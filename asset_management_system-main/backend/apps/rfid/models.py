"""
Models for the RFID app.
"""
import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from simple_history.models import HistoricalRecords

from apps.core.models import BaseModel
from apps.core.managers import CompanyManager
from apps.core.company_context import get_current_company_id
from django.contrib.contenttypes.fields import GenericForeignKey

User = get_user_model()


from django.db.models import TextChoices, IntegerChoices

class ReaderType(TextChoices):
    ENTRY = "entry", "Entry"
    EXIT = "exit", "Exit"
    WAREHOUSE = "warehouse", "Warehouse"
    HANDHELD = "handheld", "Handheld"
    OTHER = "other", "Other"

class MovementTracking(TextChoices):
    ASSET = 'asset' , _("Asset Tracking")
    VEHICLE = 'vehicle' , _("Vehicle Tracking")

class MovementStatus(TextChoices):
    """
    What step a MovementSession represents, and whether it came from an
    actual RFID scan or was manually force-closed in its place.
    """
    CHECKIN = 'checkin', _("Check-in")
    CHECKOUT = 'checkout', _("Check-out")
    FORCE_CHECKIN = 'force_checkin', _("Force Check-in")
    FORCE_CHECKOUT = 'force_checkout', _("Force Check-out")

# For now, it is not required, in future if we required then consider creating Integer Choices so DB size will be smaller and also we can use it in queries as well.
# class TransactionStatus(TextChoices):
#     PENDING = "pending", "Pending"
#     QUEUED = "queued", "Queued"
#     PROCESSING = "processing", "Processing"
#     COMPLETED = "completed", "Completed"
#     FAILED = "failed", "Failed"
#     NOT_FOUND = "not_found", "Not Found"


