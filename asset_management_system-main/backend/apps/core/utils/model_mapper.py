import logging
from django.db import models
from mptt import models as mptt_models
from apps.workflows.condition_config import FieldType
from apps.bulk_uploads.enums import BUFieldType, BulkFieldConfig
from apps.core.models import PhoneNumberField
from apps.custom_forms.models import CFFieldType 
from django.contrib.contenttypes.models import ContentType

logger = logging.getLogger(__name__)

GLOBAL_EXCLUDED_FIELDS = {
    "id",
    "is_active",
    "is_deleted",
    "created_at",
    "updated_at",
    "created_by",
    "updated_by",
    "history",
    "tree_id",
    "lft",
    "rght",
    "level",
    "company",
    "asset",
    "username",
    "password",
    "last_login",
    "auth0_user_id",
    "idp_reference",
    "auth0_invitation_id",
    "invitation_sent_at",
    "invitation_accepted_at",
    "date_joined",
    "description",
    "expected_end_date",
    "workflow_instance",
    "transfer_request",
    "validation_status",
    "tracking_type",
    "vehicle",
    "asset_disposal_request",
    "completed_at",
    # "custom_fields",
}

GLOBAL_BU_EXCLUDED_FIELDS = {
    "id",
    "is_active",
    "is_deleted",
    "created_at",
    "updated_at",
    "created_by",
    "updated_by",
    "history",
    "tree_id",
    "lft",
    "rght",
    "level",
    "company",
    "asset",
    "last_login",
    "auth0_user_id",
    "idp_reference",
    "auth0_invitation_id",
    "invitation_sent_at",
    "invitation_accepted_at",
    "date_joined",
    "expected_end_date",
    "completed_at",
    # "custom_fields",
}

GLOBAL_CF_SYSTEM_FIELDS = [
    "created_at",
    "updated_at",
    "created_by",
    "updated_by",
    "is_active",
    "is_deleted",
    "custom_fields",
    "id",
    "company",
    "documents",
    "assigned_to_email",
    "asset",
    "is_disposed",
    "tree_id",
    "lft",
    "rght",
    "level",
]


def _get_model_exclusions(model, method_name, hidden_slugs=None) -> set:
    """
    Read a model's exclusion list (``get_workflow_field_exclusions`` /
    ``get_bu_field_exclusions``) once per mapping instead of once per field:
    for Custom Forms models it includes the hidden system fields (a DB lookup).

    ``hidden_slugs`` is passed on to those models when the caller has already
    fetched it (``None`` lets the model fetch it, or ignore it).
    """
    method = getattr(model, method_name, None)
    if method is None:
        return set()
    if hidden_slugs is None:
        return set(method())
    return set(method(hidden_slugs=hidden_slugs))


class ModelFieldMapper:

    DJANGO_FIELD_TYPE_MAP = {
        models.CharField: FieldType.TEXT,
        models.TextField: FieldType.TEXT,
        models.EmailField: FieldType.TEXT,
        models.URLField: FieldType.TEXT,

        models.IntegerField: FieldType.NUMBER,
        models.FloatField: FieldType.NUMBER,
        models.DecimalField: FieldType.NUMBER,
        models.PositiveIntegerField: FieldType.NUMBER,
        models.PositiveSmallIntegerField: FieldType.NUMBER,
        models.SmallIntegerField: FieldType.NUMBER,

        models.BooleanField: FieldType.BOOLEAN,

        models.ForeignKey: FieldType.DROPDOWN,
        # models.ManyToManyField: FieldType.MULTI_DROPDOWN,

        models.DateField: FieldType.DATE,
        # models.DateTimeField: FieldType.DATETIME,

        mptt_models.TreeForeignKey: FieldType.DROPDOWN,        
    }

    CUSTOM_FIELD_TYPE_MAP = {
        CFFieldType.TEXTBOX: FieldType.TEXT,
        CFFieldType.MULTILINE_TEXT: FieldType.TEXT,
        CFFieldType.EMAIL: FieldType.TEXT,
        CFFieldType.NUMERIC: FieldType.NUMBER,
        CFFieldType.DECIMAL: FieldType.NUMBER,
        
        CFFieldType.DATE: FieldType.DATE,
        
        CFFieldType.CHOICES: FieldType.DROPDOWN,
        CFFieldType.MULTI_CHOICES: FieldType.MULTI_DROPDOWN,
    }

    @classmethod
    def get_entity_field_mapping(cls, model, hidden_slugs=None):
        config = {}
        workflow_exclusions = _get_model_exclusions(model, "get_workflow_field_exclusions", hidden_slugs)

        for field in model._meta.get_fields():
            
            # Skip reverse relations
            if field.auto_created and not field.concrete:
                continue

            # Skip globally excluded
            if field.name in GLOBAL_EXCLUDED_FIELDS:
                continue

            # Skip model-level exclusions
            if field.name in workflow_exclusions:
                continue

            # Handle the Custom JSON Field
            if isinstance(field, models.JSONField) and field.name == "custom_fields":
                cf_config = cls.get_entity_cf_field_mapping(model)
                config.update(cf_config)
                continue

            for django_field, field_type in cls.DJANGO_FIELD_TYPE_MAP.items():

                # Handle the Custom JSON Field

                if isinstance(field, django_field):
                    # CharField/TextField with choices → treat as Dropdown
                    if getattr(field, 'choices', None):
                        config[field.name] = FieldType.DROPDOWN
                    else:
                        config[field.name] = field_type
                    break

        return config
    
    @classmethod
    def get_entity_cf_field_mapping(cls, model):

        from apps.custom_forms.models import CustomFieldDefinition
        config = {}

        content_type = ContentType.objects.get_for_model(model)

        custom_fields = CustomFieldDefinition.objects.filter(
            content_type=content_type,
            is_hidden=False,
        )

        for custom_field in custom_fields:
            field_type = cls.CUSTOM_FIELD_TYPE_MAP.get(custom_field.field_type)
            if field_type:
                config[f"custom_fields.{custom_field.slug}"] = field_type
            else:
                logger.warning(f"Unmapped custom field type: {custom_field.field_type} for field {custom_field.slug} in model {model.__name__}")

        return config


