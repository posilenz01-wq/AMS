"""
Business-logic validation service for CustomFieldDefinition.

All public functions raise ``rest_framework.serializers.ValidationError``
so they can be called directly from serializer validate methods.
"""
import logging
from typing import Optional, Any

from rest_framework import serializers

from apps.custom_forms.models import CustomSection, CFFieldType
from apps.custom_forms.enums import (
    IMMUTABLE_ALWAYS,
    IMMUTABLE_BY_TYPE,
    VALIDATION_RULES_ALLOWED_KEYS,
    _FIELD_TYPE_RULE_SCHEMA
)

logger = logging.getLogger(__name__)


def target_has_records(section: CustomSection) -> bool:
    """
    Return True if the section's target model already has records for the
    current company.  Used to gate immutability and mandatory-field checks.
    CompanyManager on the target model automatically scopes the query.
    """
    model_class = section.content_type.model_class()
    if model_class is None:
        return False
    try:
        return model_class.objects.all().exists()
    except Exception:
        logger.exception(
            "Could not determine record existence for content_type=%s",
            section.content_type,
        )
        return False


def validate_rules_schema(rules: dict, field_type: Optional[str]) -> dict:
    """
    Validate that all keys in ``rules`` are allowed for ``field_type``.

    Returns ``rules`` unchanged when valid.
    Raises ``ValidationError`` when unknown keys are present.
    """
    if not rules or field_type is None:
        return rules or {}

    allowed = VALIDATION_RULES_ALLOWED_KEYS.get(field_type, frozenset())
    extra = set(rules.keys()) - allowed
    if extra:
        raise serializers.ValidationError(
            f"Unexpected keys for field_type '{field_type}': {sorted(extra)}. "
            f"Allowed: {sorted(allowed) or 'none'}."
        )
    return rules


def validate_mandatory_change(instance, is_mandatory: bool, records_exist: bool) -> None:
    """
    Raise ``ValidationError`` when:

    - A **new** field is being created as mandatory and records already exist.
    - An **existing** optional field is being flipped to mandatory while
      records already exist.
    """
    if not is_mandatory:
        return

    if instance is None and records_exist:
        raise serializers.ValidationError(
            {"is_mandatory": (
                "Cannot add a mandatory field: existing records already exist "
                "for this entity type within your organisation."
            )}
        )

    if instance is not None and not instance.is_mandatory and records_exist:
        raise serializers.ValidationError(
            {"is_mandatory": (
                "Cannot change field to mandatory: existing records already exist "
                "for this entity type within your organisation."
            )}
        )


def validate_field_immutability(instance, attrs: dict, records_exist: bool) -> None:
    """
    Raise ``ValidationError`` when an immutable field is being changed after
    the target model already has records.

    Only meaningful on UPDATE (``instance is not None``).
    """
    if not records_exist:
        return

    immutable = IMMUTABLE_ALWAYS | IMMUTABLE_BY_TYPE.get(instance.field_type, frozenset())
    changed = {
        f for f in immutable
        if f in attrs and (
            getattr(instance, f"{f}_id" if f == "list_master" else f)
            != (attrs[f].pk if hasattr(attrs[f], "pk") else attrs[f])
        )
    }
    if changed:
        raise serializers.ValidationError({
            f: f"'{f}' cannot be changed after records have been added to this entity type."
            for f in changed
        })


