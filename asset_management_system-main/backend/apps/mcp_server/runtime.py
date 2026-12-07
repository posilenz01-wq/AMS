"""
Runs tool bodies as the authenticated AMS user, inside the correct tenant.

Why this exists: the Django API gets tenant + user from its middleware stack
(TenantMiddleware -> Auth0Middleware). The MCP app is a separate ASGI app and does
NOT go through that stack, so we reproduce the same steps explicitly:

    token claims -> org_id -> ClientOrganization -> `mcp_enabled` flag -> tenant DB -> User (+ is_active)

The tenant context is thread-local (apps.core.company_context), so everything that
touches it runs in ONE worker thread and is cleaned up in `finally`.

TODO(verify): exercise against a real tenant DB (see .claude/rules/testing.md for the
tenant test-env gap). Imports of models are deferred so this module imports without
Django app registry being ready.
"""

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable

from fastmcp.server.dependencies import get_access_token
from fastmcp.exceptions import ToolError

from . import guard, refs

logger = logging.getLogger(__name__)


class McpAuthError(Exception):
    """Token is valid but cannot be mapped to an active AMS user/tenant."""


class McpDisabledError(Exception):
    """The tenant's `mcp_enabled` feature flag is off (set in the admin portal)."""


@dataclass(frozen=True)
class McpIdentity:
    user: Any            # apps.users.models.User
    client_org: Any      # apps.multi_tenancy.models.ClientOrganization
    scopes: list[str]


def _run_sync(claims: dict, scopes: list[str], fn: Callable[..., Any], args, kwargs):
    from django.db import close_old_connections

    from apps.core.context import clear_permission_context
    from apps.multi_tenancy.helper import is_mcp_enabled
    from apps.multi_tenancy.managers import TenantConnectionManager
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.multi_tenancy.tenant_context import (
        clear_current_tenant_id,
        set_current_tenant_id,
    )
    from apps.users.models import User
    from apps.users.services.user_service import get_detailed_user_qs_for_request

    org_id = claims.get("org_id")
    sub = claims.get("sub")
    if not org_id or not sub:
        # Token was not issued through an Auth0 Organization login.
        raise McpAuthError("token has no org_id/sub")

    TenantConnectionManager.cleanup()
    try:
        client_org = (
            ClientOrganization.objects.select_related("connection_configuration")
            .filter(organization_id=org_id, is_active=True)
            .first()
        )
        if not client_org:
            raise McpAuthError("unknown or inactive organization")

        # Per-tenant feature flag. Read fresh from the admin DB on every call, so toggling it in
        # the admin portal takes effect immediately. Checked before any tenant-DB work.
        if not is_mcp_enabled(client_org):
            raise McpDisabledError(str(client_org.id))

        set_current_tenant_id(str(client_org.id))
        setup_tenant_database(client_org)

        try:
            user = get_detailed_user_qs_for_request().get(
                auth0_user_id=sub,
                company__organization_id=org_id,
                is_active=True,
            )
        except User.DoesNotExist as exc:
            raise McpAuthError("user not found or inactive") from exc

        return fn(McpIdentity(user=user, client_org=client_org, scopes=scopes), *args, **kwargs)
    finally:
        # Mirror what the middleware stack clears after a request.
        clear_permission_context()   # thread-local role/permission cache (apps.core.context)
        clear_current_tenant_id()
        TenantConnectionManager.cleanup()
        close_old_connections()


async def run_as_user(
    fn: Callable[..., Any],
    *args,
    tool: str = "unknown",
    require_scopes: tuple[str, ...] = (),
    audit_args: dict | None = None,
    **kwargs,
) -> Any:
    """
    Await a *synchronous* function `fn(identity, *args, **kwargs)` as the caller.

    `fn` should reach data through the same views/services the REST API uses (see
    rest_bridge.call_view), so RBAC, location-based access and company filtering behave identically.

    Every call passes through, in order: scope check -> rate limit -> tenant/user resolution ->
    `fn`, and ALWAYS produces one audit record (guard.audit), whatever the outcome.
    `tool`, `require_scopes` and `audit_args` (hashed, never logged raw) are keyword-only
    metadata for those guards; everything else is forwarded to `fn`.
    """
    token = get_access_token()
    if token is None:  # should be impossible behind the bearer middleware
        raise ToolError("Authentication required.")
    claims = token.claims or {}

    started = time.monotonic()
    outcome = "error"
    error_id = None
    try:
        guard.require_scopes(token.scopes, require_scopes)
        await asyncio.to_thread(
            guard.check_rate_limit, claims.get("sub") or token.client_id, claims.get("org_id")
        )
        result = await asyncio.to_thread(
            _run_sync, claims, list(token.scopes), fn, args, kwargs
        )
        outcome = "ok"
        # The AI never sees raw UUIDs: swap every id in the result for an opaque reference (refs.py).
        return refs.encode_refs(result, claims)
    except guard.GuardError as exc:        # scope denied / rate limited (must precede ToolError)
        outcome = exc.outcome
        raise
    except McpDisabledError as exc:
        outcome = "mcp_disabled"
        logger.info("MCP request refused: feature disabled for org %s", exc)
        raise ToolError("MCP access is not enabled for your organization. Ask your administrator to enable it.") from exc
    except McpAuthError as exc:
        # Valid Auth0 token, but no active AMS user/tenant behind it. Log the reason
        # server-side; tell the client only what it can act on.
        outcome = "unlinked"
        logger.warning("MCP identity rejected: %s (sub=%s)", exc, claims.get("sub"))
        raise ToolError("Your account is not linked to an active AMS user.") from exc
    except ToolError:                      # deliberate, client-safe messages (denied / not found / bad input)
        outcome = "tool_error"
        raise
    except Exception as exc:
        # Unexpected: FastMCP would echo str(exc) to the AI client (DB errors, paths...).
        # Log details here, return only a reference id.
        error_id = uuid.uuid4().hex[:12]
        logger.exception("MCP tool %s failed (error_id=%s)", tool, error_id)
        raise ToolError(f"Internal error (reference {error_id}).") from exc
    finally:
        guard.audit(
            tool=tool, outcome=outcome, started=started, claims=claims,
            args=audit_args, error_id=error_id,
        )
