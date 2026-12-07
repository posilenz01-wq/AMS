"""
Smoke tests for the MCP skeleton. No DB, no network (JWKS is injected).
Run: pytest backend/apps/mcp_server/tests -q
"""

import asyncio
import time

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jose import jwk, jwt
from starlette.testclient import TestClient

from apps.mcp_server.auth import Auth0TokenVerifier

DOMAIN = "tenant.example.auth0.com"
RESOURCE = "https://mcp.example.com/mcp"


@pytest.fixture(scope="module")
def rsa_pem():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


@pytest.fixture
def verifier(rsa_pem):
    v = Auth0TokenVerifier(domain=DOMAIN, audience=RESOURCE)
    pub_pem = serialization.load_pem_private_key(rsa_pem.encode(), None).public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode()
    pub_jwk = jwk.construct(pub_pem, "RS256").to_dict()
    pub_jwk.update(kid="k1", kty="RSA")
    v._keys = {"k1": pub_jwk}
    v._fetched_at = time.monotonic()
    return v


def _token(pem, **over):
    claims = {
        "iss": f"https://{DOMAIN}/", "aud": RESOURCE, "sub": "auth0|u1",
        "org_id": "org_1", "scope": "ams:assets:read", "exp": int(time.time()) + 300,
    }
    claims.update(over)
    return jwt.encode(claims, pem, algorithm="RS256", headers={"kid": "k1"})


def _verify(v, token):
    return asyncio.run(v.verify_token(token))


def test_valid_token_accepted(verifier, rsa_pem):
    at = _verify(verifier, _token(rsa_pem))
    assert at is not None and at.subject == "auth0|u1" and "ams:assets:read" in at.scopes


@pytest.mark.parametrize("over", [
    {"aud": "https://other.example.com"},
    {"iss": "https://evil.example.com/"},
    {"exp": int(time.time()) - 10},
])
def test_bad_claims_rejected(verifier, rsa_pem, over):
    assert _verify(verifier, _token(rsa_pem, **over)) is None


def test_hs256_backend_token_rejected(verifier):
    tok = jwt.encode({"aud": RESOURCE, "sub": "x"}, "secret", algorithm="HS256")
    assert _verify(verifier, tok) is None


@pytest.fixture
def client(settings):
    settings.MCP_RESOURCE_URL = RESOURCE
    settings.AUTH0_DOMAIN = DOMAIN
    settings.MCP_ALLOWED_HOSTS = ["testserver", "mcp.example.com"]
    from apps.mcp_server.server import build_app
    return TestClient(build_app(), base_url="https://mcp.example.com")


def test_protected_resource_metadata(client):
    r = client.get("/.well-known/oauth-protected-resource/mcp")
    assert r.status_code == 200
    body = r.json()
    assert body["resource"].rstrip("/") == RESOURCE
    assert f"https://{DOMAIN}/" in [a for a in body["authorization_servers"]]


def test_unauthenticated_mcp_gets_401_with_discovery_hint(client):
    r = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert r.status_code == 401
    assert "resource_metadata" in r.headers.get("www-authenticate", "")
