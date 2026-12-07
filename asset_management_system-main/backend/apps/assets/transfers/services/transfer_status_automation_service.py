"""
Service for automating asset transfer status updates based on RFID scans.
"""
from django.utils import timezone
from apps.multi_tenancy import transaction
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.contrib.contenttypes.models import ContentType

from apps.assets.transfers.models import AssetTransferRequest, AssetTransferRequestDetail, TransferStatus, TrackingType
from apps.rfid.models import MovementSession, MovementStatus, MovementTracking, ReaderType

# A manual status update that lands on one of these transitions is standing
# in for the RFID scan that would normally have driven it (see
# GateScanMatchingService) - recorded as a MovementSession audit row so a
# force-closed step is queryable the same way a scanned one is.
FORCE_CLOSURE_TRANSITIONS = {
    (TransferStatus.APPROVED, TransferStatus.CHECKED_OUT): MovementStatus.FORCE_CHECKOUT,
    (TransferStatus.CHECKED_OUT, TransferStatus.CHECKED_IN): MovementStatus.FORCE_CHECKIN,
}

class TransferStatusAutomationService:
    """
    Service for automating asset transfer status updates based on RFID scans.
    """
    
    @staticmethod
    def update_transfer_status(transfer_id, new_status, user, comments=None):
        """
        Update a transfer status manually.

        Raises django.core.exceptions.ValidationError on any failure -
        settings.REST_FRAMEWORK['EXCEPTION_HANDLER'] (see
        apps.core.utils.exception_handler.custom_exception_handler) converts
        that into a proper 400 response, so callers don't need to inspect a
        result dict themselves.

        Args:
            transfer_id (str): Transfer ID
            new_status (str): New status
            user (User): User updating the status
            comments (str, optional): Comment explaining the status update

        Returns:
            AssetTransferRequest: the updated transfer.
        """
        try:
            transfer = AssetTransferRequest.objects.get(id=transfer_id)
        except AssetTransferRequest.DoesNotExist:
            raise ValidationError(f"Transfer not found with ID {transfer_id}")

        valid_transitions = TransferStatusAutomationService.get_valid_status_transitions(transfer.status)
        if new_status not in valid_transitions:
            raise ValidationError(f"Invalid status transition from {transfer.status} to {new_status}")

        # Update transfer status
        previous_status = transfer.status
        transfer.status = new_status

        # TODO(transfer-fields-cleanup): checkout_approved_by/checkout_approved_at and
        # checkin_approved_by/checkin_approved_at were removed from AssetTransferRequest
        # (apps/assets/transfers/models.py) with no replacement field, so who approved a
        # checkout/checkin and when is no longer recorded here. Re-add equivalents on the
        # model if that attribution is still needed.
        with transaction.atomic():
            if new_status == TransferStatus.COMPLETED:
                transfer.completed_at = timezone.now()
                transfer.save(update_fields=['status', 'completed_at'])
            else:
                transfer.save(update_fields=['status'])

            force_status = FORCE_CLOSURE_TRANSITIONS.get((previous_status, new_status))
            if force_status and transfer.movement_tracking_enabled:
                TransferStatusAutomationService._record_force_closure(transfer, force_status, user, comments)

            # Check-in (real or force) is the last real-world event a
            # movement-tracked transfer gets - complete it the same way
            # GateScanMatchingService does for a real RFID checkin.
            if new_status == TransferStatus.CHECKED_IN:
                from apps.assets.transfers.services.asset_transfer_service import AssetTransferService
                AssetTransferService.complete_transfer(transfer, user)

        # Create notification
        if transfer.created_by is not None:
            from apps.notifications.models import NotificationType
            from apps.notifications.services import NotificationService
            recipient = transfer.created_by
            NotificationService.create_notification(
                user=recipient,
                notification_type=NotificationType.TRANSFER_STATUS_UPDATE,
                context_data={
                    "user": {
                        "username": recipient.username,
                        "first_name": recipient.first_name,
                        "last_name": recipient.last_name,
                        "email": recipient.email,
                    },
                    "transfer": {"id": str(transfer.id)},
                    "previous_status": previous_status,
                    "new_status": transfer.status,
                },
            )

        return transfer

    @staticmethod
    def force_checkout(transfer_id, user, comments):
        """
        Explicit force-checkout endpoint: closes the checkout step of a
        movement-tracked transfer when the RFID exit scan never came
        through. Only valid from APPROVED - unlike update_transfer_status's
        generic new_status param, this validates the precondition and
        requires a comment itself, rather than leaving it to the caller.
        """
        return TransferStatusAutomationService._force_close_step(
            transfer_id, required_status=TransferStatus.APPROVED,
            target_status=TransferStatus.CHECKED_OUT, user=user, comments=comments,
        )

    @staticmethod
    def force_checkin(transfer_id, user, comments):
        """
        Explicit force-checkin endpoint: closes the check-in step of a
        movement-tracked transfer when the RFID entry scan never came
        through - also completes the transfer, same as a real checkin does
        (see update_transfer_status). Only valid from CHECKED_OUT.
        """
        return TransferStatusAutomationService._force_close_step(
            transfer_id, required_status=TransferStatus.CHECKED_OUT,
            target_status=TransferStatus.CHECKED_IN, user=user, comments=comments,
        )

    @staticmethod
    def _force_close_step(transfer_id, required_status, target_status, user, comments):
        """
        Shared precondition checks for force_checkout/force_checkin, kept
        out of update_transfer_status so a generic manual status change
        doesn't have to carry these stricter rules: a comment is mandatory
        (force-closing always needs one, unlike an ordinary status change),
        the transfer must currently be in the exact status this force step
        stands in for, and movement tracking must actually be enabled -
        otherwise there was never an RFID scan to substitute for, and
        update_transfer_status would silently skip _record_force_closure
        while still reporting success.

        Raises django.core.exceptions.ValidationError on any failure - see
        update_transfer_status's docstring for how that becomes a 400.

        Returns:
            AssetTransferRequest: the updated transfer.
        """
        if not comments or not comments.strip():
            raise ValidationError("A comment is required to force-close this step.")

        try:
            transfer = AssetTransferRequest.objects.get(id=transfer_id)
        except AssetTransferRequest.DoesNotExist:
            raise ValidationError(f"Transfer not found with ID {transfer_id}")

        if transfer.status != required_status:
            raise ValidationError(
                f"Cannot force this step: transfer must be {required_status} first "
                f"(current status: {transfer.status})."
            )

        if not transfer.movement_tracking_enabled:
            raise ValidationError(
                "Movement tracking is not enabled for this transfer - use the regular status update instead."
            )

        return TransferStatusAutomationService.update_transfer_status(
            transfer_id=transfer_id, new_status=target_status, user=user, comments=comments,
        )

    @staticmethod
    def _record_force_closure(transfer, force_status, user, comments):
        """
        Writes the MovementSession audit row(s) GateScanMatchingService would
        have written had a matching RFID scan come through for this step
        instead. Vehicle-tracked transfers get one row for the vehicle;
        asset-tracked transfers get one row per asset still missing an
        authorized scan in this direction - an asset that WAS already
        scanned keeps its real checkin/checkout row instead of being
        overwritten by a force one, so force-closing only ever fills the gap
        left by assets that were never scanned.
        """
        content_type_transfer = ContentType.objects.get_for_model(AssetTransferRequest)
        reader_type = ReaderType.EXIT if force_status == MovementStatus.FORCE_CHECKOUT else ReaderType.ENTRY

        if transfer.tracking_type == TrackingType.VEHICLE:
            if transfer.vehicle_id is None:
                return
            MovementSession.objects.create(
                entity_type=content_type_transfer, entity_id=transfer.id, asset=None, vehicle_id=transfer.vehicle_id,
                movement_type=MovementTracking.VEHICLE, movement_status=force_status, reader=None, transaction=None,
                scanned_at=timezone.now(), is_authorized=True, company=transfer.company,
                force_closed_by=user, force_closure_comments=comments,
            )
            return

        already_scanned_asset_ids = MovementSession.objects.filter(
            entity_type=content_type_transfer, entity_id=transfer.id, is_authorized=True,
            movement_type=MovementTracking.ASSET, reader__reader_type=reader_type,
        ).values_list("asset_id", flat=True)
        unscanned_asset_ids = AssetTransferRequestDetail.objects.filter(
            transfer_request_id=transfer.id
        ).exclude(asset_id__in=already_scanned_asset_ids).values_list("asset_id", flat=True)

        sessions = [
            MovementSession(
                entity_type=content_type_transfer, entity_id=transfer.id, asset_id=asset_id, vehicle=None,
                movement_type=MovementTracking.ASSET, movement_status=force_status, reader=None, transaction=None,
                scanned_at=timezone.now(), is_authorized=True, company=transfer.company,
                force_closed_by=user, force_closure_comments=comments,
            )
            for asset_id in unscanned_asset_ids
        ]
        if sessions:
            MovementSession.objects.bulk_create(sessions)

    @staticmethod
    def get_valid_status_transitions(current_status):
        """
        Get valid status transitions for a given status.
        
        Args:
            current_status (str): Current status
            
        Returns:
            list: List of valid status transitions
        """
        # Define status flow
        status_flow = {
            TransferStatus.DRAFT: [TransferStatus.PENDING, TransferStatus.CANCELLED],
            TransferStatus.PENDING: [TransferStatus.APPROVED, TransferStatus.REJECTED, TransferStatus.CANCELLED],
            TransferStatus.APPROVED: [TransferStatus.CHECKED_OUT, TransferStatus.CANCELLED],
            TransferStatus.CHECKED_OUT: [TransferStatus.CHECKED_IN, TransferStatus.CANCELLED],
            TransferStatus.CHECKED_IN: [TransferStatus.COMPLETED, TransferStatus.CANCELLED],
            TransferStatus.COMPLETED: [],
            TransferStatus.REJECTED: [],
            TransferStatus.CANCELLED: []
        }
        
        return status_flow.get(current_status, [])
    
    @staticmethod
    def get_status_flow():
        """
        Get the complete status flow for asset transfers.
        
        Returns:
            dict: Status flow information
        """
        # Define status flow
        status_flow = {
            TransferStatus.DRAFT: {
                'next_statuses': [TransferStatus.PENDING, TransferStatus.CANCELLED],
                'rfid_triggered': False,
                'description': 'Transfer request created but not submitted'
            },
            TransferStatus.PENDING: {
                'next_statuses': [TransferStatus.APPROVED, TransferStatus.REJECTED, TransferStatus.CANCELLED],
                'rfid_triggered': False,
                'description': 'Transfer request submitted and awaiting approval'
            },
            TransferStatus.APPROVED: {
                'next_statuses': [TransferStatus.CHECKED_OUT, TransferStatus.CANCELLED],
                'rfid_triggered': True,
                'description': 'Transfer request approved and ready for check-out'
            },
            TransferStatus.CHECKED_OUT: {
                'next_statuses': [TransferStatus.CHECKED_IN, TransferStatus.CANCELLED],
                'rfid_triggered': True,
                'description': 'Asset/vehicle checked out from source location'
            },
            TransferStatus.CHECKED_IN: {
                'next_statuses': [TransferStatus.COMPLETED, TransferStatus.CANCELLED],
                'rfid_triggered': True,
                'description': 'Asset/vehicle checked in at destination location'
            },
            TransferStatus.COMPLETED: {
                'next_statuses': [],
                'rfid_triggered': False,
                'description': 'Transfer completed and finalized'
            },
            TransferStatus.REJECTED: {
                'next_statuses': [],
                'rfid_triggered': False,
                'description': 'Transfer request rejected'
            },
            TransferStatus.CANCELLED: {
                'next_statuses': [],
                'rfid_triggered': False,
                'description': 'Transfer request cancelled'
            }
        }
        
        return status_flow