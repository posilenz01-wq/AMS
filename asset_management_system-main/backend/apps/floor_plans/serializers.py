"""
Serializers for floor plans.
"""

from rest_framework import serializers
from django.utils.translation import gettext_lazy as _

from .models import FloorPlan, FloorPlanTile
from apps.master.models import Location
from django.db import models
from apps.core.utils.mixins import ReadOnlySerializerMixin
from apps.core.storage.mixins import GenericDocumentSerializerMixin
from apps.documents.serializers import DocumentSerializer
from apps.users.serializers import UserDropDownSerializer
from apps.master.serializers import LocationSerializer, LocationWebDropdownSerializer


class FloorPlanUploadSerializer(serializers.Serializer):
    """
    Serializer for floor plan file upload.
    """
    file = serializers.FileField(
        required=False,
        help_text=_("Floor plan image file (PNG, JPG, JPEG, PDF). Optional if file is processed by middleware.")
    )
    location_id = serializers.UUIDField(
        required=True,
        help_text=_("UUID of the location to associate with this floor plan")
    )
    name = serializers.CharField(
        required=True,
        max_length=255,
        help_text=_("Name for the floor plan. If not provided, will use filename")
    )
    description = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text=_("Optional description for the floor plan")
    )
    
    def validate_location_id(self, value):
        """Validate that the location exists and user has access."""
        if value:
            try:
                location = Location.objects.get(id=value, is_deleted=False)
                return value
            except Location.DoesNotExist:
                raise serializers.ValidationError(_("Location not found or not accessible"))
        return value
    
    def validate_name(self, value):
        """Validate floor plan name."""
        if value and len(value.strip()) == 0:
            raise serializers.ValidationError(_("Name cannot be empty"))
        return value.strip() if value else value
    
    def validate(self, attrs):
        """Validate the combination of name and location to prevent duplicates."""
        name = attrs.get('name')
        location_id = attrs.get('location_id')
        
        if name and location_id:
            # Check for existing floor plan with same name and location
            from .models import FloorPlan
            existing = FloorPlan.objects.filter(
                name=name,
                location_id=location_id,
                is_deleted=False
            ).exists()
            
            if existing:
                raise serializers.ValidationError({
                    'name': _('A floor plan with this name already exists in the selected location. Please choose a different name.')
                })
        
        return attrs


class FloorPlanTileSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for floor plan tiles.
    """
    tile_document_detail = DocumentSerializer(source='tile_document', read_only=True)
    
    class Meta:
        model = FloorPlanTile
        fields = [
            'id', 'floor_plan', 'zoom_level', 'tile_x', 'tile_y',
            'tile_size', 'tile_document', 'tile_document_detail', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class FloorPlanMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for floor plan dropdown in web UI, with minimal fields for performance.
    """

    location_hierarchy = serializers.CharField(source='location.location_hierarchy', read_only=True)
    
    class Meta:
        model = FloorPlan
        fields = [
            'id', 
            'name', 
            'location_hierarchy'
            ]
        read_only_fields = fields

class FloorPlanWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for floor plan dropdown in web UI, with minimal fields for performance.
    """

    location_hierarchy = serializers.CharField(source='location.location_hierarchy', read_only=True)
    
    class Meta:
        model = FloorPlan
        fields = [
            'id', 
            'name', 
            'location_hierarchy'
            ]
        read_only_fields = fields



class FloorPlanSerializer(serializers.ModelSerializer):
    """
    Serializer for floor plan model.
    """

    location_detail = LocationSerializer(source='location', read_only=True)
    created_by_detail = UserDropDownSerializer(source='created_by', read_only=True)
    updated_by_detail = UserDropDownSerializer(source='updated_by', read_only=True)
    original_document_detail = DocumentSerializer(source='original_document', read_only=True)
    preview_document_detail = DocumentSerializer(source='preview_document', read_only=True)

    tiles_detail = FloorPlanTileSerializer(source='tiles', many=True, read_only=True)
    
    class Meta:
        model = FloorPlan
        fields = [
            'id', 'name', 'description', 'width', 'height',
            'location', 'location_detail',
            'metadata',
            'created_at', 'updated_at', 'created_by', 'created_by_detail',
            'updated_by', 'updated_by_detail',
            'original_document', 'preview_document',  # from FloorPlan model
            "original_document_detail", "preview_document_detail",  # from FloorPlan model
            "tiles_detail"
        ]
        read_only_fields = [
            'id', 'width', 'height', 'preview_path', 'metadata',
            'created_at', 'updated_at', 'created_by', 'updated_by', 'original_document',
            'preview_document'
        ]

    
    def validate_name(self, value):
        """Validate floor plan name."""
        if value and len(value.strip()) == 0:
            raise serializers.ValidationError(_("Name cannot be empty"))
        return value.strip() if value else value
    
    
    def validate_location(self, value):
        """Validate that location is required and exists."""
               
        if not value:
            raise serializers.ValidationError(_("Location is required for floor plan."))
        return value
    
    def validate(self, attrs):
        """Validate the combination of name and location to prevent duplicates during edit."""
        name = attrs.get('name')
        location = attrs.get('location')
        
        if name and location:
            # Check for existing floor plan with same name and location
            # Exclude the current instance if this is an update operation
            existing_query = FloorPlan.objects.filter(
                name=name,
                location=location,
                is_deleted=False
            )
            
            # If this is an update operation, exclude the current instance
            if self.instance:
                existing_query = existing_query.exclude(id=self.instance.id)
            
            if existing_query.exists():
                raise serializers.ValidationError({
                    'name': _('A floor plan with this name already exists in the selected location. Please choose a different name.')
                })
        
        return attrs


class FloorPlanListSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):

    location_detail = serializers.SerializerMethodField()
    created_by_detail = UserDropDownSerializer(source='created_by', read_only=True)
    updated_by_detail = UserDropDownSerializer(source='updated_by', read_only=True)
    original_document_detail = DocumentSerializer(source='original_document', read_only=True)
    preview_document_detail = DocumentSerializer(source='preview_document', read_only=True)

    class Meta:
        model = FloorPlan
        fields = [
            'id', 'name', 'description', 'width', 'height',
            'location', 'location_detail',
            'metadata',
            'created_at', 'updated_at', 'created_by', 'created_by_detail',
            'updated_by', 'updated_by_detail',
            'original_document', 'preview_document',  # from FloorPlan model
            'original_document_detail', 'preview_document_detail',  # document details
        ]
        read_only_fields = [
            'id', 'width', 'height', 'preview_path', 'metadata',
            'created_at', 'updated_at', 'created_by', 'updated_by', 'original_document',
            'preview_document'
        ]

    def get_location_detail(self, obj):
        """Get location details for the floor plan."""
        if obj.location:
            return {
                'id': str(obj.location.id),
                'name': obj.location.name,
                'location_type': obj.location.location_type,
                'location_hierarchy': obj.location.location_hierarchy
            }
        return None


# =============================================================================
# POLYGON SERIALIZERS (from serializers/polygon_serializers.py)
# =============================================================================

from .services import PolygonValidationService, SpatialCalculationService
from .models import FloorPlanPolygon, FloorPlanAssetPosition


class FloorPlanPolygonSerializer(serializers.ModelSerializer):
    """
    Serializer for FloorPlanPolygon model.
    """
    
    sub_location_name = serializers.CharField(source='sub_location.name', read_only=True)
    sub_location_type = serializers.CharField(source='sub_location.location_type', read_only=True)
    floor_plan_name = serializers.CharField(source='floor_plan.name', read_only=True)
    
    # Calculated fields
    polygon_area = serializers.SerializerMethodField()
    polygon_centroid = serializers.SerializerMethodField()
    polygon_bounds = serializers.SerializerMethodField()
    asset_count = serializers.SerializerMethodField()
    assets = serializers.SerializerMethodField()
    
    class Meta:
        model = FloorPlanPolygon
        fields = [
            'id', 'floor_plan', 'sub_location', 'polygon_data', 'label', 'color',
            'stroke_width', 'fill_opacity', 'created_at', 'updated_at',
            'sub_location_name', 'sub_location_type', 'floor_plan_name',
            'polygon_area', 'polygon_centroid', 'polygon_bounds', 'asset_count', 'assets'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_polygon_area(self, obj):
        """Calculate polygon area."""
        if obj.polygon_data:
            return SpatialCalculationService.calculate_polygon_area(obj.polygon_data)
        return 0.0
    
    def get_polygon_centroid(self, obj):
        """Calculate polygon centroid."""
        if obj.polygon_data:
            return SpatialCalculationService.calculate_polygon_centroid(obj.polygon_data)
        return None
    
    def get_polygon_bounds(self, obj):
        """Calculate polygon bounding box."""
        if obj.polygon_data:
            return SpatialCalculationService.calculate_polygon_bounds(obj.polygon_data)
        return None
    
    def get_asset_count(self, obj):
        """Count assets assigned to this polygon's sub-location."""
        if not obj.sub_location:
            return 0
        
        # Use optimized count query
        from apps.assets.models import Asset
        return Asset.objects.filter(
            location=obj.sub_location
        ).count()
    
    def get_assets(self, obj):
        """Get assets assigned to this polygon's sub-location."""
        if not obj.sub_location:
            return []
        
        # Get assets with optimized select_related to prevent N+1 queries
        from apps.assets.models import Asset
        assets = Asset.objects.filter(
            location=obj.sub_location
        ).select_related(
            'asset_status',
            'asset_condition'
        ).only(
            'id', 'asset_name', 'asset_tag', 'rfid_epc_id',
            'serial_number', 'description',
            'asset_status__name', 'asset_condition__name'
        )
        
        # Return basic asset information
        return [
            {
                'id': str(asset.id),
                'asset_name': asset.asset_name,
                'asset_tag': asset.asset_tag,
                'asset_status': asset.asset_status.name if asset.asset_status else None,
                'asset_condition': asset.asset_condition.name if asset.asset_condition else None,
                'rfid_epc_id': asset.rfid_epc_id,
                'serial_number': asset.serial_number,
                'description': asset.description
            }
            for asset in assets
        ]
    
    def validate_polygon_data(self, value):
        """Validate polygon coordinate data."""
        is_valid, error_message = PolygonValidationService.validate_polygon_data(value)
        if not is_valid:
            raise serializers.ValidationError(error_message)
        return value
    
    def validate(self, attrs):
        """Validate polygon hierarchy and constraints."""
        polygon_data = attrs.get('polygon_data')
        sub_location = attrs.get('sub_location')
        floor_plan = attrs.get('floor_plan')
        
        if polygon_data and sub_location and floor_plan:
            # Validate hierarchy rules
            is_valid, error_message = PolygonValidationService.validate_polygon_hierarchy(
                polygon_data, sub_location, floor_plan
            )
            if not is_valid:
                raise serializers.ValidationError({'polygon_data': error_message})
            
            # Validate against floor plan dimensions
            is_valid, error_message = PolygonValidationService.validate_polygon_for_floor_plan(
                polygon_data, floor_plan
            )
            if not is_valid:
                raise serializers.ValidationError({'polygon_data': error_message})
        
        return attrs


