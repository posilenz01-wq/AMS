"""
Stateless widget queries.

A saved ``DashboardWidget`` is just a bag of config values; ``ChartDataEngine.compute`` reads
``data_source, metric, group_by, filters, date_grouping, sort_by, top_n`` from it and nothing else. This module
lets a caller (e.g. the MCP-only ``WidgetPreviewView``) run the SAME engine from an in-memory
config, so nothing is written to the database.

Also holds the config validators shared with ``DashboardWidgetSerializer`` so a saved widget and an ad-hoc one
are validated by exactly one implementation.
"""

from types import SimpleNamespace

from rest_framework.exceptions import ValidationError

from apps.dashboard.models import SortBy
from apps.dashboard.services.chart_data_engine import ChartDataEngine
from apps.dashboard.services.chart_schema import CHART_SCHEMA, get_valid_filter_keys


def validate_custom_field_group_by(data_source: str, group_by: str) -> None:
    """Verify that ``cf_<slug>`` resolves to a chartable CustomFieldDefinition for *data_source*."""
    from apps.custom_forms.models import CustomFieldDefinition, CFFieldType
    from django.contrib.contenttypes.models import ContentType

    # Non-chartable types: textbox, multiline_text, email
    non_chartable = {
        CFFieldType.TEXTBOX,
        CFFieldType.MULTILINE_TEXT,
        CFFieldType.EMAIL,
    }

    cf_slug = group_by[3:]  # strip "cf_"
    source_spec = CHART_SCHEMA.get(data_source, {}).get("content_type_spec")

    if source_spec is None:
        raise ValidationError(
            {"group_by": f"Data source '{data_source}' does not support custom-field group_by."}
        )

    try:
        ct = ContentType.objects.get_by_natural_key(source_spec["app_label"], source_spec["model"])
    except ContentType.DoesNotExist:
        raise ValidationError(
            {
                "group_by": (
                    f"Could not resolve content type for data source '{data_source}'. "
                    "Verify 'content_type_spec' in chart_schema.py matches the registered "
                    "app_label and model name."
                )
            }
        )

    try:
        cf = CustomFieldDefinition.objects.get(slug=cf_slug, content_type=ct)
    except CustomFieldDefinition.DoesNotExist:
        raise ValidationError(
            {"group_by": f"No custom field with slug '{cf_slug}' found for data source '{data_source}'."}
        )

    if cf.field_type in non_chartable:
        raise ValidationError(
            {
                "group_by": (
                    f"Custom field '{cf_slug}' has type '{cf.field_type}' which is not "
                    "chartable. Only NUMERIC, DECIMAL, CHOICES, MULTI_CHOICES, and DATE "
                    "custom fields may be used as group_by dimensions."
                )
            }
        )


def validate_filter_keys(data_source: str, filters: dict) -> None:
    """Verify all keys in *filters* are valid filterable dimensions for *data_source*."""
    valid_keys = get_valid_filter_keys(data_source)
    invalid = [k for k in filters if k not in valid_keys]
    if invalid:
        raise ValidationError(
            {
                "filters": (
                    f"Invalid filter dimension(s) {invalid} for data source "
                    f"'{data_source}'. Valid keys: {valid_keys}."
                )
            }
        )


def build_transient_widget(config: dict, restrict_to=None) -> SimpleNamespace:
    """Unsaved stand-in for a DashboardWidget carrying exactly the attributes the engine reads.

    *restrict_to* (optional queryset of primary keys) is the MCP-only table-config filter, see
    ``services/table_filters.py``; saved widgets never have it.
    """
    return SimpleNamespace(
        restrict_to=restrict_to,
        data_source=config["data_source"],
        metric=config["metric"],
        group_by=config["group_by"],
        date_grouping=config.get("date_grouping") or None,
        filters=config.get("filters") or {},
        sort_by=config.get("sort_by") or SortBy.VALUE_DESC,
        top_n=config.get("top_n") or None,
    )


def run_widget_query(config: dict, user, company_id, restrict_to=None) -> dict:
    """Compute chart data for an in-memory widget config. Nothing is persisted.

    *config* must already be validated (see ``WidgetPreviewSerializer``). Role scoping is whatever
    ``ChartDataEngine`` applies for *user* - identical to a saved widget. *restrict_to* narrows it further
    (MCP-only table-config filters).
    """
    return ChartDataEngine().compute(build_transient_widget(config, restrict_to), user, company_id)
