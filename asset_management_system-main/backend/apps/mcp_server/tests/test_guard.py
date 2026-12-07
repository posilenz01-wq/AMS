"""
guard + run_as_user: scope check, rate limit, audit record, error sanitising.
No DB / network: runtime._run_sync and the access-token lookup are replaced.
"""

import asyncio
import logging

import pytest
from django.core.cache import cache
from fastmcp.server.auth import AccessToken
from fastmcp.exceptions import ToolError

from apps.mcp_server import guard, runtime

AUDIT = "apps.mcp_server.audit"


@pytest.fixture(autouse=True)
def _clean(settings):
    cache.clear()
    settings.MCP_RATE_LIMIT_PER_MINUTE = 60
    yield
    cache.clear()


def _token(scopes=("ams:assets:read",), sub="auth0|u1", org="org_1"):
    return AccessToken(
        token="SECRET-TOKEN-VALUE", client_id="client-a", scopes=list(scopes),
        claims={"sub": sub, "org_id": org, "azp": "client-a"},
    )


@pytest.fixture
def use_token(monkeypatch):
    def _set(tok):
        monkeypatch.setattr(runtime, "get_access_token", lambda: tok)
    _set(_token())
    return _set


@pytest.fixture
def fake_run(monkeypatch):
    calls = []

    def _fake(claims, scopes, fn, args, kwargs):
        calls.append(1)
        return fn("IDENTITY", *args, **kwargs)

    monkeypatch.setattr(runtime, "_run_sync", _fake)
    return calls


def _run(fn, **kw):
    return asyncio.run(runtime.run_as_user(fn, **kw))


def _audit_records(caplog):
    return [r for r in caplog.records if r.name == AUDIT]


# --- pure helpers -----------------------------------------------------------

def test_require_scopes():
    guard.require_scopes(["a", "b"], ["a"])
    with pytest.raises(guard.ScopeDenied):
        guard.require_scopes(["a"], ["a", "ams:assets:write"])


def test_args_hash_stable_and_order_insensitive():
    assert guard.args_hash({"a": 1, "b": 2}) == guard.args_hash({"b": 2, "a": 1})
    assert guard.args_hash({"a": 1}) != guard.args_hash({"a": 2})
    assert guard.args_hash(None) is None


def test_rate_limit_per_user_and_disable(settings):
    settings.MCP_RATE_LIMIT_PER_MINUTE = 3
    for _ in range(3):
        guard.check_rate_limit("u1", "org_1")
    with pytest.raises(guard.RateLimited):
        guard.check_rate_limit("u1", "org_1")
    guard.check_rate_limit("u2", "org_1")        # other user unaffected
    guard.check_rate_limit("u1", "org_2")        # same user, other org unaffected
    settings.MCP_RATE_LIMIT_PER_MINUTE = 0
    for _ in range(10):
        guard.check_rate_limit("u1", "org_1")    # disabled


# --- run_as_user ------------------------------------------------------------

def test_ok_call_is_audited_without_raw_args_or_token(use_token, fake_run, caplog):
    caplog.set_level(logging.INFO)
    out = _run(lambda ident, x: {"got": x}, tool="search_assets", require_scopes=("ams:assets:read",),
               audit_args={"query": "confidential laptop"}, x=1)
    assert out == {"got": 1}
    (rec,) = _audit_records(caplog)
    assert rec.mcp_outcome == "ok" and rec.mcp_tool == "search_assets"
    assert rec.mcp_user == "auth0|u1" and rec.mcp_org_id == "org_1" and rec.mcp_client_id == "client-a"
    assert rec.mcp_args_hash and rec.levelno == logging.INFO
    blob = " ".join(str(v) for v in rec.__dict__.values())
    assert "confidential laptop" not in blob and "SECRET-TOKEN-VALUE" not in blob


def test_missing_scope_denied_before_any_work(use_token, fake_run, caplog):
    use_token(_token(scopes=()))
    with pytest.raises(ToolError, match="scope"):
        _run(lambda ident: 1, tool="get_asset", require_scopes=("ams:assets:read",))
    assert fake_run == []                                   # tenant/DB work never started
    assert _audit_records(caplog)[0].mcp_outcome == "denied_scope"


def test_rate_limited(use_token, fake_run, settings, caplog):
    caplog.set_level(logging.INFO)
    settings.MCP_RATE_LIMIT_PER_MINUTE = 1
    _run(lambda ident: 1, tool="t")
    with pytest.raises(ToolError, match="Rate limit"):
        _run(lambda ident: 1, tool="t")
    assert [r.mcp_outcome for r in _audit_records(caplog)] == ["ok", "rate_limited"]


def test_unlinked_account(use_token, monkeypatch, caplog):
    def _raise(*a, **k):
        raise runtime.McpAuthError("user not found or inactive")
    monkeypatch.setattr(runtime, "_run_sync", _raise)
    with pytest.raises(ToolError, match="not linked"):
        _run(lambda ident: 1, tool="whoami")
    assert _audit_records(caplog)[0].mcp_outcome == "unlinked"


def test_deliberate_tool_error_message_preserved(use_token, fake_run, caplog):
    def fn(ident):
        raise ToolError("Not found.")
    with pytest.raises(ToolError, match="Not found."):
        _run(fn, tool="get_asset")
    assert _audit_records(caplog)[0].mcp_outcome == "tool_error"


def test_unexpected_error_is_sanitised_with_reference(use_token, fake_run, caplog):
    def fn(ident):
        raise RuntimeError("connection to db-prod-7.internal:5432 refused")
    with pytest.raises(ToolError) as e:
        _run(fn, tool="search_assets")
    assert "db-prod-7" not in str(e.value) and "reference" in str(e.value)
    rec = _audit_records(caplog)[0]
    assert rec.mcp_outcome == "error" and rec.mcp_error_id in str(e.value)
