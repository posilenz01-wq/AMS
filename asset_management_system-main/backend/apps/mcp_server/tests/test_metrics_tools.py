"""
Metric tools: tool surface, dynamic widget-config building, allow-listing, clamping, id masking, table-config filters.
No DB: the chart schema and the table schemas are fixtures and the dashboard views are stubbed (same approach as
test_lifecycle_tools.py). The engine's calculation and role scoping are the dashboard app's job and are not
re-tested here.
"""

import asyncio
import json
import uuid

import pytest
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.auth import AccessToken

from apps.mcp_server import asset_search as s
from apps.mcp_server import refs, runtime
from apps.mcp_server.tools import assets as asset_tools
from apps.mcp_server.tools import metrics as tools

CLAIMS = {"sub": "u", "org_id": "o"}
LOC = str(uuid.uuid4())
LOC_DATASOURCE = {"api_datasource": "/api/v1/master/locations/dropdown/", "label_key": "name", "value_key": "id"}


def col(key, label, *, ftype="", fkey="", sort="", cfg=None):
    d = {"key": key, "label": label, "visible": True, "order": 0, "width": 180, "cell_type": "textbox",
         "sort_key": sort, "filter_key": fkey, "filter_type": ftype, "relation_type": "direct"}
    if cfg is not None:
        d["filter_config"] = cfg
    return d


TABLE_SCHEMAS = {
    "asset": {"columns": [
        col("asset_name", "Name", ftype="text", fkey="asset_name", sort="asset_name"),
        col("purchase_date", "Purchased", ftype="date", fkey="purchase_date", cfg={"operators": ["gte", "lte"]}),
        col("location_detail.name", "Location", ftype="tree", fkey="location", cfg=LOC_DATASOURCE),
    ]},
    # request-level tables (one row per REQUEST); the line-level tables (asset_transfer / asset_disposal) are NOT
    # used by the metric tools, so they are deliberately absent: loading them would KeyError.
    "asset_transfer_request": {"columns": [
        col("status", "Status", ftype="text", fkey="status"),
        col("to_location_detail.name", "To", ftype="tree", fkey="to_location", cfg=LOC_DATASOURCE),
        col("created_at", "Created", ftype="date", fkey="created_at", cfg={"operators": ["gte", "lte"]}),
    ]},
    "asset_disposal_request": {"columns": [
        col("status", "Status", ftype="text", fkey="status"),
    ]},
}

CHART_SCHEMA = {
    "asset": {
        "label": "Asset",
        "metrics": [{"id": "count", "label": "Total Assets"}, {"id": "purchase_value_sum", "label": "Purchase Value"}],
        "group_by": [{"id": "location", "label": "Location"}, {"id": "cf_warranty", "label": "Warranty (Custom Field)"}],
        "filterable_dimensions": [{"id": "location", "label": "Location"}],
        "date_grouping_supported": False,
        "internal": "x",
    },
    "transfer": {
        "label": "Asset Transfer",
        "metrics": [{"id": "count", "label": "Total"}],
        "group_by": [{"id": "status", "label": "Status"}],
        "filterable_dimensions": [{"id": "status", "label": "Status"}],
        "date_grouping_supported": True,
    },
    "audit": {
        "label": "Audit",
        "metrics": [{"id": "count", "label": "Total"}],
        "group_by": [{"id": "status", "label": "Status"}],
        "filterable_dimensions": [{"id": "status", "label": "Status"}],
        "date_grouping_supported": False,
    },
}
PREVIEW_RESULT = {"labels": ["HQ", "Branch"], "datasets": [{"label": "Total Assets", "data": [12, 7]}],
                  "meta": {"total": 2, "truncated": False}, "internal": "x"}


def R(raw_id):
    return refs.codec_for(CLAIMS).encode(raw_id)


