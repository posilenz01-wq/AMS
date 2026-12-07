from fastmcp import FastMCP

from apps.mcp_server.config import McpConfig


def register_all(mcp: FastMCP, cfg: McpConfig) -> None:
    from . import assets, lifecycle, metrics, system

    system.register(mcp)
    if cfg.enable_asset_tools:
        assets.register(mcp)
        lifecycle.register(mcp)      # transfers + disposals (same flag / scope as assets)
        metrics.register(mcp)        # live dashboard-style aggregates (stateless widget engine)
