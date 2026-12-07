"""
All generic report TableConfig registrations — model-driven via ModelTableConfigGenerator.

Column schemas are derived from the underlying Django model so that:
  - All non-excluded model fields appear as columns (hidden by default, user-toggleable).
  - Custom field columns for asset-based reports (1–4) are automatically injected at
    request time by schema_generator._inject_custom_fields() via content_type_label.
  - Computed / annotated fields (sno, asset_valuation, utilization_percentage, etc.)
    are declared as extra_columns appended after the model-derived columns.

Column key contract for detail-model reports (5–10)
----------------------------------------------------
The underlying serialisers output flat / aliased structures (e.g. ``asset_tag``,
``requestor_detail.name``, ``request_date``).  ``column_patches`` renames the
generator's nested keys to match those serialiser output keys while preserving the
auto-derived ``filter_key`` and ``sort_key`` ORM paths.

Queryset factories and ``register_report()`` calls are unchanged.
"""
from __future__ import annotations

from django.db.models import BooleanField, Case, F, Prefetch, Q, Sum, Value, When, Window
from django.db.models.functions import RowNumber
from django.utils import timezone

# ── models ───────────────────────────────────────────────────────────────────
from apps.assets.models import Asset
from apps.assets.transfers.models import AssetTransferRequestDetail
from apps.assets.disposals.models import AssetDisposalRequestDetail
from apps.workflows.models_transaction import ApprovalTask, ApprovalStatus as WFApprovalStatus
from apps.audits.models import AuditAsset, AuditRequest
from apps.schedule.models import Activity
from apps.rfid.models import MovementSession, MovementTracking, ReaderType

# ── serializers ──────────────────────────────────────────────────────────────
from apps.reporting.report_serializers import (
    ReportAssetLiveSerializer,
    ReportAssetValuationSerializer,
    ReportAssetTaggingSerializer,
    ReportAssetUtilizationSerializer,
    ReportAssetTransferSerializer,
    ReportAssetDisposalSerializer,
    ReportAuditAssetSerializer,
    ReportAuditAssetV1Serializer,
    ReportAuditRequestSerializer,
    ReportActivityCostSerializer,
    ReportActivitySLASerializer,
    ReportAssetLocationMismatchSerializer,
    ReportReaderWiseAssetSerializer,
    ReportUnregisteredAssetMovementSerializer,
)

# ── table_config ─────────────────────────────────────────────────────────────
from apps.table_config.registry import ColumnConfig
from apps.table_config.services.model_generator import ModelTableConfigGenerator

# ── report registry ──────────────────────────────────────────────────────────
from apps.reporting.report_registry import ReportConfig, register as register_report

# ── report permissions ────────────────────────────────────────────────────────
from apps.reporting.permissions import (
    HasAssetReportPermission,
    HasAssetTransferReportPermission,
    HasAssetDisposalReportPermission,
    HasAuditReportPermission,
    HasActivityReportPermission,
)

# ── role access helper ────────────────────────────────────────────────────────
from apps.core.permissions.role_access import has_admin_role_access


# ---------------------------------------------------------------------------
# Shared helper — builds role-scoped asset queryset
# ---------------------------------------------------------------------------

def _scoped_asset_queryset(user):
    """Return an Asset queryset filtered to the user's role-based access."""
    location_ids: set = set()
    asset_category_ids: set = set()
    asset_statuses_ids: set = set()
    department_ids: set = set()

    if user:
        for role_assignment in user.role_assignments.all():
            for la in role_assignment.role.location_access.all():
                location_ids.add(la.location_id)
            for ca in role_assignment.role.category_access.all():
                asset_category_ids.add(ca.category_id)
            for sv in role_assignment.role.status_visibility.all():
                asset_statuses_ids.add(sv.status_id)
            for da in role_assignment.role.department_access.all():
                department_ids.add(da.department_id)

    qs = Asset.objects.filter(is_disposed=False)
    if user and not has_admin_role_access(user):
        qs = qs.filter(
            location_id__in=location_ids,
            asset_category_id__in=asset_category_ids,
            asset_status_id__in=asset_statuses_ids,
            department_id__in=department_ids,
        )
    return qs


# ---------------------------------------------------------------------------
# Shared extra-column helpers and report-wide exclusions
# ---------------------------------------------------------------------------

def _sno_col() -> ColumnConfig:
    """Return a fresh sno (serial number) ColumnConfig for extra_columns."""
    return ColumnConfig(
        key="sno",
        label="S.No",
        order=1,
        visible=True,
        filter_key="",
        sort_key="",
        filter_type="text",
        cell_type="number",
    )


# Fields excluded from every asset-based report (additive to global defaults:
# id, company, is_deleted, lft, rght, tree_id, level, custom_fields, history).
_ASSET_COMMON_EXCLUDE: set[str] = {
    "is_disposed",                             # always False in active-asset reports
    "accumulated_depreciation_opening_balance",
    "assigned_to_email",                       # redundant with assigned_to FK
    "asset_type",                              # legacy field, excluded across asset configs
    "documents",                               # GenericRelation — not surfaced in reports
}


# ===========================================================================
# 1. Asset Live Report
# ===========================================================================

def _asset_live_queryset(user=None):
    return (
        _scoped_asset_queryset(user)
        .select_related(
            "asset_category", "department", "location", "parent_asset",
            "asset_status", "asset_condition", "manufacturer", "model",
            "assigned_to", "created_by", "updated_by", "company",
        )
        .prefetch_related("financial_info", "warranties", "purchase_info")
        .annotate(sno=Window(expression=RowNumber(), order_by=F("created_at").desc()))
        .order_by("-created_at")
    )


