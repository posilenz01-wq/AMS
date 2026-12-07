"""
Filters for the RFID app.

This module defines custom filters for RFID models.
"""

import django_filters
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from .models import Reader, ReaderType, Vehicle


class ReaderFilter(django_filters.FilterSet):
    """Filter for RFID readers with enhanced reader type filtering."""

    name = django_filters.CharFilter(lookup_expr='icontains', label=_('Reader Name'))
    device_id = django_filters.CharFilter(lookup_expr='icontains', label=_('Device ID'))
    reader_type = django_filters.CharFilter(
        field_name='reader_type',
        lookup_expr='icontains',
        label=_('Reader Type Name')
    )
    
    # Filter for specific reader types using predefined codes
    is_fixed = django_filters.BooleanFilter(method='filter_is_fixed', label=_('Is Fixed Reader'))
    is_handheld = django_filters.BooleanFilter(method='filter_is_handheld', label=_('Is Handheld Reader'))
    is_entry = django_filters.BooleanFilter(method='filter_is_entry', label=_('Is Entry Reader'))
    is_exit = django_filters.BooleanFilter(method='filter_is_exit', label=_('Is Exit Reader'))
    
    def filter_is_fixed(self, queryset, name, value):
        """Filter for fixed readers (entry, exit, other)."""
        fixed_codes = [ReaderType.ENTRY, ReaderType.EXIT, ReaderType.OTHER]
        if value:
            return queryset.filter(reader_type__in=fixed_codes)
        else:
            return queryset.exclude(reader_type__in=fixed_codes)

    def filter_is_handheld(self, queryset, name, value):
        """Filter for handheld readers."""
        if value:
            return queryset.filter(reader_type=ReaderType.HANDHELD)
        else:
            return queryset.exclude(reader_type=ReaderType.HANDHELD)

    def filter_is_entry(self, queryset, name, value):
        """Filter for entry readers."""
        if value:
            return queryset.filter(reader_type=ReaderType.ENTRY)
        else:
            return queryset.exclude(reader_type=ReaderType.ENTRY)

    def filter_is_exit(self, queryset, name, value):
        """Filter for exit readers."""
        if value:
            return queryset.filter(reader_type=ReaderType.EXIT)
        else:
            return queryset.exclude(reader_type=ReaderType.EXIT)

    class Meta:
        model = Reader
        fields = {
            'device_id': ['exact', 'icontains'],
            'location': ['exact'],
            'is_deleted': ['exact'],
            'company': ['exact'],
        }


class VehicleFilter(django_filters.FilterSet):
    """Static filter set for the Vehicle model, used by the mobile client and any non-GC listing caller."""

    name = django_filters.CharFilter(lookup_expr='icontains')
    registration_number = django_filters.CharFilter(lookup_expr='icontains')
    epc_id = django_filters.BaseInFilter(lookup_expr='in')
    epc_ids = django_filters.BaseInFilter(field_name="epc_id", lookup_expr="in")
    manufacturer = django_filters.UUIDFilter(field_name="manufacturer__id")
    model = django_filters.UUIDFilter(field_name="model__id")
    created_at = django_filters.DateFromToRangeFilter()
    exclude_engaged = django_filters.BooleanFilter(method='filter_exclude_engaged', label=_('Exclude engaged vehicles'))

    def filter_exclude_engaged(self, queryset, name, value):
        """
        When true, drop vehicles already tied up in an open transfer request or
        an open, movement-tracked schedule activity — so a selection dropdown
        only offers vehicles that are actually available.
        """
        if not value:
            return queryset

        from apps.assets.transfers.services.transfer_validation_service import TransferValidationService

        return queryset.exclude(id__in=TransferValidationService.engaged_vehicle_ids())

    class Meta:
        model = Vehicle
        fields = ['name', 'registration_number', 'epc_id', 'manufacturer', 'model', 'created_at']