"""
Filters for asset disposals.
"""

import django_filters
from django_filters import rest_framework as filters
from apps.assets.models import Asset
from apps.assets.disposals.models import AssetDisposalRequest, AssetDisposalRequestDetail


class AssetDisposalRequestFilter(django_filters.FilterSet):
    """
    FilterSet for asset disposal requests with support for multiple asset tags.
    """

    asset_name = django_filters.CharFilter(
        field_name="details__asset__asset_name",
        lookup_expr='icontains',
        help_text="Filter by asset name (case-insensitive)"
    )

    asset_tag = django_filters.CharFilter(
        field_name="details__asset__asset_tag",
        lookup_expr='icontains',
        help_text="Filter by asset tag (case-insensitive)"
    )

    asset_tags = filters.BaseInFilter(
        field_name="details__asset__asset_tag",
        lookup_expr="in",
        help_text="Filter by one or multiple asset tags (comma-separated)"
    )

    asset_categories = filters.BaseInFilter(
        field_name="details__asset__asset_category__id",
        lookup_expr="in",
        help_text="Filter by one or multiple asset categories (comma-separated IDs)"
    )

    locations = filters.BaseInFilter(
        field_name="details__asset__location__id",
        lookup_expr="in",
        help_text="Filter by one or multiple locations (comma-separated IDs)"
    )

    departments = filters.BaseInFilter(
        field_name="details__asset__department__id",
        lookup_expr="in",
        help_text="Filter by one or multiple departments (comma-separated IDs)"
    )

    disposal_date = filters.DateFilter(
        field_name="details__disposal_date",
        help_text="Filter by disposal date"
    )

    disposal_date_after = filters.DateFilter(
        field_name="details__disposal_date",
        lookup_expr="gte",
        help_text="Filter by disposal date after (inclusive)"
    )

    disposal_date_before = filters.DateFilter(
        field_name="details__disposal_date",
        lookup_expr="lte",
        help_text="Filter by disposal date before (inclusive)"
    )

    reason = django_filters.CharFilter(
        field_name="details__reason",
        lookup_expr='icontains'
    )

    created_at_after = filters.DateFilter(
        field_name="created_at",
        lookup_expr="date__gte"
    )

    created_at_before = filters.DateFilter(
        field_name="created_at",
        lookup_expr="date__lte"
    )

    class Meta:
        model = AssetDisposalRequest
        fields = [
            "status",
            "created_by",
            "asset_name",
            "asset_tag",
            "asset_tags",
            "asset_categories",
            "locations",
            "departments",
            "disposal_date",
            "disposal_date_after",
            "disposal_date_before",
            "reason",
            "created_at_after",
            "created_at_before",
        ]


