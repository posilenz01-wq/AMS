import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from apps.core.managers import CompanyManager
from django.core.exceptions import ValidationError
from apps.custom_forms.mixins import SystemFieldMixin

User = get_user_model()

class DepreciationStatus(models.TextChoices):
    ACTIVE = "active", _("Active")
    INACTIVE = "inactive", _("Inactive")
    COMPLETED = "completed", _("Completed")


class AssetFinancialInfo(SystemFieldMixin, models.Model):
    """
    Model for asset financial information.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.OneToOneField(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="financial_info",
        verbose_name=_("Asset"),
    )
    depreciation_rate = models.DecimalField(_("Depreciation Rate"), max_digits=5, decimal_places=2, blank=True, null=True)
    depreciation_start_date = models.DateField(_("Depreciation Start Date"), blank=True, null=True)
    expected_end_date = models.DateField(_("Expected End Date"),help_text=_("Expected end of useful life date"),null=True, blank=True)
    depreciation_status = models.CharField(_("Depreciation Status"), max_length=50, choices=DepreciationStatus.choices, blank=True, null=True)
    expected_date = models.DateField(_("Expected Date"), blank=True, null=True)
    residual_value = models.DecimalField(_("Residual Value"), max_digits=15, decimal_places=2, blank=True, null=True)
    acc_depreciation = models.DecimalField(_("Accumulated Depreciation"), max_digits=15, decimal_places=2, blank=True, null=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_financial_info",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )

    # slug should match the field name
    SYSTEM_FIELD_DEFINITIONS = [
        {"slug": "depreciation_start_date", "label": "Depreciation Start Date", "is_mandatory": False},
        {"slug": "expected_end_date", "label": "Expected End Date", "is_mandatory": False},
        {"slug": "expected_date", "label": "Expected Date", "is_mandatory": False},
    ]

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Financial Info")
        verbose_name_plural = _("Asset Financial Info")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["depreciation_start_date"]),
            models.Index(fields=["depreciation_status"]),
            models.Index(fields=["expected_date"]),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - Financial Info"
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.assets.financial_info.serializers import AssetFinancialInfoSerializer
        return AssetFinancialInfoSerializer
    
    @classmethod
    def get_workflow_field_mappings(cls):
        """
        Return a mapping of model fields to workflow fields for this model.
        This is used to ensure that the correct fields are tracked in workflows.
        """
        
        from apps.core.utils.model_mapper import ModelFieldMapper
        mappings = ModelFieldMapper.get_entity_field_mapping(cls)
        if hasattr(cls, "get_workflow_nested_field_mappings"):
            nested_mappings = cls.get_workflow_nested_field_mappings()
            mappings.update(nested_mappings)
        return mappings
    
    @classmethod
    def get_workflow_nested_field_mappings(cls):
        """
        Return a mapping of nested model fields to workflow fields for this model.
        This is used to ensure that the correct nested fields are tracked in workflows.
        """
        return {}

    @classmethod
    def get_workflow_field_exclusions(cls):
        """
        Return a list of field names to exclude from workflow field mappings
        for this model specifically, in addition to GLOBAL_EXCLUDED_FIELDS.
        """
        return []

    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.assets.financial_info.serializers import AssetFinancialInfoSerializer
        return AssetFinancialInfoSerializer
    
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
    