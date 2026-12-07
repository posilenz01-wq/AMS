"""
Widget preview: MCP-only endpoint + MCP-only table-config filters.

No DB: the views/engine that need a tenant DB are stubbed. Covers what can be proven without one:
  * the preview endpoint is not routed, and refuses (403) any request that did not come through the MCP bridge
  * validation (supported sources, reserved params)
  * the engine restriction hook is a no-op for saved widgets and narrows only when ``restrict_to`` is set
The list-view filtering itself (role backends, runtime filters, custom fields) needs a tenant DB - see
backend/apps/mcp_server/FOLLOWUP.md F4.
"""

import json
from types import SimpleNamespace

import pytest
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.dashboard import urls as dashboard_urls
from apps.dashboard import views
from apps.dashboard.models import DashboardWidget
from apps.dashboard.serializers import WidgetPreviewSerializer
from apps.dashboard.services import table_filters as tf
from apps.dashboard.services.chart_data_engine import ChartDataEngine
from apps.dashboard.services.widget_query import build_transient_widget

PLAIN = {"data_source": "asset", "metric": "count", "group_by": "location"}
BODY = {**PLAIN, "table_filters": {"asset_name__icontains": "lap"}}


class _User:
    is_authenticated = True
    company_id = "11111111-1111-1111-1111-111111111111"


def _post(body, *, mcp, **extra):
    """Call the view with its REAL permission classes (only throttling, which needs Redis, is switched off)."""
    request = APIRequestFactory().post("/x/", body, format="json", **extra)
    if mcp:
        request.is_mcp_request = True              # what rest_bridge.call_view sets; a web client cannot
    force_authenticate(request, user=_User())
    return views.WidgetPreviewView.as_view(throttle_classes=[])(request)


def _boom(*a, **k):
    pytest.fail("must not run for a non-MCP request")


# ----------------------------------------------------------------------------- MCP-only endpoint

def test_preview_endpoint_is_not_routed_so_web_users_have_no_url():
    routed = {getattr(p.callback, "view_class", None) for p in dashboard_urls.urlpatterns}
    assert views.WidgetPreviewView not in routed
    assert not any("preview" in str(p.pattern) for p in dashboard_urls.urlpatterns)
    assert views.ChartSchemaView in routed                                       # the real routes are still there


@pytest.mark.parametrize("body", [PLAIN, BODY], ids=["plain config", "with table_filters"])
def test_web_request_is_refused_before_anything_runs(monkeypatch, body):
    monkeypatch.setattr(views, "table_filter_restriction", _boom)
    monkeypatch.setattr(views, "run_widget_query", _boom)
    response = _post(body, mcp=False)
    assert response.status_code == 403


def test_headers_or_body_cannot_fake_the_mcp_marker(monkeypatch):
    monkeypatch.setattr(views, "table_filter_restriction", _boom)
    monkeypatch.setattr(views, "run_widget_query", _boom)
    response = _post({**BODY, "is_mcp_request": True}, mcp=False, HTTP_IS_MCP_REQUEST="true", HTTP_X_MCP="1")
    assert response.status_code == 403


def test_unauthenticated_request_is_refused(monkeypatch):
    monkeypatch.setattr(views, "run_widget_query", _boom)
    request = APIRequestFactory().post("/x/", PLAIN, format="json")
    request.is_mcp_request = True
    assert views.WidgetPreviewView.as_view(throttle_classes=[])(request).status_code in (401, 403)


def test_mcp_request_resolves_the_restriction_and_passes_it_to_the_engine(monkeypatch):
    seen = {}

    def fake_restriction(source, params, user, parent_request):
        seen["restriction"] = (source, params, user.company_id, parent_request.is_mcp_request)
        return "PK_SUBQUERY"

    def fake_run(config, user, company_id, restrict_to=None):
        seen["run"] = (config, restrict_to)
        return {"labels": ["A"], "datasets": [{"label": "n", "data": [1]}], "meta": {"total": 1, "truncated": False}}

    monkeypatch.setattr(views, "table_filter_restriction", fake_restriction)
    monkeypatch.setattr(views, "run_widget_query", fake_run)
    monkeypatch.setattr(views, "get_current_company_id", lambda: "C")
    response = _post(BODY, mcp=True)
    assert response.status_code == 200 and response.data["labels"] == ["A"]
    assert seen["restriction"] == ("asset", {"asset_name__icontains": "lap"}, _User.company_id, True)
    config, restrict_to = seen["run"]
    assert restrict_to == "PK_SUBQUERY" and "table_filters" not in config      # not leaked into the widget config


