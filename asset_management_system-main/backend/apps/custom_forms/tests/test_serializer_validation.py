"""
Serializer-level validation tests for the custom_forms app.

Covers:
  - ContentTypeField  (to_internal_value)
  - CustomSectionSerializer.validate_content_type
  - CustomFieldDefinitionSerializer field-level validators
      (validate_slug, validate_field_type, validate_validation_rules)
  - CustomFieldDefinitionSerializer.validate  (cross-field + service delegation)

All DB tests use --no-migrations (tables are created from models) and
set the company context via the `company_context` fixture so CompanyManager
works correctly.
"""

import pytest
from unittest.mock import MagicMock, patch
from django.contrib.contenttypes.models import ContentType
from rest_framework import serializers as drf_serializers

from apps.custom_forms.models import (
    CFFieldType,
    CustomSection,
    ListMaster,
    RenderType,
)
from apps.custom_forms.serializers import (
    ContentTypeField,
    CustomFieldDefinitionSerializer,
    CustomSectionSerializer,
)
from apps.core.company_context import set_current_company_id, clear_current_company_id


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def reset_company_context():
    """Ensure company context is always cleared between tests."""
    yield
    clear_current_company_id()


@pytest.fixture
def company(db):
    from apps.company.models import Company
    return Company.objects.create(name="Test Company Unit")


@pytest.fixture
def company_ctx(company):
    """Set and tear down company context for tests that need CompanyManager."""
    set_current_company_id(company.id)
    yield company
    clear_current_company_id()


@pytest.fixture
def asset_content_type(db):
    from apps.assets.models import Asset
    return ContentType.objects.get_for_model(Asset)


@pytest.fixture
def custom_section(db, company_ctx, asset_content_type):
    section = CustomSection(
        company=company_ctx,
        content_type=asset_content_type,
        name="Test Section",
        order=0,
    )
    section.save()
    return section


@pytest.fixture
def list_master(db, company_ctx):
    return ListMaster.objects.create(
        company=company_ctx,
        name="Priority List",
    )


# ---------------------------------------------------------------------------
# ContentTypeField
# ---------------------------------------------------------------------------

class TestContentTypeField:

    def test_to_representation_returns_app_label_dot_model(self, db):
        from apps.assets.models import Asset
        ct = ContentType.objects.get_for_model(Asset)
        field = ContentTypeField()
        assert field.to_representation(ct) == "assets.asset"

    def test_to_internal_value_valid_string(self, db):
        field = ContentTypeField()
        result = field.to_internal_value("assets.asset")
        from apps.assets.models import Asset
        assert result == ContentType.objects.get_for_model(Asset)

    def test_to_internal_value_invalid_format_raises(self, db):
        field = ContentTypeField()
        with pytest.raises(drf_serializers.ValidationError) as exc:
            field.to_internal_value("assets")
        assert "app_label.model_name" in str(exc.value.detail[0])

    def test_to_internal_value_nonexistent_content_type_raises(self, db):
        field = ContentTypeField()
        with pytest.raises(drf_serializers.ValidationError) as exc:
            field.to_internal_value("nonexistent.model")
        assert "not found" in str(exc.value.detail[0])


# ---------------------------------------------------------------------------
# CustomSectionSerializer.validate_content_type
# ---------------------------------------------------------------------------

class TestCustomSectionSerializerValidateContentType:

    def test_valid_custom_field_enabled_model_passes(self, db, asset_content_type):
        serializer = CustomSectionSerializer()
        result = serializer.validate_content_type(asset_content_type)
        assert result == asset_content_type

    def test_none_content_type_raises(self, db):
        serializer = CustomSectionSerializer()
        with pytest.raises(drf_serializers.ValidationError):
            serializer.validate_content_type(None)

    def test_model_class_none_raises(self, db):
        ct = MagicMock()
        ct.model_class.return_value = None
        serializer = CustomSectionSerializer()
        with pytest.raises(drf_serializers.ValidationError) as exc:
            serializer.validate_content_type(ct)
        assert "Invalid content type" in str(exc.value.detail[0])

    def test_custom_field_not_enabled_raises(self, db):
        mock_model = MagicMock()
        mock_model.CUSTOM_FIELD_ENABLED = False
        ct = MagicMock()
        ct.model_class.return_value = mock_model
        serializer = CustomSectionSerializer()
        with pytest.raises(drf_serializers.ValidationError) as exc:
            serializer.validate_content_type(ct)
        assert "not enabled" in str(exc.value.detail[0])

    def test_custom_field_enabled_missing_attribute_raises(self, db):
        """Models without CUSTOM_FIELD_ENABLED attr default to False."""
        mock_model = MagicMock(spec=[])  # no CUSTOM_FIELD_ENABLED
        ct = MagicMock()
        ct.model_class.return_value = mock_model
        serializer = CustomSectionSerializer()
        with pytest.raises(drf_serializers.ValidationError):
            serializer.validate_content_type(ct)


