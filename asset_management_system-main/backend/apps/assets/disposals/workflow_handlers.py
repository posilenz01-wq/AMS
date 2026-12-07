"""
Workflow handlers for asset disposals.
"""

import logging
from django.utils import timezone
# from django.db import transaction  # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.assets.disposals.models import AssetDisposalRequest, AssetDisposalRequestDetail, DisposalStatus
from apps.assets.disposals.services.depreciation_service import DisposalDepreciationService
from apps.permits.services import PermitService
from apps.workflows.services.entity_handler import WorkflowEntityHandler

logger = logging.getLogger(__name__)


class AssetDisposalApprovalHandler(WorkflowEntityHandler):
    """
    Handler for asset disposal workflow approval events.
    """

    entity_types = ['asset_disposal']

    @classmethod
    def get_workflow_serializer_class(cls):
        from apps.assets.disposals.serializers import AssetDisposalRequestSerializer
        return AssetDisposalRequestSerializer

    @classmethod
    def get_entity_model_class(cls):
        return AssetDisposalRequest

    @classmethod
    def on_workflow_triggered(cls, entity_instance: AssetDisposalRequest, trigger_result: dict) -> None:
        """
        After a workflow transaction is created, set the disposal request's
        workflow_instance FK and move it to PENDING status.
        """
        from apps.workflows.models_transaction import WorkflowTransaction
        transaction_id = trigger_result.get('transaction', {}).get('id')
        if transaction_id:
            try:
                workflow_instance = WorkflowTransaction.objects.get(id=transaction_id)
                entity_instance.workflow_instance = workflow_instance
                entity_instance.status = DisposalStatus.PENDING
                entity_instance.save(update_fields=['workflow_instance', 'status'])
            except WorkflowTransaction.DoesNotExist:
                logger.warning(
                    "WorkflowTransaction %s not found when linking to disposal %s.",
                    transaction_id, entity_instance.id,
                )

    @classmethod
    def handle_without_wftemplate(cls, disposal_request: AssetDisposalRequest):
        if not disposal_request:
            raise ValidationError(_("Unable to handle the disposal request."))
        return cls.approve_entity(disposal_request, disposal_request.created_by)

    @classmethod
    @transaction.atomic
    def create_entity(cls, form_data, user):
        serializer_cls = cls.get_workflow_serializer_class()
        serializer = serializer_cls(data=form_data, context={"user": user})
        serializer.is_valid(raise_exception=True)
        disposal_request = serializer.save(created_by=user, status=DisposalStatus.DRAFT)
        return disposal_request

    @classmethod
    @transaction.atomic
    def approve_entity(cls, disposal_request: AssetDisposalRequest, user, workflow_transaction=None):
        # Re-validate at the point of entry into execution: a conflicting
        # Transfer or Activity may have been created/started for one of
        # these assets after this disposal was originally created (disposal
        # creation itself performs no such check today).
        from apps.assets.concurrency_service import AssetConcurrencyService

        details = list(
            AssetDisposalRequestDetail.objects.filter(
                asset_disposal_request=disposal_request
            ).select_related('asset')
        )
        asset_ids = [detail.asset_id for detail in details]
        open_transfer_ids = AssetConcurrencyService.open_transfer_asset_ids(asset_ids)
        open_activity_ids = AssetConcurrencyService.open_activity_asset_ids(asset_ids)
        if open_transfer_ids or open_activity_ids:
            blocking_errors = []
            for detail in details:
                if detail.asset_id in open_transfer_ids:
                    blocking_errors.append(f"Asset {detail.asset} has an open transfer request.")
                if detail.asset_id in open_activity_ids:
                    blocking_errors.append(f"Asset {detail.asset} has an activity in progress.")
            raise ValidationError({"asset_ids": blocking_errors})

        disposal_request.status = DisposalStatus.APPROVED
        if workflow_transaction is not None:
            disposal_request.workflow_instance = workflow_transaction
        disposal_request.save()

        if user is None:
            user = disposal_request.created_by

        # approve_entity is where both the no-workflow auto-approve path
        # (handle_without_wftemplate) and the workflow-approved path
        # (handle_approval) funnel through, so the permit is generated here -
        # previously only the no-workflow path produced one.
        PermitService.generate_permit(
            permit_type="AD",
            disposal_request=disposal_request,
            user=user,
        )

        if cls._is_auto_process_enabled(disposal_request):
            disposal_items = AssetDisposalRequestDetail.objects.filter(asset_disposal_request=disposal_request)
            for item in disposal_items:
                item.asset.is_disposed = True
                item.asset.save()
                DisposalDepreciationService.update_disposal_depreciation_value(item)

            disposal_request.status = DisposalStatus.COMPLETED
            disposal_request.save()

        logger.info(f"Asset disposal approved: {disposal_request.id}")
        return True

    @classmethod
    @transaction.atomic
    def reject_entity(cls, disposal_request: AssetDisposalRequest, workflow_transaction=None):
        disposal_request.status = DisposalStatus.REJECTED
        if workflow_transaction is not None:
            disposal_request.workflow_instance = workflow_transaction
        disposal_request.save()

        logger.info(f"Asset disposal rejected: {disposal_request.id}")
        return True

    @classmethod
    def handle_approval(cls, workflow_transaction):
        """
        Handle the approval of an asset disposal workflow.
        
        Args:
            workflow_transaction: The workflow transaction that was approved
            
        Returns:
            bool: True if successful, False otherwise
        """
        reference_object_id = workflow_transaction.ref_object_id
        if not reference_object_id:
            logger.error(f"No reference object ID found in workflow transaction: {workflow_transaction.transaction_id}")
            return False

        try:
            disposal_request = AssetDisposalRequest.objects.get(id=reference_object_id)
        except AssetDisposalRequest.DoesNotExist:
            logger.error(f"Disposal request not found with ID: {reference_object_id}")
            return False

        try:
            return cls.approve_entity(
                disposal_request,
                workflow_transaction.initiator,
                workflow_transaction=workflow_transaction,
            )
        except ValidationError:
            # A business-rule rejection (e.g. a conflicting open transfer/
            # activity found at approval time) must propagate so the caller
            # gets a clear error, instead of being swallowed into a bare
            # `False` here while WorkflowTransactionService.complete_workflow_transaction
            # goes on to mark the workflow transaction COMPLETED regardless -
            # which would otherwise leave the workflow saying "completed"
            # while the disposal itself silently stayed PENDING.
            raise
        except Exception as e:
            logger.error(f"Error handling asset disposal approval: {str(e)}")
            return False
    
    @classmethod
    def handle_rejection(cls, workflow_transaction):
        """
        Handle the rejection of an asset disposal workflow.
        
        Args:
            workflow_transaction: The rejected workflow transaction
            
        Returns:
            bool: True if successful, False otherwise
        """
        reference_object_id = workflow_transaction.ref_object_id
        if not reference_object_id:
            logger.error(f"No reference object ID found in workflow transaction: {workflow_transaction.transaction_id}")
            return False

        try:
            disposal_request = AssetDisposalRequest.objects.get(id=reference_object_id)
        except AssetDisposalRequest.DoesNotExist:
            logger.error(f"Disposal request not found with ID: {reference_object_id}")
            return False

        try:
            return cls.reject_entity(disposal_request, workflow_transaction=workflow_transaction)
        except Exception as e:
            logger.error(f"Error handling asset disposal rejection: {str(e)}")
            return False
    
    @classmethod
    def _is_auto_process_enabled(cls, disposal_request):
        """
        Determine if automatic processing is enabled for this disposal request.
        
        This method can be customized to enable or disable automatic processing based on:
        - Asset type
        - Disposal type
        - Company policy
        - User preferences
        
        Args:
            disposal_request: The disposal request
            
        Returns:
            bool: True if automatic processing is enabled, False otherwise
        """
        # Default to automatic processing
        return True