class Reader(models.Model):
    """
    Model for RFID readers.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Reader Name"), max_length=100, unique=True)
    description = models.TextField(_("Description"), blank=True, null=True)
    device_id = models.CharField(_("Device ID"), max_length=100, unique=True)
    
    # Scan configuration
    scan_interval = models.PositiveIntegerField(_("Scan Interval (seconds)"), default=5)
    debounce_time = models.PositiveIntegerField(_("Debounce Time (seconds)"), default=2)
    threshold_time = models.PositiveIntegerField(_("Threshold Time (seconds)"), default=10)
    
    # config
    config = models.JSONField(
        _("Configuration"),
        default=dict,
        blank=True,
        help_text=_("Additional configuration for the reader in JSON format")
    )
    
    # Location and type
    location = models.ForeignKey(
        'master.Location',
        on_delete=models.SET_NULL,
        null=True,
        related_name='readers',
        verbose_name=_('Location')
    )
    reader_type = models.CharField(
        _('Reader Type'),
        max_length=20,
        choices=ReaderType.choices,
        default=ReaderType.OTHER
    )

    # Floor plan integration fields
    floor_plan = models.ForeignKey(
        'floor_plans.FloorPlan',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rfid_readers',
        verbose_name=_('Floor Plan'),
        help_text=_('Floor plan where this reader is located')
    )
    detection_zone_polygon = models.JSONField(
        _("Detection Zone Polygon"),
        blank=True,
        null=True,
        help_text=_("Polygon defining the detection zone on the floor plan")
    )
    location_mapping = models.ForeignKey(
        'master.Location',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mapped_readers',
        verbose_name=_('Location Mapping'),
        help_text=_('Location that this reader maps to for asset tracking')
    )

    # Status
    last_seen = models.DateTimeField(
        _("Last Seen"),
        null=True,
        )

    is_deleted = models.BooleanField(_("Deleted"), default=False)
    
    # Company association
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="readers",
        verbose_name=_("Company"),
    )
    
    # Audit fields
    history = HistoricalRecords(table_name="rfid_reader_changehistory", use_base_model_db=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_readers",
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_readers",
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        verbose_name = _("RFID Reader")
        verbose_name_plural = _("RFID Readers")
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["device_id"]),
            models.Index(fields=["reader_type"]),
            models.Index(fields=["location"]),
            models.Index(fields=["is_deleted"]),
            models.Index(fields=["company"]),
        ]

    def __str__(self):
        return self.name

    @property
    def mqtt_config(self):
        """
        Build the read-only MQTT configuration for this reader.

        client_id/username/password all come from config["mqtt"] - whatever
        ReaderMqttCredentialService last provisioned on the broker (blank
        until then - see apps.rfid.services.reader_mqtt_credential_service).
        Stored in the existing `config` JSONField rather than dedicated
        columns, in cleartext (not encrypted): unlike a login password, this
        has to be readable back to hand to the reader/operator, and there's
        no encryption-at-rest wired up for it. Note username != client_id
        here (each is randomly generated independently - see base.py's
        generate_reader_username()/generate_reader_client_id()); client_id
        falls back to the old tenant_device placeholder shape only when no
        credential has been provisioned yet.

        hostname is settings.MQTT_PUBLIC_HOST, not MQTT_HOST: this is the
        address a physical reader should connect to, which can differ from
        the address this backend's own admin connection uses (e.g. an
        internal docker-network hostname vs. a public one) - see settings/
        base.py's comment for the full reasoning.
        """
        tenant_uuid = get_current_company_id() or 'unknown_tenant'
        # Short topic shape (ams/t/{tenant}/r/{device_id}): the previous
        # ams/rfid/tenants/{tenant}/readers/{reader_id} shape's full-UUID
        # tenant segment plus "tenants"/"readers" blew past some reader
        # firmware's topic-length limit (observed silent truncation around
        # 64 chars).
        device_id = self.device_id or 'pending'
        publish_topic = f"ams/t/{tenant_uuid}/r/{device_id}"

        mqtt_creds = (self.config or {}).get("mqtt") or {}
        username = mqtt_creds.get("username", "")
        password = mqtt_creds.get("password", "")
        client_id = mqtt_creds.get("client_id") or f"{tenant_uuid}_{device_id}".replace('-', '')

        return {
            "hostname": settings.MQTT_PUBLIC_HOST,
            "port": settings.MQTT_PORT,
            "client_id": client_id,
            "username": username,
            "password": password,
            "publish_topic": publish_topic,
            "subscription_topic": f"{publish_topic}/ry",
            "keep_alive": 30,
        }
    
    def has_active_tracking(self):
        """Check if the reader is associated with any active asset tracking."""
        # TODO(rfid-cleanup): this placeholder queried the now-removed AssetScan model and has
        # no callers anywhere in the codebase. Re-implement against `MovementSession`
        # (apps.rfid.models) if reader-level tracking-status lookups are needed.
        return self.movement_sessions.exists()

    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionally hash when a reader is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name', 'device_id']

    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.rfid.serializers import ReaderSerializer
        return ReaderSerializer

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
    def get_bu_field_exclusions(cls):
        """
        Return a list of field names to exclude from bulk update field mappings
        for this model specifically, in addition to GLOBAL_BU_EXCLUDED_FIELDS.
        """
        # threshold_time / floor_plan / location_mapping / last_seen are floor-plan
        # integration + runtime state, not part of the bulk-uploadable field set.
        return ['threshold_time', 'floor_plan', 'location_mapping', 'last_seen']

    @classmethod
    def get_bu_update_field_exclusions(cls) -> list[str]:
        """Fields excluded from the bulk update template (non-patchable fields)."""
        return []


class Vehicle(models.Model):
    """
    Model for vehicles that can be tracked with RFID tags.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Vehicle Name"), max_length=100)
    registration_number = models.CharField(_("Registration Number"), max_length=50, unique=True)
    manufacturer = models.ForeignKey(
        "manufacturers.Manufacturer",
        on_delete=models.SET_NULL,
        related_name="vehicles",
        verbose_name=_("Manufacturer"),
        null=True,
        blank=True
    )
    model = models.ForeignKey(
        "master.Model",
        on_delete=models.SET_NULL,
        related_name="vehicles",
        verbose_name=_("Model"),
        null=True,
        blank=True
    )
    description = models.TextField(_("Description"), blank=True, null=True)
    epc_id = models.CharField(
        _("EPC ID"),
        null=True,
        blank=True,
        help_text=_("Electronic Product Code ID for RFID tracking")
    )

    # Status
    is_deleted = models.BooleanField(_("Deleted"), default=False)

    # Company association
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="vehicles",
        verbose_name=_("Company"),
    )
    
    # Audit fields
    history = HistoricalRecords(table_name="rfid_vehicle_changehistory", use_base_model_db=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_vehicles",
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_vehicles",
        blank=True,
        null=True,
    )
    
    objects = CompanyManager()
    
    class Meta:
        verbose_name = _("Vehicle")
        verbose_name_plural = _("Vehicles")
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["registration_number"]),
            models.Index(fields=["manufacturer"]),
            models.Index(fields=["model"]),
            models.Index(fields=["epc_id"]),
            models.Index(fields=["is_deleted"]),
            models.Index(fields=["company"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.registration_number})"

    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionally hash when a vehicle is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['registration_number', 'epc_id']

    @classmethod
    def get_bu_serializer_class(cls):
        """
        Return the serializer class to be used for bulk update operations on this model.
        """
        from apps.rfid.serializers import VehicleSerializer
        return VehicleSerializer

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


