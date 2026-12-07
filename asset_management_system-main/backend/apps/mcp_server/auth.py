"""
Auth0 access-token verification for the MCP server (resource-server side only).

Rules enforced here (see .claude/rules/mcp-server.md):
  * RS256 only. The backend's own HS256 "extended" tokens are REJECTED - they
    must never be usable against MCP.
  * `aud` must equal the MCP resource URL and `iss` must be our Auth0 tenant.
  * Returns None (-> 401) on ANY failure; never leaks the reason to the client.

TODO(tests): unit-test with a generated RSA keypair + mocked JWKS (expired, wrong aud,
wrong iss, HS256, unknown kid, alg=none).
"""

import asyncio
import json
import logging
import threading
import time
from urllib.request import urlopen

from jose import jwt
from jose.exceptions import JWTError
from fastmcp.server.auth import AccessToken, TokenVerifier

logger = logging.getLogger(__name__)

_JWKS_TTL_SECONDS = 3600
_JWKS_MIN_REFETCH_SECONDS = 30  # throttle forced refresh on unknown `kid`


class Auth0TokenVerifier(TokenVerifier):
    """fastmcp TokenVerifier: RS256 Auth0 access tokens only (see module docstring)."""

    def __init__(self, *, domain: str, audience: str, required_scopes: list[str] | None = None):
        if not domain or not audience:
            raise ValueError("AUTH0_DOMAIN and MCP_RESOURCE_URL must be set")
        super().__init__(required_scopes=required_scopes)
        self._domain = domain
        self._audience = audience
        self._issuer = f"https://{domain}/"
        self._jwks_url = f"https://{domain}/.well-known/jwks.json"
        self._keys: dict[str, dict] = {}
        self._fetched_at = 0.0
        self._lock = threading.Lock()

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            # jose + urllib are blocking -> keep them off the event loop.
            claims = await asyncio.to_thread(self._decode, token)
        except (JWTError, ValueError, KeyError) as exc:
            logger.info("MCP token rejected: %s", type(exc).__name__)
            return None
        except Exception:  # network/JWKS failure etc. - fail closed
            logger.exception("MCP token verification error")
            return None

        # Auth0 puts scopes in `scope` (space-separated) and, with RBAC, in `permissions`.
        scopes = set(claims.get("scope", "").split()) | set(claims.get("permissions", []))
        return AccessToken(
            token=token,
            client_id=claims.get("azp") or claims.get("client_id") or "",
            scopes=sorted(scopes),
            expires_at=claims.get("exp"),
            resource=self._audience,
            subject=claims.get("sub"),
            claims=claims,
        )

    # -- internals ---------------------------------------------------------

    def _decode(self, token: str) -> dict:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != "RS256":
            raise JWTError("unsupported alg")
        key = self._get_key(header.get("kid"))
        return jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=self._audience,
            issuer=self._issuer,
        )

    def _get_key(self, kid: str | None) -> dict:
        if not kid:
            raise JWTError("missing kid")
        with self._lock:
            now = time.monotonic()
            stale = now - self._fetched_at > _JWKS_TTL_SECONDS
            unknown = kid not in self._keys
            if (stale or unknown) and now - self._fetched_at > _JWKS_MIN_REFETCH_SECONDS:
                with urlopen(self._jwks_url, timeout=5) as resp:  # noqa: S310 (https, fixed host)
                    jwks = json.loads(resp.read())
                self._keys = {k["kid"]: k for k in jwks.get("keys", []) if k.get("kty") == "RSA"}
                self._fetched_at = now
            if kid not in self._keys:
                raise JWTError("unknown kid")
            return self._keys[kid]
