"""
Opaque references: the AI never sees a raw UUID and cannot use someone else's reference.
No DB / network. Key = HKDF(SECRET_KEY), so these run under any settings module.
"""

import asyncio
import re
import types
import uuid

import pytest
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.auth import AccessToken

from apps.core.context import UserPermissionContext
from apps.mcp_server import refs, runtime
from apps.mcp_server.tools import assets as asset_tools
from apps.mcp_server.tools import system as system_tools

A = {"sub": "auth0|alice", "org_id": "org_1"}
B = {"sub": "auth0|bob", "org_id": "org_1"}
OTHER_ORG = {"sub": "auth0|alice", "org_id": "org_2"}
UUID_RE = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def test_roundtrip_and_shape():
    u = str(uuid.uuid4())
    ref = refs.codec_for(A).encode(u)
    assert ref.startswith("ref_") and len(ref) == 4 + 43 and u not in ref
    assert refs.codec_for(A).decode(ref) == u


def test_deterministic_per_caller_but_different_between_callers():
    u = str(uuid.uuid4())
    assert refs.codec_for(A).encode(u) == refs.codec_for(A).encode(u)       # AI can compare / de-duplicate
    assert refs.codec_for(A).encode(u) != refs.codec_for(B).encode(u)       # another user -> another reference
    assert refs.codec_for(A).encode(u) != refs.codec_for(OTHER_ORG).encode(u)


@pytest.mark.parametrize("other", [B, OTHER_ORG])
def test_reference_from_another_user_or_tenant_is_rejected(other):
    ref = refs.codec_for(A).encode(str(uuid.uuid4()))
    with pytest.raises(ToolError, match="Invalid reference"):
        refs.decode_refs({"filters": [ref]}, other)


def test_tampered_reference_is_rejected():
    ref = refs.codec_for(A).encode(str(uuid.uuid4()))
    flipped = ref[:-1] + ("A" if ref[-1] != "A" else "B")
    with pytest.raises(ToolError, match="Invalid reference"):
        refs.decode_refs(flipped, A)


def test_encode_replaces_every_uuid_in_nested_structures_keys_and_urls():
    u1, u2, u3 = (str(uuid.uuid4()) for _ in range(3))
    payload = {"id": u1, "rows": [{"owner": u2, "n": 3, "ok": True, "none": None}],
               "next": f"https://x/api/?page=2&asset_status={u3}", u1.upper(): "keyed", "plain": "no ids here"}
    out = refs.encode_refs(payload, A)
    assert not UUID_RE.search(repr(out))
    assert out["id"] == refs.codec_for(A).encode(u1)
    assert out["rows"][0]["n"] == 3 and out["rows"][0]["ok"] is True and out["plain"] == "no ids here"
    assert refs.decode_refs(out, A)["id"] == u1                              # and back again
    assert refs.decode_refs(out, A)["next"] == payload["next"]


def test_decode_passes_raw_uuids_and_ordinary_text_through():
    u = str(uuid.uuid4())
    args = {"filters": {"asset_status": [u], "asset_name__icontains": "laptop ref_short"}, "n": 5}
    assert refs.decode_refs(args, A) == args


# --- end to end through run_as_user: no tool can hand a raw UUID to the AI -----------------------------

IDENT = types.SimpleNamespace(
    scopes=[], client_org=types.SimpleNamespace(name="Org"),
    user=types.SimpleNamespace(company_id=str(uuid.uuid4()), has_permission=lambda *a: True),
)


def _wire(monkeypatch, claims):
    monkeypatch.setattr(runtime, "get_access_token", lambda: AccessToken(
        token="t", client_id="c", scopes=["ams:assets:read"], claims=claims))
    monkeypatch.setattr(runtime, "_run_sync", lambda c, sc, fn, args, kwargs: fn(IDENT, *args, **kwargs))


def test_run_as_user_encodes_any_tool_result(monkeypatch):
    _wire(monkeypatch, A)
    u = str(uuid.uuid4())
    out = asyncio.run(runtime.run_as_user(lambda ident: {"anything": [{"id": u}]}, tool="future_tool"))
    assert out["anything"][0]["id"] == refs.codec_for(A).encode(u)


def test_whoami_returns_user_and_role_references_never_raw_ids(monkeypatch):
    _wire(monkeypatch, A)
    me_id, role_id = str(uuid.uuid4()), str(uuid.uuid4())
    me = {"id": me_id, "email": "a@x.test", "roles": [{"id": role_id, "name": "Mgr"}],
          "company_details": {"id": str(uuid.uuid4()), "name": "Acme"}}
    monkeypatch.setattr(system_tools, "call_view", lambda *a, **k: me)
    monkeypatch.setattr("apps.users.views.UserProfileView", types.SimpleNamespace(as_view=lambda m: "V"), raising=False)
    import apps.core.context as core
    ctx = UserPermissionContext(user_id="u", is_owner=False, permissions=frozenset({("view", "asset")}))
    monkeypatch.setattr(core, "set_permission_context", lambda u: None)
    monkeypatch.setattr(core, "get_permission_context", lambda: ctx)

    mcp = FastMCP("t")
    system_tools.register(mcp)
    out = asyncio.run(mcp.call_tool("whoami", {})).structured_content
    assert not UUID_RE.search(repr(out))
    my_ref = out["profile"]["id"]
    assert my_ref == refs.codec_for(A).encode(me_id)
    assert out["roles"][0]["id"] == refs.codec_for(A).encode(role_id)
    # "assets created by me": the AI passes my_ref back as a filter value and the API gets the real id.
    assert refs.decode_refs({"created_by": [my_ref]}, A) == {"created_by": [me_id]}


