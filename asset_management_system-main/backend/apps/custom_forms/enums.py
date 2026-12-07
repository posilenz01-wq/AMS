"""
Immutability and validation-rules schema maps for CustomFieldDefinition.

These are static configuration constants keyed by CFFieldType and are kept
separate from models.py so they can be imported without pulling in the ORM.
Note: CFFieldType / RenderType (models.TextChoices) remain in models.py.
"""
from apps.custom_forms.models import CFFieldType
from typing import Any

# Fields that can never be changed after the field is first created.
IMMUTABLE_ALWAYS: frozenset = frozenset({"field_type", "slug"})

# Additional fields that become immutable per field_type once the target
# model has existing records.
IMMUTABLE_BY_TYPE: dict = {
    CFFieldType.CHOICES:       frozenset({"render_type", "list_master"}),
    CFFieldType.MULTI_CHOICES: frozenset({"render_type", "list_master"}),
}

# Allowed keys inside validation_rules for each field_type.
# Any key not in the allowed set is rejected at serializer validation time.
# This must match _FIELD_TYPE_RULE_SCHEMA in services/validation.py
VALIDATION_RULES_ALLOWED_KEYS: dict = {
    CFFieldType.TEXTBOX:        frozenset({"min_length", "max_length", "regex", "allow_whitespace_only", "trim"}),
    CFFieldType.MULTILINE_TEXT: frozenset({"min_length", "max_length", "regex", "allow_whitespace_only", "trim"}),
    CFFieldType.EMAIL:          frozenset(),
    CFFieldType.NUMERIC:        frozenset({"min_value", "max_value", "allow_negative", "allow_zero"}),
    CFFieldType.DECIMAL:        frozenset({"min_value", "max_value", "max_digits", "decimal_places"}),
    CFFieldType.DATE:           frozenset({"allow_future_date", "allow_past_date", "default_to_today", "min_date", "max_date", "max_days_from_today"}),
    CFFieldType.CHOICES:        frozenset(),
    # CFFieldType.MULTI_CHOICES:  frozenset({"min_selections", "max_selections"}),  # not needed now
    CFFieldType.MULTI_CHOICES:  frozenset(),
}

# Describes each validation rule key: its expected type and an optional default value.
_FIELD_TYPE_RULE_SCHEMA: dict[str, dict[str, dict[str, Any]]] = {
    CFFieldType.TEXTBOX: {
        "min_length":           {"type": "int"},
        "max_length":           {"type": "int"},
        "regex":                {"type": "str"},
        "allow_whitespace_only": {"type": "bool", "default": False},
        "trim":                 {"type": "bool", "default": True},
    },
    CFFieldType.MULTILINE_TEXT: {
        "min_length":           {"type": "int"},
        "max_length":           {"type": "int"},
        "regex":                {"type": "str"},
        "allow_whitespace_only": {"type": "bool", "default": False},
        "trim":                 {"type": "bool", "default": True},
    },
    CFFieldType.EMAIL: {},
    CFFieldType.NUMERIC: {
        "min_value":     {"type": "int"},
        "max_value":     {"type": "int"},
        "allow_negative": {"type": "bool", "default": True},
        "allow_zero":    {"type": "bool", "default": True},
    },
    CFFieldType.DECIMAL: {
        "min_value":     {"type": "float"},
        "max_value":     {"type": "float"},
        "max_digits":    {"type": "int"},
        "decimal_places": {"type": "int"},
    },
    CFFieldType.DATE: {
        "allow_future_date":   {"type": "bool", "default": True},
        "allow_past_date":     {"type": "bool", "default": True},
        "default_to_today":    {"type": "bool", "default": False},
        "min_date":            {"type": "date"},
        "max_date":            {"type": "date"},
        "max_days_from_today": {"type": "int"},
    },
    CFFieldType.CHOICES: {},
    CFFieldType.MULTI_CHOICES: {
        # "min_selections":     {"type": "int"},  # not needed now
        # "max_selections":     {"type": "int"},  # not needed now
    },
}