# ---------------------------------------------------------------------------
# CustomFieldDefinitionSerializer — field-level validators
# ---------------------------------------------------------------------------

class TestCustomFieldDefinitionSerializerFieldValidators:

    # validate_slug ----------------------------------------------------------

    def test_validate_slug_valid_identifier(self):
        serializer = CustomFieldDefinitionSerializer()
        assert serializer.validate_slug("my_field") == "my_field"

    def test_validate_slug_hyphens_converted_to_underscores(self):
        serializer = CustomFieldDefinitionSerializer()
        result = serializer.validate_slug("my-field-name")
        assert result == "my_field_name"

    def test_validate_slug_spaces_slugified(self):
        serializer = CustomFieldDefinitionSerializer()
        result = serializer.validate_slug("My Field Name")
        assert result.replace("-", "_").isidentifier()

    def test_validate_slug_empty_raises(self):
        serializer = CustomFieldDefinitionSerializer()
        with pytest.raises(drf_serializers.ValidationError):
            serializer.validate_slug("")

    def test_validate_slug_non_identifier_raises(self):
        serializer = CustomFieldDefinitionSerializer()
        with pytest.raises(drf_serializers.ValidationError):
            serializer.validate_slug("123-bad!")

    # validate_field_type ----------------------------------------------------

    def test_validate_field_type_valid_value_passes(self):
        serializer = CustomFieldDefinitionSerializer()
        for ft in CFFieldType.values:
            assert serializer.validate_field_type(ft) == ft

    def test_validate_field_type_empty_raises(self):
        serializer = CustomFieldDefinitionSerializer()
        with pytest.raises(drf_serializers.ValidationError):
            serializer.validate_field_type("")

    def test_validate_field_type_invalid_value_raises(self):
        serializer = CustomFieldDefinitionSerializer()
        with pytest.raises(drf_serializers.ValidationError):
            serializer.validate_field_type("not_a_real_type")

    # validate_validation_rules ----------------------------------------------

    def test_validate_validation_rules_delegates_to_service(self):
        """validate_validation_rules calls validate_rules_schema from the service."""
        serializer = CustomFieldDefinitionSerializer()
        serializer.initial_data = {"field_type": CFFieldType.TEXTBOX}
        result = serializer.validate_validation_rules({"max_length": 100})
        assert result == {"max_length": 100}

    def test_validate_validation_rules_raises_on_bad_key(self):
        serializer = CustomFieldDefinitionSerializer()
        serializer.initial_data = {"field_type": CFFieldType.TEXTBOX}
        with pytest.raises(drf_serializers.ValidationError):
            serializer.validate_validation_rules({"disallowed_key": 1})

    def test_validate_validation_rules_uses_instance_field_type_when_not_in_initial_data(self):
        instance = MagicMock()
        instance.field_type = CFFieldType.NUMERIC
        serializer = CustomFieldDefinitionSerializer(instance=instance)
        serializer.initial_data = {}
        result = serializer.validate_validation_rules({"min_value": "0", "max_value": "10"})
        assert result["min_value"] == "0"


