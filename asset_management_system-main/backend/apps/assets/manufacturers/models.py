import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from simple_history.models import HistoricalRecords
from apps.core.managers import CompanyManager
from apps.core.models import PhoneNumberField
from apps.custom_forms.mixins import SystemFieldMixin

User = get_user_model()

class Manufacturer(SystemFieldMixin, models.Model):
    """
    Model for manufacturers.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="manufacturers",
        verbose_name=_("Company"),
        blank=True,
        null=True,
    )
    name = models.CharField(_("Name"), max_length=100, unique=True)
    description = models.TextField(_("Description"), blank=True, null=True)
    website = models.TextField(_("Website"), blank=True, null=True)
    contact_email = models.EmailField(_("Contact Email"), blank=True, null=True)
    contact_phone = PhoneNumberField(_("Contact Phone"), max_length=20, blank=True, null=True)
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    history = HistoricalRecords(table_name="manufacturers_manufacturer_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_manufacturers",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_manufacturers",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Manufacturer")
        verbose_name_plural = _("Manufacturers")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name"],
                condition=models.Q(is_deleted=False),
                name="unique_manufacturer_name_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["is_deleted"]),
        ]

    def __str__(self):
        return str(self.name)
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a manufacturer is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.assets.manufacturers.serializers import ManufacturerSerializer
        return ManufacturerSerializer
    
    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.assets.manufacturers.serializers import ManufacturerSerializer
        return ManufacturerSerializer
    
    @classmethod
    def get_bu_field_mappings(cls):
        """
        Return a mapping of model fields to bulk update fields for this model.
        This is used to ensure that the correct fields are tracked in bulk update operations.
        """
        
        from apps.core.utils.model_mapper import BUModelFieldMapper
        mappings = BUModelFieldMapper.get_entity_field_mapping(cls)
        if hasattr(cls, "get_bu_nested_field_mappings"):
            nested_mappings = cls.get_bu_nested_field_mappings()
            mappings.update(nested_mappings)
        return mappings

    @classmethod
    def get_bu_nested_mappings(cls):
        """
        Return a mapping of nested model to bulk update for this model.
        """
        return {}

    @classmethod
    def get_bu_nested_field_mappings(cls):
        """
        Return a mapping of nested model fields to bulk update fields for this model.
        This is used to ensure that the correct nested fields are tracked in bulk update operations.
        """
        return {}

    @classmethod
    def get_bu_field_exclusions(cls):
        """
        Return a list of field names to exclude from bulk update field mappings
        for this model specifically, in addition to GLOBAL_BU_EXCLUDED_FIELDS.
        """
        return []

    @classmethod
    def get_bu_update_field_exclusions(cls) -> list[str]:
        """Fields excluded from the bulk update template (non-patchable fields)."""
        return []

