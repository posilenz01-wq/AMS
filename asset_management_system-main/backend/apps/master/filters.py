import django_filters
from django.db import models
from apps.master.models import (
    ActivityType, Country, State, Site, Location, Model, 
    AssetStatus, AssetCondition, LocationType
)
from apps.schedule.models import (
    UserGroup,
    CostTemplate,
    ChecklistTemplate,
)


"""
================================================================================
SORTING/ORDERING WITH MPTT
================================================================================

MPTT Ordering Options:
-----------------------

1. HIERARCHICAL ORDER (tree structure):
   ordering = ['tree_id', 'lft']
   
   Result: Buildings first, then their children in tree order
   Example:
     Building A
       Block 1
         Floor 1
       Block 2
     Building B
       Block 3

2. BY LEVEL (depth-first):
   ordering = ['level', 'name']
   
   Result: All buildings, then all blocks, then all floors, etc.
   Example:
     All Buildings (level 0)
     All Blocks (level 1)
     All Floors (level 2)

3. BY NAME WITHIN TREE:
   ordering = ['tree_id', 'level', 'name']
   
   Result: Alphabetical within each tree and level


Usage Examples in Views:
-------------------------

# Example 1: Hierarchical ordering (default)
queryset = Location.objects.order_by('tree_id', 'lft')

# Example 2: Get all at same level, alphabetically
queryset = Location.objects.filter(level=2).order_by('name')

# Example 3: Get siblings (same parent), ordered
location = Location.objects.get(pk=location_id)
siblings = location.get_siblings().order_by('name')

# Example 4: Custom ordering in API
# In LocationListCreateView:
ordering_fields = ['name', 'level', 'lft', 'tree_id', 'created_at']

# User can request: ?ordering=level,name or ?ordering=-lft


URL Filter Examples:
--------------------

# Get all buildings
GET /api/locations/?level=0

# Get all rooms
GET /api/locations/?level=4

# Get locations at level 2 or deeper
GET /api/locations/?level__gte=2

# Get all leaf nodes (locations without children)
GET /api/locations/?is_leaf=true

# Get root locations only
GET /api/locations/?is_root=true

# Hierarchical order
GET /api/locations/?ordering=tree_id,lft

# Alphabetical order
GET /api/locations/?ordering=name

# By level, then name
GET /api/locations/?ordering=level,name

"""


class CountryFilter(django_filters.FilterSet):
    """
    Filters for Country model
    """
    
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    description = django_filters.CharFilter(field_name="description", lookup_expr="icontains")
    code = django_filters.CharFilter(field_name="code", lookup_expr="icontains")
    is_active = django_filters.BooleanFilter(field_name="is_active")
    
    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters 
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains") 
    
    class Meta:
        model = Country
        fields = [
            "name",
            "description",
            "code", 
            "is_active",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]


class StateFilter(django_filters.FilterSet):
    """
    Filters for State model
    """
    
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    description = django_filters.CharFilter(field_name="description", lookup_expr="icontains")
    code = django_filters.CharFilter(field_name="code", lookup_expr="icontains")
    country = django_filters.UUIDFilter(field_name="country__id")
    country_name = django_filters.CharFilter(field_name="country__name", lookup_expr="icontains")
    is_active = django_filters.BooleanFilter(field_name="is_active")
    
    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")
    
    class Meta:
        model = State
        fields = [
            "name",
            "description",
            "code",
            "country",
            "country_name",
            "is_active",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]


class SiteFilter(django_filters.FilterSet):
    """
    Filters for Site model
    """
    
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    city = django_filters.CharFilter(field_name="city", lookup_expr="icontains")
    zip_code = django_filters.CharFilter(field_name="zip_code", lookup_expr="icontains")
    state = django_filters.UUIDFilter(field_name="state__id")
    state_name = django_filters.CharFilter(field_name="state__name", lookup_expr="icontains")
    country = django_filters.UUIDFilter(field_name="country__id")
    country_name = django_filters.CharFilter(field_name="country__name", lookup_expr="icontains")
    
    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")
    
    class Meta:
        model = Site
        fields = [
            "name",
            "city",
            "zip_code",
            "state",
            "state_name", 
            "country",
            "country_name",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]


