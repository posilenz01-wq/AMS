"""
Service for evaluating multi-dropdown (MULTI_CHOICES custom field) workflow conditions.

For MULTI_DROPDOWN fields the entity's stored value is a list of UUIDs (the selected
options).  Evaluation uses intersection logic:

- IN:     passes if at least one of the entity's values is present in the criteria list.
- NOT_IN: passes if none of the entity's values are present in the criteria list.
"""

import logging

from apps.workflows.enums import ConditionOperator

logger = logging.getLogger(__name__)


class MultiDropdownService:
    """
    Stateless service for evaluating MULTI_DROPDOWN workflow conditions.

    All public methods are class-methods; the class is never instantiated.
    """

    @classmethod
    def evaluate_condition(cls, condition, data):
        """
        Evaluate a MULTI_DROPDOWN workflow condition against entity data.

        Args:
            condition: The WorkflowCondition instance to evaluate.
            data:      Dict of field_name → entity field value (as stored, e.g. the
                       ``custom_fields`` sub-dict already expanded at the top level
                       or the raw JSON field value).

        Returns:
            bool: True if the condition is satisfied, False otherwise.
        """
        raw_entity_value = data.get(condition.field_name)

        # Normalise entity value to a list of strings
        if raw_entity_value is None or raw_entity_value == '':
            entity_values: list[str] = []
        elif isinstance(raw_entity_value, list):
            entity_values = [str(v) for v in raw_entity_value]
        else:
            # Single value stored as a string or UUID — treat as single-item list
            entity_values = [str(raw_entity_value)]

        # Normalise criteria to a list of strings
        if isinstance(condition.field_value, list):
            criteria_values = [str(v) for v in condition.field_value]
        elif condition.field_value is not None:
            criteria_values = [str(condition.field_value)]
        else:
            criteria_values = []

        if condition.operator == ConditionOperator.IN:
            # At least one entity value must appear in the criteria list
            return any(ev in criteria_values for ev in entity_values)

        elif condition.operator == ConditionOperator.NOT_IN:
            # None of the entity values may appear in the criteria list
            return all(ev not in criteria_values for ev in entity_values)

        else:
            logger.warning(
                f"Unsupported operator '{condition.operator}' for MULTI_DROPDOWN field "
                f"'{condition.field_name}'. Returning False."
            )
            return False
