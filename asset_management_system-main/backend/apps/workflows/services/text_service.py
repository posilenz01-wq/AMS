"""
Service for validating and evaluating free-text workflow field conditions.

Provides length and character validation, and operator-based string
comparison logic used when processing workflow conditions whose field
type is ``FieldType.TEXT``.
"""

from django.utils.translation import gettext_lazy as _
from apps.workflows.models import ConditionOperator
from apps.workflows.condition_config import FieldType
from apps.workflows.services.field_service import FieldService


class TextService(FieldService):
    """
    Evaluation and validation service for ``FieldType.TEXT`` workflow conditions.

    Inherits field-type and operator lookup capabilities from ``FieldService``
    and extends them with text-specific length checking, restricted-character
    validation, and string operator evaluation.

    Class attributes:
        MAX_TEXT_LENGTH (int): Default maximum character length enforced by
            ``validate_text_value`` (255).
        RESTRICTED_CHARS (list[str]): Characters disallowed in text condition
            values by default (``<``, ``>``, ``&``, ``"``, ``'``).
    """
    
    # Maximum length for text field values
    MAX_TEXT_LENGTH = 255
    
    # Characters that might be restricted in text fields
    RESTRICTED_CHARS = ['<', '>', '&', '"', "'"]
    
    
    @classmethod
    def validate_text_value(cls, value, max_length=None, restricted_chars=None):
        """
        Validate that a text value meets length and character constraints.

        ``None`` values are considered valid (the field is simply absent).
        Non-string values are rejected immediately.

        Args:
            value (str | None): The text value to validate.
            max_length (int | None): Maximum allowed character length.
                Defaults to ``cls.MAX_TEXT_LENGTH`` (255) when ``None``.
            restricted_chars (list[str] | None): Characters that must not
                appear in the value.  Defaults to ``cls.RESTRICTED_CHARS``
                (``<``, ``>``, ``&``, ``"``, ``'``) when ``None``.

        Returns:
            tuple[bool, str | None]: A 2-tuple ``(is_valid, error_message)``.
                ``is_valid`` is ``True`` when the value passes all checks;
                ``error_message`` contains a translated error string on
                failure, or ``None`` on success.
        """
        if value is None:
            return True, None
            
        if not isinstance(value, str):
            return False, _("Value must be a string.")
            
        max_length = max_length or cls.MAX_TEXT_LENGTH
        if len(value) > max_length:
            return False, _("Value exceeds maximum length of {} characters.").format(max_length)
            
        restricted_chars = restricted_chars or cls.RESTRICTED_CHARS
        for char in restricted_chars:
            if char in value:
                return False, _("Value contains restricted character: '{}'.").format(char)
                
        return True, None
    
    @classmethod
    def evaluate_condition(cls, condition, data, case_sensitive=False, trim_whitespace=True):
        """
        Evaluate a single text-type ``WorkflowCondition`` against a data dict.

        Before comparison, both the field value and the condition value are
        optionally stripped of whitespace (``trim_whitespace=True``) and
        lower-cased (``case_sensitive=False``).

        Supported operators: ``EQUALS``, ``NOT_EQUALS``, ``CONTAINS``,
        ``STARTS_WITH``, ``ENDS_WITH``, ``IS_EMPTY``, ``IS_NOT_EMPTY``.

        Args:
            condition: A ``WorkflowCondition`` instance with at least
                ``field_name``, ``operator``, and ``value`` attributes.
            data (dict): A mapping of field names to their current values,
                typically sourced from the entity being evaluated.
            case_sensitive (bool): When ``True``, string comparisons preserve
                original casing.  Defaults to ``False`` (case-insensitive).
            trim_whitespace (bool): When ``True``, leading and trailing
                whitespace is stripped from both values before comparison.
                Defaults to ``True``.

        Returns:
            bool: ``True`` if the condition is satisfied, ``False`` otherwise.
        """
        field_value = data.get(condition.field_name)
        raw_condition_value = condition.field_value
        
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
        
        # Prepare values for comparison
        if trim_whitespace:
            field_value = field_value.strip()
            condition_value = str(raw_condition_value).strip() if raw_condition_value is not None else ''
        else:
            condition_value = str(raw_condition_value) if raw_condition_value is not None else ''
        
        if not case_sensitive:
            field_value = field_value.lower()
            condition_value = condition_value.lower()
        
        # Evaluate based on operator
        if condition.operator == ConditionOperator.EQUALS:
            return field_value == condition_value
        elif condition.operator == ConditionOperator.NOT_EQUALS:
            return field_value != condition_value
        elif condition.operator == ConditionOperator.CONTAINS:
            return condition_value in field_value
        elif condition.operator == ConditionOperator.STARTS_WITH:
            return field_value.startswith(condition_value)
        elif condition.operator == ConditionOperator.ENDS_WITH:
            return field_value.endswith(condition_value)
        
        # These operators are not applicable to text fields
        else:
            return False
    
    @classmethod
    def get_text_fields(cls, entity_type: str):
        """
        Return all ``FieldType.TEXT`` fields available for the given entity type.

        Args:
            entity_type (str): The entity type key (e.g. ``'asset'``,
                ``'user'``).

        Returns:
            list[dict]: A list of dicts, each with ``"name"`` (snake_case field
                name) and ``"label"`` (Title Case human-readable label).
        """
        # Get all fields for the entity type
        fields = cls.get_fields_for_entity_type(entity_type)
        text_fields = fields.get("text", [])
        
        return text_fields