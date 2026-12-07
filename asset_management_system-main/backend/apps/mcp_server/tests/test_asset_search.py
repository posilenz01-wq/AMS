"""
Asset search contract: catalog from the table_config schema (filter/sort only), allow-list + encoding, tool wiring.
Value validation is the API's job (see FOLLOWUP.md), so it is deliberately NOT tested/duplicated here.
No DB: the schema is a fixture shaped like schema_generator._column_to_dict output, and the
DRF view call is stubbed (the real view needs a tenant DB - see README open items).
"""

import asyncio
import json
import uuid

import pytest
from fastmcp.server.auth import AccessToken
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from apps.mcp_server import asset_search as s
from apps.mcp_server import refs, runtime
from apps.mcp_server.tools import assets as tools

U1, U2 = str(uuid.uuid4()), str(uuid.uuid4())
CLAIMS = {"sub": "u", "org_id": "o"}


def R(raw_id):
    """The opaque reference the AI sees for a real id (ids never leave the tools raw - see refs.py)."""
    return refs.codec_for(CLAIMS).encode(raw_id)


def col(key, label, *, ftype="", fkey="", sort="", cfg=None, visible=False, rel="direct"):
    d = {"key": key, "label": label, "visible": visible, "order": 0, "width": 180, "cell_type": "textbox",
         "sort_key": sort, "filter_key": fkey, "filter_type": ftype, "relation_type": rel}
    if cfg is not None:
        d["filter_config"] = cfg
    return d


SCHEMA = {"name": "asset", "columns": [
    col("asset_name", "Asset Name", ftype="text", fkey="asset_name", sort="asset_name", visible=True),
    col("asset_tag", "Asset Tag", ftype="text", fkey="asset_tag", sort="asset_tag", visible=True),
    col("rfid_epc_id", "RFID EPC", ftype="text", fkey="rfid_epc_id", cfg={"operators": ["exact"]}),
    col("purchase_value", "Purchase Value", ftype="number", fkey="purchase_value", sort="purchase_value",
        cfg={"operators": ["exact", "gte", "lte", "gt", "lt"]}, visible=True),
    col("purchase_date", "Purchase Date", ftype="date", fkey="purchase_date", sort="purchase_date",
        cfg={"operators": ["exact", "gte", "lte"]}),
    col("is_disposed", "Disposed", ftype="boolean", fkey="is_disposed"),
    col("asset_status_detail.name", "Status", ftype="select", fkey="asset_status", visible=True,
        cfg={"multiple": True, "async": True, "api_datasource": "/api/v1/assets/addon/asset-statuses/dropdown/",
             "label_key": "name", "value_key": "id"}),
    col("location_detail.location_hierarchy", "Location", ftype="tree", fkey="location", visible=True,
        cfg={"api_datasource": "/api/v1/master/locations/dropdown/", "label_key": "name", "value_key": "id"}),
    col("unmapped_detail.name", "Unmapped", ftype="select", fkey="unmapped",
        cfg={"api_datasource": "/api/v1/table-config/empty-options/?model=X"}),
    col("kind", "Kind", ftype="select_choice", fkey="kind",
        cfg={"options": [{"label": "Fixed", "value": "FIXED"}, {"label": "Consumable", "value": "CONS"}]}),
    col("warranties_detail[*].amc_end_date", "AMC End Date", ftype="date", fkey="warranties__amc_end_date",
        cfg={"operators": ["lte"]}, rel="o2m"),
    # custom fields
    col("custom_fields_detail.owner", "Owner", ftype="json_text", fkey="custom_fields__owner", sort="custom_fields__owner",
        cfg={"operators": ["icontains"]}, visible=True, rel="annotation"),
    col("custom_fields_detail.cost_centre", "Cost Centre", ftype="json_number", fkey="custom_fields__cost_centre",
        sort="custom_fields__cost_centre", cfg={"operators": ["exact", "gte", "lte"]}, rel="annotation"),
    col("custom_fields_detail.tier", "Tier", ftype="json_select", fkey="custom_fields__tier",
        sort="custom_fields__tier", rel="annotation",
        cfg={"multiple": False, "async": True, "api_datasource": f"/api/v1/custom-forms/list-masters/{U2}/options/dropdown/",
             "label_key": "label", "value_key": "id"}),
    col("custom_fields_detail.tags", "Tags", ftype="json_multiselect", fkey="custom_fields__tags", sort="", rel="annotation",
        cfg={"multiple": True}),
]}


