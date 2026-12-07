"""
MCP server configuration. All values come from Django settings (which read env vars
in settings/base.py) so there is one place to look.

Kept free of Django model imports so it is cheap to import and easy to test.
"""

from dataclasses import dataclass, field

from django.conf import settings


@dataclass(frozen=True)
class McpConfig:
    # Public URL of the MCP endpoint, e.g. https://mcp.example.com/mcp
    # This is ALSO the Auth0 API identifier (token `aud`). It must be a dedicated
    # Auth0 API - do NOT reuse AUTH0_API_IDENTIFIER (see README "No token passthrough").
    resource_url: str
    auth0_domain: str
    required_scopes: list[str] = field(default_factory=list)
    allowed_hosts: list[str] = field(default_factory=list)
    allowed_origins: list[str] = field(default_factory=list)
    enable_asset_tools: bool = False
    # True: ids are exchanged as opaque references (refs.py). False: raw UUIDs.
    mask_ids: bool = True


def get_config() -> McpConfig:
    return McpConfig(
        resource_url=getattr(settings, "MCP_RESOURCE_URL", ""),
        auth0_domain=getattr(settings, "AUTH0_DOMAIN", ""),
        required_scopes=list(getattr(settings, "MCP_REQUIRED_SCOPES", [])),
        allowed_hosts=list(getattr(settings, "MCP_ALLOWED_HOSTS", [])),
        allowed_origins=list(getattr(settings, "MCP_ALLOWED_ORIGINS", [])),
        enable_asset_tools=bool(getattr(settings, "MCP_ENABLE_ASSET_TOOLS", True)),
        mask_ids=bool(getattr(settings, "MCP_MASK_IDS", True)),
    )
