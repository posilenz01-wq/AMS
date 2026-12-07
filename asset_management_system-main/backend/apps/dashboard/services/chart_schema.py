"""
Chart Schema — single source of truth for the custom dashboard widget system.

This module defines which metrics (Y-axis) and group-by dimensions (X-axis) are
available for each data source, and which dimensions are valid filter keys.  It is
consumed by:

  • DashboardWidgetSerializer   — validates widget configuration on create/update
  • ChartDataEngine             — resolves ORM field paths at query time
  • ChartSchemaView             — exposes the schema + live custom-field options to
                                  the frontend via GET /api/dashboard/chart-schema/

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Schema structure per data source
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{
  "label": str,                         # Human-readable source name shown in UI
  "metrics": [                          # Y-axis options
      {"id": str, "label": str}
  ],
  "group_by": [                         # X-axis / dimension options (static system fields)
      {"id": str, "label": str}
  ],
  "filterable_dimensions": [            # Keys allowed in widget.filters dict
      {"id": str, "label": str}
  ],
  "date_grouping_supported": bool,      # Whether DateGrouping bucketing is meaningful
  "date_field": str | None,             # ORM field used for TruncMonth/Week/Year
  "content_type_spec": dict | None,     # {"app_label": str, "model": str} for
                                        #   CustomFieldDefinition lookup; None when
                                        #   the data source has no custom-field support
}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Adding a new data source
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Add an entry to CHART_SCHEMA below with all required keys.
2. Add the source value to WidgetDataSource choices in models.py.
3. Add a handler _<source>_data() to ChartDataEngine (chart_data_engine.py).
4. Add the corresponding filter/group_by maps to chart_data_engine.py.

TODO (series_by): When stacked chart support is implemented, add a
'series_by_dimensions' list to each source entry, mirroring the 'group_by' list
format.  The ChartDataEngine will pivot the result into multiple datasets based on
the second dimension.
"""

from rest_framework.exceptions import ValidationError


# ---------------------------------------------------------------------------
# Master schema
# ---------------------------------------------------------------------------
#
# model_specs — list of specs fed to ModelVariableBuilder to auto-generate
# dynamic metric and group_by entries from real Django fields.  Entries are
# lazy-loaded (models imported on first call) to avoid circular imports.
#
# Each spec:
#   model_path     — dotted import path to the model class
#   orm_prefix     — ORM traversal prefix from the queryset's root model
#                    ("" = the root model itself, "purchase_info" = OneToOne)
#   label_prefix   — human-readable prefix used in generated labels
#   excluded_fields — extra fields to skip beyond GLOBAL_EXCLUDED_FIELDS
#                    (parent FK fields, noisy RFID/tracking/audit fields)
# ---------------------------------------------------------------------------

