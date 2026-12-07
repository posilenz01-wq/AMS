"""
whoami: sections chosen by the AI (include), yes/no checks (can), roles + permissions.
No DB: the `users/me/` view call and the permission snapshot are stubbed; `has_permission` uses a stand-in user.
"""

import asyncio
import types

import pytest
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError, ValidationError
from fastmcp.server.auth import AccessToken

from apps.core.context import UserPermissionContext
from apps.mcp_server import runtime
from apps.mcp_server.tools import system as tools

ME = {
    "id": "11111111-1111-1111-1111-111111111111", "first_name": "Asha", "last_name": "N", "email": "asha@example.test",
    "position": "Store Lead", "employee_id": "E1", "phone_number": "+910000000000", "is_active": True,
    "auth0_user_id": "auth0|SECRET", "is_superuser": False,            # must never be echoed
    "company_details": {"id": "c1", "name": "Acme Ltd"},
    "reporting_manager_detail": {"id": "m1", "name": "Boss"},
    "roles": [{"id": "r1", "name": "Asset Manager", "description": "d", "role_type": "custom",
               "is_system_role": False, "company": "c1"}],
    "permissions": [{"role_name": "x", "permission_name": "should-not-be-used"}],
}
PERMS = frozenset({("view", "asset"), ("add", "asset"), ("edit", "asset"), ("view", "user")})


def _wire(monkeypatch, *, owner=False, perms=PERMS):
    calls = []
    monkeypatch.setattr(runtime, "get_access_token", lambda: AccessToken(
        token="t", client_id="c", scopes=["ams:assets:read"], claims={"sub": "u", "org_id": "o"}))
    monkeypatch.setattr(runtime, "_run_sync", lambda claims, scopes, fn, args, kwargs: fn(IDENT, *args, **kwargs))
    monkeypatch.setattr(tools, "call_view", lambda view, identity, path, **kw: calls.append(path) or ME)
    ctx = UserPermissionContext(user_id="u", is_owner=owner, permissions=perms)
    import apps.core.context as core
    monkeypatch.setattr(core, "set_permission_context", lambda user: None)
    monkeypatch.setattr(core, "get_permission_context", lambda: ctx)
    mcp = FastMCP("t")
    tools.register(mcp)
    return mcp, calls


def _has(company_id, action, entity):
    return (action, entity) in PERMS


IDENT = types.SimpleNamespace(
    scopes=["ams:assets:read"],
    client_org=types.SimpleNamespace(name="Acme Org"),
    user=types.SimpleNamespace(company_id="c1", has_permission=_has),
)


def _call(mcp, args=None):
    return asyncio.run(mcp.call_tool("whoami", args or {})).structured_content


@pytest.fixture(autouse=True)
def _views(monkeypatch):
    monkeypatch.setattr("apps.users.views.UserProfileView", types.SimpleNamespace(as_view=lambda m: "ME_VIEW"), raising=False)


def test_default_returns_profile_roles_permissions_and_scopes(monkeypatch):
    mcp, calls = _wire(monkeypatch)
    out = _call(mcp)
    assert out["scopes"] == ["ams:assets:read"]
    assert out["profile"]["email"] == "asha@example.test" and out["profile"]["position"] == "Store Lead"
    assert out["profile"]["company"] == "Acme Ltd" and out["profile"]["organization"] == "Acme Org"
    assert out["profile"]["reporting_manager"] == "Boss"
    assert [r["name"] for r in out["roles"]] == ["Asset Manager"]
    assert out["permissions"]["by_entity"] == {"asset": ["add", "edit", "view"], "user": ["view"]}
    assert out["permissions"]["is_owner"] is False
    assert calls == ["/api/v1/users/me/"]


def test_only_requested_sections_are_returned_and_view_skipped_when_not_needed(monkeypatch):
    mcp, calls = _wire(monkeypatch)
    out = _call(mcp, {"include": ["permissions"]})
    assert set(out) == {"scopes", "permissions"} and calls == []          # no profile fetch at all
    out = _call(mcp, {"include": ["roles"]})
    assert set(out) == {"scopes", "roles"} and calls == ["/api/v1/users/me/"]


def test_empty_include_returns_only_scopes_and_can_answers(monkeypatch):
    mcp, calls = _wire(monkeypatch)
    out = _call(mcp, {"include": [], "can": ["edit:asset", "delete:asset"]})
    assert set(out) == {"scopes", "can"} and calls == []
    assert out["can"] == {"edit:asset": True, "delete:asset": False}


def test_description_documents_every_argument_and_example():
    mcp = FastMCP("t")
    tools.register(mcp)
    t = {x.name: x for x in asyncio.run(mcp.list_tools())}["whoami"]
    for needle in ("include", "can", "profile", "roles", "permissions", "scopes", "Typical calls", "Not covered", "action:entity"):
        assert needle in t.description
    assert set(t.parameters["properties"]) == {"include", "can"}


def test_never_echoes_fields_outside_the_allow_list(monkeypatch):
    mcp, _ = _wire(monkeypatch)
    blob = str(_call(mcp))
    assert "auth0|SECRET" not in blob and "should-not-be-used" not in blob


def test_can_checks_answer_true_false(monkeypatch):
    mcp, _ = _wire(monkeypatch)
    out = _call(mcp, {"include": ["roles"], "can": ["delete:asset", "View:User", "add:asset"]})
    assert out["can"] == {"delete:asset": False, "view:user": True, "add:asset": True}


@pytest.mark.parametrize("bad", ["delete", "delete:asset:x", "../etc:passwd", "", "add: asset;drop"])
def test_bad_check_format_rejected(monkeypatch, bad):
    mcp, _ = _wire(monkeypatch)
    with pytest.raises(ToolError):
        _call(mcp, {"can": [bad]})


def test_too_many_checks_rejected(monkeypatch):
    mcp, _ = _wire(monkeypatch)
    with pytest.raises(ToolError, match="At most"):
        _call(mcp, {"can": ["view:asset"] * 21})


def test_owner_is_flagged(monkeypatch):
    mcp, _ = _wire(monkeypatch, owner=True, perms=frozenset())
    out = _call(mcp, {"include": ["permissions"]})
    assert out["permissions"]["is_owner"] is True and "every action" in out["permissions"]["note"]


def test_unknown_include_value_rejected_by_schema(monkeypatch):
    mcp, _ = _wire(monkeypatch)
    with pytest.raises(ValidationError):                  # rejected before the tool body runs
        _call(mcp, {"include": ["passwords"]})
