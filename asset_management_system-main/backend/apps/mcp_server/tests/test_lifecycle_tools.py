"""
Transfer + disposal tools: tool surface, request building, output shaping, id masking, allow-listing.
No DB: the schema is a fixture and the DRF views are stubbed (the real ones need a tenant DB), same approach as
test_asset_search.py. Visibility itself is the views' job and is not re-tested here.
"""

import asyncio
import dataclasses
import json
import uuid

import pytest
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.auth import AccessToken

from apps.mcp_server import asset_search as s
from apps.mcp_server import refs, runtime
from apps.mcp_server.tools import assets as asset_tools
from apps.mcp_server.tools import lifecycle as tools

CLAIMS = {"sub": "u", "org_id": "o"}
TRANSFER, ASSET, LOC, REQ_DISP = (str(uuid.uuid4()) for _ in range(4))


def R(raw_id):
    return refs.codec_for(CLAIMS).encode(raw_id)


def col(key, label, *, ftype="", fkey="", sort="", cfg=None):
    d = {"key": key, "label": label, "visible": True, "order": 0, "width": 180, "cell_type": "textbox",
         "sort_key": sort, "filter_key": fkey, "filter_type": ftype, "relation_type": "direct"}
    if cfg is not None:
        d["filter_config"] = cfg
    return d


SCHEMAS = {
    "asset_transfer": {"columns": [
        col("asset_detail.asset_tag", "Asset Tag", ftype="text", fkey="asset__asset_tag", sort="asset__asset_tag"),
        col("transfer_request_detail.created_at", "Created", ftype="date", fkey="transfer_request__created_at",
            sort="transfer_request__created_at", cfg={"operators": ["gte", "lte"]}),
        col("transfer_request_detail.to_location.name", "To", ftype="tree", fkey="transfer_request__to_location",
            cfg={"api_datasource": "/api/v1/master/locations/dropdown/", "label_key": "name", "value_key": "id"}),
    ]},
    "asset_disposal": {"columns": [
        col("asset_detail.asset_tag", "Asset Tag", ftype="text", fkey="asset__asset_tag", sort="asset__asset_tag"),
        col("sold_value", "Sold Value", ftype="number", fkey="sold_value", sort="sold_value",
            cfg={"operators": ["gte", "lte"]}),
    ]},
}

TRANSFER_ROW = {
    "id": str(uuid.uuid4()), "transfer_request": TRANSFER, "asset": ASSET, "internal": "x",
    "asset_detail": {"asset_tag": "T1", "asset_name": "Laptop", "serial_number": "S1", "secret": "x"},
    "from_location_detail": {"id": LOC, "name": "A", "location_hierarchy": "HQ > A"},
    "current_custodian_detail": {"id": str(uuid.uuid4()), "full_name": "Ravi"},
    "current_department_detail": {"id": str(uuid.uuid4()), "name": "IT"},
    "transfer_request_detail": {
        "id": TRANSFER, "status": "PENDING", "status_display": "Pending", "reason_display": "Relocation",
        "transfer_cost": "10.00", "created_at": "2026-01-01", "internal": "x",
        "to_location_detail": {"id": LOC, "name": "B", "location_hierarchy": "HQ > B"},
        "created_by_detail": {"id": str(uuid.uuid4()), "full_name": "Meena"},
    },
}
DISPOSAL_ROW = {
    "asset_disposal_request": REQ_DISP, "asset": ASSET, "disposal_date": "2026-02-02", "sold_value": "5.00",
    "calculated_depreciation_value": "1.00", "reason": "SOLD", "comments": "c", "internal": "x",
    "asset_detail": {"asset_tag": "T9", "asset_name": "Chair"},
    "asset_disposal_request_detail": {
        "id": REQ_DISP, "status": "COMPLETED", "status_display": "Completed", "created_at": "2026-02-01",
        "created_by_detail": {"id": str(uuid.uuid4()), "full_name": "Meena"}, "workflow_instance": str(uuid.uuid4()),
    },
}


