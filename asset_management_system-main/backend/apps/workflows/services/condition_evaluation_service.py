"""
Service for evaluating multiple workflow conditions.
"""

import logging
from apps.workflows.condition_config import FieldType
from apps.workflows.models import WorkflowCondition
from apps.workflows.services.dropdown_service import DropdownService
from apps.workflows.services.multi_dropdown_service import MultiDropdownService
from apps.workflows.services.text_service import TextService
from apps.workflows.services.numeric_service import NumericService
from apps.workflows.services.date_service import DateService

logger = logging.getLogger(__name__)


class ConditionEvaluationService:
    """
    Service for evaluating multiple workflow conditions.
    
    This service provides methods for evaluating multiple conditions
    with AND operator logic.
    """
    
    @classmethod
    def evaluate_conditions(cls, conditions, data):
        """
        Evaluate multiple conditions with AND operator logic.
        
        Args:
            conditions: A list of WorkflowCondition instances to evaluate.
            data: The data to evaluate the conditions against.
            
        Returns:
            tuple: (result, details) where result is a boolean indicating if all conditions are met,
                  and details is a list of dictionaries with evaluation details for each condition.
        """
        if not conditions:
            # If there are no conditions, return True (no conditions to meet)
            logger.debug("No conditions to evaluate, returning True")
            return True, []
        
        evaluation_details = []
        all_conditions_met = True
        
        for condition in conditions:
            # Evaluate the condition
            result = cls.evaluate_condition(condition, data)
            
            # Add evaluation details
            evaluation_details.append({
                'condition_id': str(condition.id),
                'field_name': condition.field_name,
                'operator': condition.operator,
                'field_value': condition.field_value,
                'field_data': data.get(condition.field_name),
                'result': result
            })
            
            # Short-circuit if a condition is not met (AND logic)
            if not result:
                all_conditions_met = False
                logger.debug(f"Condition not met: {condition.field_name} {condition.operator} {condition.field_value}")
                # We could break here for efficiency, but we continue to collect all evaluation details
        
        logger.debug(f"All conditions met: {all_conditions_met}")
        return all_conditions_met, evaluation_details
    
    @classmethod
    def evaluate_condition(cls, condition:WorkflowCondition, data):
        """
        Evaluate a single workflow condition against data.
        
        Args:
            condition: The WorkflowCondition instance to evaluate.
            data: The data to evaluate the condition against.
            
        Returns:
            bool: True if the condition is met, False otherwise.
        """
        from apps.workflows.services.field_service import FieldService
        field_type = FieldService.get_field_type(
            condition.workflow_template.entity_type, 
            condition.field_name
        )
        
        # Evaluate based on field type
        if field_type == FieldType.DROPDOWN:
            return DropdownService.evaluate_condition(condition, data)
        elif field_type == FieldType.MULTI_DROPDOWN:
            return MultiDropdownService.evaluate_condition(condition, data)
        elif field_type == FieldType.TEXT:
            return TextService.evaluate_condition(condition, data)
        elif field_type == FieldType.NUMBER:
            return NumericService.evaluate_condition(condition, data)
        elif field_type == FieldType.DATE:
            return DateService.evaluate_condition(condition, data)
        else:
            logger.warning(f"Unsupported field type: {field_type}")
            return False