def test_mcp_request_without_table_filters_has_no_restriction(monkeypatch):
    monkeypatch.setattr(views, "table_filter_restriction", _boom)
    got = {}

    def fake_run(config, user, company_id, restrict_to=None):
        got["r"] = restrict_to
        return {"labels": [], "datasets": [], "meta": {}}

    monkeypatch.setattr(views, "run_widget_query", fake_run)
    monkeypatch.setattr(views, "get_current_company_id", lambda: "C")
    assert _post(PLAIN, mcp=True).status_code == 200 and got["r"] is None


# ----------------------------------------------------------------------------- validation

@pytest.mark.parametrize("source, ok", [("asset", True), ("transfer", True), ("disposal", True),
                                        ("audit", False), ("workflow", False), ("activity", False)])
def test_table_filters_supported_sources(source, ok):
    if ok:
        assert tf.validate_table_filters(source, {"x__icontains": "a"}) is tf.SOURCES[source]
    else:
        with pytest.raises(ValidationError):
            tf.validate_table_filters(source, {"x__icontains": "a"})


@pytest.mark.parametrize("key", sorted(tf.RESERVED_PARAMS))
def test_reserved_params_cannot_be_used_as_filters(key):
    with pytest.raises(ValidationError):
        tf.validate_table_filters("asset", {key: "1"})


def test_serializer_validates_table_filters_per_source():
    ok = WidgetPreviewSerializer(data=BODY)
    assert ok.is_valid(), ok.errors
    assert ok.validated_data["table_filters"] == {"asset_name__icontains": "lap"}
    audit = WidgetPreviewSerializer(data={**BODY, "data_source": "audit", "metric": "count", "group_by": "status"})
    assert not audit.is_valid() and "table_filters" in json.dumps(audit.errors)
    assert not WidgetPreviewSerializer(data={**BODY, "table_filters": {"a": {"nested": 1}}}).is_valid()


# ----------------------------------------------------------------------------- engine hook

class _QS:
    def __init__(self):
        self.calls = []

    def filter(self, **kw):
        self.calls.append(kw)
        return self


def test_engine_restriction_is_a_noop_for_saved_widgets():
    engine, qs = ChartDataEngine(), _QS()
    assert engine._apply_restriction(qs, DashboardWidget()) is qs and qs.calls == []      # saved widget: no attr
    assert engine._apply_restriction(qs, build_transient_widget(BODY)) is qs and qs.calls == []   # transient, unset


def test_engine_restriction_narrows_only_when_set():
    engine, qs = ChartDataEngine(), _QS()
    engine._apply_restriction(qs, SimpleNamespace(restrict_to="SUBQUERY"))
    assert qs.calls == [{"pk__in": "SUBQUERY"}]


# ----------------------------------------------------------------------------- request-level table configs

def test_request_level_table_configs_are_registered_with_request_model_filter_keys():
    from apps.table_config.registry import registry

    transfer, disposal = registry.get("asset_transfer_request"), registry.get("asset_disposal_request")
    assert transfer.content_type_label == "transfers.assettransferrequest"
    assert disposal.content_type_label == "disposals.assetdisposalrequest"
    t = {c.filter_key: c.relation_type for c in transfer.columns}
    assert {"status", "reason", "to_location", "target_custodian", "target_department", "created_at",
            "transfer_cost"} <= set(t)
    assert t["status"] == "direct" and t["to_location"] == "fk"
    assert t["details__asset"] == t["details__from_location"] == "o2m"           # asset lines: any line matches
    d = {c.filter_key: c.relation_type for c in disposal.columns}
    assert {"status", "created_by", "created_at", "details__sold_value", "details__disposal_date"} <= set(d)
    # nothing is keyed through the line-level wrapper (that is what the old tables needed request-id mapping for)
    assert not any(k.startswith(("transfer_request__", "asset_disposal_request__")) for k in {**t, **d})


