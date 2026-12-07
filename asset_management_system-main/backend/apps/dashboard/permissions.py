"""
Permissions specific to the dashboard app.
"""

from rest_framework import permissions


class IsMcpRequest(permissions.BasePermission):
    """Allow only requests that came through the MCP bridge (``apps.mcp_server.rest_bridge.call_view``).

    The bridge calls the view in-process and sets ``request.is_mcp_request = True`` on the Django request. That is a
    Python attribute, not a header, cookie, query param or body field, so a web/HTTP client cannot send it. Used on
    endpoints that exist for the MCP server only (``WidgetPreviewView``), in addition to not being routed in
    ``urls.py`` at all: if a route is ever added by mistake, web users still get 403.
    """

    message = "This endpoint is not available."

    def has_permission(self, request, view):
        return bool(getattr(request, "is_mcp_request", False))
