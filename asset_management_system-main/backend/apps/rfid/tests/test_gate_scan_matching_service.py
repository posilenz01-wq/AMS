"""
Tests for GateScanMatchingService.match_batch().
"""
from django.test import TestCase
from django.utils import timezone

from apps.assets.models import Asset
from apps.assets.transfers.models import AssetTransferRequest, AssetTransferRequestDetail, TransferStatus
from apps.assets.transfers.models import TrackingType as TransferTrackingType
from apps.company.models import Company
from apps.master.models import ActivityType, Location
from apps.rfid.models import MovementSession, MovementStatus, Reader, ReaderType, RFIDTransaction, Vehicle
from apps.rfid.services.gate_scan_matching_service import GateMatchOutcome, GateScanMatchingService
from apps.schedule.models import Activity, ActivityStatus
from apps.schedule.models import TrackingType as ScheduleTrackingType


class GateScanMatchingServiceTestCase(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Test Company")

        self.from_location = Location.objects.create(name="Warehouse A")
        self.to_location = Location.objects.create(name="Warehouse B")

        self.exit_reader = Reader.objects.create(
            name="Exit Reader",
            device_id="EXIT-1",
            reader_type=ReaderType.EXIT,
            location=self.from_location,
            company=self.company,
        )
        self.entry_reader = Reader.objects.create(
            name="Entry Reader",
            device_id="ENTRY-1",
            reader_type=ReaderType.ENTRY,
            location=self.to_location,
            company=self.company,
        )
        # Activities check out and check back in at the SAME location (no
        # from/to pair like a transfer) - this is the entry-side reader at
        # that shared location, for the activity round-trip tests below.
        self.activity_entry_reader = Reader.objects.create(
            name="Warehouse A Entry Reader",
            device_id="ENTRY-A",
            reader_type=ReaderType.ENTRY,
            location=self.from_location,
            company=self.company,
        )

        self.asset = Asset.objects.create(
            asset_name="Asset 1", company=self.company, rfid_epc_id="EPC-ASSET-1"
        )
        self.vehicle = Vehicle.objects.create(
            name="Truck 1", registration_number="TRK-1", epc_id="EPC-VEHICLE-1", company=self.company
        )

    def _scan(self, epc_id, reader):
        # bulk_create(), not create() - .create() fires the post_save signal
        # that tries to enqueue onto RabbitMQ (apps/rfid/signals.py). Production
        # ingestion (apps/rfid/middleware/async_worker.py) uses bulk_create()
        # for the same reason, so this is also the more faithful choice here.
        return RFIDTransaction.objects.bulk_create([RFIDTransaction(epc_id=epc_id, reader=reader)])[0]

    def _match(self, *transactions):
        """Runs a batch of one or more already-created RFIDTransaction rows
        through match_batch(), re-selecting them with reader/location loaded
        the same way apps/rfid/tasks.py does before handing a batch over."""
        ids = [t.id for t in transactions]
        rows = list(
            RFIDTransaction.objects.filter(id__in=ids)
            .select_related("reader", "reader__location")
            .order_by("scanned_at")
        )
        return GateScanMatchingService.match_batch(rows)

    def _make_asset_transfer(self, status, asset=None, from_location=None):
        transfer = AssetTransferRequest.objects.create(
            company=self.company,
            to_location=self.to_location,
            status=status,
            movement_tracking_enabled=True,
            tracking_type=TransferTrackingType.ASSET,
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer,
            asset=asset or self.asset,
            from_location=from_location or self.from_location,
        )
        return transfer

    # ------------------------------------------------------------------
    # Asset x Transfer
    # ------------------------------------------------------------------

    def test_asset_transfer_exit_match_flips_to_checked_out(self):
        transfer = self._make_asset_transfer(TransferStatus.APPROVED)

        counts = self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_OUT)
        session = MovementSession.objects.get(asset=self.asset)
        self.assertTrue(session.is_authorized)
        self.assertEqual(session.entity_id, transfer.id)

    def test_asset_transfer_entry_match_flips_to_checked_in(self):
        transfer = self._make_asset_transfer(TransferStatus.CHECKED_OUT)

        counts = self._match(self._scan(self.asset.rfid_epc_id, self.entry_reader))

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_IN)

    def test_multi_asset_transfer_requires_full_coverage_before_flipping_across_batches(self):
        asset2 = Asset.objects.create(asset_name="Asset 2", company=self.company, rfid_epc_id="EPC-ASSET-2")
        transfer = AssetTransferRequest.objects.create(
            company=self.company,
            to_location=self.to_location,
            status=TransferStatus.APPROVED,
            movement_tracking_enabled=True,
            tracking_type=TransferTrackingType.ASSET,
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer, asset=self.asset, from_location=self.from_location
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer, asset=asset2, from_location=self.from_location
        )

        counts1 = self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))
        self.assertEqual(counts1[GateMatchOutcome.MATCHED.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.APPROVED, "only 1 of 2 assets scanned - must not flip yet")

        counts2 = self._match(self._scan(asset2.rfid_epc_id, self.exit_reader))
        self.assertEqual(counts2[GateMatchOutcome.MATCHED.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_OUT, "both assets now scanned - flips")

    def test_multi_asset_transfer_full_coverage_within_a_single_batch(self):
        """Both assets scanned in ONE match_batch() call - coverage must
        complete from in-batch tracking alone, without needing a second
        batch/tick to notice the transfer is now fully covered."""
        asset2 = Asset.objects.create(asset_name="Asset 2", company=self.company, rfid_epc_id="EPC-ASSET-2")
        transfer = AssetTransferRequest.objects.create(
            company=self.company,
            to_location=self.to_location,
            status=TransferStatus.APPROVED,
            movement_tracking_enabled=True,
            tracking_type=TransferTrackingType.ASSET,
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer, asset=self.asset, from_location=self.from_location
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer, asset=asset2, from_location=self.from_location
        )

        counts = self._match(
            self._scan(self.asset.rfid_epc_id, self.exit_reader),
            self._scan(asset2.rfid_epc_id, self.exit_reader),
        )

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 2)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_OUT)

    def test_asset_transfer_wrong_location_records_unmatched_without_status_change(self):
        wrong_location = Location.objects.create(name="Wrong Gate")
        wrong_reader = Reader.objects.create(
            name="Wrong Exit Reader",
            device_id="EXIT-WRONG",
            reader_type=ReaderType.EXIT,
            location=wrong_location,
            company=self.company,
        )
        transfer = self._make_asset_transfer(TransferStatus.APPROVED)

        counts = self._match(self._scan(self.asset.rfid_epc_id, wrong_reader))

        self.assertEqual(counts[GateMatchOutcome.LOCATION_MISMATCH.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.APPROVED)
        session = MovementSession.objects.get(asset=self.asset)
        self.assertFalse(session.is_authorized)
        self.assertEqual(session.entity_id, transfer.id)

    def test_second_scan_after_transfer_already_advanced_is_not_double_applied_across_batches(self):
        transfer = self._make_asset_transfer(TransferStatus.APPROVED)

        counts1 = self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))
        self.assertEqual(counts1[GateMatchOutcome.MATCHED.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_OUT)

        # A redundant second EXIT read for the same asset, in a LATER batch -
        # the transfer has already moved past APPROVED, so this must be
        # treated as stale rather than a fresh match.
        counts2 = self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))
        self.assertEqual(counts2[GateMatchOutcome.LOCATION_MISMATCH.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_OUT)

    def test_duplicate_scan_within_the_same_batch_is_not_double_authorized(self):
        """Two EXIT reads for the same asset landing in ONE claimed batch
        (e.g. two redundant readers at the same gate) must not both become
        authorized MovementSession rows - only the first; the second is
        stale, same outcome as if it had arrived in a later batch."""
        transfer = self._make_asset_transfer(TransferStatus.APPROVED)

        counts = self._match(
            self._scan(self.asset.rfid_epc_id, self.exit_reader),
            self._scan(self.asset.rfid_epc_id, self.exit_reader),
        )

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        self.assertEqual(counts[GateMatchOutcome.LOCATION_MISMATCH.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_OUT)
        sessions = MovementSession.objects.filter(asset=self.asset)
        self.assertEqual(sessions.count(), 2)
        self.assertEqual(sorted(s.is_authorized for s in sessions), [False, True])

    def test_exit_then_entry_within_the_same_batch_advances_status_twice(self):
        """A single-asset transfer that gets EXIT-scanned then ENTRY-scanned
        within the SAME batch must progress APPROVED -> CHECKED_OUT ->
        CHECKED_IN using only in-memory status tracking, since nothing is
        persisted to the DB until after the whole batch is matched."""
        transfer = self._make_asset_transfer(TransferStatus.APPROVED)

        counts = self._match(
            self._scan(self.asset.rfid_epc_id, self.exit_reader),
            self._scan(self.asset.rfid_epc_id, self.entry_reader),
        )

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 2)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_IN)

    # ------------------------------------------------------------------
    # Vehicle x Transfer
    # ------------------------------------------------------------------

    def test_vehicle_transfer_exit_match_flips_immediately_with_one_session_per_asset(self):
        asset2 = Asset.objects.create(asset_name="Asset 2", company=self.company, rfid_epc_id="EPC-ASSET-2")
        transfer = AssetTransferRequest.objects.create(
            company=self.company,
            to_location=self.to_location,
            status=TransferStatus.APPROVED,
            movement_tracking_enabled=True,
            tracking_type=TransferTrackingType.VEHICLE,
            vehicle=self.vehicle,
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer, asset=self.asset, from_location=self.from_location
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer, asset=asset2, from_location=self.from_location
        )

        counts = self._match(self._scan(self.vehicle.epc_id, self.exit_reader))

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_OUT)
        sessions = MovementSession.objects.filter(vehicle=self.vehicle)
        self.assertEqual(sessions.count(), 2)
        self.assertEqual({s.asset_id for s in sessions}, {self.asset.id, asset2.id})

    def test_vehicle_transfer_disagreeing_from_locations_is_a_location_mismatch(self):
        other_location = Location.objects.create(name="Warehouse C")
        asset2 = Asset.objects.create(asset_name="Asset 2", company=self.company, rfid_epc_id="EPC-ASSET-2")
        transfer = AssetTransferRequest.objects.create(
            company=self.company,
            to_location=self.to_location,
            status=TransferStatus.APPROVED,
            movement_tracking_enabled=True,
            tracking_type=TransferTrackingType.VEHICLE,
            vehicle=self.vehicle,
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer, asset=self.asset, from_location=self.from_location
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer, asset=asset2, from_location=other_location
        )

        # exit_reader sits at from_location, which asset2's detail disagrees with.
        counts = self._match(self._scan(self.vehicle.epc_id, self.exit_reader))

        self.assertEqual(counts[GateMatchOutcome.LOCATION_MISMATCH.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.APPROVED)

    def test_vehicle_transfer_redundant_scan_within_same_batch_is_not_double_authorized(self):
        transfer = AssetTransferRequest.objects.create(
            company=self.company,
            to_location=self.to_location,
            status=TransferStatus.APPROVED,
            movement_tracking_enabled=True,
            tracking_type=TransferTrackingType.VEHICLE,
            vehicle=self.vehicle,
        )
        AssetTransferRequestDetail.objects.create(
            transfer_request=transfer, asset=self.asset, from_location=self.from_location
        )

        counts = self._match(
            self._scan(self.vehicle.epc_id, self.exit_reader),
            self._scan(self.vehicle.epc_id, self.exit_reader),
        )

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        self.assertEqual(counts[GateMatchOutcome.LOCATION_MISMATCH.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_OUT)

    # ------------------------------------------------------------------
    # Activity (status is never touched by a scan, per confirmed design)
    # ------------------------------------------------------------------

    def _make_activity(self, tracking_type, asset=None, vehicle=None, status=ActivityStatus.IN_PROGRESS):
        activity_type = ActivityType.objects.create(name="Inspection", company=self.company)
        today = timezone.now().date()
        return Activity.objects.create(
            activity_type=activity_type,
            asset=asset,
            vehicle=vehicle,
            location=self.from_location,
            generation_date=today,
            due_date=today,
            status=status,
            movement_tracking_required=True,
            tracking_type=tracking_type,
        )

    def test_asset_activity_exit_match_records_session_without_changing_status(self):
        activity = self._make_activity(ScheduleTrackingType.ASSET, asset=self.asset)

        counts = self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        activity.refresh_from_db()
        self.assertEqual(activity.status, ActivityStatus.IN_PROGRESS)
        session = MovementSession.objects.get(asset=self.asset)
        self.assertTrue(session.is_authorized)
        self.assertEqual(session.entity_id, activity.id)

    def test_vehicle_activity_entry_match_records_session_without_changing_status(self):
        activity = self._make_activity(ScheduleTrackingType.VEHICLE, asset=self.asset, vehicle=self.vehicle)

        # Check-out first - a check-in may only match once a check-out has
        # been recorded for this activity (see the sequencing tests below) -
        # then check back in at the SAME location the activity is at
        # (from_location) - an activity's check-in is expected back where it
        # started, not at a separate to_location like a transfer.
        self._match(self._scan(self.vehicle.epc_id, self.exit_reader))
        counts = self._match(self._scan(self.vehicle.epc_id, self.activity_entry_reader))

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        activity.refresh_from_db()
        self.assertEqual(activity.status, ActivityStatus.IN_PROGRESS)
        session = MovementSession.objects.get(vehicle=self.vehicle, movement_status=MovementStatus.CHECKIN)
        self.assertTrue(session.is_authorized)
        self.assertEqual(session.asset_id, self.asset.id)

    # ------------------------------------------------------------------
    # Activity check-out / check-in sequencing
    # ------------------------------------------------------------------

    def test_activity_checkin_without_prior_checkout_is_unregistered(self):
        """Per the RFID enhancement spec's "Check-in without matching
        check-out" rule: an ENTRY scan against an open Activity claim must
        NOT match if no check-out was ever recorded for it - it surfaces as
        an unregistered movement instead, same as a scan with no open claim
        at all."""
        self._make_activity(ScheduleTrackingType.VEHICLE, asset=self.asset, vehicle=self.vehicle)

        counts = self._match(self._scan(self.vehicle.epc_id, self.activity_entry_reader))

        self.assertEqual(counts[GateMatchOutcome.NO_OPEN_REQUEST.value], 1)
        session = MovementSession.objects.get(vehicle=self.vehicle)
        self.assertFalse(session.is_authorized)
        self.assertIsNone(session.entity_type)
        self.assertIsNone(session.entity_id)

    def test_activity_checkout_then_checkin_within_same_batch_both_match(self):
        """A check-out immediately followed by its check-in, both in ONE
        batch, must both match using only in-memory tracking - mirrors the
        transfer-side "exit then entry within the same batch" test."""
        activity = self._make_activity(ScheduleTrackingType.ASSET, asset=self.asset)

        counts = self._match(
            self._scan(self.asset.rfid_epc_id, self.exit_reader),
            self._scan(self.asset.rfid_epc_id, self.activity_entry_reader),
        )

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 2)
        sessions = MovementSession.objects.filter(asset=self.asset, entity_id=activity.id)
        self.assertEqual(sessions.count(), 2)
        self.assertTrue(all(s.is_authorized for s in sessions))

    def test_activity_checkin_matches_after_checkout_recorded_in_an_earlier_batch(self):
        """The "awaiting check-in" state must be sourced from persisted
        MovementSession history, not just in-batch tracking, so a check-out
        in one batch is still honored by a check-in scanned in a later
        batch."""
        activity = self._make_activity(ScheduleTrackingType.ASSET, asset=self.asset)

        self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))
        counts = self._match(self._scan(self.asset.rfid_epc_id, self.activity_entry_reader))

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        session = MovementSession.objects.get(
            asset=self.asset, entity_id=activity.id, movement_status=MovementStatus.CHECKIN
        )
        self.assertTrue(session.is_authorized)

    def test_activity_second_checkin_without_a_new_checkout_is_unregistered(self):
        """A check-in "consumes" its matching check-out - a second check-in
        scanned before any further check-out must be unregistered too, the
        same rule as a check-in with no check-out at all."""
        self._make_activity(ScheduleTrackingType.ASSET, asset=self.asset)

        self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))
        self._match(self._scan(self.asset.rfid_epc_id, self.activity_entry_reader))
        counts = self._match(self._scan(self.asset.rfid_epc_id, self.activity_entry_reader))

        self.assertEqual(counts[GateMatchOutcome.NO_OPEN_REQUEST.value], 1)
        unauthorized = MovementSession.objects.filter(asset=self.asset, is_authorized=False)
        self.assertEqual(unauthorized.count(), 1)

    def test_pending_activity_scan_is_not_claimed(self):
        """Per the RFID enhancement spec's "Check-out before initiation" scenario:
        a scan on an asset before the user runs start() (activity still PENDING)
        must not be associated with the activity - it must surface as an
        unregistered movement instead of an authorized check-out."""
        self._make_activity(ScheduleTrackingType.ASSET, asset=self.asset, status=ActivityStatus.PENDING)

        counts = self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))

        self.assertEqual(counts[GateMatchOutcome.NO_OPEN_REQUEST.value], 1)
        session = MovementSession.objects.get(asset=self.asset)
        self.assertFalse(session.is_authorized)
        self.assertIsNone(session.entity_id)

    def test_paused_activity_scan_is_still_claimed(self):
        """PAUSED stays scan-actionable (only PENDING is excluded) - a paused
        activity can still resume its movement tracking mid-flight."""
        activity = self._make_activity(ScheduleTrackingType.ASSET, asset=self.asset, status=ActivityStatus.PAUSED)

        counts = self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        session = MovementSession.objects.get(asset=self.asset)
        self.assertTrue(session.is_authorized)
        self.assertEqual(session.entity_id, activity.id)

    def test_open_transfer_takes_precedence_over_open_activity(self):
        self._make_activity(ScheduleTrackingType.ASSET, asset=self.asset)
        transfer = self._make_asset_transfer(TransferStatus.APPROVED)

        counts = self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        session = MovementSession.objects.get(asset=self.asset)
        self.assertEqual(session.entity_id, transfer.id)

    def test_transfer_wrong_direction_still_takes_precedence_over_activity(self):
        """An asset on a CHECKED_OUT transfer scanned by an EXIT reader (the
        wrong direction) still has an open transfer - scan_actionable_statuses()
        covers both APPROVED and CHECKED_OUT in one lookup, so this must
        resolve as a transfer LOCATION_MISMATCH, not fall through to the
        open Activity as if no transfer existed at all."""
        self._make_activity(ScheduleTrackingType.ASSET, asset=self.asset)
        transfer = self._make_asset_transfer(TransferStatus.CHECKED_OUT)

        counts = self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))

        self.assertEqual(counts[GateMatchOutcome.LOCATION_MISMATCH.value], 1)
        session = MovementSession.objects.get(asset=self.asset)
        self.assertFalse(session.is_authorized)
        self.assertEqual(session.entity_id, transfer.id)

    # ------------------------------------------------------------------
    # No entity / no open request
    # ------------------------------------------------------------------

    def test_unknown_epc_returns_no_entity_and_records_nothing(self):
        counts = self._match(self._scan("UNKNOWN-EPC", self.exit_reader))

        self.assertEqual(counts[GateMatchOutcome.NO_ENTITY.value], 1)
        self.assertFalse(MovementSession.objects.exists())

    def test_no_open_request_records_unmatched_with_no_entity_link(self):
        counts = self._match(self._scan(self.asset.rfid_epc_id, self.exit_reader))

        self.assertEqual(counts[GateMatchOutcome.NO_OPEN_REQUEST.value], 1)
        session = MovementSession.objects.get(asset=self.asset)
        self.assertFalse(session.is_authorized)
        self.assertIsNone(session.entity_type)
        self.assertIsNone(session.entity_id)

    def test_mixed_batch_produces_independent_outcomes_per_transaction(self):
        """A single batch containing several unrelated scans must resolve
        each one independently, without cross-contaminating the others."""
        transfer = self._make_asset_transfer(TransferStatus.APPROVED)
        asset2 = Asset.objects.create(asset_name="Asset 2", company=self.company, rfid_epc_id="EPC-ASSET-2")

        counts = self._match(
            self._scan(self.asset.rfid_epc_id, self.exit_reader),  # matches transfer
            self._scan(asset2.rfid_epc_id, self.exit_reader),  # no open request
            self._scan("UNKNOWN-EPC", self.exit_reader),  # no entity
        )

        self.assertEqual(counts[GateMatchOutcome.MATCHED.value], 1)
        self.assertEqual(counts[GateMatchOutcome.NO_OPEN_REQUEST.value], 1)
        self.assertEqual(counts[GateMatchOutcome.NO_ENTITY.value], 1)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, TransferStatus.CHECKED_OUT)
