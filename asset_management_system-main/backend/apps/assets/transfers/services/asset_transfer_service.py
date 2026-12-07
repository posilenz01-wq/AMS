"""
Asset transfer service: post-approval processing of transfer requests.

Creation is owned by the serializer (AssetTransferRequestSerializer.create);
this module only handles the business action that runs after workflow approval
(or directly when no workflow template exists).
"""

import logging
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.assets.transfers.models import (
    AssetTransferHistory,
    TransferStatus,
)

logger = logging.getLogger(__name__)


class AssetTransferService:
    """
    Post-approval processing for asset transfer requests.
    """

    @classmethod
    def complete_transfer(cls, transfer_request, user=None):
        """
        Completes a transfer regardless of how it got here - shared entry
        point for both the no-movement-tracking instant-complete-on-approval
        path and a movement-tracked transfer that has just reached
        CHECKED_IN (via a real RFID scan or a manual/force check-in), since
        check-in is the last real-world event either path ever gets.

        Falls back to the transfer's own creator when no acting user is
        given (e.g. an automated RFID-triggered completion), same fallback
        AssetTransferApprovalHandler.approve_entity uses.
        """
        if user is None:
            user = transfer_request.created_by

        if transfer_request.details.count() > 1:
            return cls.process_bulk_transfer(transfer_request, user)
        return cls.process_transfer_request(transfer_request, user)

    @classmethod
    def process_transfer_request(cls, transfer_request, user):
        """
        Process an approved (or checked-in) single-asset transfer request.

        Atomicity is the caller's responsibility (this always runs inside
        AssetTransferApprovalHandler.approve_entity, itself always called from
        within the view's or workflow engine's own transaction.atomic() block) -
        not duplicated here as a nested savepoint.
        """
        try:
            if transfer_request.status not in (TransferStatus.APPROVED, TransferStatus.CHECKED_IN):
                raise ValidationError(_("Only approved or checked-in transfer requests can be processed."))

            for item in transfer_request.details.all():
                AssetTransferHistory.objects.create(
                    asset=item.asset,
                    transfer_date=timezone.now().date(),
                    from_location=item.from_location,
                    to_location=transfer_request.to_location,
                    back_to_store=False,
                    assigned_to=item.current_custodian,
                    department=item.current_department,
                    transfer_cost=transfer_request.transfer_cost,
                    reason=transfer_request.reason,
                    status=TransferStatus.COMPLETED,
                    workflow_instance=transfer_request.workflow_instance,
                    comments=transfer_request.comments,
                    created_by=user,
                )

                item.asset.location = transfer_request.to_location
                if transfer_request.target_custodian:
                    item.asset.assigned_to = transfer_request.target_custodian
                if transfer_request.target_department:
                    item.asset.department = transfer_request.target_department
                item.asset.save()

            transfer_request.status = TransferStatus.COMPLETED
            transfer_request.completed_at = timezone.now()
            transfer_request.save()

            logger.info(f"Transfer request processed: {transfer_request.id} by {user}")
            return True

        except Exception as e:
            logger.error(f"Error processing transfer request: {e}")
            raise ValidationError(_("Error processing transfer request:") + f" {e}")

    @classmethod
    def process_bulk_transfer(cls, transfer_request, user):
        """
        Process an approved (or checked-in) multi-asset transfer request.
        """
        if transfer_request.status not in (TransferStatus.APPROVED, TransferStatus.CHECKED_IN):
            raise ValidationError(_("Only approved or checked-in transfer requests can be processed."))

        failed_assets = []

        for item in transfer_request.details.all():
            try:
                AssetTransferHistory.objects.create(
                    asset=item.asset,
                    transfer_date=timezone.now().date(),
                    from_location=item.from_location,
                    to_location=transfer_request.to_location,
                    back_to_store=False,
                    assigned_to=item.current_custodian,
                    department=item.current_department,
                    transfer_cost=transfer_request.transfer_cost,
                    reason=transfer_request.reason,
                    status=TransferStatus.COMPLETED,
                    workflow_instance=transfer_request.workflow_instance,
                    comments=transfer_request.comments,
                    created_by=user,
                )

                item.asset.location = transfer_request.to_location
                if transfer_request.target_custodian:
                    item.asset.assigned_to = transfer_request.target_custodian
                if transfer_request.target_department:
                    item.asset.department = transfer_request.target_department
                item.asset.save()

            except Exception as e:
                logger.error(f"Error processing asset {item.asset.id} in bulk transfer: {e}")
                failed_assets.append(str(item.asset.id))

        if failed_assets:
            logger.warning(
                f"Bulk transfer {transfer_request.id} partially processed. Failed: {failed_assets}"
            )
            raise ValidationError(_("Bulk transfer request failed. Assets:") + f" {failed_assets}")

        transfer_request.status = TransferStatus.COMPLETED
        transfer_request.completed_at = timezone.now()
        transfer_request.save()

        logger.info(f"Bulk transfer request processed: {transfer_request.id} by {user}")
        return True