CHART_SCHEMA: dict = {
    "asset": {
        "label": "Asset",
        "metrics": [
            {"id": "count",              "label": "Total Assets"},
            {"id": "purchase_value_sum", "label": "Total Purchase Value"},
            {"id": "current_value_sum",  "label": "Total Current Value"},
        ],
        "group_by": [
            {"id": "location",        "label": "Location",   "value_field": "location_id",        "label_field": "location__name"},
            {"id": "department",      "label": "Department", "value_field": "department_id",       "label_field": "department__name"},
            {"id": "asset_status",    "label": "Status",     "value_field": "asset_status_id",    "label_field": "asset_status__name"},
            {"id": "asset_category",  "label": "Category",   "value_field": "asset_category_id",  "label_field": "asset_category__name"},
            {"id": "asset_condition", "label": "Condition",  "value_field": "asset_condition_id", "label_field": "asset_condition__name"},
        ],
        "model_specs": [
            {
                "model_path": "apps.assets.models.Asset",
                "orm_prefix": "",
                "label_prefix": "Asset",
                "excluded_fields": [
                    "asset_tag", "asset_name", "description", "serial_number",
                    "assigned_to_email",
                    "rfid_epc_id", "parent_asset", "purchase_date",
                ],
            },
            {
                "model_path": "apps.assets.purchase_info.models.AssetPurchaseInfo",
                "orm_prefix": "purchase_info",
                "label_prefix": "Purchase Info",
                "excluded_fields": ["asset", "invoice_number"],
            },
            {
                "model_path": "apps.assets.financial_info.models.AssetFinancialInfo",
                "orm_prefix": "financial_info",
                "label_prefix": "Financial Info",
                "excluded_fields": ["asset"],
            },
        ],
        "filterable_dimensions": [
            {"id": "location",       "label": "Location"},
            {"id": "department",     "label": "Department"},
            {"id": "asset_status",   "label": "Status"},
            {"id": "asset_category", "label": "Category"},
        ],
        # TODO (date_grouping — ASSET): date_grouping_supported is False here because Asset
        # has no single canonical "event date" for time-series bucketing.  To enable:
        #   1. Set date_grouping_supported=True.
        #   2. Set date_field to the desired field (e.g. "purchase_date" or "created_at").
        #   3. Add a "created_month" / "purchase_month" entry to the group_by list above.
        #   4. Uncomment the self._apply_date_grouping() call in ChartDataEngine._asset_data().
        "date_grouping_supported": False,
        "date_field": None,
        # app_label must match the Django app label registered in INSTALLED_APPS.
        # Verify by running: ContentType.objects.get_for_model(Asset)
        "content_type_spec": {"app_label": "assets", "model": "asset"},
    },

    "transfer": {
        "label": "Asset Transfer",
        "metrics": [
            {"id": "count",             "label": "Total Transfers"},
            {"id": "transfer_cost_sum", "label": "Total Transfer Cost"},
        ],
        "group_by": [
            {"id": "to_location",       "label": "Destination Location",   "value_field": "to_location_id",       "label_field": "to_location__name"},
            {"id": "target_department", "label": "Destination Department", "value_field": "target_department_id", "label_field": "target_department__name"},
            {"id": "status",            "label": "Transfer Status",        "value_field": "status",               "label_field": None},
            {"id": "reason",            "label": "Transfer Reason",        "value_field": "reason",               "label_field": None},
        ],
        "filterable_dimensions": [
            {"id": "to_location",       "label": "Destination Location"},
            {"id": "target_department", "label": "Destination Department"},
            {"id": "status",            "label": "Transfer Status"},
        ],
        "model_specs": [
            {
                "model_path": "apps.assets.transfers.models.AssetTransferRequest",
                "orm_prefix": "",
                "label_prefix": "Transfer",
                "excluded_fields": [
                    "comments", "tracking_type", "movement_tracking_enabled",
                    "completed_at", "workflow_instance", "vehicle",
                ],
            },
        ],
        # TODO (series_by): Add 'series_by_dimensions' list here mirroring group_by
        # once stacked chart support is implemented.
        "date_grouping_supported": True,
        "date_field": "created_at",
        "content_type_spec": {"app_label": "transfers", "model": "assettransferrequest"},
    },

    "disposal": {
        "label": "Asset Disposal",
        "metrics": [
            {"id": "count",          "label": "Total Disposals"},
            {"id": "sold_value_sum", "label": "Total Sold Value"},
        ],
        "group_by": [
            {"id": "status",   "label": "Disposal Status", "value_field": "status",                            "label_field": None},
            {"id": "reason",   "label": "Disposal Reason", "value_field": "details__reason",                   "label_field": None},
            {"id": "category", "label": "Asset Category",  "value_field": "details__asset__asset_category_id", "label_field": "details__asset__asset_category__name"},
            {"id": "location", "label": "Asset Location",  "value_field": "details__asset__location_id",       "label_field": "details__asset__location__name"},
        ],
        "filterable_dimensions": [
            {"id": "status",   "label": "Disposal Status"},
            {"id": "category", "label": "Asset Category"},
            {"id": "location", "label": "Asset Location"},
        ],
        "model_specs": [
            {
                "model_path": "apps.assets.disposals.models.AssetDisposalRequest",
                "orm_prefix": "",
                "label_prefix": "Disposal",
                "excluded_fields": ["workflow_instance"],
            },
            {
                "model_path": "apps.assets.disposals.models.AssetDisposalRequestDetail",
                "orm_prefix": "details",
                "label_prefix": "Disposal Detail",
                # asset_disposal_request = parent FK, asset = complex FK (skip)
                "excluded_fields": ["asset_disposal_request", "asset", "comments", "disposal_date"],
            },
        ],
        "date_grouping_supported": True,
        "date_field": "created_at",
        "content_type_spec": {"app_label": "disposals", "model": "assetdisposalrequest"},
    },

    "audit": {
        "label": "Audit",
        "metrics": [
            {"id": "count",       "label": "Total Audit Requests"},
            {"id": "asset_count", "label": "Total Assets Audited"},
        ],
        "group_by": [
            {"id": "status",     "label": "Audit Status", "value_field": "status",     "label_field": None},
            {"id": "audit_type", "label": "Audit Type",   "value_field": "audit_type", "label_field": None},
        ],
        "filterable_dimensions": [
            {"id": "status",     "label": "Audit Status"},
            {"id": "audit_type", "label": "Audit Type"},
        ],
        "model_specs": [
            {
                "model_path": "apps.audits.models.AuditRequest",
                "orm_prefix": "",
                "label_prefix": "Audit",
                "excluded_fields": ["name", "visible_fields", "start_date", "end_date"],
            },
        ],
        # TODO (date_grouping — AUDIT): Set date_grouping_supported=True and
        # date_field="created_at" once audit trend analysis over time is needed.
        "date_grouping_supported": False,
        "date_field": None,
        "content_type_spec": {"app_label": "audits", "model": "auditrequest"},
    },

    "workflow": {
        "label": "Workflow",
        "metrics": [
            {"id": "count",          "label": "Total Workflows"},
            {"id": "approved_count", "label": "Total Approved"},
            {"id": "pending_count",  "label": "Total Pending"},
        ],
        "group_by": [
            {"id": "status",      "label": "Workflow Status", "value_field": "status",      "label_field": None},
            {"id": "entity_type", "label": "Entity Type",     "value_field": "entity_type", "label_field": None},
        ],
        "filterable_dimensions": [
            {"id": "status",      "label": "Workflow Status"},
            {"id": "entity_type", "label": "Entity Type"},
        ],
        "model_specs": [
            {
                "model_path": "apps.workflows.models_transaction.WorkflowTransaction",
                "orm_prefix": "",
                "label_prefix": "Workflow",
                "excluded_fields": [
                    "transaction_id", "workflow_template", "form_data", "form_data_snapshot",
                    "reference_object_type", "reference_object_id",
                    "ref_object_type", "ref_object_id",
                    "submission_date", "estimated_completion_date", "completion_date",
                    "is_deleted",
                ],
            },
        ],
        # TODO (date_grouping — WORKFLOW): Set date_grouping_supported=True and
        # date_field="created_at" once approval trend analysis over time is needed.
        "date_grouping_supported": False,
        "date_field": None,
        # WorkflowTransaction is not a CustomFieldModelMixin target.
        "content_type_spec": None,
    },

    "activity": {
        "label": "Activity / Schedule",
        "metrics": [
            {"id": "count",          "label": "Total Activities"},
            {"id": "total_cost_sum", "label": "Total Activity Cost"},
        ],
        "group_by": [
            {"id": "status",        "label": "Activity Status", "value_field": "status",           "label_field": None},
            {"id": "activity_type", "label": "Activity Type",   "value_field": "activity_type_id", "label_field": "activity_type__name"},
            {"id": "user_group",    "label": "User Group",      "value_field": "user_group_id",    "label_field": "user_group__name"},
        ],
        "filterable_dimensions": [
            {"id": "status",        "label": "Activity Status"},
            {"id": "activity_type", "label": "Activity Type"},
            {"id": "user_group",    "label": "User Group"},
        ],
        "model_specs": [
            {
                "model_path": "apps.schedule.models.Activity",
                "orm_prefix": "",
                "label_prefix": "Activity",
                "excluded_fields": [
                    "task_id", "schedule", "cost_template", "checklist_template",
                    "generation_date", "due_date", "start_date", "pause_date",
                    "resume_date", "completion_date", "comments", "tracking_type",
                    "movement_tracking_required", "vehicle", "expected_return_location",
                    "is_one_off",
                ],
            },
            {
                "model_path": "apps.schedule.models.ActivityCost",
                "orm_prefix": "costs",
                "label_prefix": "Activity Cost",
                # activity = parent FK, cost_template_item = complex FK (skip)
                "excluded_fields": ["activity", "cost_template_item", "label"],
            },
        ],
        "date_grouping_supported": True,
        "date_field": "due_date",
        # Activity does not use CustomFieldModelMixin; no custom-field group_by support.
        "content_type_spec": None,
    },
}