ModelTableConfigGenerator.generate_and_register(
    model_class=Asset,
    name="report_asset_live",
    label="Asset Live Report",
    content_type_label="assets.asset",
    page_size=20,
    exclude_fields=_ASSET_COMMON_EXCLUDE,
    fk_display_fields={
        "parent_asset": "asset_tag", 
        "location": "location_hierarchy",
    },
    visible_by_default={
        "asset_tag", "asset_name",
        "asset_category", "department", "location",
        "asset_status", "manufacturer", "model",
        "assigned_to", "created_at", "created_by",
    },
    column_patches={
        "assigned_to_detail.name": {"label": "Custodian"},
        "created_at":              {"label": "Creation Date"},
    },
    extra_columns=[
        _sno_col(),
        # parent_asset FK exposes asset_tag as primary leaf; also surface asset_name.
        ColumnConfig(
            key="parent_asset_detail.asset_name",
            label="Parent Asset Name",
            order=95,
            visible=False,
            filter_key="parent_asset__asset_name",
            sort_key="parent_asset__asset_name",
            filter_type="text",
        ),
    ],
)
register_report("report_asset_live", ReportConfig(
    queryset_factory=_asset_live_queryset,
    serializer_class=ReportAssetLiveSerializer,
    permission_class=HasAssetReportPermission,
))


# ===========================================================================
# 2. Asset Valuation Report
# ===========================================================================

def _asset_valuation_queryset(user=None):
    return (
        _scoped_asset_queryset(user)
        .select_related("asset_category", "location", "created_by", "purchase_info", "financial_info")
        .annotate(sno=Window(expression=RowNumber(), order_by=F("created_at").desc()))
        .order_by("-created_at")
    )


ModelTableConfigGenerator.generate_and_register(
    model_class=Asset,
    name="report_asset_valuation",
    label="Asset Valuation Report",
    content_type_label="assets.asset",
    page_size=20,
    exclude_fields=_ASSET_COMMON_EXCLUDE | {
        "rfid_epc_id", "parent_asset",
        "asset_condition", "asset_status",
        "manufacturer", "model",
        "department", "assigned_to", "updated_by",
    },
    fk_display_fields={
        "location": "location_hierarchy",
    },
    visible_by_default={
        "asset_tag", "asset_name", "description",
        "asset_category", "location",
        "purchase_value", "current_value",
        "created_at", "created_by",
    },
    column_patches={
        "created_at": {"label": "Creation Date"},
    },
    extra_columns=[
        _sno_col(),
        # Computed net-book value via depreciation service — not a DB column.
        ColumnConfig(
            key="asset_valuation",
            label="Valuation",
            order=75,
            visible=True,
            filter_key="",
            sort_key="",
            filter_type="text",
            cell_type="number",
        ),
    ],
)
register_report("report_asset_valuation", ReportConfig(
    queryset_factory=_asset_valuation_queryset,
    serializer_class=ReportAssetValuationSerializer,
    permission_class=HasAssetReportPermission,
))


# ===========================================================================
# 3. Asset Tagging Report
# ===========================================================================

def _asset_tagging_queryset(user=None):
    return (
        _scoped_asset_queryset(user)
        .select_related("asset_category", "location", "created_by")
        .annotate(sno=Window(expression=RowNumber(), order_by=F("created_at").desc()))
        .order_by("-created_at")
    )


ModelTableConfigGenerator.generate_and_register(
    model_class=Asset,
    name="report_asset_tagging",
    label="Asset Tagging Report",
    content_type_label="assets.asset",
    page_size=20,
    exclude_fields=_ASSET_COMMON_EXCLUDE | {
        "parent_asset", "asset_condition", "asset_status",
        "manufacturer", "model",
        "department", "assigned_to", "updated_by",
        "purchase_value", "current_value", "purchase_date",
    },
    fk_display_fields={
        "location": "location_hierarchy",
    },
    visible_by_default={
        "asset_tag", "asset_name", "description",
        "asset_category", "location",
        "rfid_epc_id",
        "created_at", "created_by",
    },
    column_patches={
        "created_at":  {"label": "Creation Date"},
        "rfid_epc_id": {"label": "RFID EPC ID"},
    },
    extra_columns=[_sno_col()],
)
register_report("report_asset_tagging", ReportConfig(
    queryset_factory=_asset_tagging_queryset,
    serializer_class=ReportAssetTaggingSerializer,
    permission_class=HasAssetReportPermission,
))


# ===========================================================================
# 4. Asset Utilization Report
# ===========================================================================

def _asset_utilization_queryset(user=None):
    return (
        _scoped_asset_queryset(user)
        .select_related("asset_category", "department", "location", "asset_status")
        .annotate(sno=Window(expression=RowNumber(), order_by=F("created_at").desc()))
        .order_by("-created_at")
    )


ModelTableConfigGenerator.generate_and_register(
    model_class=Asset,
    name="report_asset_utilization",
    label="Asset Utilization Report",
    content_type_label="assets.asset",
    page_size=20,
    exclude_fields=_ASSET_COMMON_EXCLUDE | {
        "rfid_epc_id", "parent_asset",
        "asset_condition",
        "manufacturer", "model",
        "assigned_to", "updated_by",
        "purchase_value", "current_value", "purchase_date",
    },
    fk_display_fields={
        "location": "location_hierarchy",
    },
    visible_by_default={
        "asset_tag", "asset_name", "description",
        "asset_category", "department", "location",
        "created_at",
    },
    column_patches={
        "created_at": {"label": "Creation Date"},
    },
    extra_columns=[
        _sno_col(),
        # Computed from asset status-history — not a DB column.
        ColumnConfig(
            key="utilization_percentage",
            label="Utilization %",
            order=85,
            visible=True,
            filter_key="",
            sort_key="",
            filter_type="text",
            cell_type="number",
        ),
    ],
)
register_report("report_asset_utilization", ReportConfig(
    queryset_factory=_asset_utilization_queryset,
    serializer_class=ReportAssetUtilizationSerializer,
    permission_class=HasAssetReportPermission,
))


# ===========================================================================
# 5. Asset Transfer Report
# ===========================================================================

