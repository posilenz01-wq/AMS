"""
Service for handling entity actions after workflow approval.
"""

import logging
from apps.multi_tenancy import transaction
from django.utils.translation import gettext_lazy as _

logger = logging.getLogger(__name__)


class EntityActionService():
    """
    Service for handling entity actions after workflow approval.
    This service is responsible for creating or updating entities
    based on the form data stored in workflow transactions.
    """

    @classmethod
    def update_asset_transfer_status(cls, reference_object_type, workflow_transaction, status): # reference_object_type Deprecated
        """
        Update the status of an asset transfer based on workflow transaction status.

        Delegates to WorkflowHandlerRegistry so no handler-specific logic lives here.
        """
        from apps.workflows.services.entity_handler import WorkflowHandlerRegistry
        try:
            if status == 'approved':
                dispatched = WorkflowHandlerRegistry.dispatch_approval(reference_object_type, workflow_transaction)
            elif status == 'cancelled':
                dispatched = WorkflowHandlerRegistry.dispatch_cancel(reference_object_type, workflow_transaction)
            else:
                dispatched = WorkflowHandlerRegistry.dispatch_rejection(reference_object_type, workflow_transaction)

            if dispatched:
                logger.info("Asset transfer status updated via registry.")
            return dispatched

        except Exception as e:
            logger.error(f"Error updating asset transfer status: {str(e)}")
            raise ValueError(f"Failed to update asset transfer status: {str(e)}") from e

    @classmethod
    def update_asset_disposal_status(cls, reference_object_type, workflow_transaction, status):     # Deprecated reference_object_type
        """
        Update the status of an asset disposal based on workflow transaction status.

        Delegates to WorkflowHandlerRegistry so no handler-specific logic lives here.
        """
        from apps.workflows.services.entity_handler import WorkflowHandlerRegistry
        try:
            if status == 'approved':
                dispatched = WorkflowHandlerRegistry.dispatch_approval(reference_object_type, workflow_transaction)
            elif status == 'cancelled':
                dispatched = WorkflowHandlerRegistry.dispatch_cancel(reference_object_type, workflow_transaction)
            else:
                dispatched = WorkflowHandlerRegistry.dispatch_rejection(reference_object_type, workflow_transaction)

            if dispatched:
                logger.info("Asset disposal status updated via registry.")
            return dispatched

        except Exception as e:
            logger.error(f"Error updating asset disposal status: {str(e)}")
            return False
    