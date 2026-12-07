"""
Models for the custom dashboard app.

This app owns all user-created named dashboards and their chart widgets.
The existing legacy dashboard (DashboardChartConfig, UserDashboardPreferences,
DashboardChartTypes) remains in apps.reporting and is untouched.
"""

import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model

from apps.core.managers import CompanyManager

User = get_user_model()


# =============================================================================
# Enums
# =============================================================================

class WidgetDataSource(models.TextChoices):
    ASSET    = "asset",    _("Asset")
    TRANSFER = "transfer", _("Asset Transfer")
    DISPOSAL = "disposal", _("Asset Disposal")
    AUDIT    = "audit",    _("Audit")
    WORKFLOW = "workflow", _("Workflow")
    ACTIVITY = "activity", _("Activity / Schedule")


class WidgetChartType(models.TextChoices):
    BAR  = "bar",  _("Bar Chart")
    PIE  = "pie",  _("Pie Chart")
    LINE = "line", _("Line Chart")
    AREA = "area", _("Area Chart")


class DateGrouping(models.TextChoices):
    DAY   = "day",   _("Day")
    WEEK  = "week",  _("Week")
    MONTH = "month", _("Month")
    YEAR  = "year",  _("Year")


class SortBy(models.TextChoices):
    VALUE_DESC = "value_desc", _("Highest First")
    VALUE_ASC  = "value_asc",  _("Lowest First")
    LABEL_ASC  = "label_asc",  _("Label A → Z")
    LABEL_DESC = "label_desc", _("Label Z → A")


# =============================================================================
# Models
# =============================================================================