class LocationFilter(django_filters.FilterSet):
    """
    Filters for Location model
    """
    
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    description = django_filters.CharFilter(field_name="description", lookup_expr="icontains")
    site = django_filters.UUIDFilter(field_name="site__id")
    site_name = django_filters.CharFilter(field_name="site__name", lookup_expr="icontains")
    location_type = django_filters.CharFilter(field_name="location_type", lookup_expr="icontains")
    parent_location = django_filters.UUIDFilter(field_name="parent_location__id")
    parent_location_name = django_filters.CharFilter(field_name="parent_location__name", lookup_expr="icontains")
    location_hierarchy = django_filters.CharFilter(field_name="location_hierarchy", lookup_expr="icontains")
    
    # NEW: MPTT-specific filters
    level = django_filters.NumberFilter(field_name="level")
    level__gte = django_filters.NumberFilter(field_name="level", lookup_expr="gte")
    level__lte = django_filters.NumberFilter(field_name="level", lookup_expr="lte")
    tree_id = django_filters.NumberFilter(field_name="tree_id")
    
    # NEW: Filter for root locations (buildings)
    is_root = django_filters.BooleanFilter(method='filter_is_root')
    
    # NEW: Filter for leaf nodes (locations without children)
    is_leaf = django_filters.BooleanFilter(method='filter_is_leaf')

    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")

    parent_location_type = django_filters.CharFilter(field_name="parent_location__location_type", lookup_expr="exact")
    parent_ascendants = django_filters.CharFilter(method='filter_parent_ascendants') 
    
    class Meta:
        model = Location
        fields = [
            "name",
            "description",
            "site",
            "site_name",
            "location_type",
            "parent_location",
            "parent_location_name",
            "location_hierarchy",
            "level",                # NEW
            "level__gte",           # NEW
            "level__lte",           # NEW
            "tree_id",              # NEW
            "is_root",              # NEW
            "is_leaf",              # NEW
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]

    def filter_is_root(self, queryset, name, value):
        """Filter for root locations (parent_location is null)"""
        if value:
            return queryset.filter(parent_location__isnull=True)  # level=0
        return queryset.filter(parent_location__isnull=False)     # level>0
    
    def filter_is_leaf(self, queryset, name, value):
        """Filter for leaf nodes (locations without children)"""
        if value:
            # Leaf nodes: rght = lft + 1
            return queryset.filter(rght=models.F('lft') + 1)
        else:
            # Non-leaf nodes: rght > lft + 1
            return queryset.filter(rght__gt=models.F('lft') + 1)
        
    def filter_parent_ascendants(self, queryset, name, value):

        """Filter locations that have a specific parent ascendant in their hierarchy"""

        parent_lt_ascendants = LocationType.get_ascendents(value)

        if value:
            if parent_lt_ascendants:
                return queryset.filter(parent_location__location_type__in=parent_lt_ascendants)
            else:
                return queryset.none()  # No ascendants, return empty queryset

        return queryset


class ModelFilter(django_filters.FilterSet):
    """
    Filters for Model model
    """
    
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    description = django_filters.CharFilter(field_name="description", lookup_expr="icontains")
    code = django_filters.CharFilter(field_name="code", lookup_expr="icontains")
    manufacturer = django_filters.UUIDFilter(field_name="manufacturer__id")
    manufacturer_name = django_filters.CharFilter(field_name="manufacturer__name", lookup_expr="icontains")
    
    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()
    
    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")
    
    class Meta:
        model = Model
        fields = [
            "name",
            "description",
            "code",
            "manufacturer",
            "manufacturer_name",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]


class AssetStatusFilter(django_filters.FilterSet):
    """
    Filters for AssetStatus model
    """
    
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    description = django_filters.CharFilter(field_name="description", lookup_expr="icontains")
    include_in_utilization = django_filters.BooleanFilter(field_name="include_in_utilization")
    
    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()
    
    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")
    
    class Meta:
        model = AssetStatus
        fields = [
            "name",
            "description",
            "include_in_utilization",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]


class AssetConditionFilter(django_filters.FilterSet):
    """
    Filters for AssetCondition model
    """
    
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    description = django_filters.CharFilter(field_name="description", lookup_expr="icontains")
    
    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")
    
    class Meta:
        model = AssetCondition
        fields = [
            "name",
            "description",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]


class ActivityTypeFilter(django_filters.FilterSet):
    """
    Filters for ActivityType model
    """

    # Exact or case-insensitive filtering
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    description = django_filters.CharFilter(field_name="description", lookup_expr="icontains")
    payment_required = django_filters.BooleanFilter(field_name="payment_required")
    checklist_required = django_filters.BooleanFilter(field_name="checklist_required")
    file_upload_required = django_filters.BooleanFilter(field_name="file_upload_required")

    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")

    class Meta:
        model = ActivityType
        fields = [
            "name",
            "description",
            "payment_required",
            "checklist_required",
            "file_upload_required",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]


class UserGroupFilter(django_filters.FilterSet):
    """
    Filters for UserGroup model
    """
    
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    description = django_filters.CharFilter(field_name="description", lookup_expr="icontains")
    is_external = django_filters.BooleanFilter(field_name="is_external")

    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")

    class Meta:
        model = UserGroup
        fields = [
            "name",
            "description",
            "is_external",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]


class CostTemplateFilter(django_filters.FilterSet):
    """
    Filters for CostTemplate model
    """
    
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    
    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")
    
    class Meta:
        model = CostTemplate
        fields = [
            "name",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]


class ChecklistTemplateFilter(django_filters.FilterSet):
    """
    Filters for ChecklistTemplate model
    """
    
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")
    
    class Meta:
        model = ChecklistTemplate
        fields = [
            "name",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name",
        ]