# ---------------------------------------------------------------------------
# Dynamic variable cache (lazy — models imported on first call)
# ---------------------------------------------------------------------------

_dynamic_cache: dict = {}
_model_registry: dict = {}


def _get_model_registry() -> dict:
    """Return a str→class map for all models referenced in CHART_SCHEMA model_specs.

    Imported lazily on first call to avoid circular imports at module load time.
    """
    if _model_registry:
        return _model_registry

    from apps.assets.models import Asset
    from apps.assets.purchase_info.models import AssetPurchaseInfo
    from apps.assets.financial_info.models import AssetFinancialInfo
    from apps.assets.transfers.models import AssetTransferRequest
    from apps.assets.disposals.models import AssetDisposalRequest, AssetDisposalRequestDetail
    from apps.audits.models import AuditRequest
    from apps.workflows.models_transaction import WorkflowTransaction
    from apps.schedule.models import Activity, ActivityCost

    _model_registry.update(
        {
            "apps.assets.models.Asset":                                Asset,
            "apps.assets.purchase_info.models.AssetPurchaseInfo":      AssetPurchaseInfo,
            "apps.assets.financial_info.models.AssetFinancialInfo":    AssetFinancialInfo,
            "apps.assets.transfers.models.AssetTransferRequest":       AssetTransferRequest,
            "apps.assets.disposals.models.AssetDisposalRequest":       AssetDisposalRequest,
            "apps.assets.disposals.models.AssetDisposalRequestDetail": AssetDisposalRequestDetail,
            "apps.audits.models.AuditRequest":                         AuditRequest,
            "apps.workflows.models_transaction.WorkflowTransaction":   WorkflowTransaction,
            "apps.schedule.models.Activity":                           Activity,
            "apps.schedule.models.ActivityCost":                       ActivityCost,
        }
    )
    return _model_registry


