"""
Cross-cutting guards for every MCP tool call: scope check, rate limit, audit log.

All three are applied in ONE place - runtime.run_as_user - so a new tool cannot forget them.
Kept free of model imports; uses only Django settings + cache, so it is unit-testable without a DB.

Design notes
  * Scope check is per tool (the bearer middleware already enforces MCP_REQUIRED_SCOPES globally);
    write tools later declare e.g. ams:assets:write.
  * Rate limit: fixed 1-minute window per (org, user) in the Django cache (Redis in all deployed
    envs => shared across replicas). A fixed window allows up to 2x the limit across a window
    boundary - acceptable here. Fails OPEN if the cache is down (logged), because an outage of
    Redis must not take the assistant offline; REST throttling still applies inside the views.
  * Audit: one structured log record per call on logger `apps.mcp_server.audit` (rides the existing
    JSON console handler -> Loki). Never logs tokens or raw arguments, only a SHA-256 prefix of them.
    TODO(Balaji): decide whether audit also needs a DB table (tenant DB model + a migration you
    generate manually) for in-app "who asked the AI what" reporting.
"""

import hashlib
import json
import logging
import time

from django.conf import settings
from django.core.cache import cache
from fastmcp.exceptions import ToolError

logger = logging.getLogger(__name__)
audit_logger = logging.getLogger("apps.mcp_server.audit")


class GuardError(ToolError):
    outcome = "denied"


class ScopeDenied(GuardError):
    outcome = "denied_scope"


class RateLimited(GuardError):
    outcome = "rate_limited"


def require_scopes(granted, required) -> None:
    granted = set(granted or [])
    missing = [s for s in required if s not in granted]
    if missing:
        raise ScopeDenied("Your connection is missing the required permission scope: " + ", ".join(missing))


def check_rate_limit(subject: str, org_id) -> None:
    limit = int(getattr(settings, "MCP_RATE_LIMIT_PER_MINUTE", 60))
    if limit <= 0:
        return
    key = f"mcp:rl:{org_id}:{subject}:{int(time.time() // 60)}"
    try:
        cache.add(key, 0, timeout=70)
        count = cache.incr(key)
    except Exception:
        logger.warning("MCP rate limiter unavailable; failing open", exc_info=True)
        return
    if count > limit:
        raise RateLimited(f"Rate limit exceeded ({limit} calls per minute). Try again shortly.")


def args_hash(args: dict | None) -> str | None:
    if not args:
        return None
    blob = json.dumps(args, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def audit(*, tool: str, outcome: str, started: float, claims: dict, args: dict | None, error_id: str | None = None) -> None:
    # Keys are prefixed so they can never collide with LogRecord attributes.
    audit_logger.log(
        logging.INFO if outcome == "ok" else logging.WARNING,
        "mcp_tool_call",
        extra={
            "mcp_tool": tool,
            "mcp_outcome": outcome,
            "mcp_duration_ms": int((time.monotonic() - started) * 1000),
            "mcp_user": claims.get("sub"),
            "mcp_org_id": claims.get("org_id"),
            "mcp_client_id": claims.get("azp"),
            "mcp_args_hash": args_hash(args),
            "mcp_error_id": error_id,
        },
    )
