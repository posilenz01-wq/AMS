"""
Chart Data Engine — computes chart payload for a DashboardWidget at request time.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Execution pipeline (same for every data source)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  1. Base queryset   — company-scoped, soft-deleted / inactive rows excluded.
  2. Role filter     — restrict to locations / categories / statuses the user is
                       permitted to see (skipped for admin users).
  3. Widget filters  — {dimension_id: [ids]} pre-set on the widget instance.
  4. Group-by        — resolve group_by → (value_field, label_field) or cf_<slug>
                       JSON annotation.
  5. Metric          — annotate with Count / Sum.
  6. Date grouping   — TruncDay/Week/Month/Year when supported by the source.
  7. Sort            — value_desc | value_asc applied in SQL; label sort done
                       in Python after formatting.
  8. Top N slice     — keep only the top N rows when widget.top_n is set.
  9. Format          — produce {labels, datasets, meta} response dict.

TODO (series_by): When series_by is added to DashboardWidget:
  - Extend step 4 to values([group_by_field, series_by_field]).
  - In step 9 pivot rows: one dataset per unique series_by value, each dataset's
    data array aligned to the shared labels list.

TODO (color_scheme): In step 9, resolve widget.color_scheme to a hex array via
a COLOR_SCHEMES dict and attach it to each dataset as 'backgroundColor'.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
from decimal import Decimal

from django.db.models import Count, Sum, Q
from django.db.models.functions import TruncDay, TruncWeek, TruncMonth, TruncYear, Coalesce
from django.db.models.fields.json import KeyTextTransform

from rest_framework.exceptions import ValidationError

from apps.core.permissions.role_access import has_admin_role_access
from apps.dashboard.services.chart_schema import (
    CHART_SCHEMA,
    get_metric_label_extended,
    get_group_by_fields,
    get_dynamic_metrics,
    get_dynamic_group_by,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Date truncation functions
# ---------------------------------------------------------------------------

_DATE_TRUNC_FUNCS = {
    "day":   TruncDay,
    "week":  TruncWeek,
    "month": TruncMonth,
    "year":  TruncYear,
}


# ---------------------------------------------------------------------------
# Metric → ORM annotation factories (per data source)
# ---------------------------------------------------------------------------

def _workflow_approved_count():
    from apps.workflows.models_transaction import WorkflowStatus
    # Final approval moves a transaction to COMPLETED, so count both.
    return Count("id", filter=Q(status__in=[WorkflowStatus.APPROVED, WorkflowStatus.COMPLETED]))


def _workflow_pending_count():
    from apps.workflows.models_transaction import WorkflowStatus
    return Count("id", filter=Q(status=WorkflowStatus.PENDING))


_ASSET_METRICS = {
    "count":              lambda: Count("id"),
    "purchase_value_sum": lambda: Coalesce(Sum("purchase_value"), Decimal("0")),
    "current_value_sum":  lambda: Coalesce(Sum("current_value"), Decimal("0")),
}

_TRANSFER_METRICS = {
    "count":             lambda: Count("id"),
    "transfer_cost_sum": lambda: Coalesce(Sum("transfer_cost"), Decimal("0")),
}

_DISPOSAL_METRICS = {
    "count":          lambda: Count("id"),
    # sold_value lives on AssetDisposalRequestDetail (related_name="details")
    "sold_value_sum": lambda: Coalesce(Sum("details__sold_value"), Decimal("0")),
}

_AUDIT_METRICS = {
    "count":       lambda: Count("id"),
    # AuditAsset.related_name = "audit_assets" on AuditRequest
    "asset_count": lambda: Count("audit_assets", distinct=True),
}

_WORKFLOW_METRICS = {
    "count":          lambda: Count("id"),
    "approved_count": _workflow_approved_count,
    "pending_count":  _workflow_pending_count,
}

_ACTIVITY_METRICS = {
    "count":          lambda: Count("id"),
    # ActivityCost.related_name = "costs" on Activity; field is named 'value' (not 'amount')
    "total_cost_sum": lambda: Coalesce(Sum("costs__value"), Decimal("0")),
}

_SOURCE_METRICS = {
    "asset":    _ASSET_METRICS,
    "transfer": _TRANSFER_METRICS,
    "disposal": _DISPOSAL_METRICS,
    "audit":    _AUDIT_METRICS,
    "workflow": _WORKFLOW_METRICS,
    "activity": _ACTIVITY_METRICS,
}


# ---------------------------------------------------------------------------
# Filter dimension → ORM filter kwarg maps
# ---------------------------------------------------------------------------

_ASSET_FILTER_MAP = {
    "location":       "location_id__in",
    "department":     "department_id__in",
    "asset_status":   "asset_status_id__in",
    "asset_category": "asset_category_id__in",
}

_TRANSFER_FILTER_MAP = {
    "to_location":       "to_location_id__in",
    "target_department": "target_department_id__in",
    "status":            "status__in",
}

_DISPOSAL_FILTER_MAP = {
    "status":   "status__in",
    "category": "details__asset__asset_category_id__in",
    "location": "details__asset__location_id__in",
}

_AUDIT_FILTER_MAP = {
    "status":     "status__in",
    "audit_type": "audit_type__in",
}

_WORKFLOW_FILTER_MAP = {
    "status":      "status__in",
    "entity_type": "entity_type__in",
}

_ACTIVITY_FILTER_MAP = {
    "status":        "status__in",
    "activity_type": "activity_type_id__in",
    "user_group":    "user_group_id__in",
}

_SOURCE_FILTER_MAP = {
    "asset":    _ASSET_FILTER_MAP,
    "transfer": _TRANSFER_FILTER_MAP,
    "disposal": _DISPOSAL_FILTER_MAP,
    "audit":    _AUDIT_FILTER_MAP,
    "workflow": _WORKFLOW_FILTER_MAP,
    "activity": _ACTIVITY_FILTER_MAP,
}


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class ChartDataEngine:
    """Compute chart data for a ``DashboardWidget`` instance.

    Usage::

        result = ChartDataEngine().compute(widget, user, company_id)
        # result: {"labels": [...], "datasets": [{"label": str, "data": [...]}],
        #          "meta": {"total": int, "truncated": bool}}
    """

    def compute(self, widget, user, company_id: str) -> dict:
        """Dispatch to the per-source handler and return the chart payload.

        Args:
            widget:     DashboardWidget instance.
            user:       Authenticated User instance.
            company_id: UUID string of the current company.

        Returns:
            dict with keys: labels, datasets, meta.

        Raises:
            ValidationError when widget.data_source is unknown.
        """
        handler = {
            "asset":    self._asset_data,
            "transfer": self._transfer_data,
            "disposal": self._disposal_data,
            "audit":    self._audit_data,
            "workflow": self._workflow_data,
            "activity": self._activity_data,
        }.get(widget.data_source)

        if handler is None:
            raise ValidationError(
                {"data_source": f"Unsupported data source: '{widget.data_source}'"}
            )

        return handler(widget, user, company_id)

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    def _get_role_ids(self, user):
        """Return (location_ids, category_ids, status_ids, department_ids) sets from the user's roles."""
        location_ids = set()
        category_ids = set()
        status_ids = set()
        department_ids = set()

        for role_assignment in user.role_assignments.all():
            role = role_assignment.role
            for la in role.location_access.all():
                location_ids.add(la.location_id)
            for ca in role.category_access.all():
                category_ids.add(ca.category_id)
            for sv in role.status_visibility.all():
                status_ids.add(sv.status_id)
            for da in role.department_access.all():
                department_ids.add(da.department_id)

        return location_ids, category_ids, status_ids, department_ids

    def _apply_restriction(self, qs, widget):
        """Restrict *qs* to ``widget.restrict_to`` (a queryset of primary keys) when the widget carries one.

        Only the MCP preview path sets ``restrict_to`` (table-config filters resolved by
        ``services/table_filters.py``). Saved ``DashboardWidget`` rows have no such attribute, so the web
        dashboard is unaffected. Applied on top of the role scoping above, never instead of it.
        """
        restrict_to = getattr(widget, "restrict_to", None)
        return qs if restrict_to is None else qs.filter(pk__in=restrict_to)

    def _apply_filters(self, qs, widget, filter_map: dict):
        """Apply ``widget.filters`` ({dimension_id: [ids]}) as ``__in`` lookups.

        Unknown dimension keys are logged and skipped rather than raising errors,
        so that a schema change does not break existing saved widgets.

        TODO (advanced_filters): Currently applies simple __in lookups only.
        To support AND/OR operators and comparators (gt, lt, contains), evolve
        widget.filters to a structured list:
          [{"field": str, "operator": str, "value": any, "logic": "AND"|"OR"}]
        Then build Q objects here and update DashboardWidgetSerializer.validate()
        to validate the operator against the field type.
        """
        if not widget.filters:
            return qs

        for dimension_id, ids in widget.filters.items():
            orm_kwarg = filter_map.get(dimension_id)
            if orm_kwarg and ids:
                qs = qs.filter(**{orm_kwarg: ids})
            else:
                logger.warning(
                    "ChartDataEngine: unknown filter dimension '%s' for data_source "
                    "'%s' — skipped.",
                    dimension_id,
                    widget.data_source,
                )

        return qs

    def _apply_date_grouping(self, qs, widget, date_field: str):
        """Annotate the queryset with a date_bucket when widget.date_grouping is set.

        Returns (qs, bucket_field_name | None).  The caller should swap
        value_field with the returned bucket_field_name when it is not None.

        TODO (date_grouping — ASSET): ASSET skips this because date_field is None.
        To enable for ASSET, set date_grouping_supported=True in CHART_SCHEMA,
        define date_field (e.g. 'purchase_date'), and call this method from
        _asset_data() instead of the current no-op comment.
        """
        if not widget.date_grouping or not date_field:
            return qs, None

        trunc_func = _DATE_TRUNC_FUNCS.get(widget.date_grouping)
        if not trunc_func:
            return qs, None

        qs = qs.annotate(date_bucket=trunc_func(date_field))
        return qs, "date_bucket"

    def _resolve_group_by(self, widget):
        """Map widget.group_by to (value_field, label_field, cf_slug | None).

        ORM paths are resolved from CHART_SCHEMA — the single source of truth.
        This removes the need for per-source _XXXX_GROUP_BY dicts in this module.

        For custom-field dimensions (``cf_<slug>``):
          - value_field  = "cf_group_value"  (annotation added by _annotate_cf_group_by)
          - label_field  = None              (the JSON annotation already holds the string)
          - cf_slug      = the slug string

        Raises:
            ValidationError if group_by is not a recognised dimension.
        """
        group_by = widget.group_by

        if group_by.startswith("cf_"):
            cf_slug = group_by[3:]  # strip "cf_" prefix
            return "cf_group_value", None, cf_slug

        try:
            value_field, label_field = get_group_by_fields(widget.data_source, group_by)
        except KeyError:
            pass
        else:
            return value_field, label_field, None

        # Fall back to dynamic group_by entries built from model_specs
        dynamic_entry = self._resolve_dynamic_group_by(widget.data_source, group_by)
        if dynamic_entry is not None:
            return dynamic_entry[0], dynamic_entry[1], None

        raise ValidationError(
            {
                "group_by": (
                    f"Invalid group_by '{group_by}' for data source '{widget.data_source}'."
                )
            }
        )

    def _annotate_cf_group_by(self, qs, cf_slug: str):
        """Annotate the queryset with custom_field_data[cf_slug] for grouping.

        Assumes the queryset model has a JSONField named ``custom_field_data``
        (provided by CustomFieldModelMixin).

        TODO (custom_field_data presence): If a data source does not use
        CustomFieldModelMixin, this will raise a FieldError at query time.
        Consider adding a per-source 'supports_custom_fields' flag to CHART_SCHEMA
        and guard against it in _resolve_group_by().
        """
        return qs.annotate(cf_group_value=KeyTextTransform(cf_slug, "custom_field_data"))

    def _build_cf_label_map(self, cf_slug: str, data_source: str) -> dict:
        """Return a ``{uuid_str: label_str}`` map for a choices-type CF dimension.

        Used by ``_format_output`` to replace raw ``ListMasterOption`` UUID values
        with their human-readable labels when the widget groups by a ``cf_<slug>``
        field whose ``field_type`` is ``choices``.

        Returns an empty dict — silently — when:
          - The data source has no ``content_type_spec`` (e.g. workflow).
          - The slug is not found in ``CustomFieldDefinition`` for this company.
          - The field_type is not ``choices`` (numeric, textbox, etc. need no map).
          - ``list_master`` is not set on the definition.
        """
        from django.contrib.contenttypes.models import ContentType
        from apps.custom_forms.models import CFFieldType
        from apps.custom_forms.services.cf_payload import get_definitions_map, _build_option_map

        ct_spec = CHART_SCHEMA.get(data_source, {}).get("content_type_spec")
        if not ct_spec:
            return {}

        try:
            content_type = ContentType.objects.get_by_natural_key(
                ct_spec["app_label"], ct_spec["model"]
            )
        except Exception:
            logger.warning(
                "ChartDataEngine: could not resolve ContentType for %s — CF label map skipped.",
                ct_spec,
            )
            return {}

        defns = get_definitions_map(content_type)
        defn = defns.get(cf_slug)

        if defn is None or defn.field_type != CFFieldType.CHOICES:
            return {}

        option_map = _build_option_map(defn)
        # Flatten from {uuid: {"id": ..., "label": ...}} to {uuid: label}
        return {uuid: entry["label"] for uuid, entry in option_map.items() if entry.get("label")}

    def _resolve_dynamic_metric(self, data_source: str, metric_id: str):
        """Return a Coalesce(Sum(...)) annotation for a dynamic metric, or None."""
        for entry in get_dynamic_metrics(data_source):
            if entry["id"] == metric_id:
                return Coalesce(Sum(entry["orm_field"]), Decimal("0"))
        return None

    def _resolve_dynamic_group_by(self, data_source: str, group_by_id: str):
        """Return (value_field, label_field) for a dynamic group_by entry, or None."""
        for entry in get_dynamic_group_by(data_source):
            if entry["id"] == group_by_id:
                return entry["value_field"], entry["label_field"]
        return None

    def _apply_metric_annotation(self, qs, widget, metric_map: dict, value_field: str, label_field: str | None = None):
        """Group by value_field (and label_field when present) and annotate with the metric.

        Including label_field in the GROUP BY ensures the human-readable name
        travels with each row without a follow-up query or Python-side join.
        """
        metric_factory = metric_map.get(widget.metric)
        if metric_factory is None:
            # Fall through to dynamic metrics built from model_specs
            dynamic_expr = self._resolve_dynamic_metric(widget.data_source, widget.metric)
            if dynamic_expr is not None:
                group_fields = [value_field]
                if label_field and label_field != value_field:
                    group_fields.append(label_field)
                return qs.values(*group_fields).annotate(value=dynamic_expr)
            raise ValidationError(
                {
                    "metric": (
                        f"Invalid metric '{widget.metric}' for data source '{widget.data_source}'."
                    )
                }
            )
        group_fields = [value_field]
        if label_field and label_field != value_field:
            group_fields.append(label_field)
        return qs.values(*group_fields).annotate(value=metric_factory())

    def _apply_sort(self, qs, widget, label_field: str | None = None):
        """Apply ORDER BY in SQL where possible; fall back to Python for CF dimensions.

        Value sorts always go to the DB (ordering on the 'value' annotation).
        Label sorts go to the DB when label_field is a concrete model path.
        When label_field is None (CF annotation, choices field, or date_bucket),
        label sort is deferred to _format_output().
        """
        if widget.sort_by == "value_desc":
            return qs.order_by("-value")
        if widget.sort_by == "value_asc":
            return qs.order_by("value")
        if widget.sort_by == "label_asc" and label_field:
            return qs.order_by(label_field)
        if widget.sort_by == "label_desc" and label_field:
            return qs.order_by(f"-{label_field}")
        return qs  # CF / choices: label sort deferred to _format_output()

    def _format_output(
        self,
        rows: list,
        value_field: str,
        label_field: str | None,
        widget,
        metric_label: str = "Value",
        cf_label_map: dict | None = None,
    ) -> dict:
        """Convert annotated queryset rows into the standard chart payload.

        Args:
            cf_label_map: Optional ``{uuid_str: label_str}`` map produced by
                ``_build_cf_label_map``.  When provided and ``label_field`` is
                ``None`` (i.e. a CF dimension), each raw UUID label is replaced
                with the corresponding ``ListMasterOption.label``.  Rows whose
                UUID is not in the map (e.g. deleted options) fall back to the
                raw UUID string so no data is silently dropped.

        Returns::

            {
                "labels":   ["Location A", "Location B", ...],
                "datasets": [{"label": "Total Assets", "data": [12, 7, ...]}],
                "meta":     {"total": <original row count>, "truncated": bool},
            }

        TODO (series_by): When series_by is implemented, receive an additional
        series_field parameter and pivot rows into multiple datasets — one per
        unique series_by value, each dataset's data array aligned to labels.

        TODO (color_scheme): Apply widget.color_scheme token here.
        Lookup a COLOR_SCHEMES dict (to be defined in this module) for the hex
        array and attach it to each dataset as 'backgroundColor'.
        """
        labels: list = []
        values: list = []
        effective_label_field = label_field or value_field

        for row in rows:
            raw_label = row.get(effective_label_field) or row.get(value_field)
            if cf_label_map is not None and label_field is None and raw_label is not None:
                label = cf_label_map.get(str(raw_label), str(raw_label))
            else:
                label = str(raw_label) if raw_label is not None else "Unknown"
            labels.append(label)
            val = row.get("value", 0)
            values.append(float(val) if isinstance(val, Decimal) else (val or 0))

        # Label-based sort in Python — only for CF dimensions (label_field=None)
        # because _apply_sort() already pushed ORDER BY to the DB for named fields.
        if widget.sort_by in ("label_asc", "label_desc") and label_field is None:
            paired = sorted(
                zip(labels, values),
                key=lambda x: x[0],
                reverse=(widget.sort_by == "label_desc"),
            )
            if paired:
                labels, values = map(list, zip(*paired))

        # Top N (applied after sorting)
        total = len(labels)
        truncated = False
        if widget.top_n and widget.top_n < total:
            labels = labels[: widget.top_n]
            values = values[: widget.top_n]
            truncated = True

        return {
            "labels": labels,
            "datasets": [{"label": metric_label, "data": values}],
            "meta": {"total": total, "truncated": truncated},
        }

    # ------------------------------------------------------------------
    # Per-source handlers
    # ------------------------------------------------------------------

    def _asset_data(self, widget, user, company_id: str) -> dict:
        from apps.assets.models import Asset

        qs = Asset.objects.filter(is_disposed=False)

        # Role permission filter
        if not has_admin_role_access(user):
            location_ids, category_ids, status_ids, department_ids = self._get_role_ids(user)
            qs = qs.filter(
                location__in=location_ids,
                asset_category__in=category_ids,
                asset_status__in=status_ids,
                department_id__in=department_ids,
            )

        qs = self._apply_restriction(qs, widget)
        qs = self._apply_filters(qs, widget, _ASSET_FILTER_MAP)

        # TODO (date_grouping — ASSET): date_grouping is not yet supported for this source.
        # Once enabled in CHART_SCHEMA['asset'], call:
        #   qs, date_bucket = self._apply_date_grouping(qs, widget, "purchase_date")
        #   if date_bucket: value_field = date_bucket; label_field = None

        value_field, label_field, cf_slug = self._resolve_group_by(widget)

        if cf_slug:
            qs = self._annotate_cf_group_by(qs, cf_slug)

        cf_label_map = self._build_cf_label_map(cf_slug, widget.data_source) if cf_slug else None

        qs = self._apply_metric_annotation(qs, widget, _ASSET_METRICS, value_field, label_field)
        qs = self._apply_sort(qs, widget, label_field)

        return self._format_output(
            list(qs), value_field, label_field, widget,
            get_metric_label_extended("asset", widget.metric),
            cf_label_map=cf_label_map,
        )

    def _transfer_data(self, widget, user, company_id: str) -> dict:
        from apps.assets.transfers.models import AssetTransferRequest

        qs = AssetTransferRequest.objects.all()

        if not has_admin_role_access(user):
            location_ids, category_ids, status_ids, department_ids = self._get_role_ids(user)
            qs = qs.filter(
                details__asset__department_id__in=department_ids,
                details__asset__location_id__in=location_ids,
                details__asset__asset_category_id__in=category_ids,
                details__asset__asset_status_id__in=status_ids,                
                ).distinct()

        qs = self._apply_restriction(qs, widget)
        qs = self._apply_filters(qs, widget, _TRANSFER_FILTER_MAP)

        qs, date_bucket = self._apply_date_grouping(qs, widget, "created_at")

        value_field, label_field, cf_slug = self._resolve_group_by(widget)

        if date_bucket:
            value_field = date_bucket
            label_field = None

        if cf_slug:
            qs = self._annotate_cf_group_by(qs, cf_slug)

        cf_label_map = self._build_cf_label_map(cf_slug, widget.data_source) if cf_slug else None

        qs = self._apply_metric_annotation(qs, widget, _TRANSFER_METRICS, value_field, label_field)
        qs = self._apply_sort(qs, widget, label_field)

        return self._format_output(
            list(qs), value_field, label_field, widget,
            get_metric_label_extended("transfer", widget.metric),
            cf_label_map=cf_label_map,
        )

    def _disposal_data(self, widget, user, company_id: str) -> dict:
        from apps.assets.disposals.models import AssetDisposalRequest

        qs = AssetDisposalRequest.objects.all()

        if not has_admin_role_access(user):
            location_ids, category_ids, status_ids, department_ids = self._get_role_ids(user)
            qs = qs.filter(
                details__asset__department_id__in=department_ids,
                details__asset__location_id__in=location_ids,
                details__asset__asset_category_id__in=category_ids,
                details__asset__asset_status_id__in=status_ids,                
                ).distinct()

        qs = self._apply_restriction(qs, widget)
        qs = self._apply_filters(qs, widget, _DISPOSAL_FILTER_MAP)

        qs, date_bucket = self._apply_date_grouping(qs, widget, "created_at")

        value_field, label_field, cf_slug = self._resolve_group_by(widget)

        if date_bucket:
            value_field = date_bucket
            label_field = None

        if cf_slug:
            qs = self._annotate_cf_group_by(qs, cf_slug)

        cf_label_map = self._build_cf_label_map(cf_slug, widget.data_source) if cf_slug else None

        qs = self._apply_metric_annotation(qs, widget, _DISPOSAL_METRICS, value_field, label_field)
        qs = self._apply_sort(qs, widget, label_field)

        return self._format_output(
            list(qs), value_field, label_field, widget,
            get_metric_label_extended("disposal", widget.metric),
            cf_label_map=cf_label_map,
        )

    def _audit_data(self, widget, user, company_id: str) -> dict:
        from apps.audits.models import AuditRequest

        qs = AuditRequest.objects.all()

        qs = self._apply_filters(qs, widget, _AUDIT_FILTER_MAP)

        # TODO (date_grouping — AUDIT): not yet supported for this source.

        value_field, label_field, cf_slug = self._resolve_group_by(widget)

        if cf_slug:
            qs = self._annotate_cf_group_by(qs, cf_slug)

        cf_label_map = self._build_cf_label_map(cf_slug, widget.data_source) if cf_slug else None

        qs = self._apply_metric_annotation(qs, widget, _AUDIT_METRICS, value_field, label_field)
        qs = self._apply_sort(qs, widget, label_field)

        return self._format_output(
            list(qs), value_field, label_field, widget,
            get_metric_label_extended("audit", widget.metric),
            cf_label_map=cf_label_map,
        )

    def _workflow_data(self, widget, user, company_id: str) -> dict:
        from apps.workflows.models_transaction import WorkflowTransaction

        qs = WorkflowTransaction.objects.all()

        qs = self._apply_filters(qs, widget, _WORKFLOW_FILTER_MAP)

        # TODO (date_grouping — WORKFLOW): not yet supported for this source.

        value_field, label_field, cf_slug = self._resolve_group_by(widget)

        if cf_slug:
            qs = self._annotate_cf_group_by(qs, cf_slug)

        cf_label_map = self._build_cf_label_map(cf_slug, widget.data_source) if cf_slug else None

        qs = self._apply_metric_annotation(qs, widget, _WORKFLOW_METRICS, value_field, label_field)
        qs = self._apply_sort(qs, widget, label_field)

        return self._format_output(
            list(qs), value_field, label_field, widget,
            get_metric_label_extended("workflow", widget.metric),
            cf_label_map=cf_label_map,
        )

    def _activity_data(self, widget, user, company_id: str) -> dict:
        from apps.schedule.models import Activity

        qs = Activity.objects.all()

        qs = self._apply_filters(qs, widget, _ACTIVITY_FILTER_MAP)

        qs, date_bucket = self._apply_date_grouping(qs, widget, "due_date")

        value_field, label_field, cf_slug = self._resolve_group_by(widget)

        if date_bucket:
            value_field = date_bucket
            label_field = None

        if cf_slug:
            qs = self._annotate_cf_group_by(qs, cf_slug)

        cf_label_map = self._build_cf_label_map(cf_slug, widget.data_source) if cf_slug else None

        qs = self._apply_metric_annotation(qs, widget, _ACTIVITY_METRICS, value_field, label_field)
        qs = self._apply_sort(qs, widget, label_field)

        return self._format_output(
            list(qs), value_field, label_field, widget,
            get_metric_label_extended("activity", widget.metric),
            cf_label_map=cf_label_map,
        )