@pytest.fixture
def wired(monkeypatch):
    calls = []
    monkeypatch.setattr(runtime, "get_access_token", lambda: AccessToken(
        token="t", client_id="c", scopes=["ams:assets:read"], claims=CLAIMS))
    monkeypatch.setattr(runtime, "_run_sync", lambda claims, scopes, fn, args, kwargs: fn("IDENT", *args, **kwargs))
    monkeypatch.setattr(asset_tools, "_load_catalog", lambda identity, table="asset": s.build_catalog(SCHEMAS[table]))

    def fake_call_view(view, identity, path, query=None, headers=None, **kw):
        calls.append((view, path, query, kw))
        if view == "TRANSFER_LIST":
            return {"count": 7, "next": "http://x/?page=2", "results": [TRANSFER_ROW]}
        if view == "DISPOSAL_LIST":
            return {"count": 1, "next": None, "results": [DISPOSAL_ROW]}
        if view == "TRANSFER_DETAIL":
            return {**TRANSFER_ROW["transfer_request_detail"], "id": TRANSFER, "details": [TRANSFER_ROW]}
        if view == "DISPOSAL_DETAIL":
            return {**DISPOSAL_ROW["asset_disposal_request_detail"], "id": REQ_DISP, "details": [DISPOSAL_ROW]}
        return {"results": [{"id": LOC, "name": "HQ"}]}                      # dropdown

    monkeypatch.setattr(tools, "call_view", fake_call_view)
    monkeypatch.setattr(asset_tools, "call_view", fake_call_view)
    fakes = {"transfer": ("TRANSFER_LIST", "TRANSFER_DETAIL"), "disposal": ("DISPOSAL_LIST", "DISPOSAL_DETAIL")}
    monkeypatch.setattr(tools, "SPECS", tuple(
        dataclasses.replace(sp, list_view=lambda v=fakes[sp.noun][0]: v, detail_view=lambda v=fakes[sp.noun][1]: v)
        for sp in tools.SPECS))
    mcp = FastMCP("t")
    tools.register(mcp)
    return mcp, calls


def _call(mcp, name, args):
    res = asyncio.run(mcp.call_tool(name, args))
    data = res.structured_content
    return data.get("result", data) if isinstance(data, dict) else json.loads(res.content[0].text)


def test_tool_surface_is_read_only_and_named_per_entity(wired):
    mcp, _ = wired
    tl = {t.name: t for t in asyncio.run(mcp.list_tools())}
    assert set(tl) == {f"{p}_{n}{x}" for n in ("transfer", "disposal")
                       for p, x in (("get", "_search_schema"), ("find", "_filter_options"), ("search", "s"), ("get", ""))}
    assert all(t.annotations.read_only_hint and not t.annotations.destructive_hint for t in tl.values())
    assert set(tl["search_transfers"].parameters["properties"]) == {"filters", "sort", "output", "limit", "page"}
    assert tl["get_disposal"].parameters["properties"]["output"]["enum"] == ["standard", "full"]
    assert tl["search_transfers"].parameters["properties"]["output"]["enum"] == ["summary", "standard", "full"]
    assert "request_id" in tl["get_transfer"].description and "transfer_id" in tl["get_transfer"].description
    assert "NEVER show" in tl["get_transfer"].description and "ONE ROW PER ASSET" in tl["search_transfers"].description


def test_registered_with_asset_tools_only_when_enabled(monkeypatch):
    from apps.mcp_server.config import McpConfig
    from apps.mcp_server.tools import register_all

    for enabled in (True, False):
        mcp = FastMCP("t")
        register_all(mcp, McpConfig(resource_url="", auth0_domain="", enable_asset_tools=enabled))
        names = {t.name for t in asyncio.run(mcp.list_tools())}
        assert ("search_transfers" in names) is enabled and ("search_disposals" in names) is enabled