class BUModelFieldMapper:

    DJANGO_FIELD_TYPE_MAP = {
        models.CharField: BUFieldType.TEXT,
        models.TextField: BUFieldType.TEXT,
        models.EmailField: BUFieldType.TEXT,
        models.URLField: BUFieldType.TEXT,
        PhoneNumberField: BUFieldType.TEXT,

        models.IntegerField: BUFieldType.NUMBER,
        models.FloatField: BUFieldType.DECIMAL,
        models.DecimalField: BUFieldType.DECIMAL,
        models.PositiveIntegerField: BUFieldType.NUMBER,
        models.PositiveSmallIntegerField: BUFieldType.NUMBER,
        models.SmallIntegerField: BUFieldType.NUMBER,

        models.BooleanField: BUFieldType.BOOLEAN,

        models.ForeignKey: BUFieldType.DROPDOWN,
        # models.ManyToManyField: BUFieldType.MULTI_DROPDOWN,

        models.DateField: BUFieldType.DATE,
        models.DateTimeField: BUFieldType.DATETIME,

        mptt_models.TreeForeignKey: BUFieldType.DROPDOWN,
    }

    CUSTOM_FIELD_TYPE_MAP = {
        CFFieldType.TEXTBOX: BUFieldType.TEXT,
        CFFieldType.MULTILINE_TEXT: BUFieldType.TEXT,
        CFFieldType.EMAIL: BUFieldType.TEXT,
        CFFieldType.NUMERIC: BUFieldType.NUMBER,
        CFFieldType.DECIMAL: BUFieldType.NUMBER,
        
        CFFieldType.DATE: BUFieldType.DATE,
        
        CFFieldType.CHOICES: BUFieldType.DROPDOWN,
    }

    @classmethod
    def get_entity_field_mapping(cls, model, hidden_slugs=None):

        config = {}
        cf_config = {}  # Collected separately so CF columns are always appended last
        bu_exclusions = _get_model_exclusions(model, "get_bu_field_exclusions", hidden_slugs)

        for field in model._meta.get_fields():

            # Skip reverse relations
            if field.auto_created and not field.concrete:
                continue

            # Skip globally excluded
            if field.name in GLOBAL_BU_EXCLUDED_FIELDS:
                continue

            # Skip model-level exclusions
            if field.name in bu_exclusions:
                continue

            # Defer CF columns — position in _meta.get_fields() depends on MRO,
            # so we collect them here and append after all system fields below.
            if isinstance(field, models.JSONField) and field.name == "custom_fields":
                cf_config = cls.get_entity_cf_field_mapping(model)
                continue

            for django_field, field_type in cls.DJANGO_FIELD_TYPE_MAP.items():
                if isinstance(field, django_field):
                    # CharField/TextField with choices → treat as Dropdown

                    actual_type = BUFieldType.DROPDOWN if getattr(field, 'choices', None) else field_type
                    bu_field_config = BulkFieldConfig(
                        field_name=field.name,
                        field_type=actual_type,
                        dropdown_source=f"{model.__name__}.{field.name}" if actual_type == BUFieldType.DROPDOWN else None,
                        header_label=str(field.verbose_name).title() if getattr(field, 'verbose_name', None) else None,
                    )
                    config[field.name] = bu_field_config
                    break

        # Patch is_mandatory from system field definitions
        if hasattr(model, 'get_system_fields'):
            for slug, info in model.get_system_fields().items():
                if slug in config and info.get('is_mandatory', False):
                    config[slug].is_mandatory = True

        # Append CF columns after all system fields
        config.update(cf_config)

        return config

    @classmethod
    def get_entity_cf_field_mapping(cls, model):

        from apps.custom_forms.models import CustomFieldDefinition
        config = {}
        content_type = ContentType.objects.get_for_model(model)
        custom_fields = CustomFieldDefinition.objects.filter(
            content_type=content_type,
            is_hidden=False,
        )
        for custom_field in custom_fields:
            field_type = cls.CUSTOM_FIELD_TYPE_MAP.get(custom_field.field_type)
            if field_type:
                bu_field_config = BulkFieldConfig(
                    field_name=custom_field.slug,
                    field_type=field_type,
                    dropdown_source=f"custom_fields.{custom_field.slug}" if field_type == BUFieldType.DROPDOWN else None,
                    header_label=custom_field.label,
                    group="custom_fields",
                    is_mandatory=custom_field.is_mandatory,
                )
                config[custom_field.slug] = bu_field_config
            else:
                logger.warning(f"Unmapped custom field type: {custom_field.field_type} for field {custom_field.slug} in model {model.__name__}")

        return config