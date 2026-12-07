"""
Metric tools (read-only). Registered with the asset tools (MCP_ENABLE_ASSET_TOOLS).

  get_metric_schema          which sources / metrics / group-bys exist, and (per source) which filters
  find_metric_filter_options ids for reference filters of a source (location, status, custom choice fields...)
  query_metric               one live aggregate ("assets by location", "transfer cost by month") built on the fly

This is the dashboard widget engine without the dashboard: nothing is stored. `query_metric` assembles a widget
config from its arguments and sends it to the stateless, MCP-only `WidgetPreviewView` (called in-process, not routed
for web users), which validates it with the same rules as saving a widget and computes it with the same ChartDataEngine (same role
scoping as a saved widget). The tool is generic: sources, metrics and group-bys come from the live chart schema, so
a new source or metric in apps/dashboard needs no change here.

Filters are table-config params (`{filter_key}__{operator}`, custom fields included), the same convention as
search_assets, but taken from the table that matches what the engine AGGREGATES:
  asset     table "asset"                    (same as search_assets)
  transfer  table "asset_transfer_request"   one row per REQUEST (the existing "asset_transfer" is one row per asset
  disposal  table "asset_disposal_request"   line; asset-line columns are `details__...`, any line matching counts)
Names are allow-listed from that table's schema, values are validated by the API. They are sent as `table_filters`,
which the MCP-only preview view accepts (web users have no access to it). Audit, workflow and
activity have no table schema yet, so they take no filters.

Rules (see .claude/rules/mcp-server.md): view-only via rest_bridge, names allow-listed from the schema, values
validated by the API, bounded output, ids masked (decode_refs on filter values), figures come from the tool -
the model never sums or averages.
"""

from typing import Any, Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations

from apps.mcp_server import asset_search as s
from apps.mcp_server.refs import decode_refs
from apps.mcp_server.rest_bridge import call_view
from apps.mcp_server.runtime import run_as_user
from apps.mcp_server.tools import assets as _assets

_READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)

SCHEMA_PATH = "/api/v1/dashboard/chart-schema/"
# Label for the in-process request only: WidgetPreviewView is NOT routed (MCP only), nothing serves this URL.
PREVIEW_PATH = "/api/v1/dashboard/widget-preview/"

MAX_TOP_N = 50
MAX_LIMIT = _assets.MAX_LIMIT

# Source -> table_config schema that defines its filters. Keep in sync with
# apps/dashboard/services/table_filters.py SOURCES (the backend only accepts these three).
_FILTER_TABLES = {
    "asset": "asset",
    "transfer": "asset_transfer_request",
    "disposal": "asset_disposal_request",
}


# ----------------------------------------------------------------------------- helpers

def _schema_view():
    from apps.dashboard.views import ChartSchemaView
    return ChartSchemaView.as_view()


def _preview_view():
    from apps.dashboard.views import WidgetPreviewView
    return WidgetPreviewView.as_view()


def _load_chart_schema(identity) -> dict:
    """Live chart schema (static sources + this tenant's custom-field group-bys), exactly as the dashboard builder sees it."""
    return call_view(_schema_view(), identity, SCHEMA_PATH)


def _ids(items) -> list[str]:
    """Ids of a schema list whose entries are `{"id": ..., "label": ...}` (tolerates bare strings)."""
    return [i.get("id") if isinstance(i, dict) else i for i in items or []]


def _entry(items) -> list[dict]:
    return [{"id": i.get("id"), "label": i.get("label")} if isinstance(i, dict) else {"id": i} for i in items or []]


def _check_name(kind: str, value: str, allowed: list[str], schema_tool: str) -> None:
    """Allow-list a name taken from the AI against the schema (the API still validates the combination)."""
    if value not in allowed:
        hint = s._suggest(value, dict.fromkeys(allowed)).strip()
        raise ToolError(f"Unknown {kind} '{value}'. {hint} See {schema_tool}.".replace("  ", " "))