@pytest.fixture
def wired(monkeypatch):
    calls, loaded = [], []
    monkeypatch.setattr(runtime, "get_access_token", lambda: AccessToken(
        token="t", client_id="c", scopes=["ams:assets:read"], claims=CLAIMS))
    monkeypatch.setattr(runtime, "_run_sync", lambda claims, scopes, fn, args, kwargs: fn("IDENT", *args, **kwargs))
    monkeypatch.setattr(tools, "_schema_view", lambda: "SCHEMA_VIEW")
    monkeypatch.setattr(tools, "_preview_view", lambda: "PREVIEW_VIEW")

    def fake_load_catalog(identity, table="asset"):
        loaded.append(table)
        return s.build_catalog(TABLE_SCHEMAS[table])           # KeyError for any table the tool should not use

    def fake_call_view(view, identity, path, query=None, headers=None, body=None, **kw):
        calls.append((view, path, body, query))
        if view == "SCHEMA_VIEW":
            return CHART_SCHEMA
        if view == "DROPDOWN_VIEW":
            return {"results": [{"id": LOC, "name": "HQ"}]}
        return PREVIEW_RESULT

    monkeypatch.setattr(asset_tools, "_load_catalog", fake_load_catalog)
    monkeypatch.setattr(tools, "call_view", fake_call_view)
    monkeypatch.setattr(asset_tools, "call_view", fake_call_view)
    mcp = FastMCP("t")
    tools.register(mcp)
    mcp.loaded_tables = loaded
    return mcp, calls


def _call(mcp, name, args):
    res = asyncio.run(mcp.call_tool(name, args))
    data = res.structured_content
    return data.get("result", data) if isinstance(data, dict) else json.loads(res.content[0].text)


def test_tool_surface_is_read_only(wired):
    mcp, _ = wired
    tl = {t.name: t for t in asyncio.run(mcp.list_tools())}
    assert set(tl) == {"get_metric_schema", "find_metric_filter_options", "query_metric"}
    assert all(t.annotations.read_only_hint and not t.annotations.destructive_hint for t in tl.values())
    assert set(tl["query_metric"].parameters["properties"]) == {
        "source", "metric", "group_by", "filters", "date_grouping", "sort", "top_n"}
    assert set(tl["find_metric_filter_options"].parameters["properties"]) == {"source", "filter", "search", "limit"}
    assert tl["query_metric"].parameters["properties"]["sort"]["enum"] == [
        "value_desc", "value_asc", "label_asc", "label_desc"]
    assert "NEVER show an id" in tl["query_metric"].description and "never add, average" in tl["query_metric"].description
    assert "NEVER show the id" in tl["find_metric_filter_options"].description
    assert "one row per REQUEST" in tl["query_metric"].description
    assert "{query_tool}" not in tl["get_metric_schema"].description            # f-string actually applied


def test_registered_with_asset_tools_only_when_enabled():
    from apps.mcp_server.config import McpConfig
    from apps.mcp_server.tools import register_all

    for enabled in (True, False):
        mcp = FastMCP("t")
        register_all(mcp, McpConfig(resource_url="", auth0_domain="", enable_asset_tools=enabled))
        names = {t.name for t in asyncio.run(mcp.list_tools())}
        for n in ("query_metric", "get_metric_schema", "find_metric_filter_options"):
            assert (n in names) is enabled


def test_schema_overview_only_flags_which_sources_take_filters(wired):
    mcp, calls = wired
    out = _call(mcp, "get_metric_schema", {})
    assert calls[-1][:2] == ("SCHEMA_VIEW", "/api/v1/dashboard/chart-schema/")
    assert set(out["sources"]) == {"asset", "transfer", "audit"}
    assert out["sources"]["asset"]["metrics"][0] == {"id": "count", "label": "Total Assets"}
    assert [out["sources"][k]["filters"] for k in ("asset", "transfer", "audit")] == [True, True, False]
    assert all("filter_catalog" not in v for v in out["sources"].values())      # catalog only when one source asked
    assert out["sources"]["transfer"]["date_grouping_supported"] is True
    assert "internal" not in json.dumps(out) and mcp.loaded_tables == []        # no table schema loaded for overview


