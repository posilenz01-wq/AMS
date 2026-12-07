import django_filters
from django_filters import rest_framework as filters
from apps.audits.models import (
    AuditRequest, AuditAsset, AuditScope, AuditStatus, AuditType, AuditAssetStatus, AuditScanType
)


class AuditRequestFilter(django_filters.FilterSet):
    # Basic text filters
    name = django_filters.CharFilter(field_name='name', lookup_expr='icontains', help_text="Filter by audit request name (case-insensitive, partial match)")
    visible_fields = django_filters.CharFilter(field_name='visible_fields', lookup_expr='icontains', help_text="Filter by visible fields (case-insensitive, partial match)")

    # Single-value choices
    audit_type  = django_filters.ChoiceFilter(choices=AuditType.choices)
    audit_scope = django_filters.ChoiceFilter(choices=AuditScope.choices)
    status      = django_filters.ChoiceFilter(choices=AuditStatus.choices)

    # Multi-value choices (comma-separated)
    audit_types  = django_filters.BaseInFilter(field_name="audit_type",  lookup_expr="in")
    audit_scopes = django_filters.BaseInFilter(field_name="audit_scope", lookup_expr="in")
    statuses     = django_filters.BaseInFilter(field_name="status",      lookup_expr="in")

    # Date ranges
    start_date = django_filters.DateFromToRangeFilter()
    end_date   = django_filters.DateFromToRangeFilter()
    created_at = django_filters.DateFromToRangeFilter()
    updated_at = django_filters.DateFromToRangeFilter()

    # Explicit date bounds (legacy param names)
    start_date_after  = django_filters.DateFilter(field_name="start_date", lookup_expr="gte")
    start_date_before = django_filters.DateFilter(field_name="start_date", lookup_expr="lte")
    end_date_after    = django_filters.DateFilter(field_name="end_date",   lookup_expr="gte")
    end_date_before   = django_filters.DateFilter(field_name="end_date",   lookup_expr="lte")

    # User FK — single
    created_by       = django_filters.UUIDFilter(field_name="created_by__id")
    assigned_auditor = django_filters.UUIDFilter(field_name="assigned_auditor__id")
    re_verifier      = django_filters.UUIDFilter(field_name="re_verifier__id")

    # User FK — multiple
    created_bys       = django_filters.BaseInFilter(field_name="created_by__id",       lookup_expr="in")
    assigned_auditors = django_filters.BaseInFilter(field_name="assigned_auditor__id", lookup_expr="in")
    re_verifiers      = django_filters.BaseInFilter(field_name="re_verifier__id",      lookup_expr="in")

    # ── Runtime-compatible params (operator suffix) ────────────────────────
    # These match the param keys the frontend sends when cf=true is active.
    # Double-underscore in the middle is fine — Python only mangles identifiers
    # that *start* with __ (e.g. __name), so name__icontains is untouched.
    name__icontains    = django_filters.CharFilter(field_name='name',        lookup_expr='icontains')
    audit_type__exact  = django_filters.CharFilter(field_name='audit_type',  lookup_expr='exact')
    audit_scope__exact = django_filters.CharFilter(field_name='audit_scope', lookup_expr='exact')
    status__exact      = django_filters.CharFilter(field_name='status',      lookup_expr='exact')
    start_date__gte    = django_filters.DateFilter(field_name='start_date',  lookup_expr='gte')
    start_date__lte    = django_filters.DateFilter(field_name='start_date',  lookup_expr='lte')
    end_date__gte      = django_filters.DateFilter(field_name='end_date',    lookup_expr='gte')
    end_date__lte      = django_filters.DateFilter(field_name='end_date',    lookup_expr='lte')
    created_at__gte    = django_filters.DateFilter(field_name='created_at',  lookup_expr='gte')
    created_at__lte    = django_filters.DateFilter(field_name='created_at',  lookup_expr='lte')
    updated_at__gte    = django_filters.DateFilter(field_name='updated_at',  lookup_expr='gte')
    updated_at__lte    = django_filters.DateFilter(field_name='updated_at',  lookup_expr='lte')

    class Meta:
        model = AuditRequest
        fields = [
            "name",
            "visible_fields",
            "audit_type",
            "audit_scope",
            "status",
            "audit_types",
            "audit_scopes",
            "statuses",
            "start_date",
            "end_date",
            "created_at",
            "updated_at",
            "start_date_after",
            "start_date_before",
            "end_date_after",
            "end_date_before",
            "created_by",
            "assigned_auditor",
            "re_verifier",
            "created_bys",
            "assigned_auditors",
            "re_verifiers",
        ]

class AuditAssetFilter(django_filters.FilterSet):
    asset_name = django_filters.CharFilter(field_name="asset__asset_name", lookup_expr="icontains")
    asset_tag = django_filters.CharFilter(field_name="asset__asset_tag", lookup_expr="icontains")
    asset_tags = filters.BaseInFilter(field_name="asset__asset_tag", lookup_expr="in")
    rfid_epc_id = django_filters.CharFilter(field_name="asset__rfid_epc_id", lookup_expr="icontains")
    rfid_epc_ids = filters.BaseInFilter(field_name="asset__rfid_epc_id", lookup_expr="in")
    status = django_filters.ChoiceFilter(choices=AuditAssetStatus.choices)
    scan_type = django_filters.ChoiceFilter(choices=AuditScanType.choices)
    verified_at = django_filters.DateFromToRangeFilter()
    remarks = django_filters.CharFilter(field_name="remarks", lookup_expr="icontains")
    is_extra_asset = django_filters.BooleanFilter()
    reverified_at = django_filters.DateFromToRangeFilter()

    audit_requests = django_filters.BaseInFilter(field_name="audit_request", lookup_expr="in")
    assets = django_filters.BaseInFilter(field_name="asset", lookup_expr="in")
    verified_bys = django_filters.BaseInFilter(field_name="verified_by", lookup_expr="in")
    reverified_bys = django_filters.BaseInFilter(field_name="reverified_by", lookup_expr="in")

    class Meta:
        model = AuditAsset
        fields = [
            "audit_request",
            "asset",
            "asset_name",
            "asset_tag",
            "asset_tags",
            "rfid_epc_id",
            "rfid_epc_ids",
            "status",
            "scan_type",
            "verified_by",
            "verified_at",
            "remarks",
            "is_extra_asset",
            "reverified_by",
            "reverified_at",
            "audit_requests",
            "assets",
            "verified_bys",
            "reverified_bys",
        ]