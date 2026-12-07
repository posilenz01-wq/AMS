"""
Service for handling workflow transactions.
"""

import logging
import json
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError

from apps.workflows.models import WorkflowTemplate
from apps.workflows.models_transaction import (
    WorkflowTransaction,
    WorkflowStatus,
    WorkflowTransactionHistory
)
from apps.workflows.services.approval_action_service import ApprovalActionService
from apps.workflows.services.entity_handler import WorkflowHandlerRegistry

logger = logging.getLogger(__name__)


class WorkflowTransactionService:
    """
    Service for handling workflow transactions.
    
    This service provides methods for creating, finding, processing, and completing
    workflow transactions for different entity types.
    """
    
    @classmethod
    def create_workflow_transaction(cls, entity, event_type, user, form_data):
        """
        Create a workflow transaction for an entity.
        
        Args:
            entity: The entity object or entity type string
            event_type: The type of event (e.g., 'create', 'update', 'delete')
            user: The user who initiated the action
            form_data: The form data that triggered the workflow
            
        Returns:
            dict: A dictionary containing the created workflow transaction or error message
        """
        try:
            # Determine entity type
            if isinstance(entity, str):
                entity_type = entity
                reference_object_id = None
            else:
                entity_type = entity.__class__.__name__.lower()
                reference_object_id = str(entity.id) if hasattr(entity, 'id') else None
            
            # Find matching template
            template = cls.find_matching_template(entity_type, event_type, form_data)
            
            if not template:
                logger.info(f"No matching workflow template found for {entity_type} - {event_type}")
                return {
                    'success': False,
                    'message': f"No matching workflow template found for {entity_type} - {event_type}"
                }
            
            # Create the workflow transaction
            with transaction.atomic():
                workflow_transaction = WorkflowTransaction.objects.create(
                    workflow_template=template,
                    initiator=user,
                    form_data=form_data,
                    reference_object_type=entity_type,
                    reference_object_id=reference_object_id
                )
                
                # Create the initial approval tasks
                first_level = template.approval_levels.filter(level=1).first()
                if first_level:
                    ApprovalActionService._create_approval_tasks(workflow_transaction, first_level)
                
                logger.info(f"Workflow transaction created: {workflow_transaction.transaction_id} for {entity_type} - {event_type}")
                
                return {
                    'success': True,
                    'transaction': {
                        'id': workflow_transaction.id,
                        'transaction_id': workflow_transaction.transaction_id,
                        'workflow_template': {
                            'id': template.id,
                            'name': template.name
                        },
                        'status': workflow_transaction.status,
                        'current_approval_level': workflow_transaction.current_approval_level,
                        'submission_date': workflow_transaction.submission_date,
                        'estimated_completion_date': workflow_transaction.estimated_completion_date
                    }
                }
        
        except Exception as e:
            logger.error(f"Error creating workflow transaction: {str(e)}")
            return {
                'success': False,
                'message': f"Error creating workflow transaction: {str(e)}"
            }
    
    @classmethod
    def find_matching_template(cls, entity_type, event_type, form_data):
        """
        Find a matching workflow template based on entity type, event type, and form data.
        
        Args:
            entity_type: The type of entity (e.g., 'location', 'asset')
            event_type: The type of event (e.g., 'create', 'update', 'delete')
            form_data: The form data to evaluate conditions against
            
        Returns:
            WorkflowTemplate: The matching workflow template or None if no match is found
        """
        # Find templates matching entity type and event type
        templates = WorkflowTemplate.objects.filter(
            entity_type=entity_type,
            event_type=event_type,
        ).prefetch_related('conditions')
        
        if not templates.exists():
            return None
        
        # Evaluate conditions for each template
        for template in templates:
            conditions = template.conditions.all()
            
            # If there are no conditions, this template is a match
            if not conditions.exists():
                return template
            
            # Check if all conditions are met
            all_conditions_met = True
            
            for condition in conditions:
                field_name = condition.field_name
                operator = condition.operator
                expected_value = condition.value
                
                # Get the actual value from form data
                actual_value = form_data.get(field_name)
                
                # Evaluate the condition
                if not cls._evaluate_condition(actual_value, operator, expected_value):
                    all_conditions_met = False
                    break
            
            if all_conditions_met:
                return template
        
        return None
    
    @classmethod
    def process_workflow_transaction(cls, transaction_id):
        """
        Process a workflow transaction.
        
        Args:
            transaction_id: The ID of the workflow transaction to process
            
        Returns:
            dict: A dictionary containing the result of the processing
        """
        try:
            # Get the workflow transaction
            workflow_transaction = WorkflowTransaction.objects.get(id=transaction_id)
            
            # Check if the transaction is already completed
            if workflow_transaction.status in [
                WorkflowStatus.APPROVED,
                WorkflowStatus.REJECTED,
                WorkflowStatus.CANCELLED,
                WorkflowStatus.COMPLETED
            ]:
                return {
                    'success': False,
                    'message': f"Workflow transaction {workflow_transaction.transaction_id} is already {workflow_transaction.get_status_display()}"
                }
            
            # Update the status to in progress
            workflow_transaction.status = WorkflowStatus.IN_PROGRESS
            workflow_transaction.save()
            
            logger.info(f"Workflow transaction {workflow_transaction.transaction_id} is now being processed")
            
            return {
                'success': True,
                'message': f"Workflow transaction {workflow_transaction.transaction_id} is now being processed"
            }
        
        except WorkflowTransaction.DoesNotExist:
            logger.error(f"Workflow transaction with ID {transaction_id} not found")
            return {
                'success': False,
                'message': f"Workflow transaction with ID {transaction_id} not found"
            }
        
        except Exception as e:
            logger.error(f"Error processing workflow transaction: {str(e)}")
            return {
                'success': False,
                'message': f"Error processing workflow transaction: {str(e)}"
            }

    @classmethod
    def complete_workflow_transaction(cls, workflow_transaction, current_approval_level):
        """
        Complete a workflow transaction when no next approval level exists.

        Args:
            workflow_transaction: The workflow transaction to complete
            current_approval_level: The current approval level (for history and metadata)

        Returns:
            None
        """
        workflow_transaction.status = WorkflowStatus.COMPLETED
        workflow_transaction.completion_date = timezone.now()

        entity_type = workflow_transaction.workflow_template.entity_type
        event_type = workflow_transaction.workflow_template.event_type

        # Dispatch to the registered handler for this entity type.
        # All entity handlers (asset, location, user, asset_transfer, etc.)
        # are registered via WorkflowEntityHandler subclasses.
        WorkflowHandlerRegistry.dispatch_approval(entity_type, workflow_transaction)

        # Save the workflow transaction with the updated reference_object_id
        workflow_transaction.save()

        WorkflowTransactionHistory.objects.create(
            workflow_transaction=workflow_transaction,
            action_type="completion",
            user=workflow_transaction.initiator,
            approval_level=current_approval_level.level,
            comments=_("Workflow completed successfully."),
            user_agent="",
            metadata={
                "final_approval_level_id": str(current_approval_level.id),
                "entity_action": f"{event_type}_{entity_type}",
                "entity_id": workflow_transaction.reference_object_id
            }
        )

    @classmethod
    def _evaluate_condition(cls, actual_value, operator, expected_value):
        """
        Evaluate a condition based on operator.

        Args:
            actual_value: The actual value from form data
            operator: The operator to use for comparison
            expected_value: The expected value to compare against

        Returns:
            bool: True if the condition is met, False otherwise
        """
        from apps.workflows.enums import ConditionOperator
        
        # Handle null values
        if actual_value is None:
            if operator == ConditionOperator.IS_NULL:
                return True
            elif operator == ConditionOperator.IS_NOT_NULL:
                return False
            else:
                return False
        
        # Handle empty values
        if actual_value == "" or (isinstance(actual_value, (list, dict)) and not actual_value):
            if operator == ConditionOperator.IS_EMPTY:
                return True
            elif operator == ConditionOperator.IS_NOT_EMPTY:
                return False
        
        # Convert values to appropriate types for comparison
        try:
            if isinstance(expected_value, str) and expected_value.startswith('[') and expected_value.endswith(']'):
                expected_value = json.loads(expected_value)
            # Numeric conversion: if both are numbers or numeric strings, convert to float for comparison
            elif (
                (isinstance(actual_value, (int, float)) or (isinstance(actual_value, str) and actual_value.replace('.', '', 1).isdigit()))
                and
                (isinstance(expected_value, (int, float)) or (isinstance(expected_value, str) and expected_value.replace('.', '', 1).isdigit()))
            ):
                # Convert both to float for comparison
                actual_value = float(actual_value)
                expected_value = float(expected_value)
            elif isinstance(actual_value, bool) and not isinstance(expected_value, bool):
                expected_value = str(expected_value).lower() == 'true'
        except (ValueError, json.JSONDecodeError):
            # If conversion fails, use the original value
            pass

        def _normalize_case_insensitive(value):
            if isinstance(value, str):
                return value.lower()
            if isinstance(value, list):
                return [_normalize_case_insensitive(v) for v in value]
            if isinstance(value, tuple):
                return tuple(_normalize_case_insensitive(v) for v in value)
            if isinstance(value, set):
                return {_normalize_case_insensitive(v) for v in value}
            return value
        
        # Evaluate based on operator
        if operator == ConditionOperator.EQUALS:
            return _normalize_case_insensitive(actual_value) == _normalize_case_insensitive(expected_value)
        elif operator == ConditionOperator.NOT_EQUALS:
            return _normalize_case_insensitive(actual_value) != _normalize_case_insensitive(expected_value)
        elif operator == ConditionOperator.GREATER_THAN:
            return actual_value > expected_value
        elif operator == ConditionOperator.LESS_THAN:
            return actual_value < expected_value
        elif operator == ConditionOperator.GREATER_THAN_OR_EQUALS:
            return actual_value >= expected_value
        elif operator == ConditionOperator.LESS_THAN_OR_EQUALS:
            return actual_value <= expected_value
        elif operator == ConditionOperator.CONTAINS:
            return _normalize_case_insensitive(expected_value) in _normalize_case_insensitive(actual_value)
        elif operator == ConditionOperator.NOT_CONTAINS:
            return _normalize_case_insensitive(expected_value) not in _normalize_case_insensitive(actual_value)
        elif operator == ConditionOperator.STARTS_WITH:
            return str(actual_value).lower().startswith(str(expected_value).lower())
        elif operator == ConditionOperator.ENDS_WITH:
            return str(actual_value).lower().endswith(str(expected_value).lower())
        elif operator == ConditionOperator.IN:
            return _normalize_case_insensitive(actual_value) in _normalize_case_insensitive(expected_value)
        elif operator == ConditionOperator.NOT_IN:
            return _normalize_case_insensitive(actual_value) not in _normalize_case_insensitive(expected_value)
        elif operator == ConditionOperator.BETWEEN:
            if isinstance(expected_value, list) and len(expected_value) == 2:
                return expected_value[0] <= actual_value <= expected_value[1]
            return False
        elif operator == ConditionOperator.NOT_BETWEEN:
            if isinstance(expected_value, list) and len(expected_value) == 2:
                return not (expected_value[0] <= actual_value <= expected_value[1])
            return False
        elif operator == ConditionOperator.IS_NOT_EMPTY:
            return bool(actual_value)
        
        return False
    

    @classmethod
    def migrate_transaction_table_reference_object(cls, batch_size=500):
        """
        Migrate the deprecated reference_object_type / reference_object_id fields
        to the new generic FK fields (ref_object_type / ref_object_id) using bulk update.

        Delegates per-instance field resolution to WorkflowTransaction.migrate_reference_object()
        with auto_save=False, then performs a single bulk_update per batch for efficiency.

        Args:
            batch_size (int): Number of records to bulk-update per batch. Default 500.

        Returns:
            dict: {
                'success': bool,
                'migrated': int,   # rows where at least one field was updated
                'skipped': int,    # rows where no update was possible
                'message': str
            }
        """
        migrated = 0
        skipped = 0
        try:
            # Only target rows that still need migration
            candidates = WorkflowTransaction.objects.filter(
                reference_object_type__isnull=False,
                ref_object_type__isnull=True
            ).iterator(chunk_size=batch_size)   # .exclude(reference_object_type='')

            batch = []

            for transaction_obj in candidates:
                before_type = transaction_obj.ref_object_type
                before_id = transaction_obj.ref_object_id

                # Use the model method with auto_save disabled
                transaction_obj.migrate_reference_object(auto_save=False)

                if transaction_obj.ref_object_type != before_type or transaction_obj.ref_object_id != before_id:
                    batch.append(transaction_obj)
                    migrated += 1
                else:
                    skipped += 1
                    logger.warning(
                        f"Could not migrate reference object for WorkflowTransaction "
                        f"{transaction_obj.id} (reference_object_type='{transaction_obj.reference_object_type}')"
                    )

            # Final partial batch
            if batch:
                WorkflowTransaction.objects.bulk_update(batch, ['ref_object_type', 'ref_object_id'], batch_size=batch_size)
                logger.info(f"Bulk updated {len(batch)} WorkflowTransaction records (final batch).")

            message = f"Migration complete. Migrated: {migrated}, Skipped: {skipped}."
            logger.info(message)

            return {
                'success': True,
                'migrated': migrated,
                'skipped': skipped,
                'message': message,
            }
        
        except Exception as e:
            logger.error(f"Error during migration: {str(e)}")
            return {
                'success': False,
                'migrated': migrated,
                'skipped': skipped,
                'message': f"Error during migration: {str(e)}"
            }