def _build_dynamic_for_source(data_source: str) -> tuple[list, list]:
    """Build (metrics, group_by) dynamic lists for *data_source*.

    Iterates over the ``model_specs`` list in CHART_SCHEMA, calls
    ``ModelVariableBuilder`` for each spec, and deduplicates against the static
    entries (static wins on identical ``id``).
    """
    from apps.dashboard.services.variable_builder import ModelVariableBuilder

    source = CHART_SCHEMA.get(data_source, {})
    specs = source.get("model_specs", [])

    static_metric_ids = {m["id"] for m in source.get("metrics", [])}
    static_group_by_ids = {g["id"] for g in source.get("group_by", [])}

    dynamic_metrics: list[dict] = []
    dynamic_group_by: list[dict] = []

    registry = _get_model_registry()
    for spec in specs:
        model_class = registry[spec["model_path"]]
        excluded = spec.get("excluded_fields", [])
        prefix = spec["orm_prefix"]
        label_prefix = spec["label_prefix"]

        for entry in ModelVariableBuilder.build_metrics(model_class, prefix, label_prefix, excluded):
            if entry["id"] not in static_metric_ids:
                dynamic_metrics.append(entry)
                static_metric_ids.add(entry["id"])  # prevent intra-spec dupes

        for entry in ModelVariableBuilder.build_group_by(model_class, prefix, label_prefix, excluded):
            if entry["id"] not in static_group_by_ids:
                dynamic_group_by.append(entry)
                static_group_by_ids.add(entry["id"])  # prevent intra-spec dupes

    return dynamic_metrics, dynamic_group_by


def get_dynamic_metrics(data_source: str) -> list[dict]:
    """Return cached dynamic metric entries for *data_source*."""
    if data_source not in _dynamic_cache:
        _dynamic_cache[data_source] = _build_dynamic_for_source(data_source)
    return _dynamic_cache[data_source][0]


def get_dynamic_group_by(data_source: str) -> list[dict]:
    """Return cached dynamic group_by entries for *data_source*."""
    if data_source not in _dynamic_cache:
        _dynamic_cache[data_source] = _build_dynamic_for_source(data_source)
    return _dynamic_cache[data_source][1]


def get_valid_metrics_extended(data_source: str) -> list[str]:
    """Return all valid metric IDs (static + dynamic) for *data_source*."""
    static_ids = get_valid_metrics(data_source)
    dynamic_ids = [m["id"] for m in get_dynamic_metrics(data_source)]
    return static_ids + dynamic_ids


def get_valid_group_by_extended(data_source: str) -> list[str]:
    """Return all valid group_by IDs (static + dynamic) for *data_source*."""
    static_ids = get_valid_group_by(data_source)
    dynamic_ids = [g["id"] for g in get_dynamic_group_by(data_source)]
    return static_ids + dynamic_ids