def _asset_transfer_queryset(user=None):
    qs = (
        AssetTransferRequestDetail.objects.all()
        .select_related(
            "transfer_request",
            "transfer_request__created_by",
            "transfer_request__to_location",
            "transfer_request__to_location__site",
            "transfer_request__to_location__site__country",
            "transfer_request__to_location__site__state",
            "transfer_request__target_custodian",
            "transfer_request__target_department",
            "transfer_request__company",
            "transfer_request__workflow_instance",
            "asset",
            "asset__asset_category",
            "asset__asset_status",
            "asset__location",
            "asset__location__site",
            "asset__location__site__country",
            "asset__location__site__state",
            "asset__asset_condition",
            "asset__assigned_to",
            "asset__manufacturer",
            "asset__model",
            "from_location",
            "from_location__site",
            "from_location__site__country",
            "from_location__site__state",
            "current_custodian",
            "current_department",
        )
        .prefetch_related(
            Prefetch(
                'transfer_request__workflow_instance__approval_tasks',
                queryset=ApprovalTask.objects.filter(
                    status=WFApprovalStatus.APPROVED,
                    completed_by__isnull=False,
                ).select_related('completed_by').order_by('-completed_date'),
                to_attr='prefetched_approved_tasks',
            )
        )
        .annotate(
            sno=Window(
                expression=RowNumber(),
                order_by=F("transfer_request__created_at").desc(),
            )
        )
        .order_by("-transfer_request__created_at")
    )
    if user and not has_admin_role_access(user):
        accessible_ids = _scoped_asset_queryset(user).values("id")
        tainted = (
            AssetTransferRequestDetail.objects
            .exclude(asset_id__in=accessible_ids)
            .values("transfer_request_id")
            .distinct()
        )
        qs = qs.exclude(transfer_request_id__in=tainted)
    return qs


ModelTableConfigGenerator.generate_and_register(
    model_class=AssetTransferRequestDetail,
    name="report_asset_transfer",
    label="Asset Transfer Report",
    content_type_label="transfers.assettransferrequestdetail",
    page_size=20,
    exclude_fields={"asset", "transfer_request"},
    sub_models={
        "asset": {
            "relation": "o2o",
            "include_fields": {"asset_tag", "asset_name", "asset_category", "asset_status"},
        },
        "transfer_request": {
            "relation": "o2o",
            "include_fields": {
                "created_at", "created_by",
                "to_location", "target_custodian", "target_department",
                "comments", "reason", "status",
            },
        },
    },
    fk_display_fields={
        "current_custodian":                "email",
        "transfer_request.created_by":      "email",
        "transfer_request.target_custodian": "email"
    },
    visible_by_default={
        "asset.asset_tag", "asset.asset_name",
        "asset.asset_category", "asset.asset_status",
        "transfer_request.created_at", "transfer_request.created_by",
        "transfer_request.to_location",
        "transfer_request.target_custodian", "transfer_request.target_department",
        "from_location", "current_custodian", "current_department",
        "transfer_request.reason", "transfer_request.status",
        "approver_detail.name", "approved_on",
    },
    column_patches={
        # ── asset sub-model ───────────────────────────────────────
        "asset_detail.asset_tag":                               {"key": "asset_tag",                       "label": "Asset Tag"},
        "asset_detail.asset_name":                              {"key": "asset_name",                      "label": "Asset Name"},
        "asset_detail.asset_category_detail.name":              {"key": "asset_category_detail.name",      "label": "Category"},
        "asset_detail.asset_status_detail.name":                {"key": "asset_status_detail.name",        "label": "Transfer Status"},
        # ── transfer_request sub-model ──────────────────────────────
        "transfer_request_detail.created_at":                   {"key": "request_date",                    "label": "Request Date",           "cell_type": "date"},
        "transfer_request_detail.created_by_detail.email":      {"key": "requestor_detail.name",           "label": "Requestor"},
        "transfer_request_detail.to_location_detail.name":      {"key": "destination_location_detail.location_hierarchy","label": "Destination Location"},
        "transfer_request_detail.target_custodian_detail.email":{"key": "destination_custodian_detail.name","label": "Destination Custodian"},
        "transfer_request_detail.target_department_detail.name":{"key": "destination_department_detail.name","label": "Destination Department"},
        "transfer_request_detail.comments":                     {"key": "comments",                        "label": "Comments",               "visible": False},
        "transfer_request_detail.reason":                           {"key": "transfer_reason",                 "label": "Transfer Reason"},
        "transfer_request_detail.status":                           {"key": "transfer_status",                 "label": "Request Status"},
        # ── root FK fields ────────────────────────────────────────────
        "from_location_detail.name":                            {"key": "source_location_detail.location_hierarchy",     "label": "Source Location"},
        "current_custodian_detail.email":                       {"key": "source_custodian_detail.name",    "label": "Source Custodian"},
        "current_department_detail.name":                       {"key": "source_department_detail.name",   "label": "Source Department"},
    },
    extra_columns=[
        _sno_col(),
        ColumnConfig(
            key="approver_detail.name",
            label="Approver",
            order=120,
            visible=True,
            filter_key="",
            sort_key="",
            filter_type="text",
            cell_type="textbox",
        ),
        ColumnConfig(
            key="approved_on",
            label="Approved On",
            order=130,
            visible=True,
            filter_key="",
            sort_key="",
            filter_type="date",
            cell_type="date",
        ),
    ],
    extra_cf_injections=[
        {
            "content_type_label": "transfers.assettransferrequest",
            "orm_prefix": "transfer_request__",
            "key_prefix": "transfer_request_detail.",
        },
    ],
)
register_report("report_asset_transfer", ReportConfig(
    queryset_factory=_asset_transfer_queryset,
    serializer_class=ReportAssetTransferSerializer,
    permission_class=HasAssetTransferReportPermission,
))


# ===========================================================================
# 6. Asset Disposal Report
# ===========================================================================

def _asset_disposal_queryset(user=None):
    qs = (
        AssetDisposalRequestDetail.objects.all()
        .select_related(
            "asset_disposal_request",
            "asset_disposal_request__created_by",
            "asset_disposal_request__workflow_instance",
            "asset",
            "asset__asset_category",
            "asset__location",
            "asset__department",
            "asset__manufacturer",
            "asset__model",
            "asset__parent_asset",
            "asset__assigned_to",
            "asset__created_by",
            "asset__updated_by",
        )
        .prefetch_related(
            Prefetch(
                'asset_disposal_request__workflow_instance__approval_tasks',
                queryset=ApprovalTask.objects.filter(
                    status=WFApprovalStatus.APPROVED,
                    completed_by__isnull=False,
                ).select_related('completed_by').order_by('-completed_date'),
                to_attr='prefetched_approved_tasks',
            )
        )
        .annotate(
            sno=Window(
                expression=RowNumber(),
                order_by=F("asset_disposal_request__created_at").desc(),
            )
        )
        .order_by("-disposal_date")
    )
    if user and not has_admin_role_access(user):
        accessible_ids = _scoped_asset_queryset(user).values("id")
        tainted = (
            AssetDisposalRequestDetail.objects
            .exclude(asset_id__in=accessible_ids)
            .values("asset_disposal_request_id")
            .distinct()
        )
        qs = qs.exclude(asset_disposal_request_id__in=tainted)
    return qs