def test_schema_for_a_source_returns_its_request_level_filter_catalog(wired):
    mcp, _ = wired
    out = _call(mcp, "get_metric_schema", {"source": "transfer"})
    assert set(out["sources"]) == {"transfer"} and mcp.loaded_tables == ["asset_transfer_request"]
    groups = {g["label"]: g for g in out["sources"]["transfer"]["filter_catalog"]}
    assert set(groups) == {"Status", "To", "Created"}
    assert groups["To"]["values_via"] == 'find_metric_filter_options(source="transfer", filter="to_location")'
    assert "status__icontains" in json.dumps(groups["Status"]["params"])
    assert "sortable" not in json.dumps(out)
    assert "filter_catalog" not in _call(mcp, "get_metric_schema", {"source": "audit"})["sources"]["audit"]
    with pytest.raises(ToolError, match="Unknown source"):
        _call(mcp, "get_metric_schema", {"source": "assetz"})


def test_filter_options_use_the_request_level_table_and_mask_ids(wired, monkeypatch):
    mcp, calls = wired
    seen = {}

    class M:
        func, kwargs = "DROPDOWN_VIEW", {}

    import django.urls
    monkeypatch.setattr(django.urls, "resolve", lambda path: (seen.setdefault("path", path), M)[1])
    out = _call(mcp, "find_metric_filter_options", {"source": "transfer", "filter": "to_location", "search": "hq"})
    assert mcp.loaded_tables == ["asset_transfer_request"]
    assert seen["path"] == "/api/v1/master/locations/dropdown/"                 # from the table schema, not the AI
    assert calls[-1][0] == "DROPDOWN_VIEW" and calls[-1][3] == {"search": "hq", "limit": 20}
    assert out["source"] == "transfer" and out["options"] == [{"id": R(LOC), "label": "HQ"}]
    with pytest.raises(ToolError, match="not supported for source 'audit'"):
        _call(mcp, "find_metric_filter_options", {"source": "audit", "filter": "status"})
    with pytest.raises(ToolError, match="no selectable options"):
        _call(mcp, "find_metric_filter_options", {"source": "transfer", "filter": "../../etc/passwd"})


def test_query_builds_widget_config_and_shapes_result(wired):
    mcp, calls = wired
    out = _call(mcp, "query_metric", {
        "source": "asset", "metric": "count", "group_by": "location", "top_n": 500})
    view, path, body, _ = calls[-1]
    assert (view, path) == ("PREVIEW_VIEW", "/api/v1/dashboard/widget-preview/")
    assert body == {"data_source": "asset", "metric": "count", "group_by": "location", "sort_by": "value_desc",
                    "top_n": 50}                                             # no filters -> no table_filters key
    assert out["labels"] == ["HQ", "Branch"] and out["datasets"][0]["data"] == [12, 7]
    assert out["meta"] == {"total": 2, "truncated": False}
    assert out["applied"] == {"filters": {}, "date_grouping": None, "sort": "value_desc", "top_n": 50}
    assert "internal" not in json.dumps(out) and mcp.loaded_tables == []        # no filters -> no table schema needed


def test_asset_filters_are_allow_listed_encoded_and_sent_as_table_filters(wired):
    mcp, calls = wired
    out = _call(mcp, "query_metric", {
        "source": "asset", "metric": "count", "group_by": "location",
        "filters": {"asset_name__icontains": "lap", "location": [R(LOC)], "purchase_date__gte": "2025-01-01"}})
    body = calls[-1][2]
    assert mcp.loaded_tables == ["asset"]
    assert body["table_filters"] == {                                        # ref decoded, list encoded
        "asset_name__icontains": "lap", "location": LOC, "purchase_date__gte": "2025-01-01"}
    assert "filters" not in body                                             # dashboard-style filters unused
    assert LOC not in json.dumps(out)                                        # result ids are masked again
    assert out["applied"]["filters"] == {**body["table_filters"], "location": R(LOC)}


