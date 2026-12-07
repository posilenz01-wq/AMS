"""
Builds the MCP ASGI application.

  GET  /.well-known/oauth-protected-resource/mcp   RFC 9728 metadata (auto-served by the SDK)
  POST /mcp                                        Streamable HTTP, Bearer token required
                                                   (missing/invalid -> 401 + WWW-Authenticate)
  GET  /health                                     Liveness probe, public, returns {"status":"ok"} only

Stateless HTTP + JSON responses: no sticky sessions needed, so it scales behind the AKS
ingress with N replicas.
"""

from urllib.parse import urlparse

from fastmcp import FastMCP
from fastmcp.server.auth import RemoteAuthProvider
from starlette.responses import JSONResponse

from .auth import Auth0TokenVerifier
from .config import get_config
from .tools import register_all

HEALTH_PATH = "/health"

_BASE_INSTRUCTIONS = (
    "Tools for querying the company's asset register. "
    "All access is limited to what the signed-in user is allowed to see. "
)
_ID_RULE = (
    "pass them back to tools exactly as received. STRICT RULE: NEVER show, quote, repeat or mention an id "
    "in any answer to the user, not even when asked - always refer to people, assets and other records "
    "by name, asset tag or other readable fields."
)


def _instructions(mask_ids: bool) -> str:
    """Server-level guidance for the AI; wording follows MCP_MASK_IDS (see refs.py)."""
    what = "opaque references (ref_...)" if mask_ids else "internal identifiers"
    return f"{_BASE_INSTRUCTIONS}Ids in results are {what}: {_ID_RULE}"


def build_mcp() -> FastMCP:
    cfg = get_config()
    if not cfg.resource_url:
        raise RuntimeError("MCP_RESOURCE_URL is not set")

    parsed = urlparse(cfg.resource_url)
    # fastmcp appends the MCP path to the resource base URL itself.
    base_url = f"{parsed.scheme}://{parsed.netloc}"

    verifier = Auth0TokenVerifier(
        domain=cfg.auth0_domain,
        audience=cfg.resource_url,
        required_scopes=cfg.required_scopes or None,
    )
    mcp = FastMCP(
        name="Asset Management System",
        instructions=_instructions(cfg.mask_ids),
        # Resource server only: RFC 9728 metadata points clients at Auth0; tokens are
        # verified by Auth0TokenVerifier (RS256, aud == resource URL, iss == our tenant).
        auth=RemoteAuthProvider(
            token_verifier=verifier,
            authorization_servers=[f"https://{cfg.auth0_domain}/"],
            base_url=base_url,
            resource_base_url=base_url,
        ),
        # Never echo unexpected exception text (DB errors, paths) to the AI client.
        mask_error_details=True,
    )
    register_all(mcp, cfg)

    @mcp.custom_route(HEALTH_PATH, methods=["GET"], include_in_schema=False)
    async def health(_request) -> JSONResponse:
        """Liveness only: "the MCP process is up and serving". Deliberately no auth, no DB, no Auth0 call, and
        no data, so a slow dependency can never make Kubernetes restart healthy pods."""
        return JSONResponse({"status": "ok"})

    return mcp


def build_app():
    cfg = get_config()
    path = urlparse(cfg.resource_url).path or "/mcp"
    return build_mcp().http_app(
        path=path,
        transport="streamable-http",
        stateless_http=True,
        json_response=True,
        host_origin_protection=True,  # DNS-rebinding protection (was enabled on mcp 1.30)
        allowed_hosts=cfg.allowed_hosts,
        allowed_origins=cfg.allowed_origins,
    )