class FloorPlanPolygonCreateSerializer(FloorPlanPolygonSerializer):
    """
    Serializer for creating floor plan polygons.
    """
    
    class Meta(FloorPlanPolygonSerializer.Meta):
        fields = [
            'floor_plan', 'sub_location', 'polygon_data', 'label', 'color',
            'stroke_width', 'fill_opacity'
        ]


class FloorPlanPolygonUpdateSerializer(FloorPlanPolygonSerializer):
    """
    Serializer for updating floor plan polygons.
    """
    
    # Make floor_plan read-only for updates, but allow sub_location updates
    floor_plan = serializers.PrimaryKeyRelatedField(read_only=True)
    sub_location = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.filter( is_deleted=False),
        required=False
    )
    
    class Meta(FloorPlanPolygonSerializer.Meta):
        fields = [
            'floor_plan', 'sub_location', 'polygon_data', 'label', 'color', 'stroke_width', 'fill_opacity', 
        ]
    
    def validate_sub_location(self, value):
        """Validate that the sub_location exists and is accessible."""
        if value:
            try:
                # Additional validation can be added here if needed
                return value
            except Exception as e:
                raise serializers.ValidationError(f"Invalid sub-location: {str(e)}")
        return value


class FloorPlanAssetPositionSerializer(serializers.ModelSerializer):
    """
    Serializer for FloorPlanAssetPosition model.
    """
    
    asset_name = serializers.CharField(source='asset.asset_name', read_only=True)
    asset_tag = serializers.CharField(source='asset.asset_tag', read_only=True)
    floor_plan_name = serializers.CharField(source='floor_plan.name', read_only=True)

    # Aliases for the frontend, which reads position_x/position_y (not the
    # model's own x_coordinate/y_coordinate field names) everywhere it
    # consumes a FloorPlanAssetPosition.
    position_x = serializers.DecimalField(source='x_coordinate', max_digits=10, decimal_places=6, read_only=True)
    position_y = serializers.DecimalField(source='y_coordinate', max_digits=10, decimal_places=6, read_only=True)

    # Calculated fields
    containing_polygon = serializers.SerializerMethodField()

    # RFID mislocation fields: an asset is mislocated when its assigned
    # location (asset.location) differs from where it was last physically
    # scanned (asset.last_scanned_location).
    is_mislocated = serializers.BooleanField(source='asset.is_mislocated', read_only=True)
    last_scanned_at = serializers.DateTimeField(source='asset.last_scanned_at', read_only=True)
    last_scanned_location_name = serializers.SerializerMethodField()

    class Meta:
        model = FloorPlanAssetPosition
        fields = [
            'id', 'floor_plan', 'asset', 'x_coordinate', 'y_coordinate',
            'position_x', 'position_y',
            'is_auto_positioned', 'created_at', 'updated_at',
            'asset_name', 'asset_tag', 'floor_plan_name',
            'containing_polygon',
            'is_mislocated', 'last_scanned_at', 'last_scanned_location_name',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_last_scanned_location_name(self, obj):
        """Name of the location where this asset was last scanned via RFID, if known."""
        location = obj.asset.last_scanned_location
        return location.name if location else None

    def get_containing_polygon(self, obj):
        """Get the polygon that contains this asset position."""
        polygon = obj.get_containing_polygon()
        if polygon:
            return {
                'id': str(polygon.id),
                'sub_location_name': polygon.sub_location.name,
                'label': polygon.label
            }
        return None
    
    def validate(self, attrs):
        """Validate asset position."""
        x_coordinate = attrs.get('x_coordinate')
        y_coordinate = attrs.get('y_coordinate')
        asset = attrs.get('asset')
        floor_plan = attrs.get('floor_plan')
        
        if x_coordinate is not None and y_coordinate is not None and asset and floor_plan:
            # Validate position bounds
            is_valid, error_message = PolygonValidationService.validate_asset_position_in_polygon(
                float(x_coordinate), float(y_coordinate), []  # Will be validated in view
            )
            # Additional validation will be done in the view with actual polygon data
        
        return attrs


class AssetPositionBulkUpdateSerializer(serializers.Serializer):
    """
    Serializer for bulk updating asset positions.
    """
    
    positions = serializers.ListField(
        child=serializers.DictField(
            child=serializers.CharField()
        ),
        help_text=_("List of position updates with asset_id, x_coordinate, y_coordinate")
    )
    
    def validate_positions(self, value):
        """Validate position data format."""
        for i, position in enumerate(value):
            if 'asset_id' not in position:
                raise serializers.ValidationError(f"Position {i}: asset_id is required")
            
            if 'x_coordinate' not in position or 'y_coordinate' not in position:
                raise serializers.ValidationError(f"Position {i}: x_coordinate and y_coordinate are required")
            
            try:
                float(position['x_coordinate'])
                float(position['y_coordinate'])
            except (ValueError, TypeError):
                raise serializers.ValidationError(f"Position {i}: coordinates must be valid numbers")
        
        return value


class PolygonValidationSerializer(serializers.Serializer):
    """
    Serializer for polygon validation requests.
    """
    
    polygon_data = serializers.ListField(
        child=serializers.DictField(),
        help_text=_("Array of coordinate points defining the polygon")
    )
    sub_location_id = serializers.UUIDField(required=False)
    floor_plan_id = serializers.UUIDField(required=False)
    
    def validate_polygon_data(self, value):
        """Validate polygon coordinate data."""
        is_valid, error_message = PolygonValidationService.validate_polygon_data(value)
        if not is_valid:
            raise serializers.ValidationError(error_message)
        return value


class AssetAutoPositionSerializer(serializers.Serializer):
    """
    Serializer for auto-positioning assets request.
    """
    
    asset_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        help_text=_("Optional list of specific asset IDs to position. If not provided, all assets will be positioned.")
    )
    avoid_overlaps = serializers.BooleanField(
        default=True,
        help_text=_("Whether to avoid overlapping asset positions")
    )
    min_distance = serializers.FloatField(
        default=20.0,
        min_value=1.0,
        max_value=100.0,
        help_text=_("Minimum distance between assets in pixels")
    )


