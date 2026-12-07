import django_filters
from django_filters import rest_framework as filters
from apps.assets.models import Asset
from apps.assets.categories.models import AssetCategory
from apps.assets.manufacturers.models import Manufacturer


class AssetFilter(django_filters.FilterSet):
    # Basic filters for Asset model
    asset_name = django_filters.CharFilter(lookup_expr='icontains')
    asset_tag = django_filters.CharFilter(lookup_expr='icontains')
    rfid_epc_id = django_filters.CharFilter(lookup_expr='icontains')
    serial_number = django_filters.CharFilter(lookup_expr='icontains')
    purchase_date = django_filters.DateFromToRangeFilter()
    created_at = django_filters.DateFromToRangeFilter()

    purchase_value = django_filters.RangeFilter()
    current_value = django_filters.RangeFilter()

    asset_category = django_filters.UUIDFilter(field_name="asset_category__id")
    asset_status = django_filters.UUIDFilter(field_name="asset_status__id")
    asset_condition = django_filters.UUIDFilter(field_name="asset_condition__id")
    location = django_filters.UUIDFilter(field_name="location__id")
    department = django_filters.UUIDFilter(field_name="department__id")
    assigned_to = django_filters.UUIDFilter(field_name="assigned_to__id")

    manufacturer = django_filters.UUIDFilter(field_name="manufacturer__id")
    model = django_filters.UUIDFilter(field_name="model__id")

    is_disposed = django_filters.BooleanFilter(field_name="is_disposed")
    created_by = django_filters.UUIDFilter(field_name="created_by__id")

    # Extended filtering capabilities can be added here
    asset_tags = filters.BaseInFilter(
        field_name="asset_tag", 
        lookup_expr="in",
        help_text="Filter by multiple asset tags"
    )

    rfid_epc_ids = filters.BaseInFilter(
        field_name="rfid_epc_id",
        lookup_expr="in",
        help_text="Filter by multiple RFID EPC IDs"
    )

    locations = filters.BaseInFilter(
        field_name="location__id", 
        lookup_expr="in",
        help_text="Filter by multiple location IDs"
    )
    departments = filters.BaseInFilter(
        field_name="department__id", 
        lookup_expr="in",
        help_text="Filter by multiple department IDs"
    )
    assigned_tos = filters.BaseInFilter(
        field_name="assigned_to__id",
        lookup_expr="in",
        help_text="Filter by multiple assigned user IDs"
    )
    asset_categories = filters.BaseInFilter(
        field_name="asset_category__id",
        lookup_expr="in",
        help_text="Filter by multiple asset category IDs"
    )
    asset_conditions = filters.BaseInFilter(
        field_name="asset_condition__id",
        lookup_expr="in",
        help_text="Filter by multiple asset condition IDs"
    )
    asset_statuses = filters.BaseInFilter(
        field_name="asset_status__id",
        lookup_expr="in",
        help_text="Filter by multiple asset status IDs"
    )
    manufacturers = filters.BaseInFilter(
        field_name="manufacturer__id",
        lookup_expr="in",
        help_text="Filter by multiple manufacturer IDs"
    )
    models = filters.BaseInFilter(
        field_name="model__id",
        lookup_expr="in",
        help_text="Filter by multiple model IDs"
    )
    parent_assets = filters.BaseInFilter(
        field_name="parent_asset__id",
        lookup_expr="in",
        help_text="Filter by multiple parent asset IDs"
    )
    created_by = filters.BaseInFilter(
        field_name="created_by__id",
        lookup_expr="in",
        help_text="Filter by multiple created by user IDs"
    )


    class Meta:
        model = Asset
        fields = [
            "asset_name",
            "asset_tag",
            "serial_number",
            "purchase_date",
            "created_at",
            "purchase_value",
            "current_value",
            "company",
            "asset_category",
            "asset_status",
            "asset_condition",
            "manufacturer",
            "model",
            "location",
            "department",
            "assigned_to",
            "is_disposed",
            "asset_tags",
            "locations",
            "departments",
            "assigned_tos",
            "asset_categories",
            "asset_conditions",
            "asset_statuses",
            "manufacturers",
            "models",
            "parent_assets",
            "created_by",
        ]


class AssetCategoryFilter(django_filters.FilterSet):
    """
    FilterSet for AssetCategory model.
    """

    name = django_filters.CharFilter(lookup_expr='icontains')
    description = django_filters.CharFilter(lookup_expr='icontains')
    parent_category = django_filters.UUIDFilter(field_name="parent_category__id")
    parent_category_name = django_filters.CharFilter(field_name="parent_category__name", lookup_expr='icontains')

    class Meta:
        model = AssetCategory
        fields = [
            "name",
            "description",
            "parent_category",
            "parent_category_name",
        ]

class ManufacturerFilter(django_filters.FilterSet):
    """
    FilterSet for Manufacturer model.
    """

    name = django_filters.CharFilter(lookup_expr='icontains')
    description = django_filters.CharFilter(lookup_expr='icontains')
    website = django_filters.CharFilter(lookup_expr='icontains')
    contact_email = django_filters.CharFilter(lookup_expr='icontains')
    contact_phone = django_filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = Manufacturer
        fields = [
            "name",
            "description",
            "website",
            "contact_email",
            "contact_phone",
        ]
