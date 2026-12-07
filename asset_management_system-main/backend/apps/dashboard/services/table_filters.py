"""
Table-config filters for the stateless widget preview (MCP only).

The MCP search tools filter with the table-config runtime params (``{filter_key}__{operator}``, custom fields as
``custom_fields__<slug>...``). This module lets ``query_metric`` use the SAME filters for an aggregate: it runs the
real list view's ``filter_queryset`` (role-access backends + runtime filter backends, exactly what ``search_*``
uses) and turns the result into a queryset of primary keys of the model ``ChartDataEngine`` aggregates, which the
engine applies through ``widget.restrict_to``.

Scope: MCP only. ``WidgetPreviewView`` (its only caller) is not routed and refuses any request that did not come
through the MCP bridge (``IsMcpRequest``). Saved widgets and the web dashboard never set ``restrict_to`` and are
unchanged.

Sources and how each is filtered:
  asset     the asset list view (table "asset"): its role backends + runtime filters, i.e. what ``search_assets`` uses.
  transfer  table "asset_transfer_request"  } request-level table configs (configs/transfer_request.py,
  disposal  table "asset_disposal_request"  } configs/disposal_request.py) applied DIRECTLY to the request model the
            engine aggregates (AssetTransferRequest / AssetDisposalRequest). The existing "asset_transfer" /
            "asset_disposal" tables are one row per ASSET LINE, which would need mapping back to request ids; these
            two avoid that. Asset-line columns are an O2M sub-model ("details__..."), so a request matches when ANY of
            its lines matches. Role scoping for these two is the engine's own (it already scopes the request model).
"""

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Callable, Optional

from rest_framework.exceptions import ValidationError

# Params the caller may never set: paging / search / ordering / mode belong to the list view, not to a filter.
RESERVED_PARAMS = frozenset({
    "cf", "limit", "page", "page_size", "offset", "paginate", "dropdown", "search", "ordering", "view", "format",
})


@dataclass(frozen=True)
class _Source:
    table: str                                       # table_config name that defines the accepted filters
    view_class: Optional[Callable[[], type]] = None  # lazy list view to filter through (role backends included)
    model: str = ""                                  # "app_label.Model": filter this model directly (no list view)


def _asset_view():
    from apps.assets.views import AssetListCreateView
    return AssetListCreateView


SOURCES: dict[str, _Source] = {
    "asset": _Source("asset", view_class=_asset_view),
    "transfer": _Source("asset_transfer_request", model="transfers.AssetTransferRequest"),
    "disposal": _Source("asset_disposal_request", model="disposals.AssetDisposalRequest"),
}


def validate_table_filters(data_source: str, params: dict) -> _Source:
    """Cheap, DB-free checks. Returns the source spec or raises a 400-style ValidationError."""
    spec = SOURCES.get(data_source)
    if spec is None:
        raise ValidationError(
            {"table_filters": f"Table filters are not supported for data source '{data_source}'."}
        )
    reserved = sorted(set(params) & RESERVED_PARAMS)
    if reserved:
        raise ValidationError({"table_filters": f"Reserved parameter(s) not allowed as filters: {reserved}."})
    return spec


def _require_valid_custom_field_params(spec: _Source, request) -> None:
    """Reject invalid custom-field values instead of letting the backend silently ignore them.

    ``CustomFieldFilterBackend`` returns the UNFILTERED queryset when its filterset is invalid (FOLLOWUP A1). For an
    aggregate that would be silently wrong, so on this path the same filterset is validated first and its errors
    raised. The shared backend is intentionally left unchanged (web list behaviour is out of scope).
    """
    if not any(key.startswith("custom_fields__") for key in request.query_params):
        return

    from django.apps import apps as django_apps
    from apps.table_config.registry import registry
    from apps.table_config.services.runtime_filter import build_custom_field_filterset
    from apps.table_config.services.schema_generator import _get_cf_column_dicts

    config = registry.get(spec.table)
    if not config or not config.content_type_label:
        raise ValidationError({"table_filters": "Custom-field filters are not available for this source."})
    model_class = django_apps.get_model(*config.content_type_label.split(".", 1))
    filterset_class = build_custom_field_filterset(model_class, _get_cf_column_dicts(config.content_type_label))
    if filterset_class is None:
        raise ValidationError({"table_filters": "No custom fields are defined for this source."})

    filterset = filterset_class(data=request.query_params, queryset=model_class.objects.none(), request=request)
    if not filterset.is_valid():
        raise ValidationError({"table_filters": filterset.errors})


def table_filter_restriction(data_source: str, params: dict, user, parent_request):
    """Queryset of engine-model primary keys matching *params* for *user* (a subquery, nothing is evaluated here).

    *parent_request* is the preview request; the tenant/company attributes the middleware stack attaches
    (``company_id``, ``client_organization``, ``is_admin_portal``) are copied to the derived list request.
    """
    from rest_framework.request import Request
    from rest_framework.test import APIRequestFactory, force_authenticate

    spec = validate_table_filters(data_source, params)

    django_request = APIRequestFactory().get("/", {**params, "cf": "true"})
    for attr in ("company_id", "client_organization", "is_admin_portal"):
        if hasattr(parent_request, attr):
            setattr(django_request, attr, getattr(parent_request, attr))
    force_authenticate(django_request, user=user)
    request = Request(django_request)

    _require_valid_custom_field_params(spec, request)

    # A bad standard-filter value raises a 400 (DjangoFilterBackend), which the caller sees.
    if spec.view_class is not None:
        # The list view's own backends: role access, disposed-asset filter, runtime filters, custom fields.
        view = spec.view_class()()
        view.request, view.args, view.kwargs, view.format_kwarg = request, (), {}, None
        queryset = view.filter_queryset(view.get_queryset())
    else:
        # Request-level table: runtime + custom-field backends straight on the engine's model (CompanyManager scopes
        # the tenant). Role scoping is applied by the engine itself.
        from django.apps import apps as django_apps
        from apps.table_config.services.runtime_backends import CustomFieldFilterBackend, RuntimeDjangoFilterBackend

        queryset = django_apps.get_model(spec.model).objects.all()
        table_view = SimpleNamespace(table_config_name=spec.table)
        for backend in (RuntimeDjangoFilterBackend, CustomFieldFilterBackend):
            queryset = backend().filter_queryset(request, queryset, table_view)
    return queryset.prefetch_related(None).select_related(None).order_by().values("pk")
