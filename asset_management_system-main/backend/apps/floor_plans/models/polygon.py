"""
Floor Plan Polygon models for sub-location management.
"""

import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from simple_history.models import HistoricalRecords
from django.core.validators import MinValueValidator, MaxValueValidator

from apps.core.models import BaseModel
from apps.core.managers import CompanyManager

User = get_user_model()


class FloorPlanPolygon(BaseModel):
    """
    Model for storing polygon definitions that mark sub-locations on floor plans.
    """
    
    # Relationships
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="floor_plan_polygons",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )
    floor_plan = models.ForeignKey(
        "floor_plans.FloorPlan",
        on_delete=models.CASCADE,
        related_name="polygons",
        verbose_name=_("Floor Plan")
    )
    sub_location = models.ForeignKey(
        "master.Location",
        on_delete=models.CASCADE,
        related_name="floor_plan_polygons",
        verbose_name=_("Sub Location")
    )
    
    # Polygon data - stored as array of coordinate points
    polygon_data = models.JSONField(
        _("Polygon Data"),
        help_text=_("Array of coordinate points defining the polygon boundary")
    )
    
    # Visual properties
    label = models.CharField(
        _("Label"),
        max_length=255,
        blank=True,
        null=True,
        help_text=_("Display label for the polygon")
    )
    color = models.CharField(
        _("Color"),
        max_length=7,
        default="#007bff",
        help_text=_("Hex color code for polygon border")
    )
    stroke_width = models.PositiveSmallIntegerField(
        _("Stroke Width"),
        default=2,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text=_("Border width in pixels")
    )
    fill_opacity = models.DecimalField(
        _("Fill Opacity"),
        max_digits=3,
        decimal_places=2,
        default=0.20,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text=_("Fill transparency (0.0 = transparent, 1.0 = opaque)")
    )
    
    # Status
    
    is_deleted = models.BooleanField(_("Deleted"), default=False)

    
    # History tracking
    history = HistoricalRecords(
        table_name="floor_plans_polygon_history",
        use_base_model_db=True
    )
    
    # Manager
    objects = CompanyManager()
    
    class Meta:
        verbose_name = _("Floor Plan Polygon")
        verbose_name_plural = _("Floor Plan Polygons")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["floor_plan", "sub_location"],
                name="unique_floor_plan_sub_location_polygon"
            )
        ]
        indexes = [
            models.Index(fields=["floor_plan"]),
            models.Index(fields=["sub_location"]),
            
            models.Index(fields=["created_at"]),
            models.Index(fields=["is_deleted"]),
            models.Index(fields=["company"]),
        ]
    
    def __str__(self):
        return f"{self.sub_location.name} polygon on {self.floor_plan.name}"
    
    # Remove the property since we now have a direct company field
    
    
    def get_polygon_bounds(self):
        """
        Calculate the bounding box of the polygon.
        Returns dict with min_x, max_x, min_y, max_y.
        """
        if not self.polygon_data or not isinstance(self.polygon_data, list):
            return None
        
        if len(self.polygon_data) < 3:
            return None
        
        x_coords = [point.get('x', 0) for point in self.polygon_data if isinstance(point, dict)]
        y_coords = [point.get('y', 0) for point in self.polygon_data if isinstance(point, dict)]
        
        if not x_coords or not y_coords:
            return None
        
        return {
            'min_x': min(x_coords),
            'max_x': max(x_coords),
            'min_y': min(y_coords),
            'max_y': max(y_coords)
        }
    
    def get_polygon_centroid(self):
        """
        Calculate the centroid (center point) of the polygon.
        Returns dict with x, y coordinates.
        """
        bounds = self.get_polygon_bounds()
        if not bounds:
            return None
        
        return {
            'x': (bounds['min_x'] + bounds['max_x']) / 2,
            'y': (bounds['min_y'] + bounds['max_y']) / 2
        }
    
    def validate_polygon_data(self):
        """
        Validate that polygon_data contains valid coordinate points.
        Returns tuple (is_valid, error_message).
        """
        if not self.polygon_data:
            return False, "Polygon data is required"
        
        if not isinstance(self.polygon_data, list):
            return False, "Polygon data must be an array"
        
        if len(self.polygon_data) < 3:
            return False, "Polygon must have at least 3 points"
        
        for i, point in enumerate(self.polygon_data):
            if not isinstance(point, dict):
                return False, f"Point {i} must be an object"
            
            if 'x' not in point or 'y' not in point:
                return False, f"Point {i} must have x and y coordinates"
            
            try:
                float(point['x'])
                float(point['y'])
            except (ValueError, TypeError):
                return False, f"Point {i} coordinates must be numbers"
        
        return True, None
    
    def is_point_inside(self, x, y):
        """
        Check if a point is inside the polygon using ray casting algorithm.
        Args:
            x, y: Coordinates to check
        Returns:
            bool: True if point is inside polygon
        """
        if not self.polygon_data or len(self.polygon_data) < 3:
            return False
        
        # Ray casting algorithm
        inside = False
        j = len(self.polygon_data) - 1
        
        for i in range(len(self.polygon_data)):
            point_i = self.polygon_data[i]
            point_j = self.polygon_data[j]
            
            xi, yi = float(point_i['x']), float(point_i['y'])
            xj, yj = float(point_j['x']), float(point_j['y'])
            
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
                inside = not inside
            
            j = i
        
        return inside


