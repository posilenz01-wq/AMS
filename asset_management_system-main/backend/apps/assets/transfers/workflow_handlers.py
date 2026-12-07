"""
Workflow handlers for asset transfers.
"""

import logging

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.assets.transfers.models import AssetTransferRequest, TransferStatus
from apps.assets.transfers.services.asset_transfer_service import AssetTransferService
from apps.permits.services import PermitService
from apps.workflows.services.entity_handler import WorkflowEntityHandler

logger = logging.getLogger(__name__)


class AssetTransferApprovalHandler(WorkflowEntityHandler):
    """
    Handler for asset transfer workflow approval events.
    """

    entity_types = ['asset_transfer', 'bulk_asset_transfer', 'high_value_asset_transfer']

    @classmethod
    def get_workflow_serializer_class(cls):
        from apps.assets.transfers.serializers import AssetTransferRequestSerializer
        return AssetTransferRequestSerializer

    @classmethod
    def get_entity_model_class(cls):
        return AssetTransferRequest

    @classmethod
    def on_workflow_triggered(cls, entity_instance: AssetTransferRequest, trigger_result: dict) -> None:
        """
        After a workflow transaction is created, set the transfer request's
        workflow_instance FK and move it to PENDING status.
        """
        from apps.workflows.models_transaction import WorkflowTransaction
        transaction_id = trigger_result.get('transaction', {}).get('id')
        if transaction_id:
            try:
                workflow_instance = WorkflowTransaction.objects.get(id=transaction_id)
                entity_instance.workflow_instance = workflow_instance
                entity_instance.status = TransferStatus.PENDING
                entity_instance.save(update_fields=['workflow_instance', 'status'])
            except WorkflowTransaction.DoesNotExist:
                logger.warning(
                    "WorkflowTransaction %s not found when linking to transfer %s.",
                    transaction_id, entity_instance.id,
                )

    @classmethod
    def handle_without_wftemplate(cls, transfer_request: AssetTransferRequest):
        if not transfer_request:
            raise ValidationError(_("Unable to handle the transfer request."))
        return cls.approve_entity(transfer_request, transfer_request.created_by)

    @classmethod
    def create_entity(cls, form_data, user):
        # Atomicity is the caller's responsibility (the view wraps create_entity +
        # permit generation + workflow trigger in one transaction.atomic() block) -
        # not duplicated here as a nested savepoint.
        serializer_cls = cls.get_workflow_serializer_class()
        serializer = serializer_cls(data=form_data, context={"user": user})
        serializer.is_valid(raise_exception=True)
        transfer_request = serializer.save(created_by=user, status=TransferStatus.PENDING)
        return transfer_request

    @classmethod
    def approve_entity(cls, transfer_request: AssetTransferRequest, user):
        # Atomicity is the caller's responsibility: either the view's
        # transaction.atomic() block (auto-approve path) or the workflow engine's
        # approve_task (@transaction.atomic in apps.workflows.services.approval_action_service) -
        # not duplicated here as a nested savepoint.
        if user is None:
            user = transfer_request.created_by

        # Re-validate at the point of entry into execution: a conflicting
        # Disposal or Activity may have been created/started for one of
        # these assets after this transfer was originally created (that
        # creation-time check only saw the world as it was then).
        from apps.assets.concurrency_service import AssetConcurrencyService

        asset_ids = list(transfer_request.details.values_list('asset_id', flat=True))
        open_disposal_ids = AssetConcurrencyService.open_disposal_asset_ids(asset_ids)
        open_activity_ids = AssetConcurrencyService.open_activity_asset_ids(asset_ids)
        if open_disposal_ids or open_activity_ids:
            blocking_errors = []
            for detail in transfer_request.details.select_related('asset'):
                if detail.asset_id in open_disposal_ids:
                    blocking_errors.append(f"Asset {detail.asset} has an open disposal request.")
                if detail.asset_id in open_activity_ids:
                    blocking_errors.append(f"Asset {detail.asset} has an activity in progress.")
            raise ValidationError({"asset_ids": blocking_errors})

        transfer_request.status = TransferStatus.APPROVED
        transfer_request.save()

        # Permit generation timeline: PENDING -> [Workflow if defined] -> APPROVED
        # (here) -> either instant-COMPLETED or CHECKED_OUT/CHECKED_IN/COMPLETED via
        # RFID, depending on movement_tracking_enabled. approve_entity is the one
        # place both the no-workflow auto-approve path (handle_without_wftemplate)
        # and the workflow-approved path (handle_approval) funnel through, so
        # generating the permit here - rather than at creation, before the transfer
        # is even approved - covers all 4 workflow/tracking combinations at the
        # same point in the timeline.
        PermitService.generate_permit(
            permit_type="AT",  # Assuming "AT" is the code for Asset Transfer permits
            transfer_request=transfer_request,
            user=user,
        )

        if cls._is_auto_process_enabled(transfer_request):
            if transfer_request.details.count() > 1:
                AssetTransferService.process_bulk_transfer(transfer_request, user)
            else:
                AssetTransferService.process_transfer_request(transfer_request, user)
        # else: movement tracking is enabled, so the transfer stays APPROVED and
        # progresses to CHECKED_OUT/CHECKED_IN/COMPLETED via the RFID scan pipeline.

        logger.info(f"Asset transfer approved: {transfer_request.id}")
        return True

    @classmethod
    def reject_entity(cls, transfer_request: AssetTransferRequest):
        # Atomicity is the caller's responsibility (the workflow engine's
        # reject_task, @transaction.atomic in apps.workflows.services.approval_action_service) -
        # not duplicated here as a nested savepoint.
        transfer_request.status = TransferStatus.REJECTED
        transfer_request.save()

        logger.info(f"Asset transfer rejected: {transfer_request.id}")
        return True

    @classmethod
    def handle_approval(cls, workflow_transaction):
        """
        Handle the approval of an asset transfer workflow.

        Args:
            workflow_transaction: The workflow transaction that was approved

        Returns:
            bool: True if successful, False otherwise
        """

        reference_object_id = workflow_transaction.ref_object_id
        if not reference_object_id:
            logger.error(f"No reference object ID found in workflow transaction: {workflow_transaction.transaction_id}")
            error_msg = _("No reference object ID found in workflow transaction:") + f" {workflow_transaction.transaction_id}"
            raise AssetTransferRequest.DoesNotExist(error_msg)

        try:
            transfer_request = AssetTransferRequest.objects.get(id=reference_object_id)
        except AssetTransferRequest.DoesNotExist:
            logger.error(f"Transfer request not found with ID: {reference_object_id}")
            raise

        return cls.approve_entity(transfer_request, workflow_transaction.initiator)

    @classmethod
    def handle_rejection(cls, workflow_transaction):
        """
        Handle the rejection of an asset transfer workflow.
        
        Args:
            workflow_transaction: The workflow transaction that was rejected
            
        Returns:
            bool: True if successful, False otherwise
        """

        reference_object_id = workflow_transaction.ref_object_id
        if not reference_object_id:
            logger.error(f"No reference object ID found in workflow transaction: {workflow_transaction.transaction_id}")
            error_msg = _("No reference object ID found in workflow transaction:") + f" {workflow_transaction.transaction_id}"
            raise AssetTransferRequest.DoesNotExist(error_msg)

        try:
            transfer_request = AssetTransferRequest.objects.get(id=reference_object_id)
        except AssetTransferRequest.DoesNotExist:
            logger.error(f"Transfer request not found with ID: {reference_object_id}")
            raise

        return cls.reject_entity(transfer_request)
        
    
    @classmethod
    def _is_auto_process_enabled(cls, transfer_request):
        """
        Determine if automatic processing is enabled for this transfer request.

        Transfers without movement tracking complete immediately on approval.
        Movement-tracked transfers stay APPROVED and are progressed through
        CHECKED_OUT/CHECKED_IN/COMPLETED by the RFID scan pipeline instead.

        Args:
            transfer_request: The transfer request

        Returns:
            bool: True if automatic processing is enabled, False otherwise
        """
        return not transfer_request.movement_tracking_enabled
