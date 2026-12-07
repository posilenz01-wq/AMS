"""
Filter classes for floor plans.
"""

import django_filters
from django.db import models
from django.utils.translation import gettext_lazy as _

from .models import FloorPlan, FloorPlanPolygon, FloorPlanAssetPosition, AssetMislocationEvent, MislocationHighlightingRule


class FloorPlanFilter(django_filters.FilterSet):
    """
    Filter class for FloorPlan model with comprehensive filtering options.
    """
    
    name = django_filters.CharFilter(
        lookup_expr='icontains',
        help_text=_("Filter by floor plan name (case-insensitive)")
    )
    
    description = django_filters.CharFilter(
        lookup_expr='icontains',
        help_text=_("Filter by description (case-insensitive)")
    )
    
    location = django_filters.UUIDFilter(
        field_name='location__id',
        help_text=_("Filter by location ID")
    )
    
    location_name = django_filters.CharFilter(
        field_name='location__name',
        lookup_expr='icontains',
        help_text=_("Filter by location name (case-insensitive)")
    )
    
    created_date = django_filters.DateFromToRangeFilter(
        field_name='created_at',
        help_text=_("Filter by creation date range")
    )
    
    created_by = django_filters.UUIDFilter(
        field_name='created_by__id',
        help_text=_("Filter by creator user ID")
    )
    
    
    is_deleted = django_filters.BooleanFilter(
        help_text=_("Filter by deleted status")
    )
    
    # Advanced filters
    has_location = django_filters.BooleanFilter(
        field_name='location',
        lookup_expr='isnull',
        exclude=True,
        help_text=_("Filter floor plans that have a location assigned")
    )
    
    width_min = django_filters.NumberFilter(
        field_name='width',
        lookup_expr='gte',
        help_text=_("Minimum width in pixels")
    )
    
    width_max = django_filters.NumberFilter(
        field_name='width',
        lookup_expr='lte',
        help_text=_("Maximum width in pixels")
    )
    
    height_min = django_filters.NumberFilter(
        field_name='height',
        lookup_expr='gte',
        help_text=_("Minimum height in pixels")
    )
    
    height_max = django_filters.NumberFilter(
        field_name='height',
        lookup_expr='lte',
        help_text=_("Maximum height in pixels")
    )

    class Meta:
        model = FloorPlan
        fields = [
            'name', 'description', 'location', 'location_name', 'is_deleted', 'created_by'
        ]


class FloorPlanPolygonFilter(django_filters.FilterSet):
    """
    Filter class for FloorPlanPolygon model.
    """
    
    floor_plan = django_filters.UUIDFilter(
        field_name='floor_plan__id',
        help_text=_("Filter by floor plan ID")
    )
    
    sub_location = django_filters.UUIDFilter(
        field_name='sub_location__id',
        help_text=_("Filter by sub-location ID")
    )
    
    sub_location_name = django_filters.CharFilter(
        field_name='sub_location__name',
        lookup_expr='icontains',
        help_text=_("Filter by sub-location name")
    )
    
    label = django_filters.CharFilter(
        lookup_expr='icontains',
        help_text=_("Filter by polygon label")
    )
    
    color = django_filters.CharFilter(
        help_text=_("Filter by polygon color (hex code)")
    )

    is_deleted = django_filters.BooleanFilter(
        help_text=_("Filter by deleted status")
    )
    
    created_date = django_filters.DateFromToRangeFilter(
        field_name='created_at',
        help_text=_("Filter by creation date range")
    )

    class Meta:
        model = FloorPlanPolygon
        fields = [
            'floor_plan', 'sub_location', 'sub_location_name', 'label',
            'color', 'is_deleted'
        ]


class FloorPlanAssetPositionFilter(django_filters.FilterSet):
    """
    Filter class for FloorPlanAssetPosition model.
    """
    
    floor_plan = django_filters.UUIDFilter(
        field_name='floor_plan__id',
        help_text=_("Filter by floor plan ID")
    )
    
    asset = django_filters.UUIDFilter(
        field_name='asset__id',
        help_text=_("Filter by asset ID")
    )
    
    asset_name = django_filters.CharFilter(
        field_name='asset__asset_name',
        lookup_expr='icontains',
        help_text=_("Filter by asset name")
    )
    
    asset_tag = django_filters.CharFilter(
        field_name='asset__asset_tag',
        lookup_expr='icontains',
        help_text=_("Filter by asset tag")
    )
    
    is_auto_positioned = django_filters.BooleanFilter(
        help_text=_("Filter by auto-positioning status")
    )
    
    is_deleted = django_filters.BooleanFilter(
        help_text=_("Filter by deleted status")
    )
    
    created_date = django_filters.DateFromToRangeFilter(
        field_name='created_at',
        help_text=_("Filter by creation date range")
    )

    class Meta:
        model = FloorPlanAssetPosition
        fields = [
            'floor_plan', 'asset', 'asset_name', 'asset_tag',
            'is_auto_positioned', 'is_deleted'
        ]


