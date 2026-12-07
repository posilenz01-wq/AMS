"""
Models for the custom_forms app.

Architecture:
  - ListMaster / ListMasterOption: Tenant-scoped option lists for choices-type fields.
  - CustomSection: Named grouping of custom fields, scoped to a model type via ContentType.
  - CustomFieldDefinition: A custom field definition attached to a section.
  - SystemFieldVisibility: Controls visibility of existing (non-fixed) system fields.

All models: UUID PK · company FK → company.Company · objects = CompanyManager().
"""

import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.contenttypes.models import ContentType
from apps.core.enums import PermissionEntityType
from apps.core.managers import CompanyManager
from apps.assets.models import Asset  # For ENTITY_MAPPING in validation.py
from apps.assets.transfers.models import AssetTransferRequest
from apps.assets.disposals.models import AssetDisposalRequest
from apps.assets.categories.models import AssetCategory
from apps.master.models import Location
from apps.audits.models import AuditRequest

CUSTOMFORMS_ENTITY_MAPPING = {
    PermissionEntityType.ASSET: Asset,
    PermissionEntityType.ASSET_TRANSFER: AssetTransferRequest,
    PermissionEntityType.ASSET_DISPOSAL: AssetDisposalRequest,
    PermissionEntityType.ASSET_CATEGORY: AssetCategory,
    PermissionEntityType.LOCATION: Location,
    PermissionEntityType.AUDIT: AuditRequest,
}


class CFFieldType(models.TextChoices):    # Don't change the values of these choices as they are referenced in code and data.
    TEXTBOX = "textbox", _("Textbox")
    MULTILINE_TEXT = "multiline_text", _("Multiline Text")
    NUMERIC = "numeric", _("Numeric (Integer)")
    DECIMAL = "decimal", _("Decimal")
    CHOICES = "choices", _("Choices")
    MULTI_CHOICES = "multi_choices", _("Multiple Choices")
    DATE = "date", _("Date")
    EMAIL = "email", _("Email")


class RenderType(models.TextChoices):    # Don't change the values of these choices as they are referenced in code and data.
    # Based on Choices/ Multi-Choices field types, determines how the options are rendered on the frontend 
    # how the user interacts with the options, and also has implications for validation (e.g. single vs multi select).
    SINGLE_SELECT = "single_select", _("Single Select Dropdown")
    RADIO_BUTTON = "radio_button", _("Radio Button")    
    MULTI_SELECT = "multi_select", _("Multi Select Dropdown")
    CHECKBOXES = "checkboxes", _("Checkboxes")

    @classmethod
    def for_choices(cls):
        """Return render types valid for single-value choice fields (CFFieldType.CHOICES)."""
        return [cls.SINGLE_SELECT, cls.RADIO_BUTTON]

    @classmethod
    def for_multi_choices(cls):
        """Return render types valid for multi-value choice fields (CFFieldType.MULTI_CHOICES)."""
        return [cls.MULTI_SELECT, cls.CHECKBOXES]

    @classmethod
    def for_field_type(cls, field_type: str):
        """
        Return allowed render types for the given CFFieldType value.
        Returns an empty list for non-choice field types.
        """
        mapping = {
            "choices":       cls.for_choices,
            "multi_choices": cls.for_multi_choices,
        }
        getter = mapping.get(field_type)
        return getter() if getter else []


# ---------------------------------------------------------------------------
# List Master
# ---------------------------------------------------------------------------

class ListMaster(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="list_masters",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    name = models.CharField(_("Name"), max_length=255)
    description = models.TextField(_("Description"), blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        related_name="created_list_masters",
        verbose_name=_("Created By"),
        null=True,
        blank=True,
    )
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        related_name="updated_list_masters",
        verbose_name=_("Updated By"),
        null=True,
        blank=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("List Master")
        verbose_name_plural = _("List Masters")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "name"],
                name="unique_list_master_name_per_company",
            )
        ]

    def __str__(self):
        return self.name


class ListMasterOption(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="list_master_options",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    list_master = models.ForeignKey(
        ListMaster,
        on_delete=models.CASCADE,
        related_name="options",
        verbose_name=_("List Master"),
    )
    label = models.CharField(_("Label"), max_length=255)
    order = models.PositiveIntegerField(_("Order"), default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("List Master Option")
        verbose_name_plural = _("List Master Options")
        ordering = ["order", "label"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "list_master", "label"],
                name="unique_list_master_option_per_company",
            )
        ]

    def __str__(self):
        return f"{self.list_master.name} — {self.label}"


# ---------------------------------------------------------------------------
# Custom Section
# ---------------------------------------------------------------------------

class CustomSection(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="custom_sections",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        verbose_name=_("Content Type"),
        help_text=_("The model type this section applies to, e.g. 'assets.asset'."),
    )
    name = models.CharField(_("Name"), max_length=128)
    order = models.PositiveIntegerField(_("Order"), default=0)
    
    is_deleted = models.BooleanField(_("Is Deleted"), default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        related_name="created_custom_sections",
        verbose_name=_("Created By"),
        null=True,
        blank=True,
    )
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        related_name="updated_custom_sections",
        verbose_name=_("Updated By"),
        null=True,
        blank=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Custom Section")
        verbose_name_plural = _("Custom Sections")
        ordering = ["order", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "content_type", "name"],
                name="unique_section_name_per_company_content_type",
            )
        ]

    def __str__(self):
        return f"{self.content_type} — {self.name}"
    
    def get_delete_hashing_fields(self):
        """Return the fields that should be used to determine if this section is "in use" and thus protected from deletion."""
        return ["name"]