def test_search_filters_with_references_reach_the_api_as_real_ids(monkeypatch):
    from apps.mcp_server import asset_search as s

    _wire(monkeypatch, A)
    status_id = str(uuid.uuid4())
    schema = {"name": "asset", "columns": [{
        "key": "asset_status_detail.name", "label": "Status", "visible": True, "order": 0, "width": 1,
        "cell_type": "textbox", "sort_key": "", "filter_key": "asset_status", "filter_type": "select",
        "relation_type": "direct", "filter_config": {"multiple": True, "async": True, "api_datasource": "/x/",
                                                       "label_key": "name", "value_key": "id"}}]}
    monkeypatch.setattr(asset_tools, "_load_catalog", lambda ident: s.build_catalog(schema))
    monkeypatch.setattr(asset_tools.s, "get_search_view", lambda: "V")
    seen = {}

    def fake(view, identity, path, query=None, headers=None, **kw):
        seen["query"] = query
        return {"count": 0, "results": []}

    monkeypatch.setattr(asset_tools, "call_view", fake)
    mcp = FastMCP("t")
    asset_tools.register(mcp)

    ref = refs.codec_for(A).encode(status_id)
    out = asyncio.run(mcp.call_tool("search_assets", {"filters": {"asset_status": [ref]}})).structured_content
    assert status_id in str(seen["query"]) and ref not in str(seen["query"])     # the API sees the real id
    assert not UUID_RE.search(repr(out))                                           # the AI never does (applied.filters)

    with pytest.raises(ToolError, match="Invalid reference"):                       # someone else's reference
        asyncio.run(mcp.call_tool(
            "search_assets", {"filters": {"asset_status": [refs.codec_for(B).encode(status_id)]}}))


# --- MCP_MASK_IDS switch ------------------------------------------------------------------------------

def test_masking_is_on_by_default(settings):
    assert refs.masking_enabled() is True


def test_switch_off_passes_ids_through_in_both_directions(settings, monkeypatch):
    settings.MCP_MASK_IDS = False
    u = str(uuid.uuid4())
    payload = {"id": u, "rows": [{"owner": u}]}
    assert refs.encode_refs(payload, A) is payload
    args = {"filters": {"asset_status": [u]}}
    assert refs.decode_refs(args, A) is args

    _wire(monkeypatch, A)
    out = asyncio.run(runtime.run_as_user(lambda ident: {"id": u}, tool="t"))
    assert out == {"id": u}                                                 # raw id reaches the AI when masking is off


def test_switch_off_search_sends_ids_unchanged(settings, monkeypatch):
    settings.MCP_MASK_IDS = False
    from apps.mcp_server import asset_search as s

    _wire(monkeypatch, A)
    status_id = str(uuid.uuid4())
    schema = {"name": "asset", "columns": [{
        "key": "asset_status_detail.name", "label": "Status", "visible": True, "order": 0, "width": 1,
        "cell_type": "textbox", "sort_key": "", "filter_key": "asset_status", "filter_type": "select",
        "relation_type": "direct", "filter_config": {"multiple": True, "async": True, "api_datasource": "/x/",
                                                       "label_key": "name", "value_key": "id"}}]}
    monkeypatch.setattr(asset_tools, "_load_catalog", lambda ident: s.build_catalog(schema))
    monkeypatch.setattr(asset_tools.s, "get_search_view", lambda: "V")
    seen = {}
    monkeypatch.setattr(asset_tools, "call_view",
                        lambda view, identity, path, query=None, headers=None, **kw:
                        seen.update(query=query) or {"count": 1, "results": [{"id": status_id, "asset_name": "L"}]})
    mcp = FastMCP("t")
    asset_tools.register(mcp)
    out = asyncio.run(mcp.call_tool("search_assets", {"filters": {"asset_status": [status_id]}})).structured_content
    assert status_id in str(seen["query"]) and out["assets"][0]["id"] == status_id


def test_server_instructions_follow_the_switch():
    from apps.mcp_server.server import _instructions

    on, off = _instructions(True), _instructions(False)
    assert "ref_" in on and "opaque references" in on and "NEVER show" in on and "STRICT RULE" in on
    assert "ref_" not in off and "internal identifiers" in off and "NEVER show" in off and "STRICT RULE" in off
    assert on.startswith("Tools for querying the company's asset register.")
    assert off.startswith("Tools for querying the company's asset register.")