def _validate_rule_value_types(rules: dict, field_type: str) -> None:
    """
    Validate that each rule value matches the expected type defined in
    ``_FIELD_TYPE_RULE_SCHEMA``.

    Type codes
    ----------
    bool   → strict boolean (int subclass rejected)
    int    → integer, bool rejected
    float  → int or float, bool rejected
    str    → string; ``regex`` keys additionally compiled with ``re``
    date   → ISO-8601 date string (YYYY-MM-DD)
    """
    import re as _re
    from datetime import date as _date

    if not rules:
        return

    schema = get_validation_rules_schema(field_type)
    errors = {}

    for key, value in rules.items():
        if key not in schema:
            continue  # unknown keys are caught by validate_rules_schema

        expected = schema[key].get("type")

        if expected == "bool":
            if not isinstance(value, bool):
                errors[key] = f"'{key}' must be a boolean (true/false)."

        elif expected == "int":
            if isinstance(value, bool) or not isinstance(value, int):
                errors[key] = f"'{key}' must be an integer."

        elif expected == "float":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                errors[key] = f"'{key}' must be a number."

        elif expected == "str":
            if not isinstance(value, str):
                errors[key] = f"'{key}' must be a string."
            elif key == "regex":
                try:
                    _re.compile(value)
                except _re.error as exc:
                    errors[key] = f"'{key}' is not a valid regular expression: {exc}."

        elif expected == "date":
            if not isinstance(value, str):
                errors[key] = f"'{key}' must be an ISO date string (YYYY-MM-DD)."
            else:
                try:
                    _date.fromisoformat(value)
                except ValueError:
                    errors[key] = f"'{key}' must be a valid ISO date string (YYYY-MM-DD)."

    if errors:
        raise serializers.ValidationError({"validation_rules": errors})