def test_transfer_filters_use_the_request_level_table_not_the_line_level_one(wired):
    mcp, calls = wired
    _call(mcp, "query_metric", {"source": "transfer", "metric": "count", "group_by": "status",
                                "filters": {"status__icontains": "PEND", "to_location": [R(LOC)],
                                            "created_at__gte": "2026-01-01"}})
    assert mcp.loaded_tables == ["asset_transfer_request"]
    assert calls[-1][2]["table_filters"] == {
        "status__icontains": "PEND", "to_location": LOC, "created_at__gte": "2026-01-01"}
    # line-level names (search_transfers) do not exist on the request-level table: rejected before the API is called
    n_calls = len(calls)
    with pytest.raises(ToolError, match="transfer_request__status__icontains"):
        _call(mcp, "query_metric", {"source": "transfer", "metric": "count", "group_by": "status",
                                    "filters": {"transfer_request__status__icontains": "x"}})
    assert all(c[0] != "PREVIEW_VIEW" for c in calls[n_calls:])


def test_disposal_filters_use_the_request_level_table(wired):
    mcp, _ = wired
    # the fixture's chart schema has no disposal source, so exercise the table lookup directly
    cat = tools._filter_catalog("IDENT", "disposal")
    assert mcp.loaded_tables == ["asset_disposal_request"] and "status__icontains" in cat.filters


def test_filters_on_a_source_without_table_schema_are_rejected(wired):
    mcp, calls = wired
    with pytest.raises(ToolError, match="not supported for source 'audit'"):
        _call(mcp, "query_metric", {"source": "audit", "metric": "count", "group_by": "status",
                                    "filters": {"status": "OPEN"}})
    assert all(c[0] == "SCHEMA_VIEW" for c in calls)


def test_date_grouping_is_forwarded_only_when_given(wired):
    mcp, calls = wired
    _call(mcp, "query_metric", {"source": "transfer", "metric": "count", "group_by": "status"})
    assert "date_grouping" not in calls[-1][2] and "top_n" not in calls[-1][2]
    _call(mcp, "query_metric", {"source": "transfer", "metric": "count", "group_by": "status",
                                "date_grouping": "month", "sort": "label_asc"})
    assert calls[-1][2]["date_grouping"] == "month" and calls[-1][2]["sort_by"] == "label_asc"


def test_custom_field_group_by_is_allowed_from_schema(wired):
    mcp, calls = wired
    _call(mcp, "query_metric", {"source": "asset", "metric": "count", "group_by": "cf_warranty"})
    assert calls[-1][2]["group_by"] == "cf_warranty"


@pytest.mark.parametrize("args, message", [
    ({"source": "assets", "metric": "count", "group_by": "location"}, "Unknown source 'assets'"),
    ({"source": "asset", "metric": "cnt", "group_by": "location"}, "Unknown metric for 'asset' 'cnt'"),
    ({"source": "asset", "metric": "count", "group_by": "loc"}, "Unknown group_by for 'asset' 'loc'"),
    ({"source": "asset", "metric": "count", "group_by": "location", "filters": {"status": ["x"]}}, "status"),
])
def test_unknown_names_are_rejected_before_calling_the_api(wired, args, message):
    mcp, calls = wired
    with pytest.raises(ToolError, match=message):
        _call(mcp, "query_metric", args)
    assert all(c[0] == "SCHEMA_VIEW" for c in calls)                         # preview view never reached


def test_filter_caps(wired):
    mcp, calls = wired
    too_many = {f"asset_name__icontains{i}": "x" for i in range(s.MAX_FILTERS + 1)}
    with pytest.raises(ToolError):
        _call(mcp, "query_metric", {"source": "asset", "metric": "count", "group_by": "location", "filters": too_many})
    assert all(c[0] == "SCHEMA_VIEW" for c in calls)


def test_bad_literals_are_rejected_by_the_tool_schema(wired):
    mcp, _ = wired
    with pytest.raises(Exception):
        _call(mcp, "query_metric", {"source": "asset", "metric": "count", "group_by": "location",
                                    "date_grouping": "decade"})