ModelTableConfigGenerator.generate_and_register(
    model_class=AssetDisposalRequestDetail,
    name="report_asset_disposal",
    label="Asset Disposal Report",
    content_type_label="disposals.assetdisposalrequestdetail",
    page_size=20,
    exclude_fields={"asset", "asset_disposal_request", "documents"},
    sub_models={
        "asset": {
            "relation": "o2o",
            "include_fields": {
                "asset_tag", "asset_name", "asset_category",
                "location", "department", "purchase_value",
            },
        },
        "asset_disposal_request": {
            "relation": "o2o",
            "include_fields": {"created_by"},
        },
    },
    fk_display_fields={
        "asset_disposal_request.created_by": "email"
    },
    visible_by_default={
        "asset.asset_tag", "asset.asset_name", "asset.asset_category",
        "asset.location", "asset.department", "asset.purchase_value",
        "asset_disposal_request.created_by",
        "sold_value", "calculated_depreciation_value",
        "disposal_date",
        "approver_detail.name", "approved_on",
    },
    column_patches={
        # ── asset sub-model ───────────────────────────────────────
        "asset_detail.asset_tag":                                    {"key": "asset_tag",                     "label": "Asset Tag"},
        "asset_detail.asset_name":                                   {"key": "asset_name",                    "label": "Asset Name"},
        "asset_detail.asset_category_detail.name":                   {"key": "asset_category_detail.name",    "label": "Category"},
        "asset_detail.location_detail.name":                         {"key": "location_detail.location_hierarchy", "label": "Location"},
        "asset_detail.department_detail.name":                       {"key": "department_detail.name",        "label": "Department"},
        "asset_detail.purchase_value":                               {"key": "purchase_value",                "label": "Purchase Value",   "cell_type": "number"},
        # ── disposal_request sub-model ───────────────────────────────
        "asset_disposal_request_detail.created_by_detail.email":     {"key": "disposal_requestor_detail.name","label": "Requestor"},
        # ── root direct fields ──────────────────────────────────────────
        "disposal_date":             {"key": "date_of_disposal",           "label": "Date of Disposal"},
        "calculated_depreciation_value": {"key": "accumulative_depreciation_value", "label": "Acc. Depreciation", "cell_type": "number"},
        "comments":                  {"visible": False},
    },
    extra_columns=[
        _sno_col(),
        ColumnConfig(
            key="difference",
            label="Difference",
            order=115,
            visible=True,
            filter_key="",
            sort_key="",
            filter_type="text",
            cell_type="number",
        ),
        ColumnConfig(
            key="approver_detail.name",
            label="Approver",
            order=116,
            visible=True,
            filter_key="",
            sort_key="",
            filter_type="text",
            cell_type="textbox",
        ),
        ColumnConfig(
            key="approved_on",
            label="Approved On",
            order=117,
            visible=True,
            filter_key="",
            sort_key="",
            filter_type="date",
            cell_type="date",
        ),
    ],
    extra_cf_injections=[
        {
            "content_type_label": "disposals.assetdisposalrequest",
            "orm_prefix": "asset_disposal_request__",
            "key_prefix": "asset_disposal_request_detail.",
        },
    ],
)
register_report("report_asset_disposal", ReportConfig(
    queryset_factory=_asset_disposal_queryset,
    serializer_class=ReportAssetDisposalSerializer,
    permission_class=HasAssetDisposalReportPermission,
))


# ===========================================================================
# 7. Audit Asset Report  [DEPRECATED — masked; replaced by report_audit_asset_v1]
# ===========================================================================

# def _audit_asset_queryset(user=None):
#     return (
#         AuditAsset.objects.all()
#         .select_related(
#             "audit_request",
#             "asset",
#             "asset__asset_category",
#             "asset__location",
#             "verified_by",
#             "reverified_by",
#         )
#         .annotate(
#             sno=Window(
#                 expression=RowNumber(),
#                 order_by=[
#                     F("audit_request__created_at").desc(),
#                     F("asset__asset_tag"),
#                 ],
#             )
#         )
#         .order_by("-audit_request__created_at", "asset__asset_tag")
#     )
#
#
# ModelTableConfigGenerator.generate_and_register(
#     model_class=AuditAsset,
#     name="report_audit_asset",
#     label="Audit Asset Report",
#     content_type_label="audits.auditasset",
#     page_size=20,
#     exclude_fields={"asset", "audit_request", "specific_config"},
#     sub_models={
#         # Include id so it surfaces as Audit ID column.
#         "audit_request": {
#             "relation": "o2o",
#             "include_fields": {"id", "name", "audit_type"},
#         },
#         "asset": {
#             "relation": "o2o",
#             "include_fields": {"asset_tag", "asset_name", "asset_category", "location"},
#         },
#     },
#     fk_display_fields={
#         "verified_by":   "email",
#         "reverified_by": "email",
#     },
#     visible_by_default={
#         "audit_request.id", "audit_request.name", "audit_request.audit_type",
#         "asset.asset_tag", "asset.asset_name", "asset.asset_category", "asset.location",
#         "verified_by", "verified_at",
#     },
#     column_patches={
#         # ── audit_request sub-model ──────────────────────────────────────
#         "audit_request_detail.id":                  {"key": "audit_id",              "label": "Audit ID"},
#         "audit_request_detail.name":                {"key": "audit_name",            "label": "Audit Name"},
#         "audit_request_detail.audit_type":          {"key": "audit_type",            "label": "Audit Type"},
#         # ── asset sub-model ────────────────────────────────────────
#         "asset_detail.asset_tag":                   {"key": "asset_code",            "label": "Asset Code"},
#         "asset_detail.asset_name":                  {"key": "asset_name",            "label": "Asset Name"},
#         "asset_detail.asset_category_detail.name":  {"key": "asset_category_detail.name","label": "Category"},
#         "asset_detail.location_detail.name":        {"key": "location_detail.name",  "label": "Location"},
#         # ── root fields ────────────────────────────────────────────────
#         "verified_by_detail.email":  {"key": "audited_by_detail.email", "label": "Audited By"},
#         "verified_at":               {"key": "audited_date",            "label": "Audited Date", "cell_type": "date"},
#         "remarks":                   {"visible": False},
#     },
#     extra_columns=[
#         _sno_col(),
#         # Computed from status + is_extra_asset flag — not a DB column.
#         ColumnConfig(
#             key="outcome",
#             label="Outcome",
#             order=110,
#             visible=True,
#             filter_key="outcome",
#             sort_key="outcome",
#             filter_type="text",
#         ),
#     ],
# )
# register_report("report_audit_asset", ReportConfig(
#     queryset_factory=_audit_asset_queryset,
#     serializer_class=ReportAuditAssetSerializer,
#     permission_class=HasAuditReportPermission,
# ))