@pytest.fixture
def cat():
    return s.build_catalog(SCHEMA)


# --- catalog ----------------------------------------------------------------

def test_filter_params_follow_runtime_conventions(cat):
    p = set(cat.filters)
    assert {"asset_name__icontains", "rfid_epc_id__exact", "purchase_value__gte", "purchase_value__lt",
            "purchase_date__lte", "is_disposed", "asset_status", "location", "kind",
            "warranties__amc_end_date__lte"} <= p
    assert "asset_name" not in p and "purchase_value" not in p        # operator params only for text/number/date
    assert {"custom_fields__owner__icontains", "custom_fields__cost_centre__gte", "custom_fields__tier",
            "custom_fields__tags"} <= p
    assert cat.filters["custom_fields__tier"].custom_field


def test_sorts_exclude_o2m_and_multichoice(cat):
    assert "asset_name" in cat.sorts and "custom_fields__owner" in cat.sorts
    assert "warranties__amc_end_date" not in cat.sorts and "custom_fields__tags" not in cat.sorts


def test_lookups_only_for_safe_datasources(cat):
    assert set(cat.lookups) == {"asset_status", "location", "custom_fields__tier"}   # empty-options excluded
    assert cat.lookups["custom_fields__tier"]["label_key"] == "label"


def test_describe_groups_and_points_to_lookup(cat):
    d = s.describe(cat)
    by_label = {f["label"]: f for f in d["filters"]}
    assert len(by_label["Purchase Value"]["params"]) == 5
    assert by_label["Status"]["values_via"] == 'find_filter_options(filter="asset_status")'
    assert by_label["Kind"]["choices"] == [{"label": "Fixed", "value": "FIXED"}, {"label": "Consumable", "value": "CONS"}]
    assert by_label["Owner"]["custom_field"] is True
    assert set(d) == {"filters", "sortable"}                      # no grid-display data leaks into the AI schema


# --- validation -------------------------------------------------------------

def test_values_are_only_transport_encoded(cat):
    out = s.normalize_filters(cat, {
        "purchase_value__gte": 1000, "purchase_date__lte": "2025-12-31", "is_disposed": False,
        "asset_status": [U1, U2], "kind": ["FIXED", "CONS"], "asset_name__icontains": "  laptop ",
        "custom_fields__cost_centre__lte": "42.5", "custom_fields__tier": U1,
    })
    assert out == {
        "purchase_value__gte": "1000", "purchase_date__lte": "2025-12-31", "is_disposed": "false",
        "asset_status": f"{U1},{U2}", "kind": "FIXED,CONS", "asset_name__icontains": "laptop",
        "custom_fields__cost_centre__lte": "42.5", "custom_fields__tier": U1,
    }


def test_values_are_not_semantically_validated_by_mcp(cat):
    # The API validates values (static filters -> HTTP 400, surfaced by rest_bridge). MCP just forwards them.
    out = s.normalize_filters(cat, {"purchase_value__gte": "abc", "purchase_date__lte": "31/12/2025",
                                    "asset_status": "Active", "kind": "bogus"})
    assert out == {"purchase_value__gte": "abc", "purchase_date__lte": "31/12/2025",
                   "asset_status": "Active", "kind": "bogus"}


def test_empty_values_are_skipped(cat):
    assert s.normalize_filters(cat, {"asset_name__icontains": "", "asset_status": [], "is_disposed": None}) == {}