# ---------------------------------------------------------------------------
# CustomFieldDefinitionSerializer.validate  (cross-field)
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCustomFieldDefinitionSerializerValidate:
    """
    Tests for the cross-field validate() method.
    Patches target_has_records to control whether records exist.
    """

    BASE_ATTRS = {
        "slug": "test_field",
        "field_type": CFFieldType.TEXTBOX,
        "label": "Test Field",
        "is_mandatory": False,
        "is_hidden": False,
        "order": 0,
        "default_value": None,
        "validation_rules": {},
        "render_type": None,
        "list_master": None,
        "hint_text": None,
    }

    def _make_serializer(self, attrs, instance=None, section=None):
        """Build a serializer instance with the given attrs injected."""
        s = CustomFieldDefinitionSerializer(instance=instance)
        s.initial_data = {}
        if section:
            attrs = {**attrs, "section": section, "content_type": section.content_type}
        return s, attrs

    def test_valid_create_no_records(self, custom_section):
        attrs = {**self.BASE_ATTRS, "section": custom_section, "content_type": custom_section.content_type}
        s, attrs = self._make_serializer(attrs, section=None)
        with patch(
            "apps.custom_forms.serializers.target_has_records", return_value=False
        ):
            result = s.validate(attrs)
        assert result["slug"] == "test_field"

    def test_mismatched_content_type_raises(self, custom_section, db):
        from apps.company.models import Company
        other_ct = ContentType.objects.get_for_model(Company)
        attrs = {**self.BASE_ATTRS, "section": custom_section, "content_type": other_ct}
        s = CustomFieldDefinitionSerializer()
        s.initial_data = {}
        with pytest.raises(drf_serializers.ValidationError) as exc:
            s.validate(attrs)
        assert "content_type" in exc.value.detail

    def test_mandatory_field_with_no_records_passes(self, custom_section):
        attrs = {
            **self.BASE_ATTRS,
            "is_mandatory": True,
            "section": custom_section,
            "content_type": custom_section.content_type,
        }
        s = CustomFieldDefinitionSerializer()
        s.initial_data = {}
        with patch("apps.custom_forms.serializers.target_has_records", return_value=False):
            result = s.validate(attrs)
        assert result["is_mandatory"] is True

    def test_mandatory_field_with_existing_records_raises(self, custom_section):
        attrs = {
            **self.BASE_ATTRS,
            "is_mandatory": True,
            "section": custom_section,
            "content_type": custom_section.content_type,
        }
        s = CustomFieldDefinitionSerializer()
        s.initial_data = {}
        with patch("apps.custom_forms.serializers.target_has_records", return_value=True):
            with pytest.raises(drf_serializers.ValidationError) as exc:
                s.validate(attrs)
        assert "is_mandatory" in exc.value.detail

    def test_choices_requires_render_type_and_list_master(self, custom_section, list_master):
        attrs = {
            **self.BASE_ATTRS,
            "field_type": CFFieldType.CHOICES,
            "section": custom_section,
            "content_type": custom_section.content_type,
            "render_type": None,
            "list_master": None,
        }
        s = CustomFieldDefinitionSerializer()
        s.initial_data = {"field_type": CFFieldType.CHOICES}
        with patch("apps.custom_forms.serializers.target_has_records", return_value=False):
            with pytest.raises(drf_serializers.ValidationError) as exc:
                s.validate(attrs)
        assert "render_type" in exc.value.detail

    def test_choices_valid_passes(self, custom_section, list_master):
        attrs = {
            **self.BASE_ATTRS,
            "field_type": CFFieldType.CHOICES,
            "section": custom_section,
            "content_type": custom_section.content_type,
            "render_type": RenderType.SINGLE_SELECT,
            "list_master": list_master,
        }
        s = CustomFieldDefinitionSerializer()
        s.initial_data = {"field_type": CFFieldType.CHOICES}
        with patch("apps.custom_forms.serializers.target_has_records", return_value=False):
            result = s.validate(attrs)
        assert result["render_type"] == RenderType.SINGLE_SELECT

    def test_immutable_field_change_on_update_with_records_raises(self, custom_section):
        from apps.custom_forms.models import CustomFieldDefinition
        instance = MagicMock(spec=CustomFieldDefinition)
        instance.field_type = CFFieldType.TEXTBOX
        instance.slug = "original"
        instance.validation_rules = {}
        instance.is_mandatory = False
        instance.section = custom_section

        attrs = {
            **self.BASE_ATTRS,
            "field_type": CFFieldType.NUMERIC,   # immutable change
            "section": custom_section,
            "content_type": custom_section.content_type,
            "slug": "original",
        }
        s = CustomFieldDefinitionSerializer(instance=instance)
        s.initial_data = {}
        with patch("apps.custom_forms.serializers.target_has_records", return_value=True):
            with pytest.raises(drf_serializers.ValidationError) as exc:
                s.validate(attrs)
        assert "field_type" in exc.value.detail

    def test_date_both_directions_false_raises(self, custom_section):
        attrs = {
            **self.BASE_ATTRS,
            "field_type": CFFieldType.DATE,
            "section": custom_section,
            "content_type": custom_section.content_type,
            "validation_rules": {"allow_future_date": False, "allow_past_date": False},
        }
        s = CustomFieldDefinitionSerializer()
        s.initial_data = {"field_type": CFFieldType.DATE}
        with patch("apps.custom_forms.serializers.target_has_records", return_value=False):
            with pytest.raises(drf_serializers.ValidationError) as exc:
                s.validate(attrs)
        assert "validation_rules" in exc.value.detail
