"""
RFID integration and mislocation detection models for floor plans.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from simple_history.models import HistoricalRecords
from django.core.validators import MinValueValidator, MaxValueValidator

from apps.core.models import BaseModel
from apps.core.managers import CompanyManager
from django.utils import timezone

User = get_user_model()

class SeverityType(models.TextChoices):
    """
    Types of Severity.
    """
    LOW = 'low', _('Low')
    MEDIUM = 'medium', _('Medium')
    HIGH = 'high', _('High')
    CRITICAL = 'critical', _('Critical')

class ResolutionMethodType(models.TextChoices):
    """
    Types of Resolution Methods.
    """
    LOCATION_UPDATED = 'location_updated', _('Location Updated')
    ASSET_MOVED = 'asset_moved', _('Asset Moved')
    MANUAL_OVERRIDE = 'manual_override', _('Manual Override')
    FALSE_POSITIVE = 'false_positive', _('False Positive')
    

class AssetMislocationEvent(BaseModel):
    """
    Model for tracking asset mislocation events detected via RFID.
    """

    # Core relationships
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="asset_mislocation_events",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="mislocation_events",
        verbose_name=_("Asset")
    )
    expected_location = models.ForeignKey(
        "master.Location",
        on_delete=models.CASCADE,
        related_name="expected_mislocation_events",
        verbose_name=_("Expected Location")
    )
    detected_location = models.ForeignKey(
        "master.Location",
        on_delete=models.CASCADE,
        related_name="detected_mislocation_events",
        blank=True,
        null=True,
        verbose_name=_("Detected Location")
    )
    rfid_reader = models.ForeignKey(
        "rfid.Reader",
        on_delete=models.SET_NULL,
        related_name="mislocation_events",
        blank=True,
        null=True,
        verbose_name=_("RFID Reader")
    )
    
    # Event details
    detection_timestamp = models.DateTimeField(
        _("Detection Timestamp"),
        help_text=_("When the mislocation was first detected")
    )
    resolved_timestamp = models.DateTimeField(
        _("Resolved Timestamp"),
        blank=True,
        null=True,
        help_text=_("When the mislocation was resolved")
    )
    
    # Resolution information
    resolution_method = models.CharField(
        _("Resolution Method"),
        max_length=50,
        choices=ResolutionMethodType.choices,
        blank=True,
        null=True
    )
    resolution_notes = models.TextField(
        _("Resolution Notes"),
        blank=True,
        null=True
    )
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="resolved_mislocation_events",
        blank=True,
        null=True,
        verbose_name=_("Resolved By")
    )
    
    # Severity and status
    severity_level = models.CharField(
        _("Severity Level"),
        max_length=20,
        choices=SeverityType.choices,
        default='medium'
    )
    is_resolved = models.BooleanField(_("Is Resolved"), default=False)
    
    # History tracking
    history = HistoricalRecords(
        table_name="floor_plans_mislocation_event_history",
        use_base_model_db=True
    )
    
    # Manager
    objects = CompanyManager()
    
    class Meta:
        verbose_name = _("Asset Mislocation Event")
        verbose_name_plural = _("Asset Mislocation Events")
        ordering = ["-detection_timestamp"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["expected_location"]),
            models.Index(fields=["detected_location"]),
            models.Index(fields=["rfid_reader"]),
            models.Index(fields=["detection_timestamp"]),
            models.Index(fields=["is_resolved"]),
            models.Index(fields=["severity_level"]),
            models.Index(fields=["is_resolved", "detection_timestamp"]),
            models.Index(fields=["company"]),
        ]
    
    def __str__(self):
        return f"{self.asset.asset_name} mislocated at {self.detection_timestamp}"
    
    # Remove the property since we now have a direct company field
    
    @property
    def duration_hours(self):
        """Calculate how long the mislocation lasted in hours."""
        if not self.resolved_timestamp:

            end_time = timezone.now()
        else:
            end_time = self.resolved_timestamp
        
        duration = end_time - self.detection_timestamp
        return duration.total_seconds() / 3600
    
    def resolve(self, method, notes=None, resolved_by=None):
        """
        Mark the mislocation event as resolved.
        """
       
        
        self.is_resolved = True
        self.resolved_timestamp = timezone.now()
        self.resolution_method = method
        self.resolution_notes = notes
        self.resolved_by = resolved_by
        self.save(update_fields=[
            'is_resolved', 'resolved_timestamp', 'resolution_method',
            'resolution_notes', 'resolved_by', 'updated_at'
        ])


class MislocationHighlightingRule(BaseModel):
    """
    Model for configuring visual highlighting rules for mislocated assets.
    """
    
    # Core relationships
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="mislocation_highlighting_rules",
        verbose_name=_("Company"),
        null=True,
        blank=True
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
    severity_level = models.CharField(
        _("Severity Level"),
        max_length=20,
        choices=SeverityType.choices
    )
    
    # Visual properties
    highlight_color = models.CharField(
        _("Highlight Color"),
        max_length=7,
        help_text=_("Hex color code for highlighting")
    )
    blink_enabled = models.BooleanField(
        _("Blink Enabled"),
        default=False,
        help_text=_("Enable blinking animation")
    )
    blink_interval_ms = models.PositiveIntegerField(
        _("Blink Interval (ms)"),
        default=1000,
        validators=[MinValueValidator(100), MaxValueValidator(5000)],
        help_text=_("Blinking interval in milliseconds")
    )
    warning_icon = models.CharField(
        _("Warning Icon"),
        max_length=50,
        blank=True,
        null=True,
        help_text=_("Icon to display for warnings")
    )
    
    # Detection rules
    tolerance_minutes = models.PositiveIntegerField(
        _("Tolerance Minutes"),
        default=30,
        validators=[MinValueValidator(1), MaxValueValidator(1440)],
        help_text=_("Grace period before marking as mislocated")
    )
    
    # Status
    
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    # History tracking
    history = HistoricalRecords(
        table_name="floor_plans_highlighting_rule_history",
        use_base_model_db=True
    )
    
    # Manager
    objects = CompanyManager()
    
    class Meta:
        verbose_name = _("Mislocation Highlighting Rule")
        verbose_name_plural = _("Mislocation Highlighting Rules")
        ordering = ["severity_level", "asset_type"]
        indexes = [
            models.Index(fields=["asset_type"]),
            models.Index(fields=["location_type"]),
            models.Index(fields=["severity_level"]),
            
            models.Index(fields=["is_deleted"]),
            models.Index(fields=["company"]),
        ]
    
    def __str__(self):
        criteria = []
        if self.asset_type:
            criteria.append(f"Asset: {self.asset_type}")
        if self.location_type:
            criteria.append(f"Location: {self.location_type}")
        criteria_str = ", ".join(criteria) if criteria else "All"
        return f"{self.get_severity_level_display()} rule for {criteria_str}"
    
    # Remove the property since we now have a direct company field
    
    def applies_to_asset(self, asset):
        """
        Check if this rule applies to the given asset.
        """
        if self.location_type and asset.location:
            if asset.location.location_type != self.location_type:
                return False
        
        return True
