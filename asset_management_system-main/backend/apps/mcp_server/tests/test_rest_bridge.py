"""
rest_bridge: proves the REAL permission_classes / filter_backends of a DRF view run
for the MCP caller, and that denials map to non-leaky tool errors.
No DB: uses a tiny stand-in view and user (the real AMS views need a tenant DB).
"""

from types import SimpleNamespace

import pytest
from fastmcp.exceptions import ToolError
from rest_framework import permissions
from rest_framework.filters import BaseFilterBackend
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.mcp_server.rest_bridge import call_view, label, parse_uuid, pick


class _User:
    is_authenticated = True
    company_id = "11111111-1111-1111-1111-111111111111"

    def __init__(self, can_view):
        self.can_view = can_view


class _NeedsViewPerm(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.can_view


class _HideSecret(BaseFilterBackend):
    def filter_queryset(self, request, queryset, view):
        return [r for r in queryset if request.user.can_view and not r["secret"]]


class _DemoView(APIView):
    permission_classes = [_NeedsViewPerm]
    authentication_classes = []
    throttle_classes = []

    def get(self, request, **kw):
        rows = [{"id": 1, "secret": False}, {"id": 2, "secret": True}]
        for backend in (_HideSecret,):
            rows = backend().filter_queryset(request, rows, self)
        return Response({
            "rows": rows,
            "company_id_seen": request.company_id,
            "client_org_seen": request.client_organization,
        })


def _identity(can_view):
    return SimpleNamespace(user=_User(can_view), client_org="ORG", scopes=[])


def test_permission_and_filters_run_for_the_user():
    data = call_view(_DemoView.as_view(), _identity(True), "/x/")
    assert data["rows"] == [{"id": 1, "secret": False}]   # filter backend applied
    assert data["company_id_seen"] == _User.company_id     # middleware-style attrs attached
    assert data["client_org_seen"] == "ORG"


def test_permission_denied_maps_to_tool_error_without_detail():
    with pytest.raises(ToolError) as e:
        call_view(_DemoView.as_view(), _identity(False), "/x/")
    assert "permission" in str(e.value).lower()


class _Bad400View(APIView):
    permission_classes = []
    authentication_classes = []
    throttle_classes = []

    def get(self, request, **kw):
        return Response({"purchase_date__lte": ["Enter a valid date."], "asset_status": ["bad id"]}, status=400)


def test_api_validation_message_is_passed_through_on_400():
    with pytest.raises(ToolError) as e:
        call_view(_Bad400View.as_view(), _identity(True), "/x/")
    msg = str(e.value)
    assert "rejected by the API" in msg and "purchase_date__lte: Enter a valid date." in msg and "asset_status: bad id" in msg


class _HeaderEchoView(APIView):
    permission_classes = []
    authentication_classes = []
    throttle_classes = []

    def get(self, request, **kw):
        return Response({"client": request.headers.get("requesting-client"), "view": request.headers.get("view"),
                         "q": dict(request.query_params)})


def test_headers_reach_the_view_as_request_headers():
    data = call_view(_HeaderEchoView.as_view(), _identity(True), "/x/", {"a": "1"},
                     headers={"requesting-client": "mobile", "view": "short"})
    assert data["client"] == "mobile" and data["view"] == "short" and data["q"] == {"a": ["1"]}
    none = call_view(_HeaderEchoView.as_view(), _identity(True), "/x/")
    assert none["client"] is None and none["view"] is None


class _PostEchoView(APIView):
    permission_classes = [_NeedsViewPerm]
    authentication_classes = []
    throttle_classes = []

    def post(self, request, **kw):
        return Response({"body": request.data, "company_id_seen": request.company_id})


def test_body_is_sent_as_json_post_with_same_auth():
    data = call_view(_PostEchoView.as_view(), _identity(True), "/x/", body={"a": [1, 2], "b": "c"})
    assert data["body"] == {"a": [1, 2], "b": "c"} and data["company_id_seen"] == _User.company_id
    with pytest.raises(ToolError) as e:                      # permission_classes still run for POST
        call_view(_PostEchoView.as_view(), _identity(False), "/x/", body={})
    assert "permission" in str(e.value).lower()


def test_requests_are_marked_as_mcp_for_endpoints_with_mcp_only_features():
    class _MarkerView(APIView):
        permission_classes = []
        authentication_classes = []
        throttle_classes = []

        def get(self, request, **kw):
            return Response({"mcp": getattr(request, "is_mcp_request", False)})

    assert call_view(_MarkerView.as_view(), _identity(True), "/x/")["mcp"] is True


def test_helpers():
    assert parse_uuid("123e4567-e89b-12d3-a456-426614174000")
    with pytest.raises(ToolError):
        parse_uuid("not-a-uuid")
    assert label({"id": 1, "name": "HQ"}) == "HQ"
    assert label({"id": 7}) == 7
    assert label({"name": "Loc", "location_hierarchy": "HQ > F2"}) == "HQ > F2"
    assert pick({"a": 1, "b": 2}, ("a", "z")) == {"a": 1}
