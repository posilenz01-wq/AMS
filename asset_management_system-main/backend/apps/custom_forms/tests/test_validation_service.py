"""
Unit tests for apps.custom_forms.services.validation

Covers every public function:
  - target_has_records
  - validate_rules_schema
  - validate_mandatory_change
  - validate_field_immutability
  - validate_field_type_rules
"""

import pytest
from unittest.mock import MagicMock, patch, PropertyMock
from rest_framework import serializers as drf_serializers

from apps.custom_forms.models import CFFieldType, RenderType
from apps.custom_forms.services.validation import (
    target_has_records,
    validate_field_immutability,
    validate_field_type_rules,
    validate_mandatory_change,
    validate_rules_schema,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_section(model_class=None):
    """Return a mock CustomSection whose content_type resolves to model_class."""
    section = MagicMock()
    section.content_type.model_class.return_value = model_class
    return section


def _mock_instance(field_type, **field_values):
    """Return a mock CustomFieldDefinition instance with the given attributes."""
    instance = MagicMock()
    instance.field_type = field_type
    for attr, val in field_values.items():
        setattr(instance, attr, val)
    return instance


# ---------------------------------------------------------------------------
# target_has_records
# ---------------------------------------------------------------------------

class TestTargetHasRecords:
    """
    Tests for `target_has_records(section)`.

    Verifies the function correctly determines whether any records exist
    for the model class resolved from the section's content type, including
    graceful handling of a None model class and unexpected DB exceptions.
    """

    def test_returns_false_when_model_class_is_none(self):
        section = _mock_section(model_class=None)
        assert target_has_records(section) is False

    def test_returns_true_when_objects_exist(self):
        mock_model = MagicMock()
        mock_model.objects.exists.return_value = True
        section = _mock_section(mock_model)
        assert target_has_records(section) is True

    def test_returns_false_when_no_objects(self):
        mock_model = MagicMock()
        mock_model.objects.exists.return_value = False
        section = _mock_section(mock_model)
        assert target_has_records(section) is False

    def test_returns_false_on_exception(self):
        mock_model = MagicMock()
        mock_model.objects.exists.side_effect = Exception("DB error")
        section = _mock_section(mock_model)
        assert target_has_records(section) is False


# ---------------------------------------------------------------------------
# validate_rules_schema
# ---------------------------------------------------------------------------

class TestValidateRulesSchema:
    """
    Tests for `validate_rules_schema(rules, field_type)`.

    Verifies that validation_rules dicts are checked against the allowed key
    sets defined per CFFieldType.  Unexpected keys must raise ValidationError;
    empty rules or an unrecognised field_type are passed through unchanged.
    """

    def test_returns_rules_unchanged_when_rules_empty(self):
        result = validate_rules_schema({}, CFFieldType.TEXTBOX)
        assert result == {}

    def test_returns_rules_unchanged_when_field_type_none(self):
        rules = {"max_length": 100}
        result = validate_rules_schema(rules, None)
        assert result == rules

    # --- textbox / multiline_text / email: only max_length ------------------

    @pytest.mark.parametrize("field_type", [
        CFFieldType.TEXTBOX,
        CFFieldType.MULTILINE_TEXT,
        CFFieldType.EMAIL,
    ])
    def test_allowed_key_max_length_passes(self, field_type):
        result = validate_rules_schema({"max_length": 255}, field_type)
        assert result == {"max_length": 255}

    @pytest.mark.parametrize("field_type", [
        CFFieldType.TEXTBOX,
        CFFieldType.MULTILINE_TEXT,
        CFFieldType.EMAIL,
    ])
    def test_disallowed_key_raises(self, field_type):
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_rules_schema({"unknown_key": 1}, field_type)
        assert "unknown_key" in str(exc.value.detail)

    # --- numeric: min_value, max_value only ----------------------------------

    def test_numeric_allowed_keys(self):
        result = validate_rules_schema(
            {"min_value": "0", "max_value": "100"}, CFFieldType.NUMERIC
        )
        assert result["min_value"] == "0"

    def test_numeric_disallowed_key_raises(self):
        with pytest.raises(drf_serializers.ValidationError):
            validate_rules_schema({"decimal_places": 2}, CFFieldType.NUMERIC)

    # --- decimal: min_value, max_value, decimal_places -----------------------

    def test_decimal_allowed_keys(self):
        result = validate_rules_schema(
            {"min_value": "0", "max_value": "100", "decimal_places": 2},
            CFFieldType.DECIMAL,
        )
        assert result["decimal_places"] == 2

    # --- date: allow_future_date, allow_past_date, default_to_today ----------

    def test_date_allowed_keys(self):
        result = validate_rules_schema(
            {"allow_future_date": True, "allow_past_date": False, "default_to_today": True},
            CFFieldType.DATE,
        )
        assert result["allow_future_date"] is True

    def test_date_disallowed_key_raises(self):
        with pytest.raises(drf_serializers.ValidationError):
            validate_rules_schema({"max_length": 10}, CFFieldType.DATE)

    # --- choices / multi_choices: no keys allowed ----------------------------

    @pytest.mark.parametrize("field_type", [
        CFFieldType.CHOICES,
        CFFieldType.MULTI_CHOICES,
    ])
    def test_choices_no_keys_passes(self, field_type):
        result = validate_rules_schema({}, field_type)
        assert result == {}

    @pytest.mark.parametrize("field_type", [
        CFFieldType.CHOICES,
        CFFieldType.MULTI_CHOICES,
    ])
    def test_choices_any_key_raises(self, field_type):
        with pytest.raises(drf_serializers.ValidationError):
            validate_rules_schema({"max_length": 10}, field_type)

    def test_error_message_lists_unexpected_keys(self):
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_rules_schema({"bad_key": 1, "also_bad": 2}, CFFieldType.TEXTBOX)
        detail = str(exc.value.detail)
        assert "also_bad" in detail or "bad_key" in detail


# ---------------------------------------------------------------------------
# validate_mandatory_change
# ---------------------------------------------------------------------------

class TestValidateMandatoryChange:
    """
    Tests for `validate_mandatory_change(instance, is_mandatory, records_exist)`.

    Verifies that making a field mandatory is only allowed when no existing
    records would be left without a value.  The check is skipped on both
    create (instance=None) and update when records_exist is False.
    """

    def test_no_error_when_not_mandatory(self):
        # Should not raise regardless of context
        validate_mandatory_change(instance=None, is_mandatory=False, records_exist=True)

    def test_create_mandatory_when_no_records_passes(self):
        validate_mandatory_change(instance=None, is_mandatory=True, records_exist=False)

    def test_create_mandatory_with_existing_records_raises(self):
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_mandatory_change(instance=None, is_mandatory=True, records_exist=True)
        assert "is_mandatory" in exc.value.detail

    def test_update_already_mandatory_with_records_passes(self):
        instance = _mock_instance(CFFieldType.TEXTBOX, is_mandatory=True)
        validate_mandatory_change(instance=instance, is_mandatory=True, records_exist=True)

    def test_update_optional_to_mandatory_with_records_raises(self):
        instance = _mock_instance(CFFieldType.TEXTBOX, is_mandatory=False)
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_mandatory_change(instance=instance, is_mandatory=True, records_exist=True)
        assert "is_mandatory" in exc.value.detail

    def test_update_optional_to_mandatory_no_records_passes(self):
        instance = _mock_instance(CFFieldType.TEXTBOX, is_mandatory=False)
        validate_mandatory_change(instance=instance, is_mandatory=True, records_exist=False)


# ---------------------------------------------------------------------------
# validate_field_immutability
# ---------------------------------------------------------------------------

class TestValidateFieldImmutability:
    """
    Tests for `validate_field_immutability(instance, attrs, records_exist)`.

    Verifies that IMMUTABLE_ALWAYS fields (field_type, slug, validation_rules)
    and IMMUTABLE_BY_TYPE fields (render_type / list_master for CHOICES /
    MULTI_CHOICES) cannot be changed once records exist.  No restriction
    applies when records_exist is False or the incoming value is unchanged.
    """

    def test_no_error_when_no_records(self):
        instance = _mock_instance(CFFieldType.TEXTBOX, field_type=CFFieldType.TEXTBOX)
        attrs = {"field_type": CFFieldType.NUMERIC}  # would be immutable change
        validate_field_immutability(instance, attrs, records_exist=False)

    def test_immutable_always_field_type_raises(self):
        instance = _mock_instance(CFFieldType.TEXTBOX, field_type=CFFieldType.TEXTBOX, slug="my_field")
        attrs = {"field_type": CFFieldType.NUMERIC}
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_immutability(instance, attrs, records_exist=True)
        assert "field_type" in exc.value.detail

    def test_immutable_always_slug_raises(self):
        instance = _mock_instance(CFFieldType.TEXTBOX, slug="original_slug")
        attrs = {"slug": "new_slug"}
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_immutability(instance, attrs, records_exist=True)
        assert "slug" in exc.value.detail

    def test_immutable_always_validation_rules_raises(self):
        instance = _mock_instance(CFFieldType.TEXTBOX, validation_rules={"max_length": 100})
        attrs = {"validation_rules": {"max_length": 200}}
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_immutability(instance, attrs, records_exist=True)
        assert "validation_rules" in exc.value.detail

    def test_choices_render_type_immutable_with_records(self):
        instance = _mock_instance(
            CFFieldType.CHOICES,
            render_type=RenderType.SINGLE_SELECT,
            list_master_id="old-id",
        )
        attrs = {"render_type": RenderType.RADIO_BUTTON}
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_immutability(instance, attrs, records_exist=True)
        assert "render_type" in exc.value.detail

    def test_non_immutable_field_change_is_allowed(self):
        """label and is_hidden are always mutable."""
        instance = _mock_instance(CFFieldType.TEXTBOX, label="Old Label", is_hidden=False)
        attrs = {"label": "New Label", "is_hidden": True}
        validate_field_immutability(instance, attrs, records_exist=True)

    def test_no_actual_change_does_not_raise(self):
        """Same value as current — not a change."""
        instance = _mock_instance(CFFieldType.TEXTBOX, field_type=CFFieldType.TEXTBOX)
        attrs = {"field_type": CFFieldType.TEXTBOX}
        validate_field_immutability(instance, attrs, records_exist=True)


# ---------------------------------------------------------------------------
# validate_field_type_rules
# ---------------------------------------------------------------------------

class TestValidateFieldTypeRules:
    """
    Tests for `validate_field_type_rules(field_type, attrs, instance, rules)`.

    Covers:
    - CHOICES / MULTI_CHOICES: render_type and list_master are required;
      render_type must belong to the correct set for the given field type.
    - DATE: at least one of allow_future_date / allow_past_date must be True.
    - NUMERIC / DECIMAL: min_value < max_value when both provided; decimal_places
      must be a positive integer for DECIMAL.
    - Fallback to instance attributes when attrs omits render_type / list_master.
    - None field_type skips all validation branches.
    """

    # --- choices / multi_choices: render_type and list_master required -------

    @pytest.mark.parametrize("field_type", [
        CFFieldType.CHOICES,
        CFFieldType.MULTI_CHOICES,
    ])
    def test_choices_missing_render_type_raises(self, field_type):
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_type_rules(
                field_type=field_type,
                attrs={"list_master": MagicMock()},
                instance=None,
                rules={},
            )
        assert "render_type" in exc.value.detail

    @pytest.mark.parametrize("field_type", [
        CFFieldType.CHOICES,
        CFFieldType.MULTI_CHOICES,
    ])
    def test_choices_missing_list_master_raises(self, field_type):
        valid_rt = RenderType.SINGLE_SELECT if field_type == CFFieldType.CHOICES else RenderType.MULTI_SELECT
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_type_rules(
                field_type=field_type,
                attrs={"render_type": valid_rt},
                instance=None,
                rules={},
            )
        assert "list_master" in exc.value.detail

    def test_choices_incompatible_render_type_raises(self):
        """CHOICES does not accept multi-select render types."""
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_type_rules(
                field_type=CFFieldType.CHOICES,
                attrs={
                    "render_type": RenderType.MULTI_SELECT,  # multi-select is for MULTI_CHOICES
                    "list_master": MagicMock(),
                },
                instance=None,
                rules={},
            )
        assert "render_type" in exc.value.detail

    def test_multi_choices_incompatible_render_type_raises(self):
        """MULTI_CHOICES does not accept single-select render types."""
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_type_rules(
                field_type=CFFieldType.MULTI_CHOICES,
                attrs={
                    "render_type": RenderType.SINGLE_SELECT,  # belongs to CHOICES
                    "list_master": MagicMock(),
                },
                instance=None,
                rules={},
            )
        assert "render_type" in exc.value.detail

    def test_choices_valid_combination_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.CHOICES,
            attrs={
                "render_type": RenderType.SINGLE_SELECT,
                "list_master": MagicMock(),
            },
            instance=None,
            rules={},
        )

    def test_multi_choices_valid_combination_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.MULTI_CHOICES,
            attrs={
                "render_type": RenderType.MULTI_SELECT,
                "list_master": MagicMock(),
            },
            instance=None,
            rules={},
        )

    def test_choices_render_type_radio_button_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.CHOICES,
            attrs={
                "render_type": RenderType.RADIO_BUTTON,
                "list_master": MagicMock(),
            },
            instance=None,
            rules={},
        )

    def test_multi_choices_render_type_checkboxes_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.MULTI_CHOICES,
            attrs={
                "render_type": RenderType.CHECKBOXES,
                "list_master": MagicMock(),
            },
            instance=None,
            rules={},
        )

    # --- date: at least one of allow_future / allow_past must be True --------

    def test_date_both_false_raises(self):
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_type_rules(
                field_type=CFFieldType.DATE,
                attrs={},
                instance=None,
                rules={"allow_future_date": False, "allow_past_date": False},
            )
        assert "validation_rules" in exc.value.detail

    def test_date_future_only_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.DATE,
            attrs={},
            instance=None,
            rules={"allow_future_date": True, "allow_past_date": False},
        )

    def test_date_past_only_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.DATE,
            attrs={},
            instance=None,
            rules={"allow_future_date": False, "allow_past_date": True},
        )

    def test_date_both_true_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.DATE,
            attrs={},
            instance=None,
            rules={"allow_future_date": True, "allow_past_date": True},
        )

    def test_date_no_allow_keys_passes(self):
        """No allow_* keys provided — no constraint triggered."""
        validate_field_type_rules(
            field_type=CFFieldType.DATE,
            attrs={},
            instance=None,
            rules={},
        )

    # --- numeric: min < max when both provided --------------------------------

    def test_numeric_min_less_than_max_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.NUMERIC,
            attrs={},
            instance=None,
            rules={"min_value": "0", "max_value": "100"},
        )

    def test_numeric_min_equal_max_raises(self):
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_type_rules(
                field_type=CFFieldType.NUMERIC,
                attrs={},
                instance=None,
                rules={"min_value": "50", "max_value": "50"},
            )
        assert "validation_rules" in exc.value.detail

    def test_numeric_min_greater_than_max_raises(self):
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_type_rules(
                field_type=CFFieldType.NUMERIC,
                attrs={},
                instance=None,
                rules={"min_value": "100", "max_value": "10"},
            )
        assert "validation_rules" in exc.value.detail

    def test_numeric_only_min_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.NUMERIC,
            attrs={},
            instance=None,
            rules={"min_value": "0"},
        )

    def test_numeric_only_max_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.NUMERIC,
            attrs={},
            instance=None,
            rules={"max_value": "100"},
        )

    def test_numeric_non_numeric_values_raises(self):
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_type_rules(
                field_type=CFFieldType.NUMERIC,
                attrs={},
                instance=None,
                rules={"min_value": "abc", "max_value": "xyz"},
            )
        assert "validation_rules" in exc.value.detail

    # --- decimal: same as numeric + decimal_places must be positive int ------

    def test_decimal_min_less_than_max_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.DECIMAL,
            attrs={},
            instance=None,
            rules={"min_value": "0.0", "max_value": "99.9", "decimal_places": 2},
        )

    def test_decimal_min_equal_max_raises(self):
        with pytest.raises(drf_serializers.ValidationError):
            validate_field_type_rules(
                field_type=CFFieldType.DECIMAL,
                attrs={},
                instance=None,
                rules={"min_value": "5.0", "max_value": "5.0"},
            )

    def test_decimal_places_zero_raises(self):
        with pytest.raises(drf_serializers.ValidationError) as exc:
            validate_field_type_rules(
                field_type=CFFieldType.DECIMAL,
                attrs={},
                instance=None,
                rules={"decimal_places": 0},
            )
        assert "validation_rules" in exc.value.detail

    def test_decimal_places_negative_raises(self):
        with pytest.raises(drf_serializers.ValidationError):
            validate_field_type_rules(
                field_type=CFFieldType.DECIMAL,
                attrs={},
                instance=None,
                rules={"decimal_places": -1},
            )

    def test_decimal_places_float_raises(self):
        with pytest.raises(drf_serializers.ValidationError):
            validate_field_type_rules(
                field_type=CFFieldType.DECIMAL,
                attrs={},
                instance=None,
                rules={"decimal_places": 2.5},
            )

    def test_decimal_places_valid_int_passes(self):
        validate_field_type_rules(
            field_type=CFFieldType.DECIMAL,
            attrs={},
            instance=None,
            rules={"decimal_places": 4},
        )

    # --- non-choice field_types: no render_type / list_master required -------

    @pytest.mark.parametrize("field_type", [
        CFFieldType.TEXTBOX,
        CFFieldType.MULTILINE_TEXT,
        CFFieldType.NUMERIC,
        CFFieldType.DECIMAL,
        CFFieldType.DATE,
        CFFieldType.EMAIL,
    ])
    def test_non_choices_type_no_render_type_required(self, field_type):
        rules = {}
        if field_type == CFFieldType.DATE:
            rules = {"allow_future_date": True}
        validate_field_type_rules(
            field_type=field_type,
            attrs={},
            instance=None,
            rules=rules,
        )

    # --- instance fallback: render_type and list_master from instance --------

    def test_choices_render_type_from_instance_fallback(self):
        """If render_type not in attrs, falls back to instance.render_type."""
        instance = _mock_instance(
            CFFieldType.CHOICES,
            render_type=RenderType.SINGLE_SELECT,
            list_master=MagicMock(),
        )
        validate_field_type_rules(
            field_type=CFFieldType.CHOICES,
            attrs={},
            instance=instance,
            rules={},
        )

    def test_none_field_type_no_validation_runs(self):
        """None field_type skips all validation branches."""
        validate_field_type_rules(
            field_type=None,
            attrs={},
            instance=None,
            rules={},
        )
