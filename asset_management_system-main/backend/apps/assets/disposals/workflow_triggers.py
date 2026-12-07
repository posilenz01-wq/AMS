"""
Workflow triggers for asset disposals.
"""

import logging
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError

from apps.workflows.enums import EntityType, EventType
from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService

logger = logging.getLogger(__name__)


class AssetDisposalWorkflowTrigger:
    """
    Workflow trigger for asset disposals.
    """
    
    @classmethod
    def trigger_workflow(cls, disposal_request, user):
        """
        Trigger a workflow for an asset disposal request.

        Args:
            disposal_request: The asset disposal request
            user: The user triggering the workflow

        Returns:
            dict: A dictionary containing the created workflow transaction or error message
        """
        try:
            # Log the disposal request details
            logger.info(f"Triggering workflow for disposal request {disposal_request.id}")
            disposed_assets = disposal_request.details.all()   # related name is disposal_request

            details = []        # if needed calculated fields can also be added here
            for item in disposed_assets:
                details.append({
                    'asset_id': str(item.asset.id),
                    'asset_name': item.asset.asset_name,
                    'purchase_value' : float(item.asset.purchase_value) if item.asset.purchase_value else None,
                    'disposal_date': item.disposal_date.isoformat() if item.disposal_date else None,
                    'sold_value': float(item.sold_value) if item.sold_value else None,
                    'calculated_depreciation_value': float(item.calculated_depreciation_value) if item.calculated_depreciation_value else None,
                    'reason': item.reason,
                    'comments': item.comments,
                    'document_ids': [str(doc.id) for doc in item.get_all_documents()],
                })

            # Prepare the form data for the workflow
            form_data = {
                'disposal_request_id': str(disposal_request.id),
                'details': details,
                'status': disposal_request.status,
                'asset_count': disposal_request.details.count(),
                'created_by': str(disposal_request.created_by.id) if disposal_request.created_by else None,
                'custom_fields': disposal_request.custom_fields or {},
            }

            logger.info(f"Form data prepared with {len(form_data['details'])} details and asset_count={form_data['asset_count']}")

            # Determine the workflow to trigger based on asset type, value, or other criteria
            entity_type = EntityType.ASSET_DISPOSAL
            event_type = EventType.CREATE

            logger.info(f"Determined entity type: {entity_type} for disposal request {disposal_request.id}")

            # Trigger the workflow
            result = WorkflowTriggerService.trigger_workflow(
                entity_type=entity_type,
                event_type=event_type,
                form_data=form_data,
                user=user,
                reference_object=disposal_request,
                ref_obj_class=disposal_request.__class__
            )

            # Call on_workflow_triggered to update the disposal request status and workflow instance
            if result.get('success'):
                from apps.assets.disposals.workflow_handlers import AssetDisposalApprovalHandler
                AssetDisposalApprovalHandler.on_workflow_triggered(disposal_request, result)

            logger.info(f"Asset disposal workflow triggered: {result}")
            return result

        except Exception as e:
            logger.error(f"Error triggering asset disposal workflow: {str(e)}")
            return {
                'success': False,
                'message': f"Error triggering workflow: {str(e)}"
            }