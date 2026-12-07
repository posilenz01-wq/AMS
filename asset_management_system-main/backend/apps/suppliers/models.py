import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from simple_history.models import HistoricalRecords
from apps.core.managers import CompanyManager
from apps.custom_forms.mixins import SystemFieldMixin

User = get_user_model()

class Supplier(SystemFieldMixin, models.Model):
    """
    Model for suppliers.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="suppliers",
        verbose_name=_("Company"),
        blank=True,
        null=True,
    )
    name = models.CharField(_("Name"), max_length=100)
    comments = models.TextField(_("Comments"), blank=True, null=True)
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    history = HistoricalRecords(table_name="suppliers_supplier_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_suppliers",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_suppliers",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Supplier")
        verbose_name_plural = _("Suppliers")
        ordering = ["company", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "company"],
                condition=models.Q(is_deleted=False),
                name="unique_supplier_name_company_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["company"]),
            models.Index(fields=["is_deleted"]),
            models.Index(fields=["name", "company"], name="idx_supplier_company_name"),
        ]

    def __str__(self):
        return f"{self.name}"
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a supplier is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.suppliers.serializers import SupplierSerializer
        return SupplierSerializer
    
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
        from apps.suppliers.serializers import SupplierSerializer
        return SupplierSerializer
    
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



class SupplierAssetCategory(models.Model):
    """
    Junction model for supplier-asset category associations.
    """

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        related_name="asset_categories",
        verbose_name=_("Supplier"),
    )
    asset_category = models.ForeignKey(
        "categories.AssetCategory",
        on_delete=models.CASCADE,
        related_name="suppliers",
        verbose_name=_("Asset Category"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Supplier Asset Category")
        verbose_name_plural = _("Supplier Asset Categories")
        unique_together = [["supplier", "asset_category"]]
        indexes = [
            models.Index(fields=["supplier"]),
            models.Index(fields=["asset_category"]),
        ]

    def __str__(self):
        return f"{self.supplier.name} - {self.asset_category.name}"


class SupplierLocation(models.Model):
    """
    Junction model for supplier-location associations.
    """

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        related_name="locations",
        verbose_name=_("Supplier"),
    )
    location = models.ForeignKey(
        "master.Location",
        on_delete=models.CASCADE,
        related_name="suppliers",
        verbose_name=_("Location"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Supplier Location")
        verbose_name_plural = _("Supplier Locations")
        unique_together = [["supplier", "location"]]
        indexes = [
            models.Index(fields=["supplier"]),
            models.Index(fields=["location"]),
        ]

    def __str__(self):
        return f"{self.supplier.name} - {self.location.name}"


class SupplierTransactionType(models.Model):
    """
    Junction model for supplier-transaction type associations.
    """

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        related_name="transaction_types",
        verbose_name=_("Supplier"),
    )
    transaction_type = models.ForeignKey(
        "transactions.TransactionType",
        on_delete=models.CASCADE,
        related_name="suppliers",
        verbose_name=_("Transaction Type"),
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Supplier Transaction Type")
        verbose_name_plural = _("Supplier Transaction Types")
        unique_together = [["supplier", "transaction_type"]]
        indexes = [
            models.Index(fields=["supplier"]),
            models.Index(fields=["transaction_type"]),
        ]

    def __str__(self):
        return f"{self.supplier.name} - {self.transaction_type.name}"
