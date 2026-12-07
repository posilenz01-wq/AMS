import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from apps.core.managers import CompanyManager
from apps.custom_forms.mixins import SystemFieldMixin

User = get_user_model()


class AssetPurchaseInfo(SystemFieldMixin, models.Model):
    """
    Model for asset purchase information.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.OneToOneField(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="purchase_info",
        verbose_name=_("Asset"),
    )
    vendor = models.ForeignKey(
        "suppliers.Supplier",
        on_delete=models.SET_NULL,
        related_name="purchased_assets",
        blank=True,
        null=True,
        verbose_name=_("Vendor")
    )
    invoice_date = models.DateField(_("Invoice Date"), blank=True, null=True)
    invoice_number = models.CharField(_("Invoice Number"), max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_purchase_info",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Purchase Info")
        verbose_name_plural = _("Asset Purchase Info")
        ordering = ["-invoice_date"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["vendor"]),
            models.Index(fields=["invoice_date"]),
            models.Index(fields=["invoice_number"]),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - Invoice Info"
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.assets.purchase_info.serializers import AssetPurchaseInfoSerializer
        return AssetPurchaseInfoSerializer
    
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
        from apps.assets.purchase_info.serializers import AssetPurchaseInfoSerializer
        return AssetPurchaseInfoSerializer
    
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