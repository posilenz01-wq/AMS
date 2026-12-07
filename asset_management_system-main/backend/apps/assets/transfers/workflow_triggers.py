"""
Workflow triggers for asset transfers.
"""

import logging
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError

from apps.workflows.enums import EntityType, EventType
from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService

logger = logging.getLogger(__name__)


class AssetTransferWorkflowTrigger:
    """
    Workflow trigger for asset transfers.
    """
    
    @classmethod
    def trigger_workflow(cls, transfer_request, user):
        """
        Trigger a workflow for an asset transfer request.

        Args:
            transfer_request: The asset transfer request
            user: The user triggering the workflow

        Returns:
            dict: A dictionary containing the created workflow transaction or error message
        """
        try:

            transfer_items = transfer_request.details.all()
            details = [
                {
                    'asset_id': str(item.asset.id),
                    'from_location': str(item.from_location.id) if item.from_location else None,
                    'current_department' : str(item.current_department.id) if item.current_department else None,
                    'current_custodian': str(item.current_custodian.id) if item.current_custodian else None
                } for item in transfer_items]

            # Prepare the form data for the workflow
            form_data = {
                'transfer_request_id': str(transfer_request.id),
                'reason': transfer_request.reason,
                'to_location': str(transfer_request.to_location.id) if transfer_request.to_location else None,
                'target_custodian': str(transfer_request.target_custodian.id) if transfer_request.target_custodian else None,
                'target_department': str(transfer_request.target_department.id) if transfer_request.target_department else None,
                'transfer_cost': float(transfer_request.transfer_cost) if transfer_request.transfer_cost else None,
                'comments': transfer_request.comments,
                'details': details,
                'asset_count': transfer_request.details.count(),
                'created_by': str(transfer_request.created_by.id) if transfer_request.created_by else None,
                'custom_fields': transfer_request.custom_fields or {},
                'document_ids': [str(doc.id) for doc in transfer_request.get_all_documents()],
            }

            # Determine the workflow to trigger based on asset type, value, or other criteria
            entity_type = EntityType.ASSET_TRANSFER
            event_type = EventType.CREATE

            # Trigger the workflow
            result = WorkflowTriggerService.trigger_workflow(
                entity_type=entity_type,
                event_type=event_type,
                form_data=form_data,
                user=user,
                reference_object=transfer_request,
                ref_obj_class=transfer_request.__class__
            )

            # Call on_workflow_triggered to update the transfer request status and workflow instance
            if result.get('success'):
                from apps.assets.transfers.workflow_handlers import AssetTransferApprovalHandler
                AssetTransferApprovalHandler.on_workflow_triggered(transfer_request, result)

            logger.info(f"Asset transfer workflow triggered: {result}")
            return result

        except Exception as e:
            logger.error(f"Error triggering asset transfer workflow: {str(e)}")
            return {
                'success': False,
                'message': f"Error triggering workflow: {str(e)}"
            }
    