"""
Services for the RFID app.
"""
import logging

from .models import (
    RFIDTransaction,
)
from apps.notifications.services import NotificationService
from apps.notifications.models import NotificationType

logger = logging.getLogger(__name__)


class RFIDMovementValidationService:
    """
    Service for validating RFID movement tracking for schedules and activities.
    """

    @staticmethod
    def validate_assets_for_movement_tracking(assets):
        """
        Validate that assets are not already part of open transfer requests.

        Args:
            assets: List of assets to validate

        Returns:
            tuple: (is_valid, error_message)
        """
        from apps.assets.concurrency_service import AssetConcurrencyService

        asset_ids = [asset.id for asset in assets]
        open_asset_ids = AssetConcurrencyService.open_transfer_asset_ids(asset_ids)

        for asset in assets:
            if asset.id in open_asset_ids:
                return False, f"Asset {asset.asset_name} is already part of an open transfer request"

        return True, None

    @staticmethod
    def validate_vehicle_for_movement_tracking(vehicle):
        """
        Validate that a vehicle is not already part of open transfer requests.

        Args:
            vehicle: Vehicle to validate

        Returns:
            tuple: (is_valid, error_message)
        """
        from apps.assets.concurrency_service import AssetConcurrencyService

        if AssetConcurrencyService.vehicle_has_open_transfer(vehicle.id):
            return False, f"Vehicle {vehicle.name} is already part of an open transfer request"

        return True, None


# TODO(rfid-cleanup): ActivityMovementTrackingService (record_activity_asset_movement,
# record_activity_vehicle_movement, _update_activity_status) and VehicleTransferMatchingService
# (find_transfers_by_vehicle_epc, process_vehicle_scan_by_epc, validate_vehicle_route,
# get_expected_route_for_transfer) were removed. Both depended directly on AssetMovement /
# VehicleMovement, and neither had any live caller anywhere in the codebase — their only callers
# were each other and the also-removed MovementRecordingService.process_scan_for_movements above.
# `apps.rfid.services.__init__` re-exported VehicleTransferMatchingService for cross-app imports;
# that re-export has been dropped too (see apps/rfid/services/__init__.py). The one external
# reference, apps/assets/transfers/tests/test_rfid_integration.py, imported
# VehicleTransferMatchingService under the alias VehicleScanService but the whole test class was
# already `@unittest.skip(...)`'d for calling a `process_fixed_reader_scan` method that never
# existed on this class — that test module needs its own cleanup pass, independent of this one.
# Rebuild activity/vehicle-EPC movement matching on top of `MovementSession` (apps.rfid.models)
# if this functionality is still needed.

# TODO(rfid-cleanup): RFIDTransactionService was removed. Its only real logic,
# process_transaction(), depended on LiveTransferDetailsService (also removed - see
# apps/rfid/services/live_transfer_details_service.py's former docstring), which imported
# apps.rfid.models.LiveTransferDetails, a model that never actually existed (a commented-out
# scaffold superseded by MovementSession) - the import failed every time, silently caught by an
# `except ImportError` that just returned True, so this never processed anything in production.
# get_pending_transactions()/get_stuck_transactions() were hardcoded to return .none() (their
# backing RFIDTransaction fields were removed), and bulk_update_transaction_status() was a
# hardcoded no-op for the same reason. categorize_error(), process_transactions_batch(), and
# notify_transfer_status_change() had no callers anywhere outside this class. The signal that
# dispatched this pipeline (apps/rfid/signals.py) and the Celery tasks that backed it
# (apps/rfid/tasks.py: schedule_transaction_processing, process_transaction_batch,
# process_transaction, monitor_transaction_processing) were removed alongside it - production
# scan processing runs entirely through GateScanMatchingService (apps.rfid.services) instead.
