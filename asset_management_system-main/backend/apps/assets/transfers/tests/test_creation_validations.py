"""
Tests for Asset Transfer Creation - Validations and the movement-tracking status flow.

Covers:
  1. Open disposal request blocks a new transfer.
  2. An existing non-Complete transfer request blocks a new one (including CHECKED_IN,
     which the pre-existing status list was missing).
  3. A scheduled activity with movement tracking blocks a new transfer (and one
     without movement tracking does not).
  4. A vehicle tied up in another open transfer or movement activity blocks reuse
     (and an activity tied to a *different* vehicle does not).
  5. AssetTransferApprovalHandler.approve_entity: non-tracking transfers complete
     immediately; movement-tracking transfers stay APPROVED for the RFID pipeline.
"""
import datetime
import uuid
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model

from apps.assets.models import Asset
from apps.master.models import Location, ActivityType
from apps.company.models import Company, Department
from apps.assets.transfers.models import (
    AssetTransferRequest,
    AssetTransferRequestDetail,
    AssetTransferHistory,
    TransferStatus,
    TrackingType,
)
from apps.assets.transfers.services.transfer_validation_service import TransferValidationService
from apps.assets.transfers.workflow_handlers import AssetTransferApprovalHandler
from apps.assets.disposals.models import AssetDisposalRequest, AssetDisposalRequestDetail, DisposalStatus
from apps.schedule.models import Activity, ActivityStatus
from apps.rfid.models import Vehicle

User = get_user_model()


