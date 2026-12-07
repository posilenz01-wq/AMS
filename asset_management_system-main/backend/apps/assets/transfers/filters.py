import django_filters
from django_filters import rest_framework as filters
from django.db.models import Q
from apps.assets.transfers.models import AssetTransferRequest, TransferStatus, AssetTransferRequestDetail


class AssetTransferRequestFilter(django_filters.FilterSet):
    """
    Filter for AssetTransferRequest model.
    Adds support for filtering by date range and status.
    """
    from_date = django_filters.DateFilter(field_name='created_at', lookup_expr='gte')
    to_date = django_filters.DateFilter(field_name='created_at', method='filter_to_date')
    status = django_filters.CharFilter(method='filter_status')
    asset_name = django_filters.CharFilter(field_name='details__asset__asset_name', lookup_expr='icontains')
    asset_tag = django_filters.CharFilter(field_name='details__asset__asset_tag', lookup_expr='icontains')
    asset_tags = filters.BaseInFilter(field_name='details__asset__asset_tag', lookup_expr='in')
    manufacturers = filters.BaseInFilter(field_name='details__asset__manufacturer__id', lookup_expr='in')
    models = filters.BaseInFilter(field_name='details__asset__model__id', lookup_expr='in')
    serial_number = django_filters.CharFilter(field_name='details__asset__serial_number', lookup_expr='icontains')
    from_locations = filters.BaseInFilter(field_name='details__asset__location__id', lookup_expr='in')
    to_locations = filters.BaseInFilter(field_name='details__to_location__id', lookup_expr='in')

    class Meta:
        model = AssetTransferRequest
        fields = [
            'status',
            'from_date',
            'to_date',
            'asset_name',
            'asset_tag',
            'asset_tags',
            'manufacturers',
            'models',
            'serial_number',
            'from_locations',
            'to_locations',
            'created_by'
        ]

    def filter_status(self, queryset, name, value):
        if value:
            valid_statuses = [choice[0] for choice in TransferStatus.choices]
            if value in valid_statuses:
                return queryset.filter(status=value)
        return queryset

    def filter_to_date(self, queryset, name, value):
        if value:
            from datetime import datetime, time, timezone
            end_of_day = datetime.combine(value, time.max, tzinfo=timezone.utc)
            return queryset.filter(created_at__lte=end_of_day)
        return queryset