def test_line_level_tables_are_untouched():
    from apps.table_config.registry import registry

    assert registry.get("asset_transfer").content_type_label == "transfers.assettransferrequestdetail"
    assert registry.get("asset_disposal").content_type_label == "disposals.assetdisposalrequestdetail"
    for name in ("asset_transfer_request", "asset_disposal_request"):              # new ones sit beside, not instead
        assert registry.get(name) is not None


def test_transfer_and_disposal_sources_filter_the_request_models_directly():
    assert tf.SOURCES["transfer"].table == "asset_transfer_request" and tf.SOURCES["transfer"].view_class is None
    assert tf.SOURCES["disposal"].table == "asset_disposal_request" and tf.SOURCES["disposal"].view_class is None
    assert tf.SOURCES["transfer"].model == "transfers.AssetTransferRequest"
    assert tf.SOURCES["disposal"].model == "disposals.AssetDisposalRequest"
    assert tf.SOURCES["asset"].view_class is not None and tf.SOURCES["asset"].table == "asset"


@pytest.mark.parametrize("source, params, expected_sql", [
    ("transfer", {"status": "PENDING"}, '"status"'),
    ("disposal", {"status": "COMPLETED"}, '"status"'),
])
def test_request_level_filter_builds_a_pk_subquery_on_the_request_model(source, params, expected_sql):
    parent = SimpleNamespace(company_id=_User.company_id, client_organization=None, is_admin_portal=False)
    qs = tf.table_filter_restriction(source, params, _User(), parent)
    sql = str(qs.query)
    assert expected_sql in sql and " WHERE " in sql
    assert "JOIN" not in sql                                                       # no join through detail rows
    assert qs.model._meta.model_name == {"transfer": "assettransferrequest", "disposal": "assetdisposalrequest"}[source]
    assert len(qs.query.values_select) == 1 and qs.query.values_select[0] in ("pk", "id")


# ----------------------------------------------------------------------------- MCP bridge -> view (in-process)

def _bridge_identity():
    return SimpleNamespace(user=_User(), client_org="ORG", scopes=[])


def test_the_mcp_bridge_can_call_the_unrouted_view_in_process(monkeypatch):
    """Real call_view -> real WidgetPreviewView with its real permissions: no URL involved."""
    from apps.mcp_server.rest_bridge import call_view

    seen = {}

    def fake_run(config, user, company_id, restrict_to=None):
        seen["call"] = (config, user.company_id, restrict_to)
        return {"labels": ["HQ"], "datasets": [{"label": "n", "data": [3]}], "meta": {"total": 1, "truncated": False}}

    monkeypatch.setattr(views.WidgetPreviewView, "throttle_classes", [])        # default throttles need Redis here
    monkeypatch.setattr(views, "run_widget_query", fake_run)
    monkeypatch.setattr(views, "get_current_company_id", lambda: "C")
    monkeypatch.setattr(views, "table_filter_restriction", lambda *a, **k: "PK_SUBQUERY")

    data = call_view(views.WidgetPreviewView.as_view(), _bridge_identity(), "/not/routed/", body=BODY)
    assert data["labels"] == ["HQ"] and data["datasets"][0]["data"] == [3]
    config, company, restrict_to = seen["call"]
    assert config["data_source"] == "asset" and company == _User.company_id and restrict_to == "PK_SUBQUERY"


def test_invalid_config_through_the_bridge_is_a_clean_tool_error(monkeypatch):
    from fastmcp.exceptions import ToolError
    from apps.mcp_server.rest_bridge import call_view

    monkeypatch.setattr(views.WidgetPreviewView, "throttle_classes", [])
    monkeypatch.setattr(views, "run_widget_query", _boom)
    with pytest.raises(ToolError, match="rejected by the API"):
        call_view(views.WidgetPreviewView.as_view(), _bridge_identity(), "/x/",
                  body={**PLAIN, "metric": "no_such_metric"})
