import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from apps.core.managers import CompanyManager
from apps.core.storage.mixins import DocumentModelMixin
from apps.custom_forms.mixins import SystemFieldMixin

User = get_user_model()


class AssetWarranty(SystemFieldMixin, DocumentModelMixin, models.Model):
    """
    Model for asset warranty information.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="warranties",
        verbose_name=_("Asset"),
    )
    warranty_from = models.DateField(_("Warranty From"), blank=True, null=True)
    warranty_to = models.DateField(_("Warranty To"), blank=True, null=True)
    warranty_vendor = models.ForeignKey(
        "suppliers.Supplier",
        on_delete=models.SET_NULL,
        related_name="warranty_assets",
        blank=True,
        null=True,
        verbose_name=_("Warranty Vendor")
    )
    amc_vendor = models.ForeignKey(
        "suppliers.Supplier",
        on_delete=models.SET_NULL,
        related_name="amc_assets",
        blank=True,
        null=True,
        verbose_name=_("AMC Vendor")
    )
    insurance_start_date = models.DateField(_("Insurance Start Date"), blank=True, null=True)
    insurance_end_date = models.DateField(_("Insurance End Date"), blank=True, null=True)
    amc_start_date = models.DateField(_("AMC Start Date"), blank=True, null=True)
    amc_end_date = models.DateField(_("AMC End Date"), blank=True, null=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_warranties",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Warranty")
        verbose_name_plural = _("Asset Warranties")
        ordering = ["-warranty_to"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["warranty_from"]),
            models.Index(fields=["warranty_to"]),
            models.Index(fields=["warranty_vendor"]),
            models.Index(fields=["amc_vendor"]),
            models.Index(fields=["insurance_start_date"]),
            models.Index(fields=["insurance_end_date"]),
            models.Index(fields=["amc_start_date"]),
            models.Index(fields=["amc_end_date"]),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - Warranty Info"
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.assets.warranties.serializers import AssetWarrantySerializer
        return AssetWarrantySerializer
    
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
        from apps.assets.warranties.serializers import AssetWarrantySerializer
        return AssetWarrantySerializer
    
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