@pytest.mark.parametrize("bad", [
    {"paginate": "false"}, {"limit": 100000}, {"cf": "false"}, {"ordering": "x"}, {"dropdown": "true"},
    {"search": "x"},
    {"asset_name": "x"},                       # missing operator suffix -> not a real param
    {"purchase_value__between": 1},
])
def test_unknown_or_reserved_params_rejected(cat, bad):
    with pytest.raises(ToolError, match="Unknown filter"):
        s.normalize_filters(cat, bad)


def test_unknown_filter_suggests_close_match(cat):
    with pytest.raises(ToolError, match="purchase_value__gte"):
        s.normalize_filters(cat, {"purchase_value_gte": 1})


def test_size_caps_and_unencodable_values(cat):
    assert len(s.normalize_filters(cat, {"asset_name__icontains": "x" * 500})["asset_name__icontains"]) == s.MAX_TEXT
    with pytest.raises(ToolError, match="at most"):
        s.normalize_filters(cat, {"asset_status": [U1] * 51})
    with pytest.raises(ToolError, match="objects are not supported"):
        s.normalize_filters(cat, {"asset_name__icontains": {"a": 1}})


def test_sort_is_allow_listed_and_mixing_is_not_second_guessed(cat):
    assert s.normalize_sort(cat, ["-purchase_value", "asset_name"]) == "-purchase_value,asset_name"
    assert s.normalize_sort(cat, "-custom_fields__owner") == "-custom_fields__owner"
    assert s.normalize_sort(cat, None) is None
    # Standard + custom-field mix is forwarded as-is; the API's behaviour is documented in FOLLOWUP.md (A2).
    assert s.normalize_sort(cat, ["asset_name", "custom_fields__owner"]) == "asset_name,custom_fields__owner"
    with pytest.raises(ToolError, match="not sortable"):
        s.normalize_sort(cat, ["warranties__amc_end_date"])
    with pytest.raises(ToolError, match="at most"):
        s.normalize_sort(cat, ["asset_name"] * 4)


@pytest.fixture
def wired(monkeypatch):
    calls = []
    monkeypatch.setattr(runtime, "get_access_token", lambda: AccessToken(
        token="t", client_id="c", scopes=["ams:assets:read"], claims=CLAIMS))
    monkeypatch.setattr(runtime, "_run_sync", lambda claims, scopes, fn, args, kwargs: fn("IDENT", *args, **kwargs))
    monkeypatch.setattr(tools, "_load_catalog", lambda identity: s.build_catalog(SCHEMA))
    monkeypatch.setattr(tools.s, "get_search_view", lambda: "SEARCH_VIEW")

    def fake_call_view(view, identity, path, query=None, headers=None, **kw):
        calls.append((view, path, query, kw, headers))
        if view == "SEARCH_VIEW":
            return {"count": 123, "limit": 2, "next": "http://x/?page=2", "previous": None,
                    "results": [{"id": U1, "asset_name": "L1", "asset_tag": "T1", "purchase_value": "10.00",
                                 "asset_status_detail": {"name": "Active"},
                                 "location_detail": {"location_hierarchy": "HQ"},
                                 "custom_fields_detail": {"owner": "Ravi"}}]}
        return {"results": [{"id": U1, "name": "Active"}, {"id": U2, "name": "Retired"}]}   # dropdown

    monkeypatch.setattr(tools, "call_view", fake_call_view)
    mcp = FastMCP("t")
    tools.register(mcp)
    return mcp, calls


def _call(mcp, name, args):
    res = asyncio.run(mcp.call_tool(name, args))  # fastmcp 4 -> ToolResult
    data = res.structured_content
    if isinstance(data, dict):
        return data.get("result", data)
    return json.loads(res.content[0].text)


def test_tools_have_expected_json_schema(wired):
    mcp, _ = wired
    tl = {t.name: t for t in asyncio.run(mcp.list_tools())}
    assert set(tl) == {"get_asset_search_schema", "find_filter_options", "search_assets", "get_asset"}
    props = tl["search_assets"].parameters["properties"]
    assert set(props) == {"filters", "sort", "output", "limit", "page"}
    assert set(props["output"]["enum"]) == set(s.OUTPUT_LEVELS)
    assert tl["get_asset"].parameters["properties"]["output"]["enum"] == ["standard", "full"]
    assert all(t.annotations.read_only_hint for t in tl.values())


def test_search_builds_runtime_request_and_shapes_output(wired):
    mcp, calls = wired
    out = _call(mcp, "search_assets", {
        "filters": {"purchase_value__gte": 500, "custom_fields__owner__icontains": "ravi"},
        "sort": ["-purchase_value"], "limit": 500, "page": 2})
    view, path, params, _, headers = calls[-1]
    assert view == "SEARCH_VIEW" and path == "/api/v1/assets/" and headers == {}   # standard = default serializer
    assert params == {"purchase_value__gte": "500", "custom_fields__owner__icontains": "ravi",
                      "cf": "true", "limit": 50, "page": 2, "ordering": "-purchase_value"}
    assert out["total"] == 123 and out["has_more"] is True and out["page_size"] == 50 and out["output"] == "standard"
    assert out["assets"][0] == {"id": R(U1), "asset_name": "L1", "asset_tag": "T1", "purchase_value": "10.00",
                                "status": "Active", "location": "HQ",
                                "custom_fields": {"owner": "Ravi"}}
    assert "columns" not in out                                  # fixed compact row, no grid columns
    assert out["applied"] == {"filters": {"purchase_value__gte": "500", "custom_fields__owner__icontains": "ravi"},
                              "sort": "-purchase_value"}


def test_search_rejects_injection_before_calling_the_view(wired):
    mcp, calls = wired
    with pytest.raises(ToolError, match="Unknown filter"):
        asyncio.run(mcp.call_tool("search_assets", {"filters": {"paginate": "false"}}))
    assert calls == []


def test_search_with_no_args_uses_defaults(wired):
    mcp, calls = wired
    _call(mcp, "search_assets", {})
    assert calls[-1][2] == {"cf": "true", "limit": 20, "page": 1}


def test_find_filter_options_uses_schema_datasource_only(wired, monkeypatch):
    mcp, calls = wired
    seen = {}

    class M:
        func, kwargs = "DROPDOWN_VIEW", {}

    import django.urls
    monkeypatch.setattr(django.urls, "resolve", lambda path: (seen.setdefault("path", path), M)[1])
    out = _call(mcp, "find_filter_options", {"filter": "asset_status", "search": "act"})
    assert seen["path"] == "/api/v1/assets/addon/asset-statuses/dropdown/"      # from schema, not from the AI
    assert calls[-1][0] == "DROPDOWN_VIEW" and calls[-1][2] == {"search": "act", "limit": 20}
    assert out["options"] == [{"id": R(U1), "label": "Active"}, {"id": R(U2), "label": "Retired"}]


def test_find_filter_options_inline_choices_and_unknown(wired):
    mcp, _ = wired
    out = _call(mcp, "find_filter_options", {"filter": "kind", "search": "cons"})
    assert out["options"] == [{"id": "CONS", "label": "Consumable"}]
    with pytest.raises(ToolError, match="no selectable options"):
        asyncio.run(mcp.call_tool("find_filter_options", {"filter": "../../etc/passwd"}))
    with pytest.raises(ToolError, match="no selectable options"):
        asyncio.run(mcp.call_tool("find_filter_options", {"filter": "unmapped"}))   # empty-options datasource


def test_schema_tool_returns_description_and_usage(wired):
    mcp, _ = wired
    out = _call(mcp, "get_asset_search_schema", {})
    assert out["filters"] and out["sortable"] and "usage" in out and "columns" not in out


# --- output levels (serializer choice) ---------------------------------------

