"""
Base floor plan models.
"""

import uuid
import os
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from simple_history.models import HistoricalRecords

from apps.core.models import BaseModel
from apps.core.managers import CompanyManager
from apps.core.storage.mixins import DocumentModelMixin


User = get_user_model()


class FloorPlan(BaseModel):
    """
    Model for floor plans associated with locations.
    """
    
    # Basic Information
    name = models.CharField(_("Name"), max_length=255)
    description = models.TextField(_("Description"), blank=True, null=True)
    # Company relationship for multi-tenancy
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="floor_plans",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )
    # Image Dimensions
    width = models.PositiveIntegerField(_("Width (pixels)"), blank=True, null=True)
    height = models.PositiveIntegerField(_("Height (pixels)"), blank=True, null=True)
    
    # Location Association
    location = models.ForeignKey(
        "master.Location",
        on_delete=models.CASCADE,
        related_name="floor_plans",
        blank=True,
        null=True,
        verbose_name=_("Location")
    )
    
    original_document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        related_name="floor_plans",
        blank=True,
        null=True,
        verbose_name=_("Original Document"),
        help_text=_("Reference to the original uploaded document for this floor plan, if applicable.")
    )

    preview_document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        related_name="floor_plan_previews",
        blank=True,
        null=True,
        verbose_name=_("Preview Document"),
        help_text=_("Reference to the preview document for this floor plan, if applicable.")
    )

    # Preview and Processing
    preview_path = models.CharField(_("Preview Path"), max_length=500, blank=True, null=True)
    
    # Metadata
    metadata = models.JSONField(_("Metadata"), blank=True, null=True, default=dict)
    
    # Status
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    
    # History tracking
    history = HistoricalRecords(
        table_name="floor_plans_floorplan_history",
        use_base_model_db=True
    )
    
    # Manager
    objects = CompanyManager()
    
    class Meta:
        verbose_name = _("Floor Plan")
        verbose_name_plural = _("Floor Plans")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "location"],
                condition=models.Q(is_deleted=False),
                name="unique_floor_plan_name_location_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["location"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["is_deleted"]),
            models.Index(fields=["company"]),
        ]
    
    def __str__(self):
        location_name = self.location.name if self.location else "No Location"
        return f"{self.name} ({location_name})"
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a floor plan is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']
    
    def get_preview_url(self):
        """Get the preview URL for the floor plan."""
        if self.preview_path:
            return f"/api/v1/floor-plans/{self.id}/preview"
        return None
    
    def get_tile_url(self, z, x, y):
        """Get the tile URL for interactive navigation."""
        return f"/api/v1/floor-plans/{self.id}/tiles/{z}/{x}/{y}"
    
    def set_metadata_field(self, field_name: str, value) -> None:
        """
        Safely set or update a field in the metadata JSON.
        
        Args:
            field_name: The metadata field key
            value: The value to set
        """
        if self.metadata is None:
            self.metadata = {}
        
        self.metadata[field_name] = value
        # Trigger JSONField change detection
        self.metadata = dict(self.metadata)
    
    def get_metadata_field(self, field_name: str, default=None):
        """
        Get a specific field from the metadata.
        
        Args:
            field_name: The metadata field key
            default: Default value if not found
        Returns:
            The field value or default
        """
        if not self.metadata:
            return default
        
        return self.metadata.get(field_name, default)
    
    def delete_metadata_field(self, field_name: str) -> bool:
        """
        Delete a specific field from the metadata.
        
        Args:
            field_name: The metadata field key
        Returns:
            bool: True if deleted, False if not found
        """
        if not self.metadata or field_name not in self.metadata:
            return False
        
        del self.metadata[field_name]
        # Trigger JSONField change detection
        self.metadata = dict(self.metadata)
        return True


class FloorPlanTile(models.Model):
    """
    Model for storing floor plan tiles for interactive navigation.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Company relationship for multi-tenancy
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="floor_plan_tiles",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )
    
    floor_plan = models.ForeignKey(
        FloorPlan,
        on_delete=models.CASCADE,
        related_name="tiles",
        verbose_name=_("Floor Plan")
    )
    
    # Tile coordinates
    zoom_level = models.PositiveSmallIntegerField(_("Zoom Level"))
    tile_x = models.PositiveIntegerField(_("Tile X"))
    tile_y = models.PositiveIntegerField(_("Tile Y"))
    
    # Tile file information
    tile_document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        related_name="floor_plan_tiles",
        blank=True,
        null=True,
        verbose_name=_("Tile Document"),
        help_text=_("Reference to the document storing this tile.")
    )

    tile_path = models.CharField(_("Tile Path"), max_length=500, null=True, blank=True)
    tile_size = models.PositiveIntegerField(_("Tile Size (bytes)"), null=True)
    
    # Status
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    
    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    
    # Manager
    objects = CompanyManager()
    
    class Meta:
        verbose_name = _("Floor Plan Tile")
        verbose_name_plural = _("Floor Plan Tiles")
        unique_together = [["floor_plan", "zoom_level", "tile_x", "tile_y"]]
        indexes = [
            models.Index(fields=["floor_plan", "zoom_level"]),
            models.Index(fields=["floor_plan", "zoom_level", "tile_x", "tile_y"]),
            models.Index(fields=["company"]),
            models.Index(fields=["is_deleted"]),
        ]
    
    def __str__(self):
        return f"Tile {self.zoom_level}/{self.tile_x}/{self.tile_y} for {self.floor_plan.name}"