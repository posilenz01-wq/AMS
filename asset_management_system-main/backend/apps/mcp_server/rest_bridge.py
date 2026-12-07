"""
Drive the *real* DRF views in-process, as the authenticated user.

Why: "MCP respects existing authorization and entity visibility" is guaranteed only if
there is exactly one implementation of those rules. The rules live in the views'
`permission_classes` (HasAssetPermission -> user.has_permission) and `filter_backends`
(role location / category / status / department access, disposed-asset filter), plus
search/filterset/pagination. Calling the view runs ALL of it; re-implementing it here
would drift the first time someone changes a role rule.

How: build a request with APIRequestFactory, `force_authenticate` the user (the token was
already validated by the MCP bearer middleware), and call the view. Must be called from
`runtime.run_as_user` so the tenant DB / company / permission thread-locals are set.

The tool decides which fields to expose by picking keys out of the serializer output, so
a tool can never return more than the REST API would return to the same user.
"""

import logging
from typing import Any, Callable
from uuid import UUID

from fastmcp.exceptions import ToolError

logger = logging.getLogger(__name__)


def call_view(
    view: Callable,
    identity,
    path: str,
    query: dict | None = None,
    headers: dict | None = None,
    body: dict | None = None,
    **url_kwargs,
) -> Any:
    """
    Call a DRF view callable (`SomeView.as_view(...)`); return `response.data`.

    GET by default. Pass `body` for a JSON POST - only for read-only endpoints whose input is too structured for a
    query string (e.g. the MCP-only dashboard WidgetPreviewView); the same auth, permission and error mapping apply.

    `headers` are request headers the view itself reads (e.g. `requesting-client`, `view`, which the asset
    views use to pick a lighter serializer). They are set by tool code from fixed maps, never by the AI.
    """
    from rest_framework.test import APIRequestFactory, force_authenticate

    meta = {f"HTTP_{k.upper().replace('-', '_')}": v for k, v in (headers or {}).items()}
    factory = APIRequestFactory()
    if body is not None:
        request = factory.post(path, body, format="json", **meta)
    else:
        request = factory.get(path, query or {}, **meta)
    # Attributes our middleware stack normally attaches to the request.
    request.company_id = str(identity.user.company_id)
    request.client_organization = identity.client_org
    request.is_admin_portal = False
    # Python-side marker (not a header/body field, so a web client cannot send it). Views that exist for MCP only,
    # e.g. the dashboard WidgetPreviewView (IsMcpRequest), check it.
    request.is_mcp_request = True
    force_authenticate(request, user=identity.user)

    response = view(request, **url_kwargs)
    status = response.status_code

    if status == 200:
        return response.data
    if status in (401, 403):
        # Same decision the REST API makes - role lacks the permission.
        raise ToolError("You do not have permission to view this data.")
    if status == 404:
        # Deliberately identical for "missing" and "not visible to you".
        raise ToolError("Not found.")
    if status == 429:
        raise ToolError("Rate limit exceeded. Try again shortly.")
    if status == 400:
        # The API's own validation message (e.g. {"purchase_date__lte": ["Enter a valid date."]}).
        raise ToolError("The request was rejected by the API: " + _summarize_errors(response.data))
    logger.warning("MCP REST bridge: %s -> HTTP %s", path, status)
    raise ToolError(f"Request could not be completed (HTTP {status}).")


def _summarize_errors(data: Any, limit: int = 300) -> str:
    """Short, single-line text from a DRF validation error payload."""
    if isinstance(data, dict):
        text = "; ".join(f"{k}: {_summarize_errors(v, limit)}" for k, v in data.items())
    elif isinstance(data, (list, tuple)):
        text = ", ".join(_summarize_errors(v, limit) for v in data)
    else:
        text = str(data)
    return text[:limit]


def parse_uuid(value: str, what: str = "id") -> str:
    try:
        return str(UUID(str(value)))
    except ValueError as exc:
        raise ToolError(f"'{value}' is not a valid {what} (expected a UUID).") from exc


def label(detail: Any) -> Any:
    """Collapse a serializer `*_detail` nested object to a short human label."""
    if isinstance(detail, dict):
        for key in ("location_hierarchy", "name", "asset_name", "full_name", "email", "label"):
            if detail.get(key):
                return detail[key]
        return detail.get("id")
    return detail


def pick(data: dict, fields: tuple[str, ...]) -> dict:
    return {f: data[f] for f in fields if f in data}