class LocationSubLocationSerializer(serializers.ModelSerializer):
    """
    Serializer for location hierarchy in polygon context.
    """
    
    has_polygon = serializers.SerializerMethodField()
    child_locations = serializers.SerializerMethodField()
    
    class Meta:
        model = Location
        fields = [
            'id', 'name', 'location_type', 'parent_location',
            'has_polygon', 'child_locations'
        ]
    
    def get_has_polygon(self, obj):
        """Check if location has a polygon defined."""
        floor_plan_id = self.context.get('floor_plan_id')
        if floor_plan_id:
            return FloorPlanPolygon.objects.filter(
                floor_plan_id=floor_plan_id,
                sub_location=obj,
                is_deleted=False
            ).exists()
        return False
    
    def get_child_locations(self, obj):
        """Get child locations."""
        children = obj.child_locations.filter( is_deleted=False)
        return LocationSubLocationSerializer(
            children, many=True, context=self.context
        ).data


# =============================================================================
# MISLOCATION SERIALIZERS (from serializers/mislocation_serializers.py)
# =============================================================================

from .models import (
    AssetMislocationEvent,
    MislocationHighlightingRule
)
from apps.rfid.models import RFIDDetectionRule


class AssetMislocationEventSerializer(serializers.ModelSerializer):
    """
    Serializer for AssetMislocationEvent model.
    """
    
    asset_name = serializers.CharField(source='asset.asset_name', read_only=True)
    asset_tag = serializers.CharField(source='asset.asset_tag', read_only=True)
    expected_location_name = serializers.CharField(source='expected_location.name', read_only=True)
    detected_location_name = serializers.CharField(source='detected_location.name', read_only=True)
    rfid_reader_name = serializers.CharField(source='rfid_reader.name', read_only=True)
    resolved_by_name = serializers.CharField(source='resolved_by.username', read_only=True)
    
    # Calculated fields
    duration_hours = serializers.ReadOnlyField()
    
    class Meta:
        model = AssetMislocationEvent
        fields = [
            'id', 'asset', 'expected_location', 'detected_location', 'rfid_reader',
            'detection_timestamp', 'resolved_timestamp', 'resolution_method',
            'resolution_notes', 'resolved_by', 'severity_level', 'is_resolved',
            'created_at', 'updated_at',
            'asset_name', 'asset_tag', 'expected_location_name', 'detected_location_name',
            'rfid_reader_name', 'resolved_by_name', 'duration_hours'
        ]
        read_only_fields = [
            'id', 'detection_timestamp', 'created_at', 'updated_at', 'duration_hours'
        ]