class RFIDTransaction(models.Model):
    """
    Model to store RFID transaction data from middleware.
    This model stores data from both raw and transfer API endpoints.
    The data format is an array of objects with the following fields.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    epc_id = models.CharField(_("EPC ID"), max_length=30, null=True, blank=True)
    reader = models.ForeignKey(
        'Reader',
        on_delete=models.SET_NULL,
        null=True,
        related_name='rfid_transactions',
        verbose_name=_('Reader')
    )
    
    # Processing fields
    last_processed_at = models.DateTimeField(_("Last Processed At"), null=True, blank=True)
    
    # Audit fields
    scanned_at = models.DateTimeField(_("Scanned At"), auto_now_add=True, null=True, blank=True)
    
    objects = CompanyManager()

    class Meta:
        verbose_name = _("RFID Transaction")
        verbose_name_plural = _("RFID Transactions")
        ordering = ["-scanned_at"]
    
    def __str__(self):
        return f"{self.epc_id} - {self.scanned_at}"


class MovementSession(models.Model):
    """
    "This transfer / activity / disposal has an open (or closed) movement."
    Replaces the duplicated checkout/checkin state that used to live
    directly on AssetTransferRequest, and the parallel transfer_request /
    activity FKs on AssetMovement + VehicleMovement.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entity_type = models.ForeignKey(
        "contenttypes.ContentType",
        on_delete=models.SET_NULL,
        null=True,
        related_name="+",
        help_text=_("Type of entity being tracked")
    )
    entity_id = models.UUIDField(
        _("Entity ID"),
        null=True,
        help_text=_("ID of the entity being tracked (e.g., Asset Transfer ID)")
    )

    entity_object = GenericForeignKey("entity_type", "entity_id")

    # denormalized identity + geography — this is what location matching
    # and "does this asset have an open session" actually query against.
    # Deliberately duplicated off the GFK target so these stay real,
    # indexable, joinable columns.
    asset = models.ForeignKey(
        "assets.Asset", 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name="movement_sessions",
    )

    vehicle = models.ForeignKey(
        Vehicle, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name="movement_sessions",
    )

    movement_type = models.CharField(
        _("Movement Type"),
        max_length=20,
        choices=MovementTracking.choices,
        null=True,
        blank=True
    )
    
    reader = models.ForeignKey(
        Reader, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name="movement_sessions",
    )

    is_authorized = models.BooleanField(default=False, db_index=True)

    # Add RFID Transaction foreignkey here
    transaction = models.ForeignKey(
        RFIDTransaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="movement_sessions",
    )

    movement_status = models.CharField(
        _("Movement Status"),
        max_length=20,
        choices=MovementStatus.choices,
        null=True,
        blank=True,
        help_text=_("Checkin/checkout step this session represents, or its force-closed variant")
    )

    force_closed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="force_closed_movement_sessions",
        verbose_name=_("Force Closed By"),
        help_text=_("User who manually force-closed this step when no RFID scan came through")
    )

    force_closure_comments = models.TextField(
        _("Force Closure Comments"),
        null=True,
        blank=True,
        help_text=_("Reason given for force-closing this step")
    )

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    scanned_at = models.DateTimeField(_("Scanned At"), null=True, blank=True)    

    company = models.ForeignKey(
        "company.Company", 
        on_delete=models.CASCADE, 
        related_name="movement_sessions",
        null=True,
        blank=True
    )
    
    objects = CompanyManager()

    class Meta:
        verbose_name = _("Movement Session")
        verbose_name_plural = _("Movement Sessions")
        ordering = ["-created_at"]
        indexes = [
            # TODO(rfid-cleanup): this Meta was copy-pasted from the commented-out
            # LiveTransferDetails scaffold this model replaced and referenced two fields
            # (epc_id, movement_id) that don't exist here, which Django's system checks reject
            # (E012). Indexed on the fields this model actually has instead.
            models.Index(fields=["entity_type", "entity_id"]),
            models.Index(fields=["movement_type"]),
            models.Index(fields=["movement_status"]),
            models.Index(fields=["asset"]),
            models.Index(fields=["vehicle"]),
        ]
    
    def __str__(self):
        return f"{self.entity_type} : {self.entity_id} - {self.movement_type}"