class AssetTransferCreationValidationsTestCase(TestCase):
    """
    Test case for the 4 Asset Transfer Creation validation rules, enforced both by
    TransferValidationService's batched helpers and by the create API endpoint.
    """

    def setUp(self):
        self.company = Company.objects.create(name="Test Company")

        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpassword",
        )
        self.user.company = self.company
        self.user.save()

        self.location1 = Location.objects.create(name="Location 1", company=self.company)
        self.location2 = Location.objects.create(name="Location 2", company=self.company)

        self.department = Department.objects.create(name="Test Department", company=self.company)

        self.asset1 = Asset.objects.create(
            asset_name="Asset 1",
            asset_tag="A001",
            location=self.location1,
            department=self.department,
            assigned_to=self.user,
            company=self.company,
        )
        self.asset2 = Asset.objects.create(
            asset_name="Asset 2",
            asset_tag="A002",
            location=self.location1,
            department=self.department,
            assigned_to=self.user,
            company=self.company,
        )

        self.vehicle = Vehicle.objects.create(
            name="Test Vehicle",
            registration_number="TV001",
            epc_id="EPC001",
            company=self.company,
        )
        self.other_vehicle = Vehicle.objects.create(
            name="Other Vehicle",
            registration_number="TV002",
            epc_id="EPC002",
            company=self.company,
        )

        self.activity_type = ActivityType.objects.create(name="Movement Check", company=self.company)

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def _create_url(self):
        return reverse("asset-transfer-request-list")

    def _base_payload(self, asset):
        return {
            "asset_ids": [str(asset.id)],
            "reason": "relocation",
            "to_location": str(self.location2.id),
            "target_department": str(self.department.id),
            "target_custodian": str(self.user.id),
        }

    def _make_activity(self, asset=None, vehicle=None, movement_tracking_required=True, status=ActivityStatus.PENDING):
        today = datetime.date.today()
        return Activity.objects.create(
            activity_type=self.activity_type,
            asset=asset,
            vehicle=vehicle,
            generation_date=today,
            due_date=today,
            status=status,
            is_one_off=False,
            movement_tracking_required=movement_tracking_required,
        )

    # -- Rule 1: open disposal request ------------------------------------------------

    def test_assets_with_open_disposal(self):
        disposal_request = AssetDisposalRequest.objects.create(status=DisposalStatus.PENDING, created_by=self.user)
        AssetDisposalRequestDetail.objects.create(
            asset_disposal_request=disposal_request,
            asset=self.asset1,
            disposal_date=datetime.date.today(),
        )

        blocked = TransferValidationService.assets_with_open_disposal([self.asset1.id, self.asset2.id])

        self.assertEqual(blocked, {self.asset1.id})

    def test_create_transfer_blocked_by_open_disposal(self):
        disposal_request = AssetDisposalRequest.objects.create(status=DisposalStatus.PENDING, created_by=self.user)
        AssetDisposalRequestDetail.objects.create(
            asset_disposal_request=disposal_request,
            asset=self.asset1,
            disposal_date=datetime.date.today(),
        )

        response = self.client.post(self._create_url(), self._base_payload(self.asset1), format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("open disposal request", str(response.data))

    # -- Rule 2: existing open transfer request ----------------------------------------

    def test_assets_with_open_transfer_includes_checked_in(self):
        """
        CHECKED_IN was missing from the pre-existing status list; an asset sitting in
        a checked-in-but-not-yet-completed transfer must still be treated as open.
        """
        transfer_request = AssetTransferRequest.objects.create(
            reason="relocation",
            to_location=self.location2,
            target_custodian=self.user,
            target_department=self.department,
            status=TransferStatus.CHECKED_IN,
            created_by=self.user,
            company=self.company,
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer_request,
            asset=self.asset1,
            from_location=self.location1,
            current_custodian=self.user,
            current_department=self.department,
        )

        blocked = TransferValidationService.assets_with_open_transfer([self.asset1.id, self.asset2.id])

        self.assertEqual(blocked, {self.asset1.id})

    def test_create_transfer_blocked_by_open_transfer(self):
        transfer_request = AssetTransferRequest.objects.create(
            reason="relocation",
            to_location=self.location2,
            target_custodian=self.user,
            target_department=self.department,
            status=TransferStatus.PENDING,
            created_by=self.user,
            company=self.company,
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer_request,
            asset=self.asset1,
            from_location=self.location1,
            current_custodian=self.user,
            current_department=self.department,
        )

        response = self.client.post(self._create_url(), self._base_payload(self.asset1), format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("open transfer request", str(response.data))

    # -- Rule 3: scheduled activity involving movement ----------------------------------

    def test_assets_with_movement_schedule_requires_movement_tracking(self):
        """
        A scheduled activity that does not require movement tracking must not block —
        the pre-existing check blocked on any active activity, regardless of this flag.
        """
        self._make_activity(asset=self.asset1, movement_tracking_required=False)

        blocked = TransferValidationService.assets_with_movement_schedule([self.asset1.id, self.asset2.id])

        self.assertEqual(blocked, set())

    def test_create_transfer_blocked_by_movement_schedule(self):
        self._make_activity(asset=self.asset1, movement_tracking_required=True)

        response = self.client.post(self._create_url(), self._base_payload(self.asset1), format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("scheduled activity involving movement", str(response.data))

    # -- Rule 4: vehicle tied up in another open transfer or activity ------------------

    def _vehicle_payload(self, asset, vehicle):
        payload = self._base_payload(asset)
        payload.update({
            "movement_tracking_enabled": True,
            "tracking_type": TrackingType.VEHICLE,
            "vehicle": str(vehicle.id),
        })
        return payload

    def test_vehicle_has_open_transfer(self):
        AssetTransferRequest.objects.create(
            reason="relocation",
            to_location=self.location2,
            target_custodian=self.user,
            target_department=self.department,
            status=TransferStatus.PENDING,
            created_by=self.user,
            company=self.company,
            movement_tracking_enabled=True,
            tracking_type=TrackingType.VEHICLE,
            vehicle=self.vehicle,
        )

        self.assertTrue(TransferValidationService.vehicle_has_open_transfer(self.vehicle.id))
        self.assertFalse(TransferValidationService.vehicle_has_open_transfer(self.other_vehicle.id))

    def test_create_transfer_blocked_by_vehicle_open_transfer(self):
        AssetTransferRequest.objects.create(
            reason="relocation",
            to_location=self.location2,
            target_custodian=self.user,
            target_department=self.department,
            status=TransferStatus.PENDING,
            created_by=self.user,
            company=self.company,
            movement_tracking_enabled=True,
            tracking_type=TrackingType.VEHICLE,
            vehicle=self.vehicle,
        )

        response = self.client.post(
            self._create_url(), self._vehicle_payload(self.asset2, self.vehicle), format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("open transfer request", str(response.data))

    def test_vehicle_movement_activity_scoped_to_vehicle(self):
        """
        The pre-existing query didn't filter by vehicle at all, so any active activity
        (for any vehicle) blocked every vehicle. It must only block for its own vehicle.
        """
        self._make_activity(vehicle=self.other_vehicle, movement_tracking_required=True)

        self.assertFalse(TransferValidationService.vehicle_has_movement_activity(self.vehicle.id))
        self.assertTrue(TransferValidationService.vehicle_has_movement_activity(self.other_vehicle.id))

    def test_create_transfer_blocked_by_vehicle_movement_activity(self):
        self._make_activity(vehicle=self.vehicle, movement_tracking_required=True)

        response = self.client.post(
            self._create_url(), self._vehicle_payload(self.asset2, self.vehicle), format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("associated with an open activity", str(response.data))


class ApproveEntityStatusFlowTestCase(TestCase):
    """
    Test case for AssetTransferApprovalHandler.approve_entity's tracking-aware
    auto-processing: no-tracking transfers complete immediately; movement-tracking
    transfers stay APPROVED for the RFID scan pipeline to progress further.
    """

    def setUp(self):
        self.company = Company.objects.create(name="Test Company")
        self.user = User.objects.create_user(
            username="approver", email="approver@example.com", password="testpassword"
        )
        self.location1 = Location.objects.create(name="Location 1", company=self.company)
        self.location2 = Location.objects.create(name="Location 2", company=self.company)
        self.department = Department.objects.create(name="Test Department", company=self.company)

        self.asset = Asset.objects.create(
            asset_name="Asset 1",
            asset_tag="A001",
            location=self.location1,
            department=self.department,
            assigned_to=self.user,
            company=self.company,
        )
        self.vehicle = Vehicle.objects.create(
            name="Test Vehicle", registration_number="TV001", epc_id="EPC001", company=self.company
        )
        self.activity_type = ActivityType.objects.create(name="Movement Check", company=self.company)

    def _make_activity(self, status):
        today = datetime.date.today()
        return Activity.objects.create(
            activity_type=self.activity_type,
            asset=self.asset,
            generation_date=today,
            due_date=today,
            status=status,
            is_one_off=False,
            movement_tracking_required=False,
        )

    def _make_transfer(self, movement_tracking_enabled=False, tracking_type=None, vehicle=None):
        transfer_request = AssetTransferRequest.objects.create(
            reason="relocation",
            to_location=self.location2,
            target_custodian=self.user,
            target_department=self.department,
            status=TransferStatus.DRAFT,
            created_by=self.user,
            company=self.company,
            movement_tracking_enabled=movement_tracking_enabled,
            tracking_type=tracking_type,
            vehicle=vehicle,
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer_request,
            asset=self.asset,
            from_location=self.location1,
            current_custodian=self.user,
            current_department=self.department,
        )
        return transfer_request

    def test_non_tracking_transfer_completes_immediately(self):
        transfer_request = self._make_transfer(movement_tracking_enabled=False)

        AssetTransferApprovalHandler.handle_without_wftemplate(transfer_request)

        transfer_request.refresh_from_db()
        self.assertEqual(transfer_request.status, TransferStatus.COMPLETED)
        self.assertTrue(AssetTransferHistory.objects.filter(asset=self.asset).exists())

    def test_movement_tracking_transfer_stays_approved(self):
        transfer_request = self._make_transfer(
            movement_tracking_enabled=True,
            tracking_type=TrackingType.VEHICLE,
            vehicle=self.vehicle,
        )

        AssetTransferApprovalHandler.handle_without_wftemplate(transfer_request)

        transfer_request.refresh_from_db()
        self.assertEqual(transfer_request.status, TransferStatus.APPROVED)
        self.assertFalse(AssetTransferHistory.objects.filter(asset=self.asset).exists())

    # -- Execution-time guard: a Disposal/Activity opened AFTER this transfer was
    # -- created must still block it from being approved. --------------------------

    def test_approve_blocked_by_open_disposal(self):
        disposal_request = AssetDisposalRequest.objects.create(status=DisposalStatus.PENDING, created_by=self.user)
        AssetDisposalRequestDetail.objects.create(
            asset_disposal_request=disposal_request,
            asset=self.asset,
            disposal_date=datetime.date.today(),
        )
        transfer_request = self._make_transfer(movement_tracking_enabled=False)

        with self.assertRaises(Exception):
            AssetTransferApprovalHandler.handle_without_wftemplate(transfer_request)

        transfer_request.refresh_from_db()
        self.assertEqual(transfer_request.status, TransferStatus.DRAFT)

    def test_approve_blocked_by_in_progress_activity(self):
        self._make_activity(status=ActivityStatus.IN_PROGRESS)
        transfer_request = self._make_transfer(movement_tracking_enabled=False)

        with self.assertRaises(Exception):
            AssetTransferApprovalHandler.handle_without_wftemplate(transfer_request)

        transfer_request.refresh_from_db()
        self.assertEqual(transfer_request.status, TransferStatus.DRAFT)

    def test_approve_blocked_by_paused_activity(self):
        self._make_activity(status=ActivityStatus.PAUSED)
        transfer_request = self._make_transfer(movement_tracking_enabled=False)

        with self.assertRaises(Exception):
            AssetTransferApprovalHandler.handle_without_wftemplate(transfer_request)

        transfer_request.refresh_from_db()
        self.assertEqual(transfer_request.status, TransferStatus.DRAFT)

    def test_approve_not_blocked_by_pending_activity(self):
        """
        A PENDING activity has been generated/scheduled but nobody has started
        work on it - it must not block a Transfer from being approved. This is
        the exact race the bug report described: Schedule created, Transfer
        created, Activity generated afterwards (still PENDING) - the Transfer
        must still be approvable.
        """
        self._make_activity(status=ActivityStatus.PENDING)
        transfer_request = self._make_transfer(movement_tracking_enabled=False)

        AssetTransferApprovalHandler.handle_without_wftemplate(transfer_request)

        transfer_request.refresh_from_db()
        self.assertEqual(transfer_request.status, TransferStatus.COMPLETED)
