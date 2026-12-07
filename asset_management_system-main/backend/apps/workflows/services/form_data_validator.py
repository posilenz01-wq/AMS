"""
Workflow form_data validation dispatcher.

This module is intentionally thin. The actual validation logic lives on each
``WorkflowEntityHandler`` (see ``entity_handler.validate_form_data``) so that
entity-specific concerns — nested sub-models, document fields, custom rules
like role-existence or Auth0 checks — stay next to the rest of the entity's
workflow code.

Call sites:
    * Workflow trigger        — apps/workflows/services/workflow_trigger_service.py
    * Approver-edit endpoint  — apps/workflows/api/views/workflow_transactions.py
                                (WorkflowTransactionFormDataView.patch)

Raises ``rest_framework.exceptions.ValidationError`` (400) on failure.
"""

import logging

from apps.workflows.services.entity_handler import WorkflowHandlerRegistry

logger = logging.getLogger(__name__)


class WorkflowFormDataValidator:
    """Resolve the registered handler and delegate to its ``validate_form_data``."""

    @classmethod
    def validate(
        cls,
        entity_type: str,
        event_type: str,
        form_data: dict,
        reference_object=None,
        user=None,
        context: dict = None,
    ) -> None:
        """
        Args:
            entity_type: Entity-type string (e.g. ``'asset'``, ``'user'``).
            event_type:  ``'create'`` | ``'update'`` | ``'delete'``.
            form_data:   Proposed payload to validate.
            reference_object: Required for UPDATE — the existing entity instance.
            user:        Requesting user (added to serializer context).
            context:     Extra serializer context (optional).
        """
        handler = WorkflowHandlerRegistry.get_handler(entity_type)
        if handler is None:
            logger.info(
                "WorkflowFormDataValidator: no handler registered for entity_type=%s — skipping validation.",
                entity_type,
            )
            return

        handler.validate_form_data(
            form_data=form_data,
            event_type=event_type,
            reference_object=reference_object,
            user=user,
            context=context,
        )
