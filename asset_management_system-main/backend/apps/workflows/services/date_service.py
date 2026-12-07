"""
Service for validating and evaluating date-type workflow field conditions.

Provides date parsing, range validation, and operator-based comparison
logic used when processing workflow conditions whose field type is
``FieldType.DATE``.
"""

from datetime import datetime, date
from django.utils.translation import gettext_lazy as _
from apps.workflows.models import ConditionOperator
from apps.workflows.services.field_service import FieldService


class DateService(FieldService):
    """
    Evaluation and validation service for ``FieldType.DATE`` workflow conditions.

    Inherits field-type and operator lookup capabilities from ``FieldService``
    and extends them with date-specific parsing, range checking, and
    operator evaluation.

    Class attributes:
        DATE_FORMAT (str): Primary date string format (ISO 8601 ``YYYY-MM-DD``).
        MIN_DATE (date): Lower bound used by ``validate_date_value`` when no
            explicit ``min_date`` is supplied (1 Jan 1900).
        MAX_DATE (date): Upper bound used by ``validate_date_value`` when no
            explicit ``max_date`` is supplied (31 Dec 2100).
    """
    
    # Default date format for string conversion
    DATE_FORMAT = "%Y-%m-%d"
    
    # Default range limits for date values
    MIN_DATE = date(1900, 1, 1)
    MAX_DATE = date(2100, 12, 31)
    
    @classmethod
    def validate_date_value(cls, value, min_date=None, max_date=None):
        """
        Validate that a date value is parseable and falls within allowed bounds.

        ``None`` values are considered valid (the field is simply absent).
        String values are parsed via ``convert_to_date`` before the range
        check is applied.

        Args:
            value (date | datetime | str | None): The date value to validate.
            min_date (date | None): Inclusive lower bound.  Defaults to
                ``cls.MIN_DATE`` (1 Jan 1900) when ``None``.
            max_date (date | None): Inclusive upper bound.  Defaults to
                ``cls.MAX_DATE`` (31 Dec 2100) when ``None``.

        Returns:
            tuple[bool, str | None]: A 2-tuple ``(is_valid, error_message)``.
                ``is_valid`` is ``True`` when the value passes all checks;
                ``error_message`` contains a translated error string on failure,
                or ``None`` on success.
        """
        if value is None:
            return True, None
        
        # Set default limits if not provided
        min_date = min_date if min_date is not None else cls.MIN_DATE
        max_date = max_date if max_date is not None else cls.MAX_DATE
        
        # Convert to date object if it's a string
        date_value = cls.convert_to_date(value)
        if date_value is None:
            return False, _("Value must be a valid date in YYYY-MM-DD format.")
        
        # Check range limits
        if date_value < min_date:
            return False, _("Date must be on or after {}.").format(min_date.strftime(cls.DATE_FORMAT))
        
        if date_value > max_date:
            return False, _("Date must be on or before {}.").format(max_date.strftime(cls.DATE_FORMAT))
        
        return True, None
    
    @classmethod
    def convert_to_date(cls, value):
        """
        Coerce a value into a ``date`` object.

        Attempts conversion in the following order:

        1. ``None`` → returns ``None`` immediately.
        2. Already a ``date`` instance → returned as-is.
        3. ``datetime`` instance → ``datetime.date()`` is returned.
        4. ``str`` → tried against ``DATE_FORMAT`` (``YYYY-MM-DD``) first,
           then ``DD/MM/YYYY``, ``MM/DD/YYYY``, ``YYYY/MM/DD``,
           ``DD-MM-YYYY``, and ``MM-DD-YYYY``.

        Args:
            value (date | datetime | str | None): The value to convert.

        Returns:
            date | None: The parsed ``date`` object, or ``None`` if the value
                is ``None`` or cannot be parsed by any of the attempted formats.
        """
        if value is None:
            return None
        
        # If already a date object, return it
        if isinstance(value, date):
            return value
        
        # If a datetime object, convert to date
        if isinstance(value, datetime):
            return value.date()
        
        # If a string, try to parse it
        if isinstance(value, str):
            try:
                # Try ISO format (YYYY-MM-DD)
                return datetime.strptime(value.strip(), cls.DATE_FORMAT).date()
            except ValueError:
                # Try other common formats
                formats = [
                    "%d/%m/%Y",  # DD/MM/YYYY
                    "%m/%d/%Y",  # MM/DD/YYYY
                    "%Y/%m/%d",  # YYYY/MM/DD
                    "%d-%m-%Y",  # DD-MM-YYYY
                    "%m-%d-%Y",  # MM-DD-YYYY
                ]
                
                for fmt in formats:
                    try:
                        return datetime.strptime(value.strip(), fmt).date()
                    except ValueError:
                        continue
        
        # If conversion failed, return None
        return None
    
    @classmethod
    def evaluate_condition(cls, condition, data):
        """
        Evaluate a single date-type ``WorkflowCondition`` against a data dict.

        Both the field value extracted from ``data`` and the condition's stored
        value are converted to ``date`` objects via ``convert_to_date`` before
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
        
        # Convert values to date objects for comparison
        date_field_value = cls.convert_to_date(field_value)
        date_condition_value = cls.convert_to_date(condition.field_value)
        
        # If conversion fails, the condition is not met
        if date_field_value is None or date_condition_value is None:
            return False
        
        # Evaluate based on operator
        if condition.operator == ConditionOperator.EQUALS:
            return date_field_value == date_condition_value
        elif condition.operator == ConditionOperator.NOT_EQUALS:
            return date_field_value != date_condition_value
        elif condition.operator == ConditionOperator.GREATER_THAN:
            return date_field_value > date_condition_value
        elif condition.operator == ConditionOperator.LESS_THAN:
            return date_field_value < date_condition_value
        elif condition.operator == ConditionOperator.GREATER_THAN_OR_EQUALS:
            return date_field_value >= date_condition_value
        elif condition.operator == ConditionOperator.LESS_THAN_OR_EQUALS:
            return date_field_value <= date_condition_value
        
        # These operators are not applicable to date fields
        else:
            return False
    
    @classmethod
    def get_date_fields(cls, entity_type: str):
        """
        Return all ``FieldType.DATE`` fields available for the given entity type.

        Args:
            entity_type (str): The entity type key (e.g. ``'asset'``,
                ``'user'``).

        Returns:
            list[dict]: A list of dicts, each with ``"name"`` (snake_case field
                name) and ``"label"`` (Title Case human-readable label).
        """
        # Get all fields for the entity type
        fields = cls.get_fields_for_entity_type(entity_type)
        date_fields = fields.get("date", [])
        
        return date_fields