# ===========================================================================
# 7v1. Audit Asset Report v1 — Asset-centric; shows audited + non-audited
# ===========================================================================

_AUDIT_ASSET_V1_EXCLUDE: set[str] = _ASSET_COMMON_EXCLUDE | {
    "description", "asset_status", "asset_condition", "parent_asset",
    "manufacturer", "model", "serial_number",
    "purchase_value", "current_value", "purchase_date",
    "department", "assigned_to", "rfid_epc_id",
    "created_at", "updated_at", "created_by", "updated_by",
}


def _audit_asset_v1_queryset(user=None):
    return (
        _scoped_asset_queryset(user)
        .select_related("asset_category", "location")
        .prefetch_related(
            Prefetch(
                "audit_instances",
                queryset=AuditAsset.objects.select_related(
                    "audit_request",
                    "verified_by",
                    "reverified_by",
                ).order_by("-audit_request__created_at"),
                to_attr="prefetched_audit_instances",
            )
        )
        .annotate(sno=Window(expression=RowNumber(), order_by=[F("asset_tag")]))
        .order_by("asset_tag")
    )


ModelTableConfigGenerator.generate_and_register(
    model_class=Asset,
    name="report_audit_asset_v1",
    label="Audit Asset Report",
    content_type_label="assets.asset",
    page_size=20,
    exclude_fields=_AUDIT_ASSET_V1_EXCLUDE,
    # sub_models={
    #     "asset_category": {"relation": "o2o", "include_fields": {"name"}},
    #     "location":       {"relation": "o2o", "include_fields": {"name", "location_hierarchy"}},
    # },
    visible_by_default={
        "asset_tag", "asset_name",
        "asset_category.name",
        "location.location_hierarchy",
    },
    column_patches={
        "asset_tag":                  {"key": "asset_code",             "label": "Asset Code"},
        "location_detail.location_hierarchy":       {"label": "Location"},
    },
    extra_columns=[
        _sno_col(),
        ColumnConfig(key="audit_name",              label="Audit Name",   order=200, visible=True, filter_key="", sort_key="", filter_type="text"),
        ColumnConfig(key="audit_type",              label="Audit Type",   order=210, visible=True, filter_key="", sort_key="", filter_type="text"),
        ColumnConfig(key="audited_by_detail.email", label="Audited By",   order=220, visible=True, filter_key="", sort_key="", filter_type="text"),
        ColumnConfig(key="audited_date",            label="Audited Date", order=230, visible=True, filter_key="", sort_key="", cell_type="date"),
        ColumnConfig(key="outcome",                 label="Outcome",      order=240, visible=True, filter_key="", sort_key="", filter_type="text"),
    ],
)
register_report("report_audit_asset_v1", ReportConfig(
    queryset_factory=_audit_asset_v1_queryset,
    serializer_class=ReportAuditAssetV1Serializer,
    permission_class=HasAuditReportPermission,
))


# ===========================================================================
# 8. Audit Request Report
# ===========================================================================

def _audit_request_queryset(user=None):
    return (
        AuditRequest.objects.all()
        .select_related("assigned_auditor", "re_verifier", "created_by")
        .annotate(sno=Window(expression=RowNumber(), order_by=F("created_at").desc()))
        .order_by("-created_at")
    )


ModelTableConfigGenerator.generate_and_register(
    model_class=AuditRequest,
    name="report_audit_request",
    label="Audit Request Report",
    content_type_label="audits.auditrequest",
    page_size=20,
    fk_display_fields={
        "assigned_auditor": "email",
        "re_verifier":      "email",
        "location":         "location_hierarchy",
    },
    visible_by_default={
        "name", "audit_type",
        "assigned_auditor", "re_verifier",
        "status",
        "start_date", "end_date",
        "created_by",
    },
    column_patches={
        "name":                          {"key": "audit_name",             "label": "Audit Name"},
        "audit_type":                    {"key": "audit_type",             "label": "Audit Type"},
        "assigned_auditor_detail.email": {"key": "audit_user_detail.email","label": "Auditor"},
        "re_verifier_detail.email":      {"key": "reverifier_detail.email","label": "Re-Verifier"},
        # Serialiser exposes status choice display-value as "outcome".
        "status":                        {"key": "outcome",                "label": "Outcome"},
        "created_at":                    {"visible": False},
    },
    extra_columns=[
        _sno_col(),
        # id is globally excluded by the generator; surface it as Audit ID.
        ColumnConfig(
            key="audit_id",
            label="Audit ID",
            order=15,
            visible=True,
            filter_key="id",
            sort_key="id",
            filter_type="text",
        ),
    ],
)
register_report("report_audit_request", ReportConfig(
    queryset_factory=_audit_request_queryset,
    serializer_class=ReportAuditRequestSerializer,
    permission_class=HasAuditReportPermission,
))


# ===========================================================================
# 9. Activity Cost Report
# ===========================================================================

