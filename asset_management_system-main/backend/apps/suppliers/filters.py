import django_filters
from apps.suppliers.models import Supplier

class SupplierFilter(django_filters.FilterSet):
    """
    Filters for Supplier model
    """

    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    comments = django_filters.CharFilter(field_name="comments", lookup_expr="icontains")

    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    created_by = django_filters.UUIDFilter(field_name="created_by__id")
    updated_by = django_filters.UUIDFilter(field_name="updated_by__id")

    # Extended filters
    created_by_name = django_filters.CharFilter(field_name="created_by__username", lookup_expr="icontains")
    updated_by_name = django_filters.CharFilter(field_name="updated_by__username", lookup_expr="icontains")

    class Meta:
        model = Supplier
        fields = [
            "name",
            "comments",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "created_by_name",
            "updated_by_name"
        ]
