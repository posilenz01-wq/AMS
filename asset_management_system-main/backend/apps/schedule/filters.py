"""
Filters for the schedule app.
"""
from django_filters import rest_framework as filters
from apps.schedule.models import Activity, ActivityStatus, UserGroup


class ActivityFilter(filters.FilterSet):
    """
    Filter class for Activity model to handle all filtering logic from lines 517-612.
    """
    # Status filter
    status = filters.ChoiceFilter(
        field_name='status',
        choices=ActivityStatus.choices,
        help_text='Filter by activity status'
    )

    # User group filters
    user_group = filters.UUIDFilter(
        field_name='user_group_id',
        help_text='Filter by user group ID'
    )

    # Asset filter
    asset = filters.UUIDFilter(
        field_name='asset_id',
        help_text='Filter by asset ID'
    )

    # Location filter
    location = filters.UUIDFilter(
        field_name='location_id',
        help_text='Filter by location ID'
    )

    # Assigned user filter
    assigned_user = filters.UUIDFilter(
        field_name='assigned_user_id',
        help_text='Filter by assigned user ID'
    )

    # Date range filters
    start_date = filters.DateFilter(
        field_name='due_date',
        lookup_expr='gte',
        help_text='Filter activities with due date greater than or equal to this date'
    )

    end_date = filters.DateFilter(
        field_name='due_date',
        lookup_expr='lte',
        help_text='Filter activities with due date less than or equal to this date'
    )

    # Column-specific search filters
    task_id = filters.CharFilter(
        field_name='task_id',
        lookup_expr='icontains',
        help_text='Filter by task ID (case-insensitive partial match)'
    )

    schedule_name = filters.CharFilter(
        field_name='schedule__name',
        lookup_expr='icontains',
        help_text='Filter by schedule name (case-insensitive partial match)'
    )

    activity_type = filters.UUIDFilter(
        field_name='activity_type__id',
        help_text='Filter by activity type ID'
    )

    class Meta:
        model = Activity
        fields = [
            'status',
            'user_group',
            'asset',
            'location',
            'assigned_user',
            'start_date',
            'end_date',
            'task_id',
            'schedule_name',
            'activity_type',
        ]

class UserGroupFilter(filters.FilterSet):
    # Custom filters
    name = filters.CharFilter(field_name="name", lookup_expr="icontains")
    company = filters.UUIDFilter(field_name="company__id")
    is_external = filters.BooleanFilter(field_name="is_external")

    created_at = filters.DateFromToRangeFilter()

    class Meta:
        model = UserGroup
        fields = [
            "name",
            "company",
            "is_external",
            "created_at",
        ]