def _activity_cost_queryset(user=None):
    return (
        Activity.objects.filter(status="COMPLETED", costs__isnull=False)
        .distinct()
        .select_related(
            "schedule", "activity_type", "asset", "location",
            "user_group", "assigned_user", "cost_template",
            "checklist_template", "vehicle",
        )
        .prefetch_related(
            "costs",
            "costs__cost_template_item",
            "costs__updated_by",
            "checklist_items",
            "attachments",
            "status_history",
        )
        .annotate(
            total_cost=Sum("costs__value"),
            sno=Window(expression=RowNumber(), order_by=F("completion_date").desc()),
        )
        .order_by("-completion_date")
    )


ModelTableConfigGenerator.generate_and_register(
    model_class=Activity,
    name="report_activity_cost",
    label="Activity Cost Report",
    content_type_label="schedule.activity",
    page_size=20,
    exclude_fields={"schedule", "asset", "documents"},
    sub_models={
        "schedule": {
            "relation": "o2o",
            "include_fields": {"id", "name"},
        },
        "asset": {
            "relation": "o2o",
            "include_fields": {"asset_tag", "asset_name"},
        },
    },
    visible_by_default={
        "schedule.id", "schedule.name",
        "activity_type",
        "asset.asset_tag", "asset.asset_name",
        "completion_date",
    },
    column_patches={
        "schedule_detail.id":        {"key": "schedule_id",        "label": "Schedule ID"},
        "schedule_detail.name":      {"key": "schedule_name",      "label": "Schedule Name"},
        "completion_date":           {"key": "date_of_completion", "label": "Completion Date", "cell_type": "date"},
        "activity_type_detail.name": {"label": "Activity Type"},
    },
    extra_columns=[
        _sno_col(),
        # id is globally excluded; surface it as Activity ID.
        ColumnConfig(
            key="activity_id",
            label="Activity ID",
            order=35,
            visible=True,
            filter_key="id",
            sort_key="id",
            filter_type="text",
        ),
        # Aggregated from ActivityCost records — not a DB column.
        ColumnConfig(
            key="total_cost",
            label="Total Cost",
            order=85,
            visible=True,
            filter_key="",
            sort_key="",
            filter_type="text",
            cell_type="number",
        ),
    ],
)
register_report("report_activity_cost", ReportConfig(
    queryset_factory=_activity_cost_queryset,
    serializer_class=ReportActivityCostSerializer,
    permission_class=HasActivityReportPermission,
))


# ===========================================================================
# 10. Activity SLA Compliance Report
# ===========================================================================

def _activity_sla_queryset(user=None):
    current_date = timezone.now().date()
    return (
        Activity.objects.filter(
            Q(status="COMPLETED") | Q(due_date__lt=current_date)
        )
        .select_related(
            "schedule", "asset", "activity_type", "location",
            "user_group", "assigned_user", "cost_template",
            "checklist_template", "vehicle",
        )
        .prefetch_related(
            "costs",
            "costs__cost_template_item",
            "costs__updated_by",
            "checklist_items",
            "attachments",
            "status_history",
        )
        .annotate(sno=Window(expression=RowNumber(), order_by=F("completion_date").desc()))
        .order_by("-completion_date")
    )


ModelTableConfigGenerator.generate_and_register(
    model_class=Activity,
    name="report_activity_sla",
    label="Activity SLA Compliance Report",
    content_type_label="schedule.activity",
    page_size=20,
    exclude_fields={"schedule", "asset", "documents"},
    sub_models={
        "schedule": {
            "relation": "o2o",
            "include_fields": {"id", "name"},
        },
        "asset": {
            "relation": "o2o",
            "include_fields": {"asset_tag", "asset_name"},
        },
    },
    visible_by_default={
        "schedule.id", "schedule.name",
        "activity_type",
        "asset.asset_tag", "asset.asset_name",
        "due_date", "completion_date",
    },
    column_patches={
        "schedule_detail.id":        {"key": "schedule_id",   "label": "Schedule ID"},
        "schedule_detail.name":      {"key": "schedule_name", "label": "Schedule Name"},
        # Serialiser exposes completion_date as "executed_on".
        "completion_date":           {"key": "executed_on",   "label": "Executed On", "cell_type": "date"},
        "activity_type_detail.name": {"label": "Activity Type"},
        "due_date":                  {"label": "Due Date"},
    },
    extra_columns=[
        _sno_col(),
        ColumnConfig(
            key="activity_id",
            label="Activity ID",
            order=35,
            visible=True,
            filter_key="id",
            sort_key="id",
            filter_type="text",
        ),
        # Computed: completion_date ≤ due_date — not a DB column.
        ColumnConfig(
            key="sla_compliance",
            label="SLA Compliance",
            order=95,
            visible=True,
            filter_key="",
            sort_key="",
            filter_type="text",
        ),
    ],
)
register_report("report_activity_sla", ReportConfig(
    queryset_factory=_activity_sla_queryset,
    serializer_class=ReportActivitySLASerializer,
    permission_class=HasActivityReportPermission,
))


# ===========================================================================
# 11. Asset Location Mismatch Report
# ===========================================================================

def _asset_location_mismatch_queryset(user=None):
    """
    Assets whose last RFID-scanned location doesn't exactly match their
    expected (assigned) location. Both locations live directly on Asset
    (``location``, ``last_scanned_location``), so the comparison is a
    single same-row F() filter — no per-row Python work, no N+1 (FKs are
    select_related, and the reader id is a single correlated subquery
    evaluated by the database, not a query per row).
    """
    qs = (
        _scoped_asset_queryset(user)
        .filter(last_scanned_location__isnull=False)
        .filter(Q(location__isnull=True) | ~Q(location_id=F("last_scanned_location_id")))
        .select_related("location", "last_scanned_location")
        .annotate(
            # Commented out for now — uncomment together with the
            # `scanned_reader_id` field in ReportAssetLocationMismatchSerializer
            # and the extra_columns entry below if this column needs to come
            # back. Latest RFIDTransaction for this asset's EPC is exactly the
            # source process_warehouse_scans_for_tenant() (apps/rfid/tasks.py)
            # reads last_scanned_at/last_scanned_location from.
            # scanned_reader_id=Subquery(
            #     RFIDTransaction.objects.filter(
            #         epc_id=OuterRef("rfid_epc_id")
            #     ).order_by("-scanned_at").values("reader__device_id")[:1]
            # ),
            sno=Window(expression=RowNumber(), order_by=F("last_scanned_at").desc()),
        )
        .order_by("-last_scanned_at")
    )
    return qs


