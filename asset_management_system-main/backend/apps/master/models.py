"""
Models for the master app.
"""
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from simple_history.models import HistoricalRecords
from rest_framework.exceptions import ValidationError
from mptt.models import MPTTModel, TreeForeignKey
from apps.core.managers import CompanyManager, CompanyTreeManager
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin, SystemFieldMixin


User = get_user_model()

class Country(models.Model):
    """
    Model for countries.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=100)
    code = models.CharField(_("Country Code"), max_length=3, unique=True)
    is_active = models.BooleanField(_("Active"), default=True)
    history = HistoricalRecords(table_name="master_country_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_countries",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_countries",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Country")
        verbose_name_plural = _("Countries")
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["code"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return str(self.name)
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a country is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.master.serializers import CountrySerializer
        return CountrySerializer
    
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


class State(models.Model):
    """
    Model for states/provinces.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=100)
    code = models.CharField(_("State Code"), max_length=10)
    country = models.ForeignKey(
        Country,
        on_delete=models.CASCADE,
        related_name="states",
        verbose_name=_("Country"),
    )
    is_active = models.BooleanField(_("Active"), default=True)
    history = HistoricalRecords(table_name="master_state_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_states",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_states",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("State")
        verbose_name_plural = _("States")
        ordering = ["country", "name"]
        unique_together = [["code", "country"]]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["code"]),
            models.Index(fields=["country"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return str(f"{self.name}, {self.country.name}")
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a state is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']


class Site(SystemFieldMixin, models.Model):
    """
    Model for site locations (static location information).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=100)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="sites",
        verbose_name=_("Company"),
        blank=True,
        null=True,
    )
    address_line1 = models.CharField(_("Address Line 1"), max_length=255)
    address_line2 = models.CharField(
        _("Address Line 2"), max_length=255, blank=True, null=True
    )
    city = models.CharField(_("City"), max_length=100)
    zip_code = models.CharField(_("ZIP/Postal Code"), max_length=20)
    country = models.ForeignKey(
        Country,
        on_delete=models.PROTECT,
        related_name="sites",
        verbose_name=_("Country"),
    )
    state = models.ForeignKey(
        State,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sites",
        verbose_name=_("State"),
    )
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    history = HistoricalRecords(table_name="master_site_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_sites",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_sites",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Site")
        verbose_name_plural = _("Sites")
        ordering = ["name", "company"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "company"],
                condition=models.Q(is_deleted=False),
                name="unique_site_name_company_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["company"]),
            models.Index(fields=["country"]),
            models.Index(fields=["state"]),
            models.Index(fields=["city"]),
            models.Index(fields=["is_deleted"]),
        ]

    def __str__(self):
        return str(f"{self.name}")
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a site is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.master.serializers import SiteSerializer
        return SiteSerializer
    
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
        from apps.master.serializers import SiteSerializer
        return SiteSerializer
    
    @classmethod
    def get_bu_field_mappings(cls):
        """
        Return a mapping of model fields to bulk update fields for this model.
        This is used to ensure that the correct fields are tracked in bulk update operations.
        """
        
        from apps.core.utils.model_mapper import BUModelFieldMapper, BulkFieldConfig, BUFieldType
        mappings = BUModelFieldMapper.get_entity_field_mapping(cls)

        # Override the state field mapping to include the dependency on country
        mappings.update({
            'state': BulkFieldConfig(
                field_name='state',
                field_type=BUFieldType.DROPDOWN,
                dropdown_source='state',
                field_source='name',
                depends_on=['country'],
                depends_on_source=['country__name'],
            )
        })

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

    def clean(self):
        """
        Validate that the selected state belongs to the selected country
        """
        super().clean()
        if self.state and self.country:
            if self.state.country_id != self.country.id:
                raise ValidationError({
                    'state': f'The selected state "{self.state.name}" does not belong to the selected country "{self.country.name}".'
                })
    
    def save(self, *args, **kwargs):
        """Override save to run full_clean validation"""
        self.full_clean()
        super().save(*args, **kwargs)


class LocationType(models.TextChoices):
    BUILDING  = "BUILDING", "Building"
    BLOCK = "BLOCK", "Block / Wing / Tower"
    FLOOR = "FLOOR", "Floor / Level"
    ZONE = "ZONE", "Zone / Area"
    ROOM = "ROOM", "Room"
    SUB_LOCATION = "SUB_LOCATION", "Sub-location / Position / Point"

    @classmethod
    def get_ascendents(cls, location_type):
        """
        Get the list of allowed ascendent location types for a given location type.
        """

        if not location_type:
            return []

        if location_type == cls.BUILDING:
            return []
        elif location_type == cls.BLOCK:
            return [cls.BUILDING]
        elif location_type == cls.FLOOR:
            return [cls.BUILDING, cls.BLOCK]
        elif location_type == cls.ZONE:
            return [cls.BUILDING, cls.BLOCK, cls.FLOOR]
        elif location_type == cls.ROOM:
            return [cls.BUILDING, cls.BLOCK, cls.FLOOR, cls.ZONE]
        elif location_type == cls.SUB_LOCATION:
            return [cls.BUILDING, cls.BLOCK, cls.FLOOR, cls.ZONE, cls.ROOM]
        else:
            return []

class Location(CustomFieldSchemaMixin, CustomFieldModelMixin, MPTTModel):
    SYSTEM_FIELD_DEFINITIONS = [
        {"slug": "site", "label": "Site", "is_mandatory": True},
        {"slug": "location_type", "label": "Location Type", "is_mandatory": True},
        {"slug": "parent_location", "label": "Parent Location", "is_mandatory": True},
    ]
    SYSTEM_FIELD_EXCLUSIONS = []

    # Defines allowed parent type for each location type
    LOCATION_PARENT_TYPE_MAP = {
        LocationType.BUILDING: None,            # Parent is Site
        LocationType.BLOCK: LocationType.BUILDING,
        LocationType.FLOOR: LocationType.BLOCK,
        LocationType.ZONE: LocationType.FLOOR,
        LocationType.ROOM: LocationType.ZONE,
        LocationType.SUB_LOCATION: LocationType.ROOM,
    }

    LOCATION_TYPE_ORDER = [
        LocationType.BUILDING,
        LocationType.BLOCK,
        LocationType.FLOOR,
        LocationType.ZONE,
        LocationType.ROOM,
        LocationType.SUB_LOCATION,
    ]


    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=100)

    site = models.ForeignKey(
        "Site",
        on_delete=models.CASCADE,
        related_name="locations",
        verbose_name=_("Site"),
        blank=True,
        null=True,
    )

    location_type = models.CharField(
        _("Location Type"),
        max_length=30,
        choices=LocationType.choices,
        null=True,
        blank=True,
    )

    description = models.TextField(_("Description"), blank=True, null=True)

    parent_location = TreeForeignKey(
        "self",
        on_delete=models.SET_NULL,
        related_name="child_locations",
        verbose_name=_("Parent Location"),
        blank=True,
        null=True,
    )

    location_hierarchy = models.TextField(
        _("Location Hierarchy"),
        blank=True,
        null=True,
        help_text=_("Stores the full hierarchical path of the location"),
    )

    address = models.TextField(_("Address"), blank=True, null=True)

    latitude = models.DecimalField(
        _("Latitude"), max_digits=15, decimal_places=6, blank=True, null=True
    )

    longitude = models.DecimalField(
        _("Longitude"), max_digits=15, decimal_places=6, blank=True, null=True
    )

    is_deleted = models.BooleanField(_("Deleted"), default=False)

    history = HistoricalRecords(
        table_name="master_location_changehistory",
        use_base_model_db=True,
        excluded_fields=["tree_id", "lft", "rght", "level"]
    )

    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_locations",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )

    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_locations",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyTreeManager()

    # ========================================================================
    # MPTT CONFIGURATION (MPTT-SPECIFIC SETTINGS ONLY)
    # ========================================================================
    class MPTTMeta:
        parent_attr = 'parent_location'
        order_insertion_by = ['site', 'name']

    # ========================================================================
    # DJANGO MODEL CONFIGURATION (NORMAL META SETTINGS)
    # ========================================================================
    class Meta:
        verbose_name = _("Location")
        verbose_name_plural = _("Locations")
        ordering = ["site", "name"]

        constraints = [
            models.UniqueConstraint(
                fields=["name", "site", "parent_location"],
                condition=models.Q(is_deleted=False),
                name="unique_location_name_site_parent_not_deleted",
            )
        ]

        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["site"]),
            models.Index(fields=["location_type"]),
            models.Index(fields=["parent_location"]),
            models.Index(fields=["is_deleted"]),
            models.Index(fields=["location_hierarchy"], name="idx_location_hierarchy"),
        ]

    def __str__(self):
        return f"{self.name} ({self.location_type}, {self.site})"
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a location is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']
    
    @classmethod
    def get_workflow_serializer_class(cls):
        """
        Return the serializer class to be used for workflow operations on this model.
        """
        from apps.master.serializers import LocationSerializer
        return LocationSerializer
    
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
        from apps.master.serializers import LocationSerializer
        return LocationSerializer
    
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
        return cls.exclude_hidden_system_fields(["location_hierarchy", "address"], hidden_slugs)

    @classmethod
    def get_bu_update_field_exclusions(cls) -> list[str]:
        """Fields excluded from the bulk update template (non-patchable fields)."""
        return []

    # =========================
    # AUTO HIERARCHY (SAFE SAVE)
    # =========================
    def save(self, *args, **kwargs):
        if self.parent_location:
            self.location_hierarchy = (
                f"{self.parent_location.location_hierarchy} > {self.name}"
            )
        else:
            self.location_hierarchy = self.name

        super().save(*args, **kwargs)


class Model(SystemFieldMixin, models.Model):
    """
    Model for equipment models.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=255)
    code = models.CharField(_("Code"), max_length=50, blank=True, null=True)
    description = models.TextField(_("Description"), blank=True, null=True)
    manufacturer = models.ForeignKey(
        "manufacturers.Manufacturer",
        on_delete=models.CASCADE,
        related_name="models",
        verbose_name=_("Manufacturer"),
    )
    specifications = models.JSONField(_("Specifications"), blank=True, null=True)
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    history = HistoricalRecords(table_name="master_model_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_models",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_models",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Model")
        verbose_name_plural = _("Models")
        ordering = ["manufacturer__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "manufacturer"],
                condition=models.Q(is_deleted=False),
                name="unique_model_name_manufacturer_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["manufacturer"]),
            models.Index(fields=["is_deleted"]),
        ]

    def __str__(self):
        return str(f"{self.name} ({self.manufacturer.name})")
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a model is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']

    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.master.serializers import ModelSerializer
        return ModelSerializer
    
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


class AssetStatus(SystemFieldMixin, models.Model):
    """
    Model for asset statuses.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"), blank=True, null=True)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="asset_statuses",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    include_in_utilization = models.BooleanField(
        _("Include in Utilization Metric"),
        default=False,
        help_text=_("If enabled, assets with this status will be considered as utilized in utilization reports")
    )
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    history = HistoricalRecords(table_name="master_assetstatus_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_asset_statuses",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_asset_statuses",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Status")
        verbose_name_plural = _("Asset Statuses")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "company"],
                condition=models.Q(is_deleted=False),
                name="unique_asset_status_name_company_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["company"]),
            models.Index(fields=["is_deleted"]),
        ]

    def __str__(self):
        return str(self.name)
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when an asset status is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']

    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.master.serializers import AssetStatusSerializer
        return AssetStatusSerializer
    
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


class AssetCondition(SystemFieldMixin, models.Model):
    """
    Model for asset conditions.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"), blank=True, null=True)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="asset_conditions",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    history = HistoricalRecords(table_name="master_assetcondition_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_asset_conditions",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_asset_conditions",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Asset Condition")
        verbose_name_plural = _("Asset Conditions")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "company"],
                condition=models.Q(is_deleted=False),
                name="unique_asset_condition_name_company_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["company"]),
            models.Index(fields=["is_deleted"]),
        ]

    def __str__(self):
        return str(self.name)
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when an asset condition is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']

    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.master.serializers import AssetConditionSerializer
        return AssetConditionSerializer
    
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


class ActivityType(models.Model):
    """
    Model for activity types used in scheduling.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="activity_types",
        verbose_name=_("Company"),
        blank=True,
        null=True,
    )
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"), blank=True, null=True)
    payment_required = models.BooleanField(_("Payment Required"), default=False)
    checklist_required = models.BooleanField(_("Checklist Required"), default=False)
    file_upload_required = models.BooleanField(_("File Upload Required"), default=False)
    # DEPRECATED: no longer used for schedule masters (superseded by is_deleted).
    # Left in place to avoid an out-of-band migration; drop this field (and the
    # matching index below) in the next schedule app migration cleanup.
    is_active = models.BooleanField(_("Active"), default=True)
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    history = HistoricalRecords(table_name="master_activitytype_changehistory", use_base_model_db=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_activity_types",
        verbose_name=_("Created By"),
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_activity_types",
        verbose_name=_("Updated By"),
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Activity Type")
        verbose_name_plural = _("Activity Types")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "company"],
                condition=models.Q(is_deleted=False),
                name="unique_activity_type_name_company_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["company"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["is_deleted"]),
        ]

    def __str__(self):
        return str(f"{self.name}")
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when an activity type is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']