def _filter_catalog(identity, source: str) -> s.Catalog:
    """Filter catalog of the table that defines this source's filters (incl. this tenant's custom fields)."""
    table = _FILTER_TABLES.get(source)
    if table is None:
        raise ToolError(
            f"Filters are not supported for source '{source}' yet. Leave `filters` empty "
            f"(supported: {', '.join(_FILTER_TABLES)})."
        )
    return _assets._load_catalog(identity, table)


# ----------------------------------------------------------------------------- registration

def register(mcp: FastMCP) -> None:
    schema_tool, options_tool, query_tool = "get_metric_schema", "find_metric_filter_options", "query_metric"

    # --- schema ---------------------------------------------------------
    schema_description = (
        "Describe what can be measured: for each data source (asset, transfer, disposal, audit, workflow, activity) "
        "the metrics (e.g. count, purchase value sum), the group-bys (what to break the number down by, including this "
        "company's custom-field dimensions named cf_<slug>) and whether date grouping (day/week/month/year) is "
        f"supported. Call this before {query_tool}. Pass `source` to see only that source; for asset, transfer and "
        "disposal this also returns `filter_catalog`: every filter you may pass to "
        f"{query_tool} (exact parameter names, operators, and for reference filters how to look up values with "
        f"{options_tool}). Without `source` each source only says whether it takes filters (`filters`; null = none "
        "yet). Does not modify anything."
    )

    @mcp.tool(name=schema_tool, description=schema_description, annotations=_READ_ONLY)
    async def metric_schema(source: str | None = None) -> dict:
        def _impl(identity):
            schema = _load_chart_schema(identity)
            if source is not None:
                _check_name("source", source, list(schema), schema_tool)
            sources: dict[str, dict] = {}
            for name, d in schema.items():
                if source not in (None, name):
                    continue
                entry = {
                    "label": d.get("label"),
                    "metrics": _entry(d.get("metrics")),
                    "group_by": _entry(d.get("group_by")),
                    "date_grouping_supported": bool(d.get("date_grouping_supported")),
                    "filters": bool(name in _FILTER_TABLES),
                }
                if source == name and name in _FILTER_TABLES:
                    catalog = s.describe(_filter_catalog(identity, name), options_tool)["filters"]
                    for g in catalog:                      # the options tool also needs the source
                        if "values_via" in g:
                            g["values_via"] = g["values_via"].replace("(", f'(source="{name}", ', 1)
                    entry["filter_catalog"] = catalog
                sources[name] = entry
            return {
                "sources": sources,
                "usage": (
                    f"{query_tool}(source, metric, group_by, filters={{param: value}}, "
                    "date_grouping?, sort?, top_n<=50). Use only ids listed here. Call "
                    f"{schema_tool}(source=...) to see that source's filters; reference values come from "
                    f"{options_tool}. Dates are YYYY-MM-DD; text filters use the *_icontains style names listed."
                ),
            }

        return await run_as_user(
            _impl, tool=schema_tool, audit_args={"source": source},
        )

    # --- filter options -------------------------------------------------
    options_description = (
        f"List the selectable values (and their ids) for a reference filter of a {query_tool} source, e.g. a "
        "location, status, category, custodian or a custom choice field. Use the `filter` name exactly as in "
        f"{schema_tool}(source=...).filter_catalog (the base name, without an operator). Each option has an opaque "
        f"`id`: pass it to {query_tool} in `filters` exactly as received. STRICT RULE: NEVER show the id to the user "
        "(show the label). Only values the signed-in user may see are returned. Does not modify anything."
    )

    @mcp.tool(name=options_tool, description=options_description, annotations=_READ_ONLY)
    async def metric_filter_options(source: str, filter: str, search: str = "", limit: int = 20) -> dict:
        lim = max(1, min(int(limit), MAX_LIMIT))
        needle = (search or "").strip()[:100]

        def _impl(identity):
            out = _assets._filter_options(_filter_catalog(identity, source), identity, filter, needle, lim, schema_tool)
            return {"source": source, **out}

        return await run_as_user(
            _impl, tool=options_tool,
            audit_args={"source": source, "filter": filter, "search": needle, "limit": lim},
        )

    # --- query ----------------------------------------------------------
    query_description = (
        "Compute one live metric like a dashboard chart, without saving anything: a number (count, sum, ...) "
        "broken down by one dimension, optionally per day/week/month/year. Returns only data the signed-in user may "
        "see (the same visibility as the dashboard). Examples: assets by location; purchase value by category; "
        "transfers by status; disposals sold value by month.\n"
        f"- source / metric / group_by: exact ids from {schema_tool} (custom-field group-bys are cf_<slug>). "
        "Not every metric/group-by pair is valid for every source - the API rejects invalid combinations.\n"
        f"- filters: {{param: value}} with exact names from {schema_tool}(source=...).filter_catalog (operators, "
        "dates YYYY-MM-DD, text and custom-field filters included). Same convention as search_assets, but the "
        "names come from the table that matches what is counted: for transfer and disposal that is one row per "
        "REQUEST (e.g. `status`, `to_location`, `created_at`), and the asset lines of a request are `details__...` "
        "(a request is counted when any of its assets matches); do not use the names of search_transfers / "
        f"search_disposals here. Reference values are ids from {options_tool} (pass them back exactly as received). "
        "All filters are AND-ed. Only asset, transfer and disposal accept filters; for audit, workflow and "
        "activity leave it empty.\n"
        "- date_grouping: day|week|month|year, only for sources where the schema says it is supported; "
        "it replaces the group-by with time buckets.\n"
        "- sort: value_desc (default), value_asc, label_asc, label_desc. top_n: keep the first N rows after sorting "
        f"(max {MAX_TOP_N}); `meta.truncated` tells you if rows were dropped and `meta.total` how many there were.\n"
        "Result: labels[] plus datasets[0].data[] aligned with it (one number per label). Report these figures as "
        "given - never add, average or re-estimate them yourself. STRICT RULE: NEVER show an id to the user. "
        "Does not modify anything."
    )

    @mcp.tool(name=query_tool, description=query_description, annotations=_READ_ONLY)
    async def query(
        source: str,
        metric: str,
        group_by: str,
        filters: dict[str, str | int | float | bool | list[str]] | None = None,
        date_grouping: Literal["day", "week", "month", "year"] | None = None,
        sort: Literal["value_desc", "value_asc", "label_asc", "label_desc"] = "value_desc",
        top_n: int | None = None,
    ) -> dict:
        top = None if top_n is None else max(1, min(int(top_n), MAX_TOP_N))
        flt = decode_refs(filters)              # ref_... -> real ids

        def _impl(identity):
            schema = _load_chart_schema(identity)
            _check_name("source", source, list(schema), schema_tool)
            src = schema[source]
            _check_name(f"metric for '{source}'", metric, _ids(src.get("metrics")), schema_tool)
            _check_name(f"group_by for '{source}'", group_by, _ids(src.get("group_by")), schema_tool)
            applied: dict[str, str] = {}
            if flt:
                applied = s.normalize_filters(_filter_catalog(identity, source), flt, schema_tool)

            body: dict[str, Any] = {
                "data_source": source, "metric": metric, "group_by": group_by, "sort_by": sort,
            }
            if applied:
                body["table_filters"] = applied
            if date_grouping:
                body["date_grouping"] = date_grouping
            if top:
                body["top_n"] = top

            data = call_view(_preview_view(), identity, PREVIEW_PATH, body=body)
            return {
                "source": source,
                "metric": metric,
                "group_by": date_grouping and f"{group_by} by {date_grouping}" or group_by,
                "labels": data.get("labels", []),
                "datasets": data.get("datasets", []),
                "meta": data.get("meta", {}),
                "applied": {"filters": applied, "date_grouping": date_grouping, "sort": sort, "top_n": top},
            }

        return await run_as_user(
            _impl, tool=query_tool,
            audit_args={"source": source, "metric": metric, "group_by": group_by, "filters": flt,
                        "date_grouping": date_grouping, "sort": sort, "top_n": top},
        )