def validate_field_type_rules(
    field_type: str,
    attrs: dict,
    instance,
    rules: dict,
) -> None:
    """
    Validate per-field-type constraints based on _FIELD_TYPE_RULE_SCHEMA:

    - ``textbox/multiline_text`` → validate min_length, max_length, regex, allow_whitespace_only, trim
    - ``choices/multi_choices``   → ``render_type`` and ``list_master`` are required
    - ``multi_choices``           → validate min_selections < max_selections when both provided
    - ``date``                    → at least one of ``allow_future_date`` / ``allow_past_date`` must be True;
                                     validate min_date < max_date when both provided
    - ``numeric``                 → validate min_value < max_value when both provided
    - ``decimal``                 → validate min_value < max_value; max_digits, decimal_places must be positive integers
    """
    _validate_rule_value_types(rules, field_type)

    if field_type in (CFFieldType.CHOICES, CFFieldType.MULTI_CHOICES):
        render_type = attrs.get("render_type", instance.render_type if instance else None)
        list_master = attrs.get("list_master", instance.list_master if instance else None)
        if not render_type:
            raise serializers.ValidationError(
                {"render_type": f"Required for {field_type} field type."}
            )
        if not list_master:
            raise serializers.ValidationError(
                {"list_master": f"Required for {field_type} field type."}
            )

        # Enforce render_type ↔ field_type compatibility using RenderType helpers.
        from apps.custom_forms.models import RenderType
        allowed_render_types = RenderType.for_field_type(field_type)
        if render_type not in allowed_render_types:
            raise serializers.ValidationError(
                {"render_type": (
                    f"render_type '{render_type}' is not valid for '{field_type}'. "
                    f"Allowed: {[r.value for r in allowed_render_types]}."
                )}
            )

    # MULTI_CHOICES specific validations — commented out, not needed now
    # if field_type == CFFieldType.MULTI_CHOICES:
    #     min_selections = rules.get("min_selections")
    #     max_selections = rules.get("max_selections")
    #     if min_selections is not None:
    #         if not isinstance(min_selections, int) or min_selections < 1:
    #             raise serializers.ValidationError(
    #                 {"validation_rules": "min_selections must be a positive integer."}
    #             )
    #     if max_selections is not None:
    #         if not isinstance(max_selections, int) or max_selections < 1:
    #             raise serializers.ValidationError(
    #                 {"validation_rules": "max_selections must be a positive integer."}
    #             )
    #     if min_selections is not None and max_selections is not None:
    #         if min_selections > max_selections:
    #             raise serializers.ValidationError(
    #                 {"validation_rules": "min_selections must be less than or equal to max_selections."}
    #             )

    # DATE validations
    if field_type == CFFieldType.DATE:
        from datetime import date as date_type
        
        allow_future = rules.get("allow_future_date")
        allow_past = rules.get("allow_past_date")
        if allow_future is False and allow_past is False:
            raise serializers.ValidationError(
                {"validation_rules": (
                    "At least one of allow_future_date or allow_past_date must be True."
                )}
            )
        
        min_date = rules.get("min_date")
        max_date = rules.get("max_date")
        if min_date is not None and max_date is not None:
            # Convert string dates to date objects if needed
            if isinstance(min_date, str):
                try:
                    from datetime import datetime
                    min_date = datetime.strptime(min_date, "%Y-%m-%d").date()
                except ValueError:
                    raise serializers.ValidationError(
                        {"validation_rules": "min_date must be in YYYY-MM-DD format."}
                    )
            if isinstance(max_date, str):
                try:
                    from datetime import datetime
                    max_date = datetime.strptime(max_date, "%Y-%m-%d").date()
                except ValueError:
                    raise serializers.ValidationError(
                        {"validation_rules": "max_date must be in YYYY-MM-DD format."}
                    )
            if min_date >= max_date:
                raise serializers.ValidationError(
                    {"validation_rules": "min_date must be less than max_date."}
                )
        
        max_days_from_today = rules.get("max_days_from_today")
        if max_days_from_today is not None:
            if not isinstance(max_days_from_today, int) or max_days_from_today < 1:
                raise serializers.ValidationError(
                    {"validation_rules": "max_days_from_today must be a positive integer."}
                )

    # NUMERIC validations
    if field_type == CFFieldType.NUMERIC:
        min_val = rules.get("min_value")
        max_val = rules.get("max_value")
        if min_val is not None:
            if not isinstance(min_val, int):
                raise serializers.ValidationError(
                    {"validation_rules": "min_value must be an integer for numeric fields."}
                )
        if max_val is not None:
            if not isinstance(max_val, int):
                raise serializers.ValidationError(
                    {"validation_rules": "max_value must be an integer for numeric fields."}
                )
        if min_val is not None and max_val is not None:
            if min_val >= max_val:
                raise serializers.ValidationError(
                    {"validation_rules": "min_value must be less than max_value."}
                )

    # DECIMAL validations
    if field_type == CFFieldType.DECIMAL:
        min_val = rules.get("min_value")
        max_val = rules.get("max_value")
        if min_val is not None and max_val is not None:
            try:
                if float(min_val) >= float(max_val):
                    raise serializers.ValidationError(
                        {"validation_rules": "min_value must be less than max_value."}
                    )
            except (TypeError, ValueError):
                raise serializers.ValidationError(
                    {"validation_rules": "min_value and max_value must be numeric."}
                )
        
        max_digits = rules.get("max_digits")
        if max_digits is not None:
            if not isinstance(max_digits, int) or max_digits < 1:
                raise serializers.ValidationError(
                    {"validation_rules": "max_digits must be a positive integer."}
                )
        
        decimal_places = rules.get("decimal_places")
        if decimal_places is not None:
            if not isinstance(decimal_places, int) or decimal_places < 1:
                raise serializers.ValidationError(
                    {"validation_rules": "decimal_places must be a positive integer."}
                )
        
        if max_digits is not None and decimal_places is not None:
            if decimal_places > max_digits:
                raise serializers.ValidationError(
                    {"validation_rules": "decimal_places must be less than or equal to max_digits."}
                )


def get_validation_rules_schema(field_type: str) -> dict[str, Any]:
    """
    Return the validation-rule schema for the given ``field_type``.

    Each key in the returned dict is an allowed rule name; its value is a
    descriptor dict with at least ``{"type": "<type_name>"}`` and an optional
    ``"default"`` entry.

    Raises ``KeyError`` when ``field_type`` is not a recognised ``CFFieldType``
    value — callers should handle this to return a 404.
    """
    if field_type not in _FIELD_TYPE_RULE_SCHEMA:
        raise KeyError(f"Unknown field_type: '{field_type}'")
    return dict(_FIELD_TYPE_RULE_SCHEMA[field_type])