class RFIDDetectionRule(BaseModel):
    """
    Model for configuring RFID detection rules for mislocation detection.
    """

    # Rule identification
    name = models.CharField(
        _("Rule Name"),
        max_length=255,
        help_text=_("Descriptive name for the detection rule")
    )
    description = models.TextField(
        _("Description"),
        blank=True,
        null=True,
        help_text=_("Detailed description of the rule")
    )

    # Rule criteria
    asset_type = models.CharField(
        _("Asset Type"),
        max_length=100,
        blank=True,
        null=True,
        help_text=_("Asset type to apply rule to (blank for all)")
    )
    location_type = models.CharField(
        _("Location Type"),
        max_length=100,
        blank=True,
        null=True,
        help_text=_("Location type to apply rule to (blank for all)")
    )

    # Detection parameters
    tolerance_zone_meters = models.DecimalField(
        _("Tolerance Zone (meters)"),
        max_digits=5,
        decimal_places=2,
        default=5.0,
        validators=[MinValueValidator(0.1), MaxValueValidator(100.0)],
        help_text=_("Acceptable distance from expected location")
    )
    detection_threshold_seconds = models.PositiveIntegerField(
        _("Detection Threshold (seconds)"),
        default=30,
        validators=[MinValueValidator(1), MaxValueValidator(3600)],
        help_text=_("Minimum time asset must be detected before triggering")
    )
    grace_period_minutes = models.PositiveIntegerField(
        _("Grace Period (minutes)"),
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(1440)],
        help_text=_("Grace period before marking as mislocated")
    )

    # Status
    is_active = models.BooleanField(_("Active"), default=True)

    # History tracking
    history = HistoricalRecords(
        table_name="rfid_detection_rule_history",
        use_base_model_db=True
    )

    # Manager
    objects = CompanyManager()

    class Meta:
        verbose_name = _("RFID Detection Rule")
        verbose_name_plural = _("RFID Detection Rules")
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["asset_type"]),
            models.Index(fields=["location_type"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return self.name

    @property
    def company(self):
        """Get the company from the created_by user."""
        return getattr(self.created_by, 'company', None) if self.created_by else None

    def applies_to_asset(self, asset):
        """
        Check if this rule applies to the given asset.
        """
        if self.location_type and asset.location:
            if asset.location.location_type != self.location_type:
                return False

        return True

