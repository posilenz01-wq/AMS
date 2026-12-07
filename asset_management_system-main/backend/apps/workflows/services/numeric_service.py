"""
Service for validating and evaluating numeric-type workflow field conditions.

Provides ``Decimal``-based parsing, range and precision validation, and
operator-based comparison logic used when processing workflow conditions
whose field type is ``FieldType.NUMBER``.
"""

from decimal import Decimal, InvalidOperation
from django.utils.translation import gettext_lazy as _
from apps.workflows.models import ConditionOperator
from apps.workflows.services.field_service import FieldService


class NumericService(FieldService):
    """
    Evaluation and validation service for ``FieldType.NUMBER`` workflow conditions.

    Inherits field-type and operator lookup capabilities from ``FieldService``
    and extends them with numeric-specific parsing, range checking, decimal
    precision validation, and operator evaluation.

    Class attributes:
        MIN_VALUE (int): Default inclusive lower bound for ``validate_numeric_value``
            (-1 000 000 000).
        MAX_VALUE (int): Default inclusive upper bound for ``validate_numeric_value``
            (1 000 000 000).
        MAX_DECIMAL_PLACES (int): Default maximum number of fractional digits
            permitted by ``validate_numeric_value`` (6).
    """
    
    # Default range limits for numeric values
    MIN_VALUE = -1000000000  # -1 billion
    MAX_VALUE = 1000000000   # 1 billion
    
    # Default decimal places
    MAX_DECIMAL_PLACES = 6
    
    @classmethod
    def validate_numeric_value(cls, value, min_value=None, max_value=None, max_decimal_places=None):
        """
        Validate that a numeric value is parseable, within range, and within
        the allowed decimal precision.

        ``None`` values are considered valid (the field is simply absent).
        String values are coerced to ``Decimal`` before validation.

        Args:
            value (int | float | Decimal | str | None): The numeric value to
                validate.
            min_value (int | float | Decimal | None): Inclusive lower bound.
                Defaults to ``cls.MIN_VALUE`` (-1 000 000 000) when ``None``.
            max_value (int | float | Decimal | None): Inclusive upper bound.
                Defaults to ``cls.MAX_VALUE`` (1 000 000 000) when ``None``.
            max_decimal_places (int | None): Maximum number of fractional
                digits allowed.  Defaults to ``cls.MAX_DECIMAL_PLACES`` (6)
                when ``None``.

        Returns:
            tuple[bool, str | None]: A 2-tuple ``(is_valid, error_message)``.
                ``is_valid`` is ``True`` when the value passes all checks;
                ``error_message`` contains a translated error string on
                failure, or ``None`` on success.
        """
        if value is None:
            return True, None
        
        # Set default limits if not provided
        min_value = min_value if min_value is not None else cls.MIN_VALUE
        max_value = max_value if max_value is not None else cls.MAX_VALUE
        max_decimal_places = max_decimal_places if max_decimal_places is not None else cls.MAX_DECIMAL_PLACES
        
        # Convert to Decimal for precise validation
        try:
            if isinstance(value, str):
                decimal_value = Decimal(value.strip())
            else:
                decimal_value = Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError):
            return False, _("Value must be a valid number.")
        
        # Check range limits
        if decimal_value < min_value:
            return False, _("Value must be at least {}.").format(min_value)
        
        if decimal_value > max_value:
            return False, _("Value must be at most {}.").format(max_value)
        
        # Check decimal places
        decimal_tuple = decimal_value.as_tuple()
        if decimal_tuple.exponent < 0:  # Has decimal places
            decimal_places = abs(decimal_tuple.exponent)
            if decimal_places > max_decimal_places:
                return False, _("Value cannot have more than {} decimal places.").format(max_decimal_places)
        
        return True, None
    
    @classmethod
    def convert_to_decimal(cls, value):
        """
        Coerce a value to a ``Decimal`` for precise numeric comparison.

        String values are stripped of leading/trailing whitespace before
        conversion.  All other types are converted via ``str()`` first.

        Args:
            value (int | float | Decimal | str | None): The value to convert.

        Returns:
            Decimal | None: The ``Decimal`` representation of the value, or
                ``None`` if the value is ``None`` or cannot be parsed
                (``InvalidOperation``, ``ValueError``, ``TypeError``).
        """
        if value is None:
            return None
        
        try:
            if isinstance(value, str):
                return Decimal(value.strip())
            return Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError):
            return None
    
    @classmethod
    def evaluate_condition(cls, condition, data):
        """
        Evaluate a single numeric-type ``WorkflowCondition`` against a data dict.

        Both the field value extracted from ``data`` and the condition's stored
        value are converted to ``Decimal`` via ``convert_to_decimal`` before
        comparison.  If either conversion fails the condition is treated as
        not satisfied (returns ``False``).

        Supported operators: ``EQUALS``, ``NOT_EQUALS``, ``GREATER_THAN``,
        ``LESS_THAN``, ``GREATER_THAN_OR_EQUALS``, ``LESS_THAN_OR_EQUAL``,
        ``IS_EMPTY``, ``IS_NOT_EMPTY``.

        Args:
            condition: A ``WorkflowCondition`` instance with at least
                ``field_name``, ``operator``, and ``value`` attributes.
            data (dict): A mapping of field names to their current values,
                typically sourced from the entity being evaluated.

        Returns:
            bool: ``True`` if the condition is satisfied, ``False`` otherwise.
        """
        field_value = data.get(condition.field_name)
        
        # Handle empty values
        if field_value is None or field_value == '':
            if condition.operator == ConditionOperator.IS_EMPTY:
                return True
            elif condition.operator == ConditionOperator.IS_NOT_EMPTY:
                return False
            else:
                return False
        
        # For non-empty values, evaluate based on operator
        if condition.operator == ConditionOperator.IS_EMPTY:
            return False
        elif condition.operator == ConditionOperator.IS_NOT_EMPTY:
            return True
        
        # Convert values to Decimal for comparison
        decimal_field_value = cls.convert_to_decimal(field_value)
        decimal_condition_value = cls.convert_to_decimal(condition.field_value)
        
        # If conversion fails, the condition is not met
        if decimal_field_value is None or decimal_condition_value is None:
            return False
        
        # Evaluate based on operator
        if condition.operator == ConditionOperator.EQUALS:
            return decimal_field_value == decimal_condition_value
        elif condition.operator == ConditionOperator.NOT_EQUALS:
            return decimal_field_value != decimal_condition_value
        elif condition.operator == ConditionOperator.GREATER_THAN:
            return decimal_field_value > decimal_condition_value
        elif condition.operator == ConditionOperator.LESS_THAN:
            return decimal_field_value < decimal_condition_value
        elif condition.operator == ConditionOperator.GREATER_THAN_OR_EQUALS:
            return decimal_field_value >= decimal_condition_value
        elif condition.operator == ConditionOperator.LESS_THAN_OR_EQUALS:
            return decimal_field_value <= decimal_condition_value
        
        # These operators are not applicable to numeric fields
        else:
            return False
    
    @classmethod
    def get_numeric_fields(cls, entity_type: str):
        """
        Return all ``FieldType.NUMBER`` fields available for the given screen type.

        Args:
            screen_type (str): The screen / entity type key (e.g. ``'asset'``,
                ``'user'``).

        Returns:
            list[dict]: A list of dicts, each with ``"name"`` (snake_case field
                name) and ``"label"`` (Title Case human-readable label).
        """
        # Get all fields for the screen type
        fields = cls.get_fields_for_entity_type(entity_type)
        numeric_fields = fields.get("number", [])
        
        return numeric_fields