# ---------------------------------------------------------------------------
# Custom Field Definition
# ---------------------------------------------------------------------------

class CustomFieldDefinition(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="custom_field_definitions",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    section = models.ForeignKey(
        CustomSection,
        on_delete=models.CASCADE,
        related_name="fields",
        verbose_name=_("Section"),
    )
    # Denormalised replica of section.content_type — kept in sync by clean().
    # Enables a DB-level unique constraint on (company, content_type, slug)
    # without a cross-table partial index.
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        verbose_name=_("Content Type"),
        help_text=_(
            "Replica of the parent section's content_type. "
            "Set automatically; must match section.content_type."
        ),
    )
    slug = models.SlugField(
        _("Slug"),
        max_length=100,
        help_text=_(
            "Unique machine identifier for this field within the entity type. "
            "Used as the key in custom_field_data JSON and in API references."
        ),
    )

    # --- Core properties -------------------------------------------------
    field_type = models.CharField(
        _("Field Type"),
        max_length=20,
        choices=CFFieldType.choices,
    )
    label = models.CharField(_("Label"), max_length=255)
    hint_text = models.CharField(_("Hint Text"), max_length=500, blank=True, null=True)
    
    is_hidden = models.BooleanField(_("Is Hidden"), default=False)
    is_mandatory = models.BooleanField(_("Is Mandatory"), default=False)
    order = models.PositiveIntegerField(_("Order"), default=0)
    
    # --- Default value (JSON-typed to preserve str/int/float/date) --------
    default_value = models.JSONField(
        _("Default Value"),
        null=True,
        blank=True,
        help_text=_(
            "Type-aware default. Use a JSON-native type matching field_type: "
            "string for textbox/multiline_text/email/date (\"YYYY-MM-DD\"), "
            "number for numeric, UUID string for choices single, "
            "list of UUID strings for choices multi."
        ),
    )

    # --- Validation rules (immutable once target entity has records) ------
    # Schema is determined by field_type:
    #
    #   textbox / multiline_text / email:
    #       { "max_length": <positive int> }           (optional)
    #
    #   numeric:
    #       { "min_value": "<decimal>", "max_value": "<decimal>" }  (optional)
    #
    #   date:
    #       { "allow_future_date": <bool>,             (required, at least one true)
    #         "allow_past_date":   <bool>,
    #         "default_to_today":  <bool> }            (optional, default false)
    #
    #   choices:
    #       {}   (validation is governed by list_master / render_type below)
    validation_rules = models.JSONField(
        _("Validation Rules"),
        default=dict,
        blank=True,
        help_text=_(
            "Field-type-specific constraint bag. See model docstring for schema per type."
        ),
    )

    # --- Choices rendering (immutable once target entity has records) -----
    render_type = models.CharField(
        _("Render Type"),
        max_length=20,
        choices=RenderType.choices,
        null=True,
        blank=True,
        help_text=_("Required when field_type=choices."),
    )
    list_master = models.ForeignKey(
        ListMaster,
        on_delete=models.PROTECT,
        related_name="field_definitions",
        verbose_name=_("List Master"),
        null=True,
        blank=True,
        help_text=_("Required when field_type=choices."),
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Custom Field Definition")
        verbose_name_plural = _("Custom Field Definitions")
        ordering = ["order", "label"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "content_type", "slug"],
                name="unique_field_slug_per_company_content_type",
            )
        ]

    def clean(self):
        """Ensure content_type mirrors section.content_type before saving."""
        from django.core.exceptions import ValidationError
        if self.section_id:  # type: ignore[attr-defined]
            expected_ct = self.section.content_type
            if self.content_type_id and self.content_type_id != expected_ct.pk:  # type: ignore[attr-defined]
                raise ValidationError(
                    {"content_type": (
                        "content_type must match the parent section's content_type "
                        f"(expected '{expected_ct.app_label}.{expected_ct.model}')."
                    )}
                )
            # Auto-populate when not explicitly set.
            self.content_type = expected_ct

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.section} — {self.label} ({self.field_type})"


# ---------------------------------------------------------------------------
# System Field Visibility
# ---------------------------------------------------------------------------

class SystemFieldVisibility(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="system_field_visibilities",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        verbose_name=_("Content Type"),
    )
    slug = models.CharField(
        _("Slug"),
        max_length=100,
        help_text=_("Machine name of the system field, e.g. 'reason'."),
    )
    is_hidden = models.BooleanField(_("Is Hidden"), default=False)
    is_mandatory = models.BooleanField(
        _("Is Mandatory"),
        default=False,
        help_text=_(
            "When True the field is required on the form regardless of the "
            "base model's blank/null settings. This is the canonical source of "
            "truth shared by the DB model, serializer, and frontend."
        ),
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("System Field Visibility")
        verbose_name_plural = _("System Field Visibilities")
        constraints = [
            models.UniqueConstraint(
                fields=["company", "content_type", "slug"],
                name="unique_system_field_visibility",
            )
        ]

    def clean(self):
        from django.core.exceptions import ValidationError as DjangoValidationError
        if self.is_mandatory and self.is_hidden:
            raise DjangoValidationError(
                {"is_hidden": _("A mandatory field cannot be hidden.")}
            )

    def __str__(self):
        return f"{self.content_type} — {self.slug} (hidden={self.is_hidden})"