def get_metric_label_extended(data_source: str, metric_id: str) -> str:
    """Return human-readable label for *metric_id*, checking dynamic entries too."""
    label = get_metric_label(data_source, metric_id)
    if label != "Value":
        return label
    for entry in get_dynamic_metrics(data_source):
        if entry["id"] == metric_id:
            return entry["label"]
    return "Value"


# ---------------------------------------------------------------------------
# Helper accessors
# ---------------------------------------------------------------------------

def get_schema() -> dict:
    """Return the full CHART_SCHEMA dict."""
    return CHART_SCHEMA


def get_valid_metrics(data_source: str) -> list:
    """Return the list of valid metric IDs for *data_source*."""
    source = CHART_SCHEMA.get(data_source)
    if not source:
        return []
    return [m["id"] for m in source["metrics"]]


def get_valid_group_by(data_source: str) -> list:
    """Return the list of valid static group_by dimension IDs for *data_source*.

    Custom-field group_by values (``cf_<slug>``) are NOT listed here; they are
    resolved dynamically from ``CustomFieldDefinition`` in the serializer.
    """
    source = CHART_SCHEMA.get(data_source)
    if not source:
        return []
    return [g["id"] for g in source["group_by"]]


def get_group_by_fields(data_source: str, dimension_id: str) -> tuple:
    """Return (value_field, label_field) ORM paths for a group_by dimension.

    value_field — the model field path used in .values() for DB grouping.
    label_field — the human-readable name field path for the display label;
                  None when the value_field itself is a display string
                  (choices fields, date_bucket annotations, CF annotations).

    Raises:
        KeyError when dimension_id is not found in the schema for data_source.
    """
    entries = CHART_SCHEMA.get(data_source, {}).get("group_by", [])
    for entry in entries:
        if entry["id"] == dimension_id:
            return entry["value_field"], entry["label_field"]
    raise KeyError(
        f"'{dimension_id}' is not a valid group_by dimension for data source '{data_source}'."
    )


def get_valid_filter_keys(data_source: str) -> list:
    """Return the list of valid filter dimension IDs for *data_source*."""
    source = CHART_SCHEMA.get(data_source)
    if not source:
        return []
    return [d["id"] for d in source["filterable_dimensions"]]


def is_date_grouping_supported(data_source: str) -> bool:
    """Return True when *data_source* supports DateGrouping bucketing."""
    source = CHART_SCHEMA.get(data_source)
    return bool(source and source.get("date_grouping_supported"))


def get_metric_label(data_source: str, metric_id: str) -> str:
    """Return the human-readable label for *metric_id* within *data_source*.

    Falls back to ``"Value"`` when not found.
    """
    metrics = CHART_SCHEMA.get(data_source, {}).get("metrics", [])
    return next((m["label"] for m in metrics if m["id"] == metric_id), "Value")


def validate_widget_config(
    data_source: str,
    metric: str,
    group_by: str,
    date_grouping: str | None = None,
) -> None:
    """Validate that the widget configuration is a legal combination.

    Custom-field group_by values (``cf_<slug>``) are accepted without slug
    verification here — the serializer checks the slug against
    ``CustomFieldDefinition`` separately.

    Raises:
        rest_framework.exceptions.ValidationError on any invalid input.
    """
    if data_source not in CHART_SCHEMA:
        raise ValidationError(
            {"data_source": f"'{data_source}' is not a recognised data source."}
        )

    valid_metrics = get_valid_metrics_extended(data_source)
    if metric not in valid_metrics:
        raise ValidationError(
            {
                "metric": (
                    f"'{metric}' is not a valid metric for data source '{data_source}'. "
                    f"Valid options: {valid_metrics}."
                )
            }
        )

    valid_group_by = get_valid_group_by_extended(data_source)
    if not group_by.startswith("cf_") and group_by not in valid_group_by:
        raise ValidationError(
            {
                "group_by": (
                    f"'{group_by}' is not a valid group_by dimension for data source "
                    f"'{data_source}'. "
                    f"Valid options: {valid_group_by} (or 'cf_<slug>' for custom fields)."
                )
            }
        )

    if date_grouping and not is_date_grouping_supported(data_source):
        raise ValidationError(
            {
                "date_grouping": (
                    f"Data source '{data_source}' does not support date_grouping. "
                    "Set date_grouping to null or choose a source that supports it "
                    "(transfer, disposal, activity)."
                )
            }
        )