def test_search_transfers_builds_runtime_request_and_shapes_rows(wired):
    mcp, calls = wired
    out = _call(mcp, "search_transfers", {
        "filters": {"asset__asset_tag__icontains": "T1", "transfer_request__to_location": [R(LOC)]},
        "sort": ["-transfer_request__created_at"], "limit": 500, "page": 2})
    view, path, params, _ = calls[-1]
    assert (view, path) == ("TRANSFER_LIST", "/api/v1/assets/transfers/requests/detail/")
    assert params == {"asset__asset_tag__icontains": "T1", "transfer_request__to_location": LOC,   # ref decoded
                      "cf": "true", "limit": 50, "page": 2, "ordering": "-transfer_request__created_at"}
    assert out["total"] == 7 and out["has_more"] is True and out["page_size"] == 50
    assert out["rows"] == [{
        "transfer_id": R(TRANSFER), "asset_id": R(ASSET), "asset_tag": "T1", "asset_name": "Laptop",
        "serial_number": "S1", "from_location": "HQ > A", "current_custodian": "Ravi", "current_department": "IT",
        "status": "PENDING", "status_display": "Pending", "reason_display": "Relocation", "transfer_cost": "10.00",
        "created_at": "2026-01-01", "to_location": "HQ > B", "created_by": "Meena"}]
    assert "internal" not in out["rows"][0] and "secret" not in json.dumps(out)


def test_search_disposals_shapes_rows(wired):
    mcp, calls = wired
    out = _call(mcp, "search_disposals", {"filters": {"sold_value__gte": 1}})
    assert calls[-1][:2] == ("DISPOSAL_LIST", "/api/v1/assets/disposals/requests/detail/")
    assert out["rows"] == [{
        "disposal_id": R(REQ_DISP), "asset_id": R(ASSET), "asset_tag": "T9", "asset_name": "Chair",
        "disposal_date": "2026-02-02", "sold_value": "5.00", "calculated_depreciation_value": "1.00",
        "reason": "SOLD", "comments": "c", "status": "COMPLETED", "status_display": "Completed",
        "created_at": "2026-02-01", "created_by": "Meena"}]


def test_summary_output_is_the_smallest_row_and_a_subset_of_standard(wired):
    mcp, _ = wired
    t = _call(mcp, "search_transfers", {"output": "summary"})["rows"][0]
    d = _call(mcp, "search_disposals", {"output": "summary"})["rows"][0]
    assert t == {"transfer_id": R(TRANSFER), "asset_tag": "T1", "asset_name": "Laptop", "status_display": "Pending",
                 "from_location": "HQ > A", "to_location": "HQ > B"}
    assert d == {"disposal_id": R(REQ_DISP), "asset_tag": "T9", "asset_name": "Chair", "status_display": "Completed",
                 "disposal_date": "2026-02-02", "sold_value": "5.00"}
    assert set(t) < set(_call(mcp, "search_transfers", {})["rows"][0])


def test_full_output_passes_the_payload_through(wired):
    mcp, _ = wired
    out = _call(mcp, "search_transfers", {"output": "full"})
    assert out["rows"][0]["internal"] == "x" and out["rows"][0]["transfer_request"] == R(TRANSFER)


@pytest.mark.parametrize("tool,bad", [
    ("search_transfers", {"paginate": "false"}), ("search_transfers", {"cf": "false"}),
    ("search_transfers", {"sold_value__gte": 1}),                      # a disposal filter is not a transfer filter
    ("search_disposals", {"transfer_request__status": "X"}),
])
def test_unknown_or_reserved_filters_are_rejected_before_the_view(wired, tool, bad):
    mcp, calls = wired
    with pytest.raises(ToolError, match=r"Unknown filter.*Call get_(transfer|disposal)_search_schema"):
        asyncio.run(mcp.call_tool(tool, {"filters": bad}))
    assert calls == []


