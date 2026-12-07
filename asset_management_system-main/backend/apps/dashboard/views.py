"""
API views for the custom dashboard system.

URL layout (all prefixed with /api/v1/dashboard/ from dashboard/urls.py):

  GET  /dashboards/                                 — list user's dashboards
  POST /dashboards/                                 — create dashboard
  GET  /dashboards/<dashboard_id>/                  — retrieve
  PUT  /dashboards/<dashboard_id>/                  — full update
  PATCH /dashboards/<dashboard_id>/                 — partial update
  DELETE /dashboards/<dashboard_id>/                — delete

  GET  /dashboards/<dashboard_id>/widgets/          — list widgets
  POST /dashboards/<dashboard_id>/widgets/          — create widget
  GET  /dashboards/<dashboard_id>/widgets/<widget_id>/         — retrieve
  PUT  /dashboards/<dashboard_id>/widgets/<widget_id>/         — full update
  PATCH /dashboards/<dashboard_id>/widgets/<widget_id>/        — partial update
  DELETE /dashboards/<dashboard_id>/widgets/<widget_id>/       — delete

  GET  /dashboards/<dashboard_id>/widgets/<widget_id>/data/    — chart payload

  GET  /chart-schema/                               — available sources/metrics/dimensions

Not routed here (MCP only, called in-process by the MCP bridge): WidgetPreviewView — chart payload for an
ad-hoc (unsaved) widget config.
"""

import logging

from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.core.company_context import get_current_company_id
from apps.core.permissions.role_permissions import IsAuthenticated

from apps.dashboard.models import UserDashboard, DashboardWidget
from apps.dashboard.services.chart_schema import (
    CHART_SCHEMA,
    get_dynamic_metrics,
    get_dynamic_group_by,
)
from apps.dashboard.services.chart_data_engine import ChartDataEngine
from apps.dashboard.permissions import IsMcpRequest
from apps.dashboard.services.table_filters import table_filter_restriction
from apps.dashboard.services.widget_query import run_widget_query
from apps.dashboard.serializers import (
    UserDashboardSerializer,
    DashboardWidgetSerializer,
    WidgetDataResponseSerializer,
    WidgetPreviewSerializer,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_dashboard_for_user(dashboard_id, user):
    """Return the UserDashboard owned by *user*, or raise NotFound."""
    try:
        return UserDashboard.objects.get(id=dashboard_id, user=user)
    except UserDashboard.DoesNotExist:
        raise NotFound("Dashboard not found.")


def _get_widget_for_dashboard(widget_id, dashboard):
    """Return a DashboardWidget belonging to *dashboard*, or raise NotFound."""
    try:
        return DashboardWidget.objects.get(id=widget_id, dashboard=dashboard)
    except DashboardWidget.DoesNotExist:
        raise NotFound("Widget not found.")


# ---------------------------------------------------------------------------
# Dashboard CRUD
# ---------------------------------------------------------------------------

class UserDashboardListCreateView(generics.ListCreateAPIView):
    """List dashboards owned by the current user, or create a new one.

    Dashboards are private per user — this endpoint only ever returns /
    operates on dashboards belonging to ``request.user`` within the current
    company.
    """

    serializer_class = UserDashboardSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return UserDashboard.objects.filter(user=self.request.user).order_by("name")

    def perform_create(self, serializer):
        company_id = get_current_company_id()
        serializer.save(user=self.request.user, company_id=company_id)


class UserDashboardDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a single dashboard.

    Ownership is enforced: only the dashboard's owner can access it.
    """

    serializer_class = UserDashboardSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return _get_dashboard_for_user(
            self.kwargs["dashboard_id"], self.request.user
        )


# ---------------------------------------------------------------------------
# Widget CRUD
# ---------------------------------------------------------------------------

class DashboardWidgetListCreateView(APIView):
    """List widgets for a dashboard, or create a new widget."""

    permission_classes = [IsAuthenticated]

    def _get_dashboard(self, dashboard_id):
        return _get_dashboard_for_user(dashboard_id, self.request.user)

    def get(self, request, dashboard_id):
        dashboard = self._get_dashboard(dashboard_id)
        widgets = dashboard.widgets.order_by("position")
        serializer = DashboardWidgetSerializer(widgets, many=True)
        return Response(serializer.data)

    def post(self, request, dashboard_id):
        dashboard = self._get_dashboard(dashboard_id)
        serializer = DashboardWidgetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Enforce that the widget is created for the correct dashboard
        if str(serializer.validated_data.get("dashboard", dashboard).id) != str(dashboard.id):
            raise ValidationError(
                {"dashboard": "Widget must belong to the dashboard in the URL."}
            )

        company_id = get_current_company_id()
        serializer.save(dashboard=dashboard, company_id=company_id)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class DashboardWidgetDetailView(APIView):
    """Retrieve, update, or delete a single widget."""

    permission_classes = [IsAuthenticated]

    def _get_widget(self, dashboard_id, widget_id):
        dashboard = _get_dashboard_for_user(dashboard_id, self.request.user)
        return _get_widget_for_dashboard(widget_id, dashboard)

    def get(self, request, dashboard_id, widget_id):
        widget = self._get_widget(dashboard_id, widget_id)
        return Response(DashboardWidgetSerializer(widget).data)

    def put(self, request, dashboard_id, widget_id):
        widget = self._get_widget(dashboard_id, widget_id)
        serializer = DashboardWidgetSerializer(widget, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request, dashboard_id, widget_id):
        widget = self._get_widget(dashboard_id, widget_id)
        serializer = DashboardWidgetSerializer(widget, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, dashboard_id, widget_id):
        widget = self._get_widget(dashboard_id, widget_id)
        widget.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Widget data endpoint
# ---------------------------------------------------------------------------

class DashboardWidgetDataView(APIView):
    """Return the computed chart payload for a single widget.

    Calls ChartDataEngine.compute(widget, user, company_id) and returns the
    result through WidgetDataResponseSerializer.

    TODO (caching): chart data computation is currently synchronous. For large
    datasets, wrap ChartDataEngine.compute() in a cache layer (e.g. Redis or
    Django cache, keyed by widget.id + str(widget.updated_at) + filters hash)
    to avoid redundant DB queries on repeated requests.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, dashboard_id, widget_id):
        dashboard = _get_dashboard_for_user(dashboard_id, request.user)
        widget = _get_widget_for_dashboard(widget_id, dashboard)
        company_id = get_current_company_id()

        engine = ChartDataEngine()
        chart_data = engine.compute(widget, request.user, company_id)

        serializer = WidgetDataResponseSerializer(data=chart_data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)


