"""
Per-tenant `mcp_enabled` feature flag: schema (admin portal form), helper, and the runtime gate.
No DB: ClientOrganization lookups and tenant setup are stubbed.
"""

import asyncio
import types

import pytest
from fastmcp.exceptions import ToolError
from fastmcp.server.auth import AccessToken

from apps.mcp_server import runtime
from apps.multi_tenancy.enums import MCP_ENABLED_FLAG
from apps.multi_tenancy.helper import is_mcp_enabled
from apps.multi_tenancy.service import FeatureFlagService


# -- helper: fails closed ------------------------------------------------------------------------

@pytest.mark.parametrize("flags, expected", [
    ({"mcp_enabled": True}, True),
    ({"mcp_enabled": False}, False),
    ({}, False),                       # existing orgs created before the flag existed
    (None, False),
    ({"mcp_enabled": None}, False),
    ({"mcp_enabled": "true"}, False),  # only a literal boolean True enables
    ({"mcp_enabled": 1}, False),
])
def test_is_mcp_enabled_fails_closed(flags, expected):
    assert is_mcp_enabled(types.SimpleNamespace(feature_flags=flags)) is expected


# -- schema served to the admin portal ------------------------------------------------------------

@pytest.mark.parametrize("provider", ["azure", "onpremise"])
def test_schema_exposes_optional_boolean_defaulting_off(provider):
    schema = FeatureFlagService.feature_flags_schema_for(provider)
    field = schema["properties"][MCP_ENABLED_FLAG]
    assert field["type"] == "boolean" and field["default"] is False and field["editable"] is True
    assert field["badge"] == "Under Development"        # chip rendered by the admin portal
    assert MCP_ENABLED_FLAG not in schema["required"]


def test_validate_accepts_bool_rejects_other_types():
    assert FeatureFlagService.validate_feature_flags("azure", {MCP_ENABLED_FLAG: True})[0]
    assert FeatureFlagService.validate_feature_flags("azure", {MCP_ENABLED_FLAG: False})[0]
    ok, errors = FeatureFlagService.validate_feature_flags("azure", {MCP_ENABLED_FLAG: "yes"})
    assert not ok and MCP_ENABLED_FLAG in errors


def test_sanitize_fills_default_off_and_keeps_explicit_on():
    assert FeatureFlagService.sanitize_feature_flags("azure", {})[MCP_ENABLED_FLAG] is False
    assert FeatureFlagService.sanitize_feature_flags("azure", {MCP_ENABLED_FLAG: True})[MCP_ENABLED_FLAG] is True


# -- runtime gate ----------------------------------------------------------------------------------

class _Qs:
    def __init__(self, org):
        self._org = org

    def select_related(self, *_a):
        return self

    def filter(self, **_kw):
        return self

    def first(self):
        return self._org


@pytest.fixture
def wired(monkeypatch, settings):
    """Stub everything _run_sync touches; returns a recorder of tenant-side work."""
    settings.MCP_RATE_LIMIT_PER_MINUTE = 0
    seen = {"tenant_setup": 0, "fn": 0}
    monkeypatch.setattr(runtime, "get_access_token", lambda: AccessToken(
        token="t", client_id="c", scopes=[], claims={"sub": "u", "org_id": "org_1"}))

    import django.db
    import apps.multi_tenancy.managers as managers
    import apps.multi_tenancy.models as models
    import apps.multi_tenancy.service as service
    import apps.users.services.user_service as user_service

    monkeypatch.setattr(django.db, "close_old_connections", lambda: None)
    monkeypatch.setattr(managers.TenantConnectionManager, "cleanup", staticmethod(lambda: None))
    monkeypatch.setattr(service, "setup_tenant_database",
                        lambda org: seen.__setitem__("tenant_setup", seen["tenant_setup"] + 1))
    monkeypatch.setattr(user_service, "get_detailed_user_qs_for_request",
                        lambda: types.SimpleNamespace(get=lambda **kw: "USER"))

    def set_org(flags):
        org = types.SimpleNamespace(id="00000000-0000-0000-0000-000000000001", feature_flags=flags)
        monkeypatch.setattr(models, "ClientOrganization", types.SimpleNamespace(objects=_Qs(org)))

    def fn(identity):
        seen["fn"] += 1
        return {"ok": True}

    seen["set_org"], seen["fn_ref"] = set_org, fn
    return seen


@pytest.mark.parametrize("flags", [{}, {"mcp_enabled": False}, {"mcp_enabled": "true"}])
def test_disabled_tenant_is_refused_before_any_tenant_work(wired, flags):
    wired["set_org"](flags)
    with pytest.raises(ToolError, match="not enabled for your organization"):
        asyncio.run(runtime.run_as_user(wired["fn_ref"], tool="t"))
    assert wired["tenant_setup"] == 0 and wired["fn"] == 0


def test_enabled_tenant_runs_the_tool(wired):
    wired["set_org"]({"mcp_enabled": True})
    assert asyncio.run(runtime.run_as_user(wired["fn_ref"], tool="t")) == {"ok": True}
    assert wired["tenant_setup"] == 1 and wired["fn"] == 1


def test_disabled_outcome_is_audited(wired, monkeypatch):
    wired["set_org"]({})
    outcomes = []
    monkeypatch.setattr(runtime.guard, "audit", lambda **kw: outcomes.append(kw["outcome"]))
    with pytest.raises(ToolError):
        asyncio.run(runtime.run_as_user(wired["fn_ref"], tool="t"))
    assert outcomes == ["mcp_disabled"]
