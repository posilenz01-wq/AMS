"""
Serializers for the custom dashboard system.

Covers:
  • UserDashboard  — CRUD
  • DashboardWidget — CRUD with cross-field validation
  • WidgetDataResponse — read-only payload returned by the data endpoint
"""

from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from apps.dashboard.models import (
    DashboardWidget,
    DateGrouping,
    SortBy,
    UserDashboard,
    WidgetDataSource,
)
from apps.dashboard.services.chart_schema import (
    CHART_SCHEMA,
    get_valid_metrics,
    get_valid_group_by,
    get_valid_filter_keys,
    is_date_grouping_supported,
    validate_widget_config,
)
from apps.dashboard.services.table_filters import validate_table_filters
from apps.dashboard.services.widget_query import (
    validate_custom_field_group_by,
    validate_filter_keys,
)

# Upper bound for top_n on ad-hoc (preview) widgets; saved widgets are unchanged.
MAX_TOP_N = 100


# ---------------------------------------------------------------------------
# UserDashboard
# ---------------------------------------------------------------------------

class UserDashboardSerializer(serializers.ModelSerializer):
    """Serializer for UserDashboard create / update / list operations.

    ``user`` and ``company`` are set by the view, not accepted from the request
    body.
    """

    widget_count = serializers.SerializerMethodField(
        help_text="Number of widgets attached to this dashboard."
    )

    class Meta:
        model = UserDashboard
        fields = [
            "id",
            "name",
            "description",
            "widget_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "widget_count"]

    def get_widget_count(self, obj) -> int:
        return obj.widgets.count()


# ---------------------------------------------------------------------------
# DashboardWidget
# ---------------------------------------------------------------------------

class DashboardWidgetSerializer(serializers.ModelSerializer):
    """Serializer for DashboardWidget create / update / list operations.

    Validation rules
    ────────────────
    1. data_source must be a value in WidgetDataSource.
    2. metric must be valid for the chosen data_source (see chart_schema.py).
    3. group_by must be valid for the chosen data_source, OR be a 'cf_<slug>'
       referring to a chartable CustomFieldDefinition (NUMERIC, DECIMAL,
       CHOICES, DATE) on the data source's content type.
    4. All keys in filters must be valid filterable dimensions for data_source.
    5. date_grouping may only be set when data_source supports it.

    TODO (series_by): When DashboardWidget.series_by is added to the model,
    validate it here:
      - Must exist in CHART_SCHEMA[data_source]['series_by_dimensions'].
      - Must differ from group_by.

    TODO (advanced_filters): When filters evolve to a structured list
    [{field, operator, value, logic}], validate that 'operator' is in the
    allowed set for the field's type (e.g. gt/lt only for numeric/date fields).
    """

    class Meta:
        model = DashboardWidget
        fields = [
            "id",
            "dashboard",
            "title",
            "data_source",       # functional
            "chart_type",        # functional
            "metric",            # functional — Y-axis
            "group_by",          # functional — X-axis
            "date_grouping",     # functional, extendable (see TODO in models.py)
            "filters",           # functional, extendable (see TODO in models.py)
            "sort_by",           # functional
            "top_n",             # functional
            "show_legend",       # functional
            "color_scheme",      # stored, not yet consumed by engine (see TODO in models.py)
            "position",          # functional
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    # ------------------------------------------------------------------
    # Cross-field validation
    # ------------------------------------------------------------------

    def validate(self, attrs):
        # On partial update, fall back to the instance's existing values
        # for fields not present in the incoming payload.
        instance = self.instance

        data_source = attrs.get("data_source", getattr(instance, "data_source", None))
        metric = attrs.get("metric", getattr(instance, "metric", None))
        group_by = attrs.get("group_by", getattr(instance, "group_by", None))
        date_grouping = attrs.get("date_grouping", getattr(instance, "date_grouping", None))
        filters = attrs.get("filters", getattr(instance, "filters", {}))

        if data_source and metric and group_by:
            # 1 & 2 & 3 (static dimensions): schema-level validation
            validate_widget_config(data_source, metric, group_by, date_grouping)

            # 3 (custom-field dimensions): verify the cf_<slug> exists and is chartable
            if group_by.startswith("cf_"):
                self._validate_custom_field_group_by(data_source, group_by)

        # 4: filter keys
        if data_source and filters:
            self._validate_filter_keys(data_source, filters)

        return attrs

    # The cf_<slug> and filter-key validators live in services/widget_query.py so the
    # stateless preview endpoint validates ad-hoc widgets with the same code.
    _validate_custom_field_group_by = staticmethod(validate_custom_field_group_by)
    _validate_filter_keys = staticmethod(validate_filter_keys)


# ---------------------------------------------------------------------------
# Widget preview (stateless, nothing is stored)
# ---------------------------------------------------------------------------

class WidgetPreviewSerializer(serializers.Serializer):
    """Ad-hoc widget config for the MCP-only ``WidgetPreviewView``. Same rules as DashboardWidgetSerializer."""

    data_source = serializers.ChoiceField(choices=WidgetDataSource.choices)
    metric = serializers.CharField(max_length=100)
    group_by = serializers.CharField(max_length=100)
    date_grouping = serializers.ChoiceField(choices=DateGrouping.choices, required=False, allow_null=True)
    sort_by = serializers.ChoiceField(choices=SortBy.choices, required=False, default=SortBy.VALUE_DESC)
    top_n = serializers.IntegerField(required=False, allow_null=True, min_value=1, max_value=MAX_TOP_N)
    filters = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField(), allow_empty=True),
        required=False,
        default=dict,
    )
    # Table-config runtime params ({filter_key}__{operator}: value), same as the list screens. The whole view is MCP
    # only (not routed, IsMcpRequest). See services/table_filters.py.
    table_filters = serializers.DictField(
        child=serializers.CharField(allow_blank=False, max_length=500),
        required=False,
        default=dict,
    )

    def validate(self, attrs):
        data_source = attrs["data_source"]
        validate_widget_config(data_source, attrs["metric"], attrs["group_by"], attrs.get("date_grouping"))
        if attrs["group_by"].startswith("cf_"):
            validate_custom_field_group_by(data_source, attrs["group_by"])
        if attrs.get("filters"):
            validate_filter_keys(data_source, attrs["filters"])
        if attrs.get("table_filters"):
            validate_table_filters(data_source, attrs["table_filters"])
        return attrs


# ---------------------------------------------------------------------------
# Widget data response (read-only)
# ---------------------------------------------------------------------------

class WidgetDataResponseSerializer(serializers.Serializer):
    """Read-only serializer for the chart data payload returned by the data endpoint.

    Shape::

        {
            "labels":   ["Location A", "Location B"],
            "datasets": [{"label": "Total Assets", "data": [12, 7]}],
            "meta":     {"total": 5, "truncated": false}
        }
    """

    labels = serializers.ListField(child=serializers.CharField(), help_text="X-axis labels.")
    datasets = serializers.ListField(
        child=serializers.DictField(),
        help_text=(
            "List of dataset objects. Each has 'label' (str) and 'data' (list of numbers). "
            # TODO (series_by): When series_by is implemented, this list will contain one
            # entry per unique series_by value instead of always being a single-item list.
            # TODO (color_scheme): Each dataset will also carry 'backgroundColor' once
            # the color_scheme token is resolved to a hex array in ChartDataEngine.
        ),
    )
    meta = serializers.DictField(
        help_text="{'total': original row count before top_n, 'truncated': bool}."
    )