class AssetDisposalListFilter(django_filters.FilterSet):

    asset_name = django_filters.CharFilter(
        field_name="asset__asset_name",
        lookup_expr='icontains',
        help_text="Filter by asset name (case-insensitive)"
    )

    serial_number = django_filters.CharFilter(
        field_name="asset__serial_number",
        lookup_expr='icontains',
        help_text="Filter by serial number (case-insensitive)"
    )

    asset_tag = django_filters.CharFilter(
        field_name="asset__asset_tag",
        lookup_expr='icontains',
        help_text="Filter by asset tag (case-insensitive)"
    )

    asset_tags = filters.BaseInFilter(
        field_name="asset__asset_tag",
        lookup_expr="in",
        help_text="Filter by one or multiple asset tags (comma-separated)"
    )

    rfid_epc_id = django_filters.CharFilter(
        field_name="asset__rfid_epc_id",
        lookup_expr='iexact',
        help_text="Filter by RFID EPC ID (case-insensitive)"
    )

    rfid_epc_ids = filters.BaseInFilter(
        field_name="asset__rfid_epc_id",
        lookup_expr="in",
        help_text="Filter by one or multiple RFID EPC IDs (comma-separated)"
    )

    asset_categories = filters.BaseInFilter(
        field_name="asset__asset_category__id",
        lookup_expr="in",
        help_text="Filter by one or multiple asset categories (comma-separated IDs)"
    )

    locations = filters.BaseInFilter(
        field_name="asset__location__id",
        lookup_expr="in",
        help_text="Filter by one or multiple locations (comma-separated IDs)"
    )

    departments = filters.BaseInFilter(
        field_name="asset__department__id",
        lookup_expr="in",
        help_text="Filter by one or multiple departments (comma-separated IDs)"
    )

    disposal_date = filters.DateFromToRangeFilter(
        field_name="disposal_date",
        help_text="Filter by disposal date"
    )

    disposal_date_after = filters.DateFilter(
        field_name="disposal_date",
        lookup_expr="gte",
        help_text="Filter by disposal date after (inclusive)"
    )

    disposal_date_before = filters.DateFilter(
        field_name="disposal_date",
        lookup_expr="lte",
        help_text="Filter by disposal date before (inclusive)"
    )

    reason = django_filters.CharFilter(
        field_name="reason",
        lookup_expr="icontains",
        help_text="Filter by disposal reason (case-insensitive)"
    )

    reasons = filters.BaseInFilter(
        field_name="reason",
        lookup_expr="in",
        help_text="Filter by one or multiple disposal reasons (comma-separated)"
    )

    comments = django_filters.CharFilter(
        field_name="comments",
        lookup_expr="icontains",
        help_text="Filter by comments (case-insensitive)"
    )

    requested_by = django_filters.CharFilter(
        field_name="asset_disposal_request__created_by__first_name",
        lookup_expr='icontains',
        help_text="Filter by requested by user name (case-insensitive)"
    )

    requested_bys = filters.BaseInFilter(
        field_name="asset_disposal_request__created_by__id",
        lookup_expr="in",
        help_text="Filter by one or multiple requested by users (comma-separated IDs)"
    )

    status = django_filters.CharFilter(
        field_name="asset_disposal_request__status",
        lookup_expr='icontains',
        help_text="Filter by disposal request status (case-insensitive)"
    )

    statuses = filters.BaseInFilter(
        field_name="asset_disposal_request__status",
        lookup_expr="in",
        help_text="Filter by one or multiple statuses (comma-separated)"
    )

    created_at = filters.DateFromToRangeFilter(
        field_name="asset_disposal_request__created_at",
    )

    created_at_after = filters.DateFilter(
        field_name="asset_disposal_request__created_at",
        lookup_expr="gte",
        help_text="Filter by creation date after (inclusive)"
    )

    created_at_before = filters.DateFilter(
        field_name="asset_disposal_request__created_at",
        lookup_expr="lte",
        help_text="Filter by creation date before (inclusive)"
    )

    # ── Number range filters for value columns ────────────────────────────────
    # These match the filter_key__gte / filter_key__lte params the frontend
    # sends when the user uses the number range filter on these columns.

    sold_value__gte = filters.NumberFilter(
        field_name="sold_value",
        lookup_expr="gte",
        help_text="Filter by sold value greater than or equal to"
    )

    sold_value__lte = filters.NumberFilter(
        field_name="sold_value",
        lookup_expr="lte",
        help_text="Filter by sold value less than or equal to"
    )

    calculated_depreciation_value__gte = filters.NumberFilter(
        field_name="calculated_depreciation_value",
        lookup_expr="gte",
        help_text="Filter by depreciation value greater than or equal to"
    )

    calculated_depreciation_value__lte = filters.NumberFilter(
        field_name="calculated_depreciation_value",
        lookup_expr="lte",
        help_text="Filter by depreciation value less than or equal to"
    )

    asset__purchase_value__gte = filters.NumberFilter(
        field_name="asset__purchase_value",
        lookup_expr="gte",
        help_text="Filter by purchase value greater than or equal to"
    )

    asset__purchase_value__lte = filters.NumberFilter(
        field_name="asset__purchase_value",
        lookup_expr="lte",
        help_text="Filter by purchase value less than or equal to"
    )

    class Meta:
        model = AssetDisposalRequestDetail
        fields = [
            "asset_name",
            "serial_number",
            "asset_tag",
            "asset_tags",
            "rfid_epc_id",
            "rfid_epc_ids",
            "asset_categories",
            "locations",
            "departments",
            "disposal_date",
            "disposal_date_after",
            "disposal_date_before",
            "reason",
            "reasons",
            "comments",
            "requested_by",
            "requested_bys",
            "status",
            "statuses",
            "created_at",
            "created_at_after",
            "created_at_before",
            # value range filters
            "sold_value__gte",
            "sold_value__lte",
            "calculated_depreciation_value__gte",
            "calculated_depreciation_value__lte",
            "asset__purchase_value__gte",
            "asset__purchase_value__lte",
        ]