class AssetMislocationEventFilter(django_filters.FilterSet):
    """
    Filter class for AssetMislocationEvent model.
    """
    
    asset = django_filters.UUIDFilter(
        field_name='asset__id',
        help_text=_("Filter by asset ID")
    )
    
    asset_name = django_filters.CharFilter(
        field_name='asset__asset_name',
        lookup_expr='icontains',
        help_text=_("Filter by asset name")
    )
    
    expected_location = django_filters.UUIDFilter(
        field_name='expected_location__id',
        help_text=_("Filter by expected location ID")
    )
    
    detected_location = django_filters.UUIDFilter(
        field_name='detected_location__id',
        help_text=_("Filter by detected location ID")
    )
    
    severity_level = django_filters.ChoiceFilter(
        choices=[
            ('low', _('Low')),
            ('medium', _('Medium')),
            ('high', _('High')),
            ('critical', _('Critical')),
        ],
        help_text=_("Filter by severity level")
    )
    
    is_resolved = django_filters.BooleanFilter(
        help_text=_("Filter by resolution status")
    )
    
    resolution_method = django_filters.ChoiceFilter(
        choices=[
            ('location_updated', _('Location Updated')),
            ('asset_moved', _('Asset Moved')),
            ('manual_override', _('Manual Override')),
            ('false_positive', _('False Positive')),
        ],
        help_text=_("Filter by resolution method")
    )
    
    detection_date = django_filters.DateFromToRangeFilter(
        field_name='detection_timestamp',
        help_text=_("Filter by detection date range")
    )
    
    resolved_date = django_filters.DateFromToRangeFilter(
        field_name='resolved_timestamp',
        help_text=_("Filter by resolution date range")
    )
    
    rfid_reader = django_filters.UUIDFilter(
        field_name='rfid_reader__id',
        help_text=_("Filter by RFID reader ID")
    )

    class Meta:
        model = AssetMislocationEvent
        fields = [
            'asset', 'asset_name', 'expected_location', 'detected_location',
            'severity_level', 'is_resolved', 'resolution_method', 'rfid_reader'
        ]


class MislocationHighlightingRuleFilter(django_filters.FilterSet):
    """
    Filter class for MislocationHighlightingRule model.
    """
    
    asset_type = django_filters.CharFilter(
        lookup_expr='icontains',
        help_text=_("Filter by asset type")
    )
    
    location_type = django_filters.CharFilter(
        lookup_expr='icontains',
        help_text=_("Filter by location type")
    )
    
    severity_level = django_filters.ChoiceFilter(
        choices=[
            ('low', _('Low')),
            ('medium', _('Medium')),
            ('high', _('High')),
            ('critical', _('Critical')),
        ],
        help_text=_("Filter by severity level")
    )
    
    highlight_color = django_filters.CharFilter(
        help_text=_("Filter by highlight color (hex code)")
    )
    
    blink_enabled = django_filters.BooleanFilter(
        help_text=_("Filter by blink enabled status")
    )
    
    
    
    is_deleted = django_filters.BooleanFilter(
        help_text=_("Filter by deleted status")
    )
    
    tolerance_minutes_min = django_filters.NumberFilter(
        field_name='tolerance_minutes',
        lookup_expr='gte',
        help_text=_("Minimum tolerance minutes")
    )
    
    tolerance_minutes_max = django_filters.NumberFilter(
        field_name='tolerance_minutes',
        lookup_expr='lte',
        help_text=_("Maximum tolerance minutes")
    )

    class Meta:
        model = MislocationHighlightingRule
        fields = [
            'asset_type', 'location_type', 'severity_level', 'highlight_color',
            'blink_enabled', 'is_deleted'
        ]