# ---------------------------------------------------------------------------
# Widget preview endpoint (stateless)
# ---------------------------------------------------------------------------

class WidgetPreviewView(APIView):
    """Compute chart data for an ad-hoc widget config. Nothing is stored.

    POST body = the functional fields of a widget (data_source, metric, group_by, date_grouping,
    sort_by, top_n, filters). Validated by WidgetPreviewSerializer (same rules as saving a widget)
    and computed by the same ChartDataEngine, so role scoping is identical to a saved widget.

    It is a POST only because the config is a body; it is read-only (no rows are created/changed).

    MCP ONLY, not for web users. Two independent locks:
      1. It is not routed in urls.py: the MCP bridge calls it in-process (``rest_bridge.call_view``), so there is no
         URL a browser or API client could hit.
      2. ``IsMcpRequest`` refuses (403) anything the bridge did not send, in case a route is ever added by mistake.
    So ``table_filters`` (table-config runtime params, same as the list screens) need no extra check here.
    """

    permission_classes = [IsAuthenticated, IsMcpRequest]

    def post(self, request):
        serializer = WidgetPreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        config = dict(serializer.validated_data)

        table_filters = config.pop("table_filters", None) or {}
        restrict_to = None
        if table_filters:
            restrict_to = table_filter_restriction(
                config["data_source"], table_filters, request.user, request
            )

        chart_data = run_widget_query(
            config, request.user, get_current_company_id(), restrict_to=restrict_to
        )

        serializer = WidgetDataResponseSerializer(data=chart_data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)


# ---------------------------------------------------------------------------
# Chart schema endpoint
# ---------------------------------------------------------------------------

class ChartSchemaView(APIView):
    """Return the available data sources, metrics, group-by dimensions, and
    filterable dimensions for the current company.

    Static system-field options come from CHART_SCHEMA in chart_schema.py.
    Custom-field group_by options are appended dynamically per data source
    using the company's active CustomFieldDefinition records.

    TODO (series_by): When series_by is implemented, include a
    'series_by_dimensions' list in each source's schema response here,
    sourced from CHART_SCHEMA[source]['series_by_dimensions'].
    """

    permission_classes = [IsAuthenticated]

    # Field types that are chartable (can be used as group_by dimensions)
    _CHARTABLE_CF_TYPES = frozenset(["numeric", "decimal", "choices", "multi_choices", "date"])

    def get(self, request):
        company_id = get_current_company_id()
        schema = self._build_schema(company_id)
        return Response(schema)

    def _build_schema(self, company_id) -> dict:
        """Build the schema response, injecting custom-field group_by options."""
        result = {}

        for source_id, source_def in CHART_SCHEMA.items():
            entry = {
                "label":                source_def["label"],
                "metrics":              list(source_def["metrics"]) + get_dynamic_metrics(source_id),
                "group_by":             list(source_def["group_by"]) + get_dynamic_group_by(source_id),
                "filterable_dimensions": list(source_def["filterable_dimensions"]),
                "date_grouping_supported": source_def["date_grouping_supported"],
                # TODO (series_by): add series_by_dimensions here when implemented.
            }

            # Append chartable custom fields to group_by
            if source_def.get("content_type_spec") and company_id:
                cf_options = self._get_custom_field_group_by_options(
                    source_def["content_type_spec"], company_id
                )
                entry["group_by"] = entry["group_by"] + cf_options

            result[source_id] = entry

        return result

    def _get_custom_field_group_by_options(self, content_type_spec: dict, company_id) -> list:
        """Return group_by option dicts for chartable custom fields.

        Each entry has the form::

            {"id": "cf_warranty_status", "label": "Warranty Status (Custom Field)"}
        """
        try:
            from apps.custom_forms.models import CustomFieldDefinition
            from django.contrib.contenttypes.models import ContentType

            ct = ContentType.objects.get_by_natural_key(
                content_type_spec["app_label"], content_type_spec["model"]
            )
        except Exception:
            logger.warning(
                "ChartSchemaView: could not resolve ContentType for spec %s.",
                content_type_spec,
            )
            return []

        fields = CustomFieldDefinition.objects.filter(
            company_id=company_id,
            content_type=ct,
            field_type__in=self._CHARTABLE_CF_TYPES,
            is_hidden=False,
        ).values("slug", "label")

        return [
            {"id": f"cf_{cf['slug']}", "label": f"{cf['label']} (Custom Field)"}
            for cf in fields
        ]
