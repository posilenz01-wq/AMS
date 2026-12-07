"""
Filters for the company app models.
"""

from django.db.models import Q
import django_filters
from apps.company.models import Department


class DepartmentFilter(django_filters.FilterSet):
    """
    Filter for Department model.
    """

    name = django_filters.CharFilter(lookup_expr='icontains')
    department_code = django_filters.CharFilter(lookup_expr='icontains')

    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name='created_by__id')
    updated_by = django_filters.UUIDFilter(field_name='updated_by__id')

    # Extended filters 
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains") 

    class Meta:
        model = Department
        fields = [
            'name',
            'department_code',
            'created_at',
            'updated_at',
            'created_by',
            'updated_by',
            'created_by_name',
            'updated_by_name',
        ]