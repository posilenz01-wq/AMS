"""
Tests for AssetDisposalApprovalHandler.approve_entity's execution-time guard.

Disposal creation performs no open-transfer/open-activity validation at all
(unlike Transfer creation) - the only enforcement point is approve_entity,
re-checked at the moment the disposal actually executes (APPROVED, which
immediately cascades to is_disposed=True/COMPLETED). Covers:
  1. An open Transfer on the asset blocks disposal approval.
  2. An IN_PROGRESS/PAUSED Activity on the asset blocks disposal approval.
  3. A PENDING Activity does NOT block disposal approval (it hasn't started
     occupying the asset yet).
  4. The conflict raised through the *workflow* approval path (handle_approval)
     propagates instead of being silently swallowed into a bare `False`.
"""
import datetime
from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.assets.models import Asset
from apps.assets.disposals.models import AssetDisposalRequest, AssetDisposalRequestDetail, DisposalStatus
from apps.assets.disposals.workflow_handlers import AssetDisposalApprovalHandler
from apps.assets.transfers.models import AssetTransferRequest, AssetTransferRequestDetail, TransferStatus
from apps.company.models import Company, Department
from apps.master.models import Location, ActivityType
from apps.schedule.models import Activity, ActivityStatus
from apps.users.models import User


class DisposalApprovalGuardTestCase(TestCase):
    """
    Test case for the execution-time concurrency guard in
    AssetDisposalApprovalHandler.approve_entity.
    """

    def setUp(self):
        self.company = Company.objects.create(name="Test Company")
        self.user = User.objects.create_user(
            username="disposer", email="disposer@example.com", password="testpassword"
        )
        self.location = Location.objects.create(name="Location 1", company=self.company)
        self.department = Department.objects.create(name="Test Department", company=self.company)
        self.activity_type = ActivityType.objects.create(name="Inspection", company=self.company)

        self.asset = Asset.objects.create(
            asset_name="Asset 1",
            asset_tag="A001",
            location=self.location,
            department=self.department,
            assigned_to=self.user,
            company=self.company,
        )

    def _make_disposal(self):
        disposal_request = AssetDisposalRequest.objects.create(
            status=DisposalStatus.PENDING, created_by=self.user
        )
        AssetDisposalRequestDetail.objects.create(
            asset_disposal_request=disposal_request,
            asset=self.asset,
            disposal_date=datetime.date.today(),
        )
        return disposal_request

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

    def _make_open_transfer(self):
        transfer_request = AssetTransferRequest.objects.create(
            reason="relocation",
            to_location=self.location,
            target_custodian=self.user,
            target_department=self.department,
            status=TransferStatus.APPROVED,
            created_by=self.user,
            company=self.company,
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer_request,
            asset=self.asset,
            from_location=self.location,
            current_custodian=self.user,
            current_department=self.department,
        )
        return transfer_request

    def test_approval_blocked_by_open_transfer(self):
        self._make_open_transfer()
        disposal_request = self._make_disposal()

        with self.assertRaises(ValidationError):
            AssetDisposalApprovalHandler.handle_without_wftemplate(disposal_request)

        disposal_request.refresh_from_db()
        self.assertEqual(disposal_request.status, DisposalStatus.PENDING)
        self.asset.refresh_from_db()
        self.assertFalse(self.asset.is_disposed)

    def test_approval_blocked_by_in_progress_activity(self):
        self._make_activity(status=ActivityStatus.IN_PROGRESS)
        disposal_request = self._make_disposal()

        with self.assertRaises(ValidationError):
            AssetDisposalApprovalHandler.handle_without_wftemplate(disposal_request)

        disposal_request.refresh_from_db()
        self.assertEqual(disposal_request.status, DisposalStatus.PENDING)

    def test_approval_blocked_by_paused_activity(self):
        self._make_activity(status=ActivityStatus.PAUSED)
        disposal_request = self._make_disposal()

        with self.assertRaises(ValidationError):
            AssetDisposalApprovalHandler.handle_without_wftemplate(disposal_request)

        disposal_request.refresh_from_db()
        self.assertEqual(disposal_request.status, DisposalStatus.PENDING)

    def test_approval_not_blocked_by_pending_activity(self):
        """
        A PENDING activity (generated but not yet started) must not block
        disposal approval - this is the exact race the bug report described.
        """
        self._make_activity(status=ActivityStatus.PENDING)
        disposal_request = self._make_disposal()

        AssetDisposalApprovalHandler.handle_without_wftemplate(disposal_request)

        disposal_request.refresh_from_db()
        self.assertEqual(disposal_request.status, DisposalStatus.COMPLETED)
        self.asset.refresh_from_db()
        self.assertTrue(self.asset.is_disposed)

    def test_workflow_approval_path_propagates_conflict_instead_of_swallowing(self):
        """
        handle_approval used to catch every exception from approve_entity and
        return False, which would leave the workflow transaction marked
        COMPLETED by the caller (WorkflowTransactionService) while the
        disposal itself silently stayed PENDING. A business-rule ValidationError
        must now propagate instead of being swallowed.
        """
        self._make_open_transfer()
        disposal_request = self._make_disposal()

        fake_workflow_transaction = SimpleNamespace(
            ref_object_id=disposal_request.id,
            initiator=self.user,
        )

        with self.assertRaises(ValidationError):
            AssetDisposalApprovalHandler.handle_approval(fake_workflow_transaction)

        disposal_request.refresh_from_db()
        self.assertEqual(disposal_request.status, DisposalStatus.PENDING)