ModelTableConfigGenerator.generate_and_register(
    model_class=Asset,
    name="report_asset_location_mismatch",
    label="Asset Location Mismatch Report",
    content_type_label="assets.asset",
    page_size=20,
    exclude_fields=_ASSET_COMMON_EXCLUDE | {
        "description", "serial_number", "parent_asset",
        "asset_condition", "asset_status", "manufacturer", "model",
        "department", "assigned_to", "purchase_value", "current_value", "purchase_date",
        "created_at", "updated_at", "created_by", "updated_by",
    },
    fk_display_fields={
        "location":              "location_hierarchy",
        "last_scanned_location":  "location_hierarchy",
    },
    visible_by_default={
        "asset_tag", "asset_name", "location",
        "last_scanned_location", "last_scanned_at",
    },
    column_patches={
        "asset_tag":                                {"label": "Asset ID"},
        "location_detail.location_hierarchy":        {"label": "Asset Location"},
        "last_scanned_location_detail.location_hierarchy": {"label": "Scanned Location"},
        "last_scanned_at":                           {"label": "Scanned Timestamp", "cell_type": "datetime"},
    },
    extra_columns=[
        _sno_col(),
        # Correlated subquery annotation (latest RFIDTransaction reader for this asset's EPC) — not a DB column.
        # Commented out for now — uncomment together with the `scanned_reader_id`
        # annotation above and the serializer field if this column needs to come back.
        # ColumnConfig(
        #     key="scanned_reader_id",
        #     label="Scanned Reader ID",
        #     order=200,
        #     visible=True,
        #     filter_key="",
        #     sort_key="",
        #     filter_type="text",
        # ),
    ],
)
register_report("report_asset_location_mismatch", ReportConfig(
    queryset_factory=_asset_location_mismatch_queryset,
    serializer_class=ReportAssetLocationMismatchSerializer,
    permission_class=HasAssetReportPermission,
))


# ===========================================================================
# 12. Reader-wise Asset Report - Entry and Exit
# ===========================================================================

_ENTRY_EXIT_READER_TYPES = [ReaderType.ENTRY, ReaderType.EXIT]


def _reader_wise_asset_report_queryset(user=None):
    """
    Rooted on MovementSession (not RFIDTransaction directly): each Entry/Exit
    scan is recorded there against the specific asset it belongs to, whether
    tracked directly (movement_type=ASSET) or resolved from the vehicle
    carrying it (movement_type=VEHICLE) — see MovementRecordingService in
    apps/rfid/service.py. Unauthorized movements (is_authorized=False, i.e.
    not tied to an approved transfer/activity) are excluded.

    Returns real ``MovementSession`` instances (not a ``.values()`` dict) —
    now that this is a single, un-unioned queryset, the serializer can read
    FK objects directly (``obj.reader``, ``obj.reader.location``, ``obj.asset``,
    ``obj.vehicle``) instead of pre-flattening everything here.
    ``vehicle_tracking`` is still computed in SQL, not in the serializer,
    since it's a real boolean the column needs and every row already carries
    ``movement_type`` for it — a query annotation, not a per-row Python UDF.
    """
    return (
        MovementSession.objects
        .filter(
            reader__reader_type__in=_ENTRY_EXIT_READER_TYPES,
            is_authorized=True,
            asset__isnull=False,
        )
        .select_related("reader", "reader__location", "asset", "vehicle", "transaction")
        .annotate(
            vehicle_tracking=Case(
                When(movement_type=MovementTracking.VEHICLE, then=Value(True)),
                default=Value(False),
                output_field=BooleanField(),
            ),
        )
        .order_by("-scanned_at")
    )


ModelTableConfigGenerator.generate_and_register(
    model_class=MovementSession,
    name="report_reader_wise_asset",
    label="Reader-wise Asset Report - Entry and Exit",
    content_type_label="",
    exclude_fields={
        "entity_type", "entity_id", "asset", "vehicle", "movement_type",
        "reader", "is_authorized", "transaction", "created_at", "updated_at",
        "scanned_at", "company", "movement_status", "force_closed_by",
        "force_closure_comments",
        # GenericForeignKey virtual field (MovementSession.entity_object) - no
        # column, no verbose_name, so the generator's field introspection
        # can't resolve it. Same issue and same fix as "reference_object" in
        # apps/table_config/configs/workflow_transaction.py.
        "entity_object",
    },
    extra_columns=[
        # reader_detail mirrors the FK-object convention used elsewhere in this codebase
        # (e.g. location_detail in the Location Mismatch report below): every FK-derived
        # field is nested under "<field>_detail", including a FK-of-FK like Reader.location.
        # filter_key/sort_key are the real double-underscore ORM path behind each *_detail
        # leaf - same convention as parent_asset_detail.asset_name in the Asset Live Report
        # above (filter_key="parent_asset__asset_name").
        ColumnConfig(key="reader_detail.device_id", label="Reader ID", order=10, visible=True,
                     filter_key="reader__device_id", sort_key="reader__device_id", filter_type="text"),
        ColumnConfig(key="reader_detail.description", label="Reader Description", order=20, visible=True,
                     filter_key="reader__description", sort_key="reader__description", filter_type="text"),
        ColumnConfig(key="reader_detail.location_detail.location_hierarchy", label="Location", order=30, visible=True,
                     filter_key="reader__location__location_hierarchy", sort_key="reader__location__location_hierarchy",
                     filter_type="text"),
        # key matches the underlying MovementSession.scanned_at field name; label stays "Timestamp"
        ColumnConfig(key="scanned_at", label="Timestamp", order=40, visible=True,
                     filter_key="scanned_at", sort_key="scanned_at", filter_type="date", cell_type="datetime"),
        # Filters/sorts on the raw ENTRY/EXIT code, not the humanized display text.
        ColumnConfig(key="reader_type_label", label="Reader Type", order=50, visible=True,
                     filter_key="reader__reader_type", sort_key="reader__reader_type", filter_type="text"),
        # A queryset annotation (Case/When on movement_type), not a real column -
        # relation_type="annotation" tells the runtime filter backend not to treat
        # it as a normal field (see apps/table_config/docs/custom-fields-cookbook.md).
        ColumnConfig(key="vehicle_tracking", label="Vehicle Tracking", order=60, visible=True,
                     filter_key="vehicle_tracking", sort_key="vehicle_tracking", filter_type="boolean",
                     cell_type="boolean", relation_type="annotation"),
        ColumnConfig(key="vehicle_detail.name", label="Vehicle Type", order=70, visible=True,
                     filter_key="vehicle__name", sort_key="vehicle__name", filter_type="text"),
        ColumnConfig(key="asset_detail.asset_tag", label="Asset ID", order=80, visible=True,
                     filter_key="asset__asset_tag", sort_key="asset__asset_tag", filter_type="text"),
        # EPC ID is grouped under asset_detail (it identifies the tag scanned for this asset)
        ColumnConfig(key="asset_detail.rfid_epc_id", label="Asset EPC ID", order=90, visible=True,
                     filter_key="asset__rfid_epc_id", sort_key="asset__rfid_epc_id", filter_type="text"),
        ColumnConfig(key="movement_type_label", label="Movement Type", order=100, visible=True,
                     filter_key="movement_type", sort_key="movement_type", filter_type="text"),
        # force_closed_by_detail.name is UserDropDownSerializer's computed display name
        # (no such DB column) - filter/sort against the real first_name column instead.
        ColumnConfig(key="force_closed_by_detail.name", label="Force Closed By", order=110, visible=True,
                     filter_key="force_closed_by__first_name", sort_key="force_closed_by__first_name",
                     filter_type="text"),
        ColumnConfig(key="force_closure_comments", label="Force Closure Comments", order=120, visible=True,
                     filter_key="force_closure_comments", sort_key="force_closure_comments", filter_type="text"),
    ],
)
register_report("report_reader_wise_asset", ReportConfig(
    queryset_factory=_reader_wise_asset_report_queryset,
    serializer_class=ReportReaderWiseAssetSerializer,
    permission_class=HasAssetReportPermission,
))


