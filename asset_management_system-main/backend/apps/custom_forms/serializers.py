import logging
import re

from rest_framework import serializers
from django.contrib.contenttypes.models import ContentType
from django.utils.text import slugify
from apps.custom_forms.models import (
    CustomSection,
    CustomFieldDefinition,
    SystemFieldVisibility,
    ListMaster,
    ListMasterOption,
    CFFieldType
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Shared field
# ---------------------------------------------------------------------------

class ContentTypeField(serializers.Field):
    """Serialises ContentType as integer ID."""

    def to_representation(self, value):
        return value.id if value else None

    def to_internal_value(self, data):
        try:
            pk = int(data)
        except (ValueError, TypeError):
            raise serializers.ValidationError("content_type must be an integer ID.")
        try:
            return ContentType.objects.get(pk=pk)
        except ContentType.DoesNotExist:
            raise serializers.ValidationError(f"Content type with id '{pk}' not found.")


# ---------------------------------------------------------------------------
# List Master
# ---------------------------------------------------------------------------

class ListMasterOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListMasterOption
        fields = ["id", "list_master", "label", "order", "created_at"]
        read_only_fields = ["created_at"]

    def validate(self, attrs):
        from apps.core.company_context import get_current_company_id

        list_master = attrs.get("list_master") or (
            self.instance.list_master if self.instance else None
        )
        label = attrs.get("label") or (self.instance.label if self.instance else None)

        qs = ListMasterOption.objects.filter(
            list_master=list_master,
            label=label,
        )
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(
                {"label": "An option with this label already exists for the selected list master."}
            )

        return attrs


class ListMasterOptionDropdownSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListMasterOption
        fields = ["id", "label"]


class ListMasterMinimalSerializer(serializers.ModelSerializer):
    """Read-only minimal representation of a ListMaster (id + name only)."""
    options = ListMasterOptionSerializer(many=True, read_only=True)

    class Meta:
        model = ListMaster
        fields = ["id", "name", "options"]


class ListMasterSerializer(serializers.ModelSerializer):
    """Read serializer — includes nested options."""
    options = ListMasterOptionSerializer(many=True, read_only=True)

    class Meta:
        model = ListMaster
        fields = ["id", "name", "description", "options", "created_at", "updated_at"]
        read_only_fields = ["created_at", "updated_at"]


# ---------------------------------------------------------------------------
# Custom Section
# ---------------------------------------------------------------------------

class CustomSectionSerializer(serializers.ModelSerializer):
    content_type = ContentTypeField()

    class Meta:
        model = CustomSection
        fields = ["id", "content_type", "name", "order", "created_at"]
        read_only_fields = ["created_at"]

    def validate_content_type(self, value):
        
        if not value:
            raise serializers.ValidationError("content_type is required.")
        
        # Ensure the content type exists and is valid for custom fields.
        model_class = value.model_class()
        
        if model_class is None:
            raise serializers.ValidationError(f"Invalid content type: '{value}'.")
        
        if not getattr(model_class, "CUSTOM_FIELD_ENABLED", False):
            raise serializers.ValidationError(
                f"Custom fields are not enabled for content type '{value}'."
            )
        return value


# ---------------------------------------------------------------------------
# Custom Field Definition
# ---------------------------------------------------------------------------

class CustomFieldDefinitionSerializer(serializers.ModelSerializer):
    # content_type is derived from the parent section — exposed read-only
    # as 'app_label.model_name'; the DB column is populated by model.clean().
    content_type = ContentTypeField()
    section_detail = CustomSectionSerializer(source="section", read_only=True)
    list_master_detail = ListMasterMinimalSerializer(source="list_master", read_only=True)
    list_options = serializers.SerializerMethodField()

    class Meta:
        model = CustomFieldDefinition
        fields = [
            "id",
            "section",
            "section_detail",
            "content_type",
            "slug",
            "field_type",
            "label",
            "hint_text",
            "is_hidden",
            "is_mandatory",
            "order",
            "default_value",
            "validation_rules",
            "render_type",
            "list_master",
            "list_master_detail",
            "list_options",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at", "is_hidden", "slug"]

    def get_list_options(self, obj):
        if obj.field_type not in (CFFieldType.CHOICES, CFFieldType.MULTI_CHOICES) or not obj.list_master_id:
            return []
        return [
            {"id": str(opt.id), "label": opt.label, "order": opt.order}
            for opt in obj.list_master.options.all()
        ]

    def create(self, validated_data):
        from apps.core.company_context import get_current_company_id

        section = validated_data["section"]
        content_type = section.content_type

        label = validated_data.get("label", "")
        base = re.sub(r"_+", "_", slugify(label).replace("-", "_")).strip("_") or "field"

        slug = base
        counter = 2
        while CustomFieldDefinition.objects.filter(
            # content_type=content_type, # dont uncomment becoz it will break the workflow & BU will solve in future
            slug=slug,
        ).exists():
            slug = f"{base}_{counter}"
            counter += 1

        validated_data["slug"] = slug
        return super().create(validated_data)

    def validate_section(self, value):

        if not value:
            raise serializers.ValidationError("Section is required.")

        return value

    def validate_field_type(self, value):

        if not value:
            raise serializers.ValidationError("field_type is required.")
        
        if value not in CFFieldType.values:
            raise serializers.ValidationError(f"Invalid field_type '{value}'. Must be one of: {CFFieldType.values}.")

        return value

    def validate_validation_rules(self, rules):
        """Delegate schema check to the validation service."""
        from apps.custom_forms.services.validation import validate_rules_schema
        field_type = (
            self.initial_data.get("field_type")  # type: ignore[union-attr]
            or (self.instance.field_type if self.instance else None)
        )
        return validate_rules_schema(rules, field_type)

    def validate(self, attrs):
        from apps.custom_forms.services.validation import (
            target_has_records,
            validate_mandatory_change,
            validate_field_immutability,
            validate_field_type_rules,
        )
        instance = self.instance
        section = attrs.get("section", instance.section if instance else None)
        is_mandatory = attrs.get("is_mandatory", instance.is_mandatory if instance else False)

        # --- content_type / section consistency ---------------------------
        # Only validate if content_type was explicitly provided (not present on PATCH).
        submitted_ct = attrs.get("content_type")
        if submitted_ct is not None and submitted_ct != section.content_type:
            raise serializers.ValidationError(
                {"content_type": (
                    "content_type must match the parent section's content_type "
                    f"(expected id={section.content_type.id})."
                )}
            )

        records_exist = target_has_records(section)
        validate_mandatory_change(instance, is_mandatory, records_exist)
        if instance is not None:
            validate_field_immutability(instance, attrs, records_exist)

        field_type = attrs.get("field_type", instance.field_type if instance else None)
        rules = attrs.get("validation_rules", instance.validation_rules if instance else {})
        validate_field_type_rules(field_type, attrs, instance, rules)

        if field_type == CFFieldType.MULTI_CHOICES and is_mandatory:
            raise serializers.ValidationError(
                {"is_mandatory": "Multi-choice fields cannot be set as mandatory because they are not supported in bulk uploads."}
            )

        return attrs


# ---------------------------------------------------------------------------
# System Field Visibility
# ---------------------------------------------------------------------------

class SystemFieldVisibilitySerializer(serializers.ModelSerializer):
    content_type = ContentTypeField(read_only=True)

    class Meta:
        model = SystemFieldVisibility
        fields = ["slug", "content_type", "is_hidden", "is_mandatory", "created_at"]
        read_only_fields = ["content_type", "slug", "created_at", "is_mandatory"]

    def validate(self, attrs):
        is_hidden = attrs.get("is_hidden")
        # On PATCH the instance already exists; is_mandatory comes from the DB record.
        instance = self.instance
        if is_hidden and instance is not None and instance.is_mandatory:
            raise serializers.ValidationError(
                {"is_hidden": "A mandatory field cannot be hidden."}
            )
        # A hidden field is dropped from the workflow fields, so a workflow still
        # using it would stop working as configured: block hiding it until it is
        # removed from those workflows (no cascade, unlike deleting a custom field).
        if is_hidden and instance is not None and not instance.is_hidden:
            from apps.workflows.services.field_service import FieldService

            templates = FieldService.get_templates_using_field(
                instance.content_type.model_class(), instance.slug
            )
            if templates:
                raise serializers.ValidationError({
                    "is_hidden": (
                        "This field is used in the following workflow template(s): "
                        f"{', '.join(templates)}. Remove it from those workflows before disabling it."
                    )
                })
        return attrs
