import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from simple_history.models import HistoricalRecords
from apps.core.managers import CompanyManager
from apps.assets.validators import validate_epc_id
from apps.core.storage.mixins import DocumentModelMixin
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin

User = get_user_model()


class Asset(CustomFieldSchemaMixin, CustomFieldModelMixin, DocumentModelMixin, models.Model):
    """
    Model for assets.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset_tag = models.CharField(_("Asset Tag"), max_length=100, blank=True, null=True)
    asset_name = models.CharField(_("Asset Name"), max_length=100)
    description = models.TextField(_("Description"), blank=True, null=True)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="assets",
        verbose_name=_("Company"),
        blank=True,
        null=True,
    )

    # Classification
    asset_category = models.ForeignKey(
        "categories.AssetCategory",
        on_delete=models.SET_NULL,
        related_name="assets",
        verbose_name=_("Asset Category"),
        blank=True,
        null=True,
    )
    asset_status = models.ForeignKey(
        "master.AssetStatus",
        on_delete=models.SET_NULL,
        related_name="assets",
        verbose_name=_("Asset Status"),
        blank=True,
        null=True,
    )
    asset_condition = models.ForeignKey(
        "master.AssetCondition",
        on_delete=models.SET_NULL,
        related_name="assets",
        verbose_name=_("Asset Condition"),
        blank=True,
        null=True,
    )
    parent_asset = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        related_name="child_assets",
        verbose_name=_("Parent Asset"),
        blank=True,
        null=True,
    )

    # Manufacturer and model information
    manufacturer = models.ForeignKey(
        "manufacturers.Manufacturer",
        on_delete=models.SET_NULL,
        related_name="assets",
        verbose_name=_("Manufacturer"),
        blank=True,
        null=True,
    )
    model = models.ForeignKey(
        "master.Model",
        on_delete=models.SET_NULL,
        related_name="assets",
        verbose_name=_("Model"),
        blank=True,
        null=True,
    )
    serial_number = models.CharField(
        _("Serial Number"), max_length=100, blank=True, null=True
    )

    # Financial information
    purchase_value = models.DecimalField(
        _("Purchase Value"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    current_value = models.DecimalField(
        _("Current Value"), max_digits=15, decimal_places=2, blank=True, null=True
    )
    purchase_date = models.DateField(_("Purchase Date"), blank=True, null=True)

    accumulated_depreciation_opening_balance = models.DecimalField(
        _("Accumulated Depreciation Opening Balance"),
        max_digits=15,
        decimal_places=2,
        blank=True,
        null=True,
        help_text=_("Opening balance for accumulated depreciation (for migrated assets)")
    )

    # Location and assignment
    location = models.ForeignKey(
        "master.Location",
        on_delete=models.SET_NULL,
        related_name="assets",
        verbose_name=_("Location"),
        blank=True,
        null=True,
    )
    department = models.ForeignKey(
        "company.Department",
        on_delete=models.SET_NULL,
        related_name="assets",
        verbose_name=_("Department"),
        blank=True,
        null=True,
    )
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="assigned_assets",
        verbose_name=_("Assigned To"),
        blank=True,
        null=True,
    )
    assigned_to_email = models.EmailField(_("Assigned To Email"), blank=True, null=True)

    is_disposed = models.BooleanField(_("Disposed"), default=False)

    # RFID fields
    rfid_epc_id = models.CharField(
        _("RFID EPC-ID"),
        max_length=24,
        unique=True,
        blank=True,
        null=True,
        help_text=_("Electronic Product Code ID for RFID tracking")
    )

    # Warehouse tracking fields (populated by RFID scans, not user-entered)
    last_scanned_location = models.ForeignKey(
        "master.Location",
        on_delete=models.SET_NULL,
        related_name="last_scanned_assets",
        verbose_name=_("Last Scanned Location"),
        blank=True,
        null=True,
        help_text=_("Location where this asset was last scanned via RFID (warehouse tracking)"),
    )
    last_scanned_at = models.DateTimeField(
        _("Last Scanned At"),
        blank=True,
        null=True,
        help_text=_("Timestamp of the last RFID scan for this asset (warehouse tracking)"),
    )

    is_deleted = models.BooleanField(_("Deleted"), default=False)

    history = HistoricalRecords(table_name="assets_asset_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_assets",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_assets",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    # slug should match the field name
    SYSTEM_FIELD_DEFINITIONS = [
        {"slug": "asset_tag", "label": "Asset Tag", "is_mandatory": True},
        {"slug": "serial_number", "label": "Serial Number", "is_mandatory": True},
        {"slug": "location", "label": "Location", "is_mandatory": True},
        {"slug": "asset_status", "label": "Asset Status", "is_mandatory": True},
        {"slug": "asset_category", "label": "Asset Category", "is_mandatory": True},
        {"slug": "department", "label": "Department", "is_mandatory": True},
        # RFID warehouse fields — system-populated by RFID scans, never user-entered.
        {"slug": "last_scanned_location", "label": "Last Scanned Location", "is_mandatory": False, "is_readonly": True},
        {"slug": "last_scanned_at", "label": "Last Scanned At", "is_mandatory": False, "is_readonly": True},
    ]

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset")
        verbose_name_plural = _("Assets")
        ordering = ["asset_name"]
        constraints = [
            # Asset ID (asset_tag) + Serial Number combination must be unique within company
            # This allows duplicate asset_tag values as long as serial_number differs
            models.UniqueConstraint(
                fields=['asset_tag', 'serial_number', 'company'],
                condition=models.Q(is_deleted=False),
                name='unique_asset_tag_serial_number_company_not_deleted'
            )
        ]
        indexes = [
            models.Index(fields=["asset_tag"], name="idx_asset_tag"),
            models.Index(fields=["asset_name"], name="idx_asset_name"),
            models.Index(fields=["asset_category"], name="idx_asset_category"),
            models.Index(fields=["asset_status"], name="idx_asset_status"),
            models.Index(fields=["asset_condition"], name="idx_asset_condition"),
            models.Index(fields=["manufacturer"], name="idx_asset_manufacturer"),
            models.Index(fields=["model"], name="idx_asset_model"),
            models.Index(fields=["location"], name="idx_asset_location"),
            models.Index(fields=["department"], name="idx_asset_department"),
            models.Index(fields=["assigned_to"], name="idx_asset_assigned_to"),
            models.Index(fields=["parent_asset"], name="idx_asset_parent"),
            models.Index(fields=["is_deleted"], name="idx_asset_deleted"),
            models.Index(fields=["rfid_epc_id"], name="idx_asset_rfid_epc_id"),
            models.Index(fields=["last_scanned_location"], name="idx_asset_last_scanned_loc"),
        ]

    def __str__(self):
        return f"{self.asset_name} ({self.asset_tag})"

    @property
    def is_mislocated(self) -> bool:
        """
        True when the asset's last RFID scan location differs from its assigned
        location. Unknown (never scanned) assets are not considered mislocated.
        """
        return bool(self.last_scanned_location_id) and self.last_scanned_location_id != self.location_id

    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when an asset is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['asset_tag']
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.assets.serializers import AssetSerializer
        return AssetSerializer
    
    @classmethod
    def get_workflow_field_mappings(cls):
        """
        Return a mapping of model fields to workflow fields for this model.
        This is used to ensure that the correct fields are tracked in workflows.
        System fields hidden in Custom Forms are left out; their slugs are
        fetched once here and shared with the exclusions and nested mappings.
        """
        
        from apps.core.utils.model_mapper import ModelFieldMapper
        hidden_slugs = cls.get_hidden_system_field_slugs()
        mappings = ModelFieldMapper.get_entity_field_mapping(cls, hidden_slugs=hidden_slugs)
        if hasattr(cls, "get_workflow_nested_field_mappings"):
            nested_mappings = cls.get_workflow_nested_field_mappings(hidden_slugs=hidden_slugs)
            mappings.update(nested_mappings)
        return mappings
    
    @classmethod
    def get_workflow_nested_field_mappings(cls, hidden_slugs=None):
        """
        Return a mapping of nested model fields to workflow fields for this model.
        This is used to ensure that the correct nested fields are tracked in workflows.
        Nested fields hidden in Custom Forms (slugs like "purchase_info.invoice_number",
        the same format as the keys built here) are left out.
        """
        from apps.assets.financial_info.models import AssetFinancialInfo
        from apps.assets.purchase_info.models import AssetPurchaseInfo
        from apps.assets.warranties.models import AssetWarranty
        
        NESTED_MAPPING = {
            'purchase_info' : AssetPurchaseInfo,
            'financial_info' : AssetFinancialInfo,
            'warranties[*]' : AssetWarranty,
        }

        if hidden_slugs is None:
            hidden_slugs = cls.get_hidden_system_field_slugs()

        mappings = {}
        for key, nested_model in NESTED_MAPPING.items():
            nested_mappings = nested_model.get_workflow_field_mappings()
            for nested_fn, nested_fv in nested_mappings.items():
                if f"{key}.{nested_fn}" in hidden_slugs:
                    continue
                mappings[f"{key}.{nested_fn}"] = nested_fv

        return mappings

    @classmethod
    def get_workflow_field_exclusions(cls, hidden_slugs=None):
        """
        Return a list of field names to exclude from workflow field mappings
        for this model specifically, in addition to GLOBAL_EXCLUDED_FIELDS.
        Includes the standard fields hidden in Custom Forms (the nested ones
        are dropped in get_workflow_nested_field_mappings()).
        """
        return cls.exclude_hidden_system_fields([], hidden_slugs)

    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.assets.serializers import AssetSerializer
        return AssetSerializer
    
    @classmethod
    def get_bu_nested_mappings(cls):

        from apps.assets.financial_info.models import AssetFinancialInfo
        from apps.assets.purchase_info.models import AssetPurchaseInfo
        from apps.assets.warranties.models import AssetWarranty
        
        return {
            'purchase_info' : AssetPurchaseInfo,
            'financial_info' : AssetFinancialInfo,
            'warranties[*]' : AssetWarranty,
        }

    
    @classmethod
    def get_bu_field_mappings(cls, hidden_slugs=None):
        """
        Return a mapping of model fields to bulk update fields for this model.
        This is used to ensure that the correct fields are tracked in bulk update operations.

        System fields hidden in Custom Forms are left out. ``hidden_slugs`` is
        fetched once here when ``None`` and shared with the exclusions and the
        nested mappings; pass ``set()`` for the mapping with nothing hidden.
        """
        
        from apps.core.utils.model_mapper import BUModelFieldMapper
        if hidden_slugs is None:
            hidden_slugs = cls.get_hidden_system_field_slugs()
        mappings = BUModelFieldMapper.get_entity_field_mapping(cls, hidden_slugs=hidden_slugs)
        if hasattr(cls, "get_bu_nested_field_mappings"):
            nested_mappings = cls.get_bu_nested_field_mappings(hidden_slugs=hidden_slugs)
            mappings.update(nested_mappings)
        return mappings
    
    @classmethod
    def get_bu_nested_field_mappings(cls, hidden_slugs=None):
        """
        Return a mapping of nested model fields to bulk update fields for this model.
        This is used to ensure that the correct nested fields are tracked in bulk update operations.
        Nested fields hidden in Custom Forms (slugs like "purchase_info.invoice_number",
        the same format as the keys built here) are left out.
        """
        from apps.assets.financial_info.models import AssetFinancialInfo
        from apps.assets.purchase_info.models import AssetPurchaseInfo
        from apps.assets.warranties.models import AssetWarranty
        
        NESTED_MAPPING = cls.get_bu_nested_mappings()

        if hidden_slugs is None:
            hidden_slugs = cls.get_hidden_system_field_slugs()

        mappings = {}
        for key, nested_model in NESTED_MAPPING.items():
            nested_mappings = nested_model.get_bu_field_mappings()
            for nested_fn, nested_fv in nested_mappings.items():
                if f"{key}.{nested_fn}" in hidden_slugs:
                    continue
                nested_fv.group = key  # Set group to the parent field name for bulk upload grouping
                mappings[f"{key}.{nested_fn}"] = nested_fv

        return mappings

    @classmethod
    def get_bu_field_exclusions(cls, hidden_slugs=None):
        """
        Return a list of field names to exclude from bulk update field mappings
        for this model specifically, in addition to GLOBAL_BU_EXCLUDED_FIELDS.
        Includes the standard fields hidden in Custom Forms (the nested ones
        are dropped in get_bu_nested_field_mappings()).
        """
        return cls.exclude_hidden_system_fields([
            "assigned_to_email", "is_disposed", "accumulated_depreciation_opening_balance",
            "last_scanned_location", "last_scanned_at",
        ], hidden_slugs)

    @classmethod
    def get_bu_update_field_exclusions(cls) -> list[str]:
        """Fields excluded from the bulk update template (lookup identity + non-patchable fields)."""
        return [
            "asset_tag", "is_disposed", "accumulated_depreciation_opening_balance",
            "last_scanned_location", "last_scanned_at",
        ]

    @classmethod
    def get_nested_system_fields(cls) -> dict:

        from apps.assets.financial_info.models import AssetFinancialInfo
        from apps.assets.purchase_info.models import AssetPurchaseInfo
        from apps.assets.warranties.models import AssetWarranty
        
        NESTED_CLASS_MAPPING = {
            'purchase_info' : AssetPurchaseInfo,
            'financial_info' : AssetFinancialInfo,
            'warranties[*]' : AssetWarranty,
        }

        fields = {}

        for key, nested_model in NESTED_CLASS_MAPPING.items():
            nested_fields = nested_model.get_system_fields()
            for nested_fn, nested_fv in nested_fields.items():
                nested_fv['slug'] = f"{key}.{nested_fn}"
                fields[f"{key}.{nested_fn}"] = nested_fv

        return fields

    def calculate_total_expense(self):
        """
        Calculate the total expense for this asset based on purchase value.
        """
        return self.purchase_value if self.purchase_value else 0

    def get_condition_display(self):
        """
        Get a display string for the asset condition.
        """
        if self.asset_condition:
            return self.asset_condition.name
        return "Unknown"


    def save(self, *args, **kwargs):

        if not self.asset_tag:
            from apps.company.services import generate_asset_id_by_company
            from django.db import IntegrityError
            max_attempts = 10
            for attempt in range(max_attempts):
                self.asset_tag = generate_asset_id_by_company(self)
                try:
                    super().save(*args, **kwargs)
                    return
                except IntegrityError as e:
                    # Only retry for the specific asset_tag constraint violation
                    error_message = str(e).lower()
                    expected_constraints = [
                        'unique_asset_tag_company',
                        'asset_tag'  # Generic fallback for asset_tag related errors
                    ]
                    
                    # Check if this is the expected constraint violation
                    is_asset_tag_constraint = any(
                        constraint in error_message for constraint in expected_constraints
                    )
                    
                    if is_asset_tag_constraint:
                        if attempt == max_attempts - 1:
                            raise IntegrityError(
                                f"Unable to generate unique asset_tag after {max_attempts} attempts. "
                                f"Please try again or set asset_tag manually."
                            ) from e
                        continue
                    else:
                        # Re-raise immediately for unrelated integrity errors
                        raise
        super().save(*args, **kwargs)


class SystemIntegration(models.Model):
    """
    Model for system integrations.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="system_integrations",
    )
    system_name = models.CharField(_("System Name"), max_length=100)
    asset_id_in_system = models.CharField(_("Asset ID in System"), max_length=100)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_system_integrations",
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("System Integration")
        verbose_name_plural = _("System Integrations")
        unique_together = [["asset", "system_name"]]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["system_name"]),
        ]

    def __str__(self):
        return f"{self.asset.asset_name} - {self.system_name}"