class AssetTransferListFilter(django_filters.FilterSet):
    """
    FilterSet for AssetTransferListView (model: AssetTransferRequestDetail).
    Every column in asset_transfer_table_config has a corresponding filter here.
    """

    # ── Request meta ──────────────────────────────────────────────────────────

    created_at = django_filters.DateFromToRangeFilter(
        field_name='transfer_request__created_at'
    )
    status = django_filters.CharFilter(
        field_name='transfer_request__status',
        lookup_expr='iexact'
    )
    statuses = filters.BaseInFilter(
        field_name='transfer_request__status',
        lookup_expr='in'
    )

    # ── Asset identity ────────────────────────────────────────────────────────

    asset_name = filters.CharFilter(
        field_name='asset__asset_name',
        lookup_expr='icontains'
    )
    asset_tag = filters.CharFilter(
        field_name='asset__asset_tag',
        lookup_expr='icontains'
    )
    asset_tags = filters.BaseInFilter(
        field_name='asset__asset_tag',
        lookup_expr='in'
    )
    rfid_epc_id = filters.CharFilter(
        field_name='asset__rfid_epc_id',
        lookup_expr='icontains'
    )
    rfid_epc_ids = filters.BaseInFilter(
        field_name='asset__rfid_epc_id',
        lookup_expr='in'
    )
    serial_number = filters.CharFilter(
        field_name='asset__serial_number',
        lookup_expr='icontains'
    )

    # ── Asset relations ───────────────────────────────────────────────────────

    asset_categories = filters.BaseInFilter(
        field_name='asset__asset_category__id',
        lookup_expr='in'
    )
    asset_statuses = filters.BaseInFilter(
        field_name='asset__asset_status__id',
        lookup_expr='in'
    )

    asset_locations = filters.BaseInFilter(
        field_name='asset__location__id',
        lookup_expr='in'
    )

    asset_departments = filters.BaseInFilter(
        field_name='asset__department__id',
        lookup_expr='in'
    )

    # ── Asset number ranges ───────────────────────────────────────────────────

    asset__purchase_value__gte = filters.NumberFilter(
        field_name='asset__purchase_value',
        lookup_expr='gte'
    )
    asset__purchase_value__lte = filters.NumberFilter(
        field_name='asset__purchase_value',
        lookup_expr='lte'
    )

    # ── Source side ───────────────────────────────────────────────────────────

    from_locations = django_filters.BaseInFilter(
        field_name='from_location',
        lookup_expr='in'
    )
    current_custodians = django_filters.BaseInFilter(
        field_name='current_custodian',
        lookup_expr='in'
    )
    current_departments = django_filters.BaseInFilter(
        field_name='current_department',
        lookup_expr='in'
    )

    # ── Destination side ──────────────────────────────────────────────────────

    to_locations = django_filters.BaseInFilter(
        field_name='transfer_request__to_location',
        lookup_expr='in'
    )
    target_departments = django_filters.BaseInFilter(
        field_name='transfer_request__target_department',
        lookup_expr='in'
    )
    target_custodians = django_filters.BaseInFilter(
        field_name='transfer_request__target_custodian',
        lookup_expr='in'
    )

    # ── Transfer cost range ───────────────────────────────────────────────────

    transfer_request__transfer_cost__gte = filters.NumberFilter(
        field_name='transfer_request__transfer_cost',
        lookup_expr='gte'
    )
    transfer_request__transfer_cost__lte = filters.NumberFilter(
        field_name='transfer_request__transfer_cost',
        lookup_expr='lte'
    )

    # ── Requested date range ─────────────────────────────────────────────────

    transfer_request__created_at__gte = filters.DateFilter(
        field_name='transfer_request__created_at',
        lookup_expr='gte'
    )

    transfer_request__created_at__lte = filters.DateFilter(
        field_name='transfer_request__created_at',
        lookup_expr='lte'
    )

    # ── Completed date range ──────────────────────────────────────────────────

    transfer_request__completed_at__gte = filters.DateFilter(
        field_name='transfer_request__completed_at',
        lookup_expr='gte'
    )
    transfer_request__completed_at__lte = filters.DateFilter(
        field_name='transfer_request__completed_at',
        lookup_expr='lte'
    )

    # ── Text search on hidden fields ──────────────────────────────────────────

    reason = django_filters.CharFilter(
        field_name='transfer_request__reason',
        lookup_expr='icontains'
    )
    comments = django_filters.CharFilter(
        field_name='transfer_request__comments',
        lookup_expr='icontains'
    )

    # ── Filter by multiple reasons (comma-separated) ─────────────────────────────

    reasons = filters.BaseInFilter(
        field_name='transfer_request__reason',
        lookup_expr='in'
    )

    class Meta:
        model = AssetTransferRequestDetail
        fields = [
            # Request meta
            'created_at', 'status', 'statuses',
            # Asset identity
            'asset_name', 'asset_tag', 'asset_tags', 'rfid_epc_id', 'rfid_epc_ids', 'serial_number',
            # Asset relations
            'asset_categories', 'asset_statuses', 'asset_locations', 'asset_departments',
            # Asset number ranges
            'asset__purchase_value__gte', 'asset__purchase_value__lte',
            # Source
            'from_locations', 'current_custodians', 'current_departments',
            # Destination
            'to_locations', 'target_departments', 'target_custodians',
            # Transfer cost range
            'transfer_request__transfer_cost__gte', 'transfer_request__transfer_cost__lte',
            # Requested date range
            'transfer_request__created_at__gte', 'transfer_request__created_at__lte',
            # Completed date range
            'transfer_request__completed_at__gte', 'transfer_request__completed_at__lte',
            # Text fields
            'reason', 'comments',
            # Multiple reasons
            'reasons',
        ]