def test_sort_is_allow_listed_and_error_names_the_entity_schema_tool(wired):
    mcp, calls = wired
    with pytest.raises(ToolError, match="not sortable.*get_disposal_search_schema"):
        asyncio.run(mcp.call_tool("search_disposals", {"sort": ["comments"]}))
    assert calls == []


def test_schema_tools_describe_their_own_table_and_point_to_their_options_tool(wired):
    mcp, _ = wired
    t = _call(mcp, "get_transfer_search_schema", {})
    d = _call(mcp, "get_disposal_search_schema", {})
    assert {x["sort"] for x in t["sortable"]} == {"asset__asset_tag", "transfer_request__created_at"}
    assert {x["sort"] for x in d["sortable"]} == {"asset__asset_tag", "sold_value"}
    ref_filter = next(f for f in t["filters"] if f["type"] == "reference")
    assert ref_filter["values_via"] == 'find_transfer_filter_options(filter="transfer_request__to_location")'
    assert "search_transfers(" in t["usage"] and "search_disposals(" in d["usage"]


def test_find_filter_options_uses_schema_datasource_and_masks_ids(wired, monkeypatch):
    mcp, calls = wired
    seen = {}

    class M:
        func, kwargs = "DROPDOWN_VIEW", {}

    import django.urls
    monkeypatch.setattr(django.urls, "resolve", lambda path: (seen.setdefault("path", path), M)[1])
    out = _call(mcp, "find_transfer_filter_options", {"filter": "transfer_request__to_location", "search": "h"})
    assert seen["path"] == "/api/v1/master/locations/dropdown/"                      # from our schema, not the AI
    assert out["options"] == [{"id": R(LOC), "label": "HQ"}]
    with pytest.raises(ToolError, match="no selectable options.*get_transfer_search_schema"):
        asyncio.run(mcp.call_tool("find_transfer_filter_options", {"filter": "../../etc/passwd"}))


@pytest.mark.parametrize("tool,rid,view,path,id_key", [
    ("get_transfer", TRANSFER, "TRANSFER_DETAIL", "/api/v1/assets/transfers/requests/{}/", "transfer_id"),
    ("get_disposal", REQ_DISP, "DISPOSAL_DETAIL", "/api/v1/assets/disposals/requests/{}/", "disposal_id"),
])
def test_get_request_decodes_ref_and_returns_all_assets(wired, tool, rid, view, path, id_key):
    mcp, calls = wired
    out = _call(mcp, tool, {"request_id": R(rid)})                 # reference in
    assert calls[-1][0] == view and calls[-1][1] == path.format(rid) and calls[-1][3] == {"pk": rid}   # real id to API
    assert out[id_key] == R(rid) and len(out["assets"]) == 1 and out["assets"][0]["asset_id"] == R(ASSET)
    assert "internal" not in json.dumps(out)
    raw = _call(mcp, tool, {"request_id": rid, "output": "full"})  # pasted raw id still works
    assert raw["details"][0]["internal"] == "x"


def test_get_request_rejects_bad_ids_and_foreign_references(wired):
    mcp, calls = wired
    with pytest.raises(ToolError, match="not a valid"):
        asyncio.run(mcp.call_tool("get_transfer", {"request_id": "not-a-uuid"}))
    foreign = refs.codec_for({"sub": "someone-else", "org_id": "o"}).encode(TRANSFER)
    with pytest.raises(ToolError, match="Invalid reference"):
        asyncio.run(mcp.call_tool("get_transfer", {"request_id": foreign}))
    assert calls == []


def test_no_raw_uuid_reaches_the_ai(wired):
    import re
    mcp, _ = wired
    uuid_re = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
    for tool, args in (("search_transfers", {}), ("search_disposals", {"output": "full"}),
                       ("get_transfer", {"request_id": TRANSFER}), ("get_disposal", {"request_id": REQ_DISP, "output": "full"})):
        assert not uuid_re.search(json.dumps(_call(mcp, tool, args))), tool
