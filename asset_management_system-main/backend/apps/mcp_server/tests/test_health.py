"""
/health: public liveness probe for the MCP process. Nothing sensitive, no auth, no DB / Auth0 call;
the authenticated /mcp endpoint must stay closed.
"""

import pytest
from starlette.testclient import TestClient

from apps.mcp_server.server import HEALTH_PATH, build_app

HOST = "mcp.example.test"


@pytest.fixture
def client(settings):
    settings.MCP_RESOURCE_URL = f"https://{HOST}/mcp"
    settings.AUTH0_DOMAIN = "tenant.example.auth0.test"
    settings.MCP_ALLOWED_HOSTS = [HOST, "localhost:*"]
    settings.MCP_ALLOWED_ORIGINS = []
    with TestClient(build_app(), base_url=f"https://{HOST}") as c:
        yield c


def test_health_is_public_and_minimal(client):
    r = client.get(HEALTH_PATH)                       # no Authorization header
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_health_only_allows_get(client):
    assert client.post(HEALTH_PATH).status_code == 405


def test_mcp_endpoint_is_still_authenticated(client):
    r = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                    headers={"Accept": "application/json, text/event-stream"})
    assert r.status_code == 401 and "resource_metadata" in r.headers["www-authenticate"]


def test_health_is_not_an_mcp_tool(client):
    # Liveness is plain HTTP; the AI-facing tool list (behind auth) is not affected by it.
    assert client.get("/.well-known/oauth-protected-resource/mcp").status_code == 200


def test_health_respects_host_protection(client):
    assert client.get(HEALTH_PATH, headers={"Host": "evil.example"}).status_code == 421
    assert client.get(HEALTH_PATH, headers={"Host": "localhost:8001"}).status_code == 200