class ResolutionMethodType(models.TextChoices):
    """
    Types of Resolution Methods.
    """
    LOCATION_UPDATED = 'location_updated', _('Location Updated')
    ASSET_MOVED = 'asset_moved', _('Asset Moved')
    MANUAL_OVERRIDE = 'manual_override', _('Manual Override')
    FALSE_POSITIVE = 'false_positive', _('False Positive')
    

class MislocationResolutionSerializer(serializers.Serializer):
    """
    Serializer for resolving mislocation events.
    """
    
    resolution_method = serializers.ChoiceField(
        choices=ResolutionMethodType.choices,
        help_text=_("How the mislocation was resolved")
    )
    resolution_notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        help_text=_("Optional notes about the resolution")
    )


class BulkMislocationResolutionSerializer(serializers.Serializer):
    """
    Serializer for bulk resolving mislocation events.
    """
    
    event_ids = serializers.ListField(
        child=serializers.UUIDField(),
        help_text=_("List of mislocation event IDs to resolve")
    )
    resolution_method = serializers.ChoiceField(
        choices=ResolutionMethodType.choices,
        help_text=_("How the mislocations were resolved")
    )
    resolution_notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        help_text=_("Optional notes about the resolution")
    )


class MislocationHighlightingRuleSerializer(serializers.ModelSerializer):
    """
    Serializer for MislocationHighlightingRule model.
    """
    
    class Meta:
        model = MislocationHighlightingRule
        fields = [
            'id', 'asset_type', 'location_type', 'severity_level',
            'highlight_color', 'blink_enabled', 'blink_interval_ms',
            'warning_icon', 'tolerance_minutes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_highlight_color(self, value):
        """Validate hex color format."""
        if not value.startswith('#') or len(value) != 7:
            raise serializers.ValidationError(_("Color must be in hex format (#RRGGBB)"))
        
        try:
            int(value[1:], 16)
        except ValueError:
            raise serializers.ValidationError(_("Invalid hex color code"))
        
        return value


class RFIDDetectionRuleSerializer(serializers.ModelSerializer):
    """
    Serializer for RFIDDetectionRule model.
    """
    
    class Meta:
        model = RFIDDetectionRule
        fields = [
            'id', 'name', 'description', 'asset_type', 'location_type',
            'tolerance_zone_meters', 'detection_threshold_seconds',
            'grace_period_minutes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class MislocationAnalyticsSerializer(serializers.Serializer):
    """
    Serializer for mislocation analytics data.
    """
    
    time_range_days = serializers.IntegerField(
        default=30,
        min_value=1,
        max_value=365,
        help_text=_("Number of days to analyze")
    )
    location_id = serializers.UUIDField(
        required=False,
        help_text=_("Optional location ID to filter by")
    )


class RFIDDetectionEventSerializer(serializers.Serializer):
    """
    Serializer for processing RFID detection events.
    """
    
    reader_id = serializers.CharField(
        max_length=100,
        help_text=_("RFID reader device ID")
    )
    epc_id = serializers.CharField(
        max_length=24,
        help_text=_("Asset EPC ID")
    )
    timestamp = serializers.DateTimeField(
        help_text=_("Detection timestamp")
    )
    signal_strength = serializers.FloatField(
        required=False,
        help_text=_("Optional signal strength")
    )
    
    def validate_epc_id(self, value):
        """Validate EPC ID format."""
        # Basic EPC ID validation - adjust based on your EPC format requirements
        if len(value) < 8 or len(value) > 24:
            raise serializers.ValidationError(_("EPC ID must be between 8 and 24 characters"))
        return value


class AssetHighlightingConfigSerializer(serializers.Serializer):
    """
    Serializer for asset highlighting configuration.
    """
    
    asset_id = serializers.UUIDField()
    highlight_color = serializers.CharField(max_length=7)
    blink_enabled = serializers.BooleanField(default=False)
    blink_interval_ms = serializers.IntegerField(default=1000)
    warning_icon = serializers.CharField(max_length=50, required=False)
    severity_level = serializers.CharField(max_length=20)


class FloorPlanMislocatedAssetsSerializer(serializers.Serializer):
    """
    Serializer for getting mislocated assets on a floor plan.
    """
    
    severity_filter = serializers.ChoiceField(
        choices=[
            ('all', _('All')),
            ('low', _('Low')),
            ('medium', _('Medium')),
            ('high', _('High')),
            ('critical', _('Critical')),
        ],
        default='all',
        required=False,
        help_text=_("Filter by severity level")
    )
    time_range_hours = serializers.IntegerField(
        default=24,
        min_value=1,
        max_value=168,  # 1 week
        required=False,
        help_text=_("Time range in hours to look for mislocations")
    )
    include_resolved = serializers.BooleanField(
        default=False,
        required=False,
        help_text=_("Include resolved mislocation events")
    )