def test_output_levels_map_to_the_views_own_serializer_switches():
    L = s.OUTPUT_LEVELS
    assert L["minimal"].headers == {"requesting-client": "mobile", "view": "short"} and not L["minimal"].params
    assert L["brief"].params == {"dropdown": "true"} and not L["brief"].headers
    assert L["summary"].headers == {"requesting-client": "mobile"} and not L["summary"].params
    assert L["standard"].trim and not L["full"].trim and L["standard"].serializer == L["full"].serializer
    assert list(L) == ["minimal", "brief", "summary", "standard", "full"]            # cheapest first
    with pytest.raises(ToolError, match="Unknown output"):
        s.output_spec("everything")


@pytest.mark.parametrize("level,headers,extra", [
    ("minimal", {"requesting-client": "mobile", "view": "short"}, {}),
    ("brief", {}, {"dropdown": "true"}),
    ("summary", {"requesting-client": "mobile"}, {}),
    ("full", {}, {}),
])
def test_search_sends_the_selected_serializer_switches(wired, level, headers, extra):
    mcp, calls = wired
    _call(mcp, "search_assets", {"output": level, "filters": {"asset_name__icontains": "x"}})
    _, _, params, _, sent_headers = calls[-1]
    assert sent_headers == headers
    assert params == {"asset_name__icontains": "x", **extra, "cf": "true", "limit": 20, "page": 1}


def test_light_levels_pass_the_serializer_payload_through_untrimmed(wired):
    mcp, calls = wired
    out = _call(mcp, "search_assets", {"output": "summary"})
    assert out["output"] == "summary"
    assert out["assets"][0]["asset_status_detail"] == {"name": "Active"}      # row as the view returned it
    std = _call(mcp, "search_assets", {})
    assert "asset_status_detail" not in std["assets"][0] and std["assets"][0]["status"] == "Active"


def test_ai_cannot_override_serializer_switch_through_filters(wired):
    mcp, calls = wired
    for bad in ({"dropdown": "true"}, {"requesting-client": "mobile"}, {"view": "short"}):
        with pytest.raises(ToolError, match="Unknown filter"):
            asyncio.run(mcp.call_tool("search_assets", {"filters": bad}))
    assert calls == []


def test_get_asset_output_levels(wired, monkeypatch):
    import sys
    import types

    mcp, _ = wired
    aid = str(uuid.uuid4())
    row = {"id": aid, "asset_name": "L1", "description": "d", "internal": "x", "asset_status_detail": {"name": "Active"}}

    # The real AssetDetailView needs the Django app registry; stand in for it (auto-restored by monkeypatch).
    fake_views = types.ModuleType("apps.assets.views")
    fake_views.AssetDetailView = type("V", (), {"as_view": staticmethod(lambda mapping: "DETAIL_VIEW")})
    monkeypatch.setitem(sys.modules, "apps.assets.views", fake_views)
    paths = []
    monkeypatch.setattr(tools, "call_view",
                        lambda view, identity, path, query=None, headers=None, **kw: paths.append(path) or row)

    std = _call(mcp, "get_asset", {"asset_id": R(aid)})                    # the AI passes the reference it was given
    full = _call(mcp, "get_asset", {"asset_id": aid, "output": "full"})   # a pasted raw id still works
    assert std == {"id": R(aid), "asset_name": "L1", "description": "d", "status": "Active"}   # compact, no "internal"
    assert full == {**row, "id": R(aid)}                                                       # complete record
    assert paths == [f"/api/v1/assets/{aid}/"] * 2                         # the API only ever sees the real id


def test_compact_fields_are_in_the_serializer_payload():
    """pick() silently skips keys the payload lacks, so a field removed from the serializer would just vanish from
    the compact output. Keep the field lists in step with the serializers (VAMSG-1795: a removed Asset field lingered here)."""
    from apps.assets.serializers import AssetListSerializer, AssetSerializer

    assert set(tools._LIST_FIELDS) <= set(AssetListSerializer.Meta.fields)   # search_assets standard (list view)
    assert set(tools._DETAIL_FIELDS) <= set(AssetSerializer.Meta.fields)     # get_asset standard (detail view)
