import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from simple_history.models import HistoricalRecords
from apps.core.managers import CompanyTreeManager
from django.core.exceptions import ValidationError
from mptt.models import MPTTModel, TreeForeignKey
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin

User = get_user_model()

class AssetCategory(CustomFieldSchemaMixin, CustomFieldModelMixin, MPTTModel):
    """
    Model for asset categories.
    """
    SYSTEM_FIELD_DEFINITIONS = [
        {"slug": "parent_category", "label": "Parent Category", "is_mandatory": True},
        {"slug": "default_useful_life_years", "label": "Default Useful Life (Years)", "is_mandatory": True},
        {"slug": "default_residual_value_percentage", "label": "Default Residual Value (%)", "is_mandatory": True},
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="asset_categories",
        verbose_name=_("Company"),
        blank=True,
        null=True,
    )
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"), blank=True, null=True)
    parent_category = TreeForeignKey(
        "self",
        on_delete=models.SET_NULL,
        related_name="child_categories",
        verbose_name=_("Parent Category"),
        blank=True,
        null=True,
    )

    category_hierarchy = models.TextField(
        _("Category Hierarchy"),
        blank=True,
        null=True,
        help_text=_("Stores the full hierarchical path of the category"),
    )
    is_deleted = models.BooleanField(_("Deleted"), default=False)

    # Default depreciation parameters for assets in this category
    default_depreciation_rate = models.DecimalField(
        _("Default Depreciation Rate (%)"),
        default=0.0,
        max_digits=5,
        decimal_places=2,
        help_text=_("Default annual depreciation rate for assets in this category")
    )
    default_useful_life_years = models.IntegerField(
        _("Default Useful Life (Years)"),
        blank=True,
        null=True,
        help_text=_("Default useful life in years for assets in this category")
    )
    default_residual_value_percentage = models.DecimalField(
        _("Default Residual Value (%)"),
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
        help_text=_("Default residual value as percentage of purchase price")
    )

    history = HistoricalRecords(
        table_name="categories_assetcategory_changehistory", 
        use_base_model_db=True,
        excluded_fields=["tree_id", "lft", "rght", "level"]
        )

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_categories",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_categories",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyTreeManager()

    # ========================================================================
    # MPTT CONFIGURATION (MPTT-SPECIFIC SETTINGS ONLY)
    # ========================================================================
    class MPTTMeta:
        parent_attr = "parent_category"
        order_insertion_by = ["name"]

    # ========================================================================
    # DJANGO MODEL CONFIGURATION (NORMAL META SETTINGS)
    # ========================================================================
    class Meta:
        verbose_name = _("Asset Category")
        verbose_name_plural = _("Asset Categories")
        ordering = ["company", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "company"],
                condition=models.Q(is_deleted=False),
                name="unique_asset_category_name_company_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["name", "is_deleted"], name="idx_asset_cat_name_not_deleted"),
            models.Index(fields=["company", "is_deleted"], name="idx_asset_cat_com_not_deleted"),
            models.Index(fields=["parent_category", "is_deleted"], name="idx_asset_cat_par_not_deleted"),
            models.Index(fields=["is_deleted"]),
            models.Index(fields=["name", "company", "is_deleted"], name="idx_asset_cat_company_name"),
        ]

    def __str__(self):
        return str(self.name)
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a category is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']

    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.assets.categories.serializers import AssetCategorySerializer
        return AssetCategorySerializer
    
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
    def get_workflow_field_exclusions(cls, hidden_slugs=None):
        """
        Return a list of field names to exclude from workflow field mappings
        for this model specifically, in addition to GLOBAL_EXCLUDED_FIELDS.
        Includes the standard fields hidden in Custom Forms.
        """
        return cls.exclude_hidden_system_fields([], hidden_slugs)
    
    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.assets.categories.serializers import AssetCategorySerializer
        return AssetCategorySerializer
    
    @classmethod
    def get_bu_field_mappings(cls, hidden_slugs=None):
        """
        Return a mapping of model fields to bulk update fields for this model.
        This is used to ensure that the correct fields are tracked in bulk update operations.
        System fields hidden in Custom Forms are left out (``hidden_slugs``:
        fetched when ``None``; pass ``set()`` for the mapping with nothing hidden).
        """
        
        from apps.core.utils.model_mapper import BUModelFieldMapper
        mappings = BUModelFieldMapper.get_entity_field_mapping(cls, hidden_slugs=hidden_slugs)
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
    def get_bu_field_exclusions(cls, hidden_slugs=None):
        """
        Return a list of field names to exclude from bulk update field mappings
        for this model specifically, in addition to GLOBAL_BU_EXCLUDED_FIELDS.
        Includes the standard fields hidden in Custom Forms.
        """
        return cls.exclude_hidden_system_fields(["category_hierarchy"], hidden_slugs)

    @classmethod
    def get_bu_update_field_exclusions(cls) -> list[str]:
        """Fields excluded from the bulk update template (non-patchable fields)."""
        return []

    def save(self, *args, **kwargs):       
        missing = []
        # default_depreciation_rate: consider None as missing
        # if getattr(self, "default_depreciation_rate", None) is None:
        #     missing.append("default_depreciation_rate")

        if self.parent_category:
            self.category_hierarchy = (
                f"{self.parent_category.category_hierarchy} > {self.name}"
            )
        else:
            self.category_hierarchy = self.name

        # default_useful_life_years: consider None as missing
        if getattr(self, "default_useful_life_years", None) is None:
            missing.append("default_useful_life_years")

        if missing:
            raise ValidationError(f"Cannot save AssetCategory - missing required fields: {', '.join(missing)}")

        super().save(*args, **kwargs)