# ===========================================================================
# 13. Unregistered Asset Movement Report
# ===========================================================================

def _unregistered_asset_movement_queryset(user=None):
    """
    Assets/vehicles scanned at an Entry/Exit reader with no authorized
    transfer or activity behind the scan - the unauthorized counterpart of
    _reader_wise_asset_report_queryset above (is_authorized=False instead
    of True). GateScanMatchingService._unmatched_session() never sets both
    asset and vehicle on the same row (that combination only happens on the
    matched path), so unlike the reader-wise report this deliberately does
    NOT filter asset__isnull=False - an unmatched vehicle-only scan is a
    real row this report needs to surface too.
    """
    return (
        MovementSession.objects
        .filter(
            reader__reader_type__in=_ENTRY_EXIT_READER_TYPES,
            is_authorized=False,
        )
        .select_related("reader", "reader__location", "asset", "vehicle", "transaction")
        .order_by("-scanned_at")
    )


ModelTableConfigGenerator.generate_and_register(
    model_class=MovementSession,
    name="report_unregistered_asset_movement",
    label="Unregistered Asset Movement Report",
    content_type_label="",
    exclude_fields={
        # Real MovementSession fields already covered by extra_columns below
        # (reader/asset/vehicle -> *_detail; movement_type/is_authorized are
        # implicit in this report's fixed queryset filter).
        "entity_type", "entity_id", "asset", "vehicle", "movement_type",
        "reader", "is_authorized", "transaction", "created_at", "updated_at",
        "scanned_at", "company", "movement_status", "force_closed_by",
        "force_closure_comments",
        # GenericForeignKey virtual field (MovementSession.entity_object) - no
        # column, no verbose_name, so the generator's field introspection
        # can't resolve it. Same issue and same fix as "reference_object" in
        # apps/table_config/configs/workflow_transaction.py.
        "entity_object",
    },
    extra_columns=[
        ColumnConfig(key="reader_detail.device_id", label="Reader ID", order=10, visible=True,
                     filter_key="reader__device_id", sort_key="reader__device_id", filter_type="text"),
        ColumnConfig(key="reader_detail.description", label="Reader Description", order=20, visible=True,
                     filter_key="reader__description", sort_key="reader__description", filter_type="text"),
        ColumnConfig(key="reader_detail.location_detail.location_hierarchy", label="Location", order=30, visible=True,
                     filter_key="reader__location__location_hierarchy", sort_key="reader__location__location_hierarchy",
                     filter_type="text"),
        # key matches the underlying MovementSession.scanned_at field name; label stays "Timestamp"
        ColumnConfig(key="scanned_at", label="Timestamp", order=40, visible=True,
                     filter_key="scanned_at", sort_key="scanned_at", filter_type="date", cell_type="datetime"),
        # Filters/sorts on the raw ENTRY/EXIT code, not the humanized display text.
        ColumnConfig(key="reader_type_label", label="Reader Type", order=50, visible=True,
                     filter_key="reader__reader_type", sort_key="reader__reader_type", filter_type="text"),
        # EPC ID is grouped under asset_detail (it identifies the tag scanned for this asset)
        ColumnConfig(key="asset_detail.rfid_epc_id", label="Asset EPC ID", order=60, visible=True,
                     filter_key="asset__rfid_epc_id", sort_key="asset__rfid_epc_id", filter_type="text"),
        ColumnConfig(key="vehicle_detail.epc_id", label="Vehicle RFID", order=70, visible=True,
                     filter_key="vehicle__epc_id", sort_key="vehicle__epc_id", filter_type="text"),
        ColumnConfig(key="vehicle_detail.name", label="Vehicle", order=80, visible=True,
                     filter_key="vehicle__name", sort_key="vehicle__name", filter_type="text"),
        ColumnConfig(key="asset_detail.asset_tag", label="Asset ID", order=90, visible=True,
                     filter_key="asset__asset_tag", sort_key="asset__asset_tag", filter_type="text"),
    ],
)
register_report("report_unregistered_asset_movement", ReportConfig(
    queryset_factory=_unregistered_asset_movement_queryset,
    serializer_class=ReportUnregisteredAssetMovementSerializer,
    permission_class=HasAssetReportPermission,
))