class UserDashboard(models.Model):
    """
    A named dashboard owned by a single user within a company.

    Users can create multiple dashboards and populate each with DashboardWidget
    instances that render chart data on demand.  Dashboards are private — no
    sharing between users is supported in this version.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="user_dashboards",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="custom_dashboards",
        verbose_name=_("User"),
    )
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"), blank=True, null=True)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("User Dashboard")
        verbose_name_plural = _("User Dashboards")
        ordering = ["user", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "company", "name"],
                name="unique_dashboard_name_per_user_company",
            )
        ]
        indexes = [
            models.Index(fields=["user"],    name="idx_udash_user"),
            models.Index(fields=["company"], name="idx_udash_company"),
        ]

    def __str__(self):
        return f"{self.user} – {self.name}"


class DashboardWidget(models.Model):
    """
    A single chart widget attached to a UserDashboard.

    Each widget is fully self-describing: it carries the data_source, chart_type,
    metric (Y-axis), group_by (X-axis) and a set of optional display/filter
    parameters.  The ChartDataEngine in services/chart_data_engine.py reads these
    fields and produces the chart payload at request time.

    Custom-field group_by
    ─────────────────────
    Set group_by to "cf_<slug>" to group by a CustomFieldDefinition value stored
    in the model's custom_field_data JSONField.  The slug must belong to a
    chartable field type (NUMERIC, DECIMAL, CHOICES, DATE) on the corresponding
    data source's content type.

    Deferred features (see TODO comments below)
    ────────────────────────────────────────────
    - series_by       : stacked chart support (second dimension)
    - advanced_filters: AND/OR filter operators
    - color_scheme    : token-to-hex-array mapping in the engine
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dashboard = models.ForeignKey(
        UserDashboard,
        on_delete=models.CASCADE,
        related_name="widgets",
        verbose_name=_("Dashboard"),
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="dashboard_widgets",
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    title = models.CharField(
        _("Title"),
        max_length=200,
        blank=True,
        help_text=_(
            "Display label for this widget.  Auto-generated from data_source + group_by "
            "if left blank."
        ),
    )

    # ── Chart configuration ──────────────────────────────────────────────────
    data_source = models.CharField(
        _("Data Source"),
        max_length=20,
        choices=WidgetDataSource.choices,
        help_text=_("Entity this chart draws data from."),
    )
    chart_type = models.CharField(
        _("Chart Type"),
        max_length=10,
        choices=WidgetChartType.choices,
        default=WidgetChartType.BAR,
    )
    metric = models.CharField(
        _("Metric (Y-Axis)"),
        max_length=100,
        help_text=_(
            "Aggregated numeric value plotted on the Y-axis. "
            "Examples: 'count', 'purchase_value_sum'. "
            "Valid values per data source are defined in services/chart_schema.py."
        ),
    )
    group_by = models.CharField(
        _("Group By (X-Axis)"),
        max_length=100,
        help_text=_(
            "Dimension / category for the X-axis. "
            "Use 'cf_<slug>' prefix for custom fields (e.g. 'cf_warranty_status'). "
            "Valid values per data source are defined in services/chart_schema.py."
        ),
    )

    # TODO (series_by): Add a 'series_by' CharField here when stacked chart support is needed.
    # series_by splits each X-axis bar into sub-segments by a second dimension
    # (e.g. group_by=location, series_by=status → stacked bar per location broken down by status).
    # Implementation checklist:
    #   1. Add 'series_by_dimensions' list to each data source in CHART_SCHEMA (chart_schema.py).
    #   2. Extend _resolve_group_by() in ChartDataEngine to return a series_field.
    #   3. Pivot results in _format_output(): one dataset per unique series_by value, data arrays
    #      aligned to the shared labels list.
    #   4. Add cross-field validation in DashboardWidgetSerializer.validate():
    #      series_by must differ from group_by and exist in schema['series_by_dimensions'].

    date_grouping = models.CharField(
        _("Date Grouping"),
        max_length=10,
        choices=DateGrouping.choices,
        blank=True,
        null=True,
        help_text=_(
            "Time-bucket for date-aware group_by dimensions. "
            "Only meaningful when the data source has date_grouping_supported=True "
            "in chart_schema.py CHART_SCHEMA.  "
            # TODO (date_grouping — ASSET): ASSET source does not yet support date_grouping.
            # To enable: set date_grouping_supported=True in CHART_SCHEMA['asset'], define
            # date_field (e.g. 'purchase_date'), and add the TruncMonth/Week/Year handling
            # in ChartDataEngine._asset_data() (chart_data_engine.py).
        ),
    )
    filters = models.JSONField(
        _("Filters"),
        default=dict,
        blank=True,
        help_text=_(
            "Optional pre-applied filter dict keyed by filterable dimension ID. "
            "Each value is a list of IDs (strings) to include. "
            "Example: {'location': ['uuid1', 'uuid2']}. "
            "Valid dimension keys per data source are defined in chart_schema.py. "
            # TODO (advanced_filters): Currently a flat {dimension: [ids]} dict.
            # To support AND/OR operators and comparators (gt, lt, contains), evolve to a
            # structured list: [{'field': str, 'operator': str, 'value': any, 'logic': 'AND'|'OR'}].
            # Update DashboardWidgetSerializer.validate() and ChartDataEngine._apply_filters()
            # accordingly when this is needed.
        ),
    )

    # ── Display options ──────────────────────────────────────────────────────
    sort_by = models.CharField(
        _("Sort By"),
        max_length=20,
        choices=SortBy.choices,
        default=SortBy.VALUE_DESC,
    )
    top_n = models.PositiveSmallIntegerField(
        _("Top N"),
        null=True,
        blank=True,
        help_text=_("Limit chart to the top N bars/slices after sorting. Null = show all."),
    )
    show_legend = models.BooleanField(_("Show Legend"), default=True)
    color_scheme = models.CharField(
        _("Color Scheme"),
        max_length=50,
        blank=True,
        null=True,
        help_text=_(
            "Color palette token for this widget. Currently stored but not yet applied by the engine. "
            # TODO (color_scheme): Define a ColorScheme TextChoices enum
            # (e.g. DEFAULT, RAINBOW, MONO_BLUE, MONO_GREEN) and map each token to a hex array
            # in ChartDataEngine._apply_color_scheme() (chart_data_engine.py).
            # Attach the array to each dataset as 'backgroundColor' in _format_output().
        ),
    )
    position = models.IntegerField(
        _("Position"),
        default=0,
        help_text=_("Integer ordering within the dashboard. Lower values appear first."),
    )

    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    objects = CompanyManager()

    class Meta:
        verbose_name = _("Dashboard Widget")
        verbose_name_plural = _("Dashboard Widgets")
        ordering = ["dashboard", "position"]
        indexes = [
            models.Index(fields=["dashboard"],   name="idx_widget_dashboard"),
            models.Index(fields=["company"],      name="idx_widget_company"),
            models.Index(fields=["data_source"],  name="idx_widget_data_source"),
        ]

    def __str__(self):
        return f"{self.dashboard.name} – {self.title or self.data_source}/{self.group_by}"