class FloorPlanAssetPosition(BaseModel):
    """
    Model for storing asset positions on floor plans.
    """
    
    # Relationships
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="floor_plan_asset_positions",
        verbose_name=_("Company"),
        null=True,
        blank=True
    )
    floor_plan = models.ForeignKey(
        "floor_plans.FloorPlan",
        on_delete=models.CASCADE,
        related_name="asset_positions",
        verbose_name=_("Floor Plan")
    )
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="floor_plan_positions",
        verbose_name=_("Asset")
    )
    
    # Position coordinates (relative to floor plan dimensions)
    x_coordinate = models.DecimalField(
        _("X Coordinate"),
        max_digits=10,
        decimal_places=6,
        help_text=_("X position relative to floor plan dimensions")
    )
    y_coordinate = models.DecimalField(
        _("Y Coordinate"),
        max_digits=10,
        decimal_places=6,
        help_text=_("Y position relative to floor plan dimensions")
    )
    
    # Positioning metadata
    is_auto_positioned = models.BooleanField(
        _("Auto Positioned"),
        default=True,
        help_text=_("True if position was calculated automatically, False if manually set")
    )
    
    # Status
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    
    # History tracking
    history = HistoricalRecords(
        table_name="floor_plans_asset_position_history",
        use_base_model_db=True
    )
    
    # Manager
    objects = CompanyManager()
    
    class Meta:
        verbose_name = _("Floor Plan Asset Position")
        verbose_name_plural = _("Floor Plan Asset Positions")
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["floor_plan", "asset"],
                name="unique_floor_plan_asset_position"
            )
        ]
        indexes = [
            models.Index(fields=["floor_plan"]),
            models.Index(fields=["asset"]),
            models.Index(fields=["is_auto_positioned"]),
            models.Index(fields=["updated_at"]),
            models.Index(fields=["is_deleted"]),
            models.Index(fields=["company"]),
        ]
    
    def __str__(self):
        return f"{self.asset.asset_name} position on {self.floor_plan.name}"
    
    # Remove the property since we now have a direct company field
    
    def get_containing_polygon(self):
        """
        Find the polygon that contains this asset position.
        Returns FloorPlanPolygon instance or None.
        """
        polygons = FloorPlanPolygon.objects.filter(
            floor_plan=self.floor_plan,
            is_deleted=False
        )
        
        for polygon in polygons:
            if polygon.is_point_inside(float(self.x_coordinate), float(self.y_coordinate)):
                return polygon
        
        return None
    
    def validate_position_bounds(self):
        """
        Validate that the position is within reasonable bounds.
        Returns tuple (is_valid, error_message).
        """
        # Basic bounds checking (assuming normalized coordinates 0-1 or pixel coordinates)
        x = float(self.x_coordinate)
        y = float(self.y_coordinate)
        
        if x < 0 or y < 0:
            return False, "Coordinates cannot be negative"
        
        # Additional validation could be added based on floor plan dimensions
        return True, None