"""
Transfer and disposal tools (read-only). Registered together with the asset tools (MCP_ENABLE_ASSET_TOOLS).

Same four-tool shape as assets.py, once per entity:

  get_{x}_search_schema   what can be filtered / sorted (table_config schema `asset_{x}`, incl. custom fields)
  find_{x}_filter_options look up ids for reference filters
  search_{x}s             list with filters, sorting, paging (one row per ASSET LINE of a request)
  get_{x}                 one whole request (all its assets) by id

  x = transfer | disposal

Authorization / visibility: every call goes through `rest_bridge.call_view`, i.e. the SAME views the web app uses:
  list    AssetTransferListView / AssetDisposalListView  (cf=true runtime mode; HasAsset{Transfer,Disposal}Permission +
          Role{Transfer,Disposal}AccessFilterBackend)
  detail  AssetTransferRequestViewSet / AssetDisposalRequestViewSet `retrieve` (same permission + role filter backend)
Output fields are picked from the serializer payload, never added. Filter names / sort keys are allow-listed against
the schema (asset_search.py); values are validated by the API. See .claude/rules/mcp-server.md.
"""

from dataclasses import dataclass
from typing import Any, Callable, Literal

from fastmcp import FastMCP
from mcp.types import ToolAnnotations

from apps.mcp_server import asset_search as s
from apps.mcp_server.refs import decode_refs
from apps.mcp_server.rest_bridge import call_view, label, parse_uuid, pick
from apps.mcp_server.runtime import run_as_user
from apps.mcp_server.tools import assets as _assets

_READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
MAX_LIMIT = _assets.MAX_LIMIT


# ----------------------------------------------------------------------------- shaping (payload -> compact dict)

def _labelled(row: dict, mapping: dict[str, str]) -> dict:
    return {dst: label(row[src]) for src, dst in mapping.items() if src in row}


def _asset_brief(detail: dict | None) -> dict:
    return pick(detail or {}, ("asset_tag", "asset_name", "serial_number"))


# transfer ---------------------------------------------------------------
_TRANSFER_HEADER = ("status", "status_display", "reason", "reason_display", "transfer_cost", "comments",
                    "created_at", "completed_at")
_TRANSFER_HEADER_LABELLED = {
    "to_location_detail": "to_location",
    "target_custodian_detail": "target_custodian",
    "target_department_detail": "target_department",
    "created_by_detail": "created_by",
    "vehicle_detail": "vehicle",
}
_TRANSFER_LINE_LABELLED = {
    "from_location_detail": "from_location",
    "current_custodian_detail": "current_custodian",
    "current_department_detail": "current_department",
}


def _transfer_header(req: dict) -> dict:
    return {**pick(req, _TRANSFER_HEADER), **_labelled(req, _TRANSFER_HEADER_LABELLED)}


def _transfer_line(line: dict) -> dict:
    return {"asset_id": line.get("asset"), **_asset_brief(line.get("asset_detail")),
            **_labelled(line, _TRANSFER_LINE_LABELLED)}


def _transfer_row(row: dict) -> dict:
    """List row = one asset line + its request header."""
    return {"transfer_id": row.get("transfer_request"), **_transfer_line(row),
            **_transfer_header(row.get("transfer_request_detail") or {})}


def _transfer_detail(data: dict) -> dict:
    return {"transfer_id": data.get("id"), **_transfer_header(data),
            "assets": [_transfer_line(d) for d in data.get("details") or []]}


# disposal ---------------------------------------------------------------
_DISPOSAL_HEADER = ("status", "status_display", "created_at", "updated_at")
_DISPOSAL_LINE = ("disposal_date", "sold_value", "calculated_depreciation_value", "reason", "reason_display", "comments")


def _disposal_header(req: dict) -> dict:
    return {**pick(req, _DISPOSAL_HEADER), **_labelled(req, {"created_by_detail": "created_by"})}


def _disposal_line(line: dict) -> dict:
    return {"asset_id": line.get("asset"), **_asset_brief(line.get("asset_detail")), **pick(line, _DISPOSAL_LINE)}


def _disposal_row(row: dict) -> dict:
    return {"disposal_id": row.get("asset_disposal_request"), **_disposal_line(row),
            **_disposal_header(row.get("asset_disposal_request_detail") or {})}


def _disposal_detail(data: dict) -> dict:
    return {"disposal_id": data.get("id"), **_disposal_header(data),
            "assets": [_disposal_line(d) for d in data.get("details") or []]}


# ----------------------------------------------------------------------------- per-entity spec

@dataclass(frozen=True)
class _Spec:
    noun: str                      # "transfer" | "disposal"
    table: str                     # table_config name
    list_path: str
    detail_path: str               # "{id}" placeholder
    list_view: Callable[[], Any]   # lazy: views need the Django app registry
    detail_view: Callable[[], Any]
    row: Callable[[dict], dict]
    detail: Callable[[dict], dict]
    id_key: str                    # name of the request id in the output (transfer_id / disposal_id)
    example_filter: str            # shown in tool descriptions
    example_sort: str
    sum_hint: str                  # one line on what a row / request contains
    summary_fields: tuple[str, ...]  # keys of the standard row kept by output="summary" (lightweight lists)


def _transfer_list_view():
    from apps.assets.transfers.views import AssetTransferListView
    return AssetTransferListView.as_view()


def _transfer_detail_view():
    from apps.assets.transfers.views import AssetTransferRequestViewSet
    return AssetTransferRequestViewSet.as_view({"get": "retrieve"})


def _disposal_list_view():
    from apps.assets.disposals.views import AssetDisposalListView
    return AssetDisposalListView.as_view()


def _disposal_detail_view():
    from apps.assets.disposals.views import AssetDisposalRequestViewSet
    return AssetDisposalRequestViewSet.as_view({"get": "retrieve"})


SPECS = (
    _Spec("transfer", "asset_transfer", "/api/v1/assets/transfers/requests/detail/",
          "/api/v1/assets/transfers/requests/{id}/", _transfer_list_view, _transfer_detail_view,
          _transfer_row, _transfer_detail, "transfer_id",
          "transfer_request__status", "-transfer_request__created_at",
          "from/to location, custodian, department, reason, status, cost, dates",
          ("transfer_id", "asset_tag", "asset_name", "status_display", "from_location", "to_location")),
    _Spec("disposal", "asset_disposal", "/api/v1/assets/disposals/requests/detail/",
          "/api/v1/assets/disposals/requests/{id}/", _disposal_list_view, _disposal_detail_view,
          _disposal_row, _disposal_detail, "disposal_id",
          "reason", "-asset_disposal_request__created_at",
          "disposal date, reason, sold value, calculated depreciation value, status",
          ("disposal_id", "asset_tag", "asset_name", "status_display", "disposal_date", "sold_value")),
)


# ----------------------------------------------------------------------------- registration

def register(mcp: FastMCP) -> None:
    for spec in SPECS:
        _register_entity(mcp, spec)


def _shape_row(sp: _Spec, row: dict, output: str) -> dict:
    if output == "full":
        return dict(row)
    compact = sp.row(row)
    return compact if output == "standard" else pick(compact, sp.summary_fields)


def _register_entity(mcp: FastMCP, sp: _Spec) -> None:
    n = sp.noun
    schema_tool, options_tool = f"get_{n}_search_schema", f"find_{n}_filter_options"
    search_tool, get_tool = f"search_{n}s", f"get_{n}"

    def load_catalog(identity) -> s.Catalog:
        return _assets._load_catalog(identity, sp.table)

    # --- schema ---------------------------------------------------------
    schema_description = (
        f"Describe how {n} requests can be searched: every filter (with its exact parameter names and "
        "operators) and every sortable field, including the asset columns and this company's custom-form "
        f"fields. Call this before using filters or sort in {search_tool}. Reference filters take ids - get "
        f"them with {options_tool}. Does not modify anything."
    )

    @mcp.tool(name=schema_tool, description=schema_description, annotations=_READ_ONLY)
    async def schema() -> dict:
        def _impl(identity):
            out = s.describe(load_catalog(identity), options_tool)
            out["usage"] = (
                f"{search_tool}(filters={{param: value}}, sort=['{sp.example_sort}'], limit<=50, page). "
                "Text search: use text filters such as asset__asset_name__icontains / asset__asset_tag__icontains. "
                "Numbers/dates: use the *_gte/_lte/... params; dates are YYYY-MM-DD. "
                "Reference filters take ids (comma list or array)."
            )
            return out

        return await run_as_user(_impl, tool=schema_tool)


    # --- filter options -------------------------------------------------
    options_description = (
        f"List the selectable values for a {n} filter and their ids (e.g. a location, status, category or a "
        f"custom choice field). Each option has an opaque `id`: pass it to {search_tool} in `filters` exactly "
        "as received. STRICT RULE: NEVER show the id to the user (show the label). `filter` is the filter "
        f"name shown in {schema_tool} (the base name, without an operator). Only values the signed-in user "
        "may see are returned. Does not modify anything."
    )

    @mcp.tool(name=options_tool, description=options_description, annotations=_READ_ONLY)
    async def options(filter: str, search: str = "", limit: int = 20) -> dict:
        lim = max(1, min(int(limit), MAX_LIMIT))
        needle = (search or "").strip()[:100]

        def _impl(identity):
            return _assets._filter_options(load_catalog(identity), identity, filter, needle, lim, schema_tool)

        return await run_as_user(
            _impl, tool=options_tool, audit_args={"filter": filter, "search": needle, "limit": lim},
        )


    # --- search ---------------------------------------------------------
    search_description = (
        f"Search/list {n} requests like the {n.capitalize()} listing screen. Returns only {n} data the "
        f"signed-in user may see. The result has ONE ROW PER ASSET of a request (a {n} of 3 assets appears as "
        f"3 rows sharing the same `{sp.id_key}`); each row carries the asset tag/name and the request's "
        f"{sp.sum_hint}. Every id in the result is an opaque value: use `{sp.id_key}` for {get_tool}, or any "
        "id as a filter value, exactly as received. STRICT RULE: NEVER show an id to the user - show the "
        "asset tag / name instead.\n"
        f"- filters: {{param: value}} using the exact param names from {schema_tool}. All filters are AND-ed. "
        "There is no single free-text box: use the text filters, e.g. {\"asset__asset_tag__icontains\": \"A-10\"}. "
        f"Asset columns are prefixed `asset__`, request columns e.g. `{sp.example_filter}`: always copy exact "
        f"names from {schema_tool}. Reference filters need ids from {options_tool}; dates are YYYY-MM-DD.\n"
        f"- sort: e.g. [\"{sp.example_sort}\"] (see 'sortable' in the schema).\n"
        "- output: summary = smallest row (request id, asset tag/name, status and the main location/value) - "
        "good for browsing long lists; standard (default) = compact row with all request fields; full = the "
        "complete list payload (large, use only when needed).\n"
        "- limit: at most 50. page: 1-based. Does not modify anything."
    )

    @mcp.tool(name=search_tool, description=search_description, annotations=_READ_ONLY)
    async def search(
        filters: dict[str, str | int | float | bool | list[str]] | None = None,
        sort: list[str] | None = None,
        output: Literal["summary", "standard", "full"] = "standard",
        limit: int = 20,
        page: int = 1,
    ) -> dict:
        lim = max(1, min(int(limit), MAX_LIMIT))
        pg = max(1, int(page))
        flt = decode_refs(filters)              # ref_... -> real ids

        def _impl(identity):
            cat = load_catalog(identity)
            applied = s.normalize_filters(cat, flt, schema_tool)
            ordering = s.normalize_sort(cat, sort, schema_tool)
            # Reserved keys last so a filter can never override paging / mode.
            params = {**applied, "cf": "true", "limit": lim, "page": pg}
            if ordering:
                params["ordering"] = ordering

            data = call_view(sp.list_view(), identity, sp.list_path, params)
            rows = data.get("results", []) if isinstance(data, dict) else data
            return {
                "total": data.get("count", len(rows)) if isinstance(data, dict) else len(rows),
                "page": pg,
                "page_size": lim,
                "output": output,
                "has_more": bool(isinstance(data, dict) and data.get("next")),
                "rows": [_shape_row(sp, r, output) for r in rows[:lim]],
                "applied": {"filters": applied, "sort": ordering},
            }

        return await run_as_user(
            _impl, tool=search_tool,
            audit_args={"filters": flt, "sort": sort, "output": output, "limit": lim, "page": pg},
        )


    # --- get one --------------------------------------------------------
    get_description = (
        f"Get one {n} request with ALL its assets. Pass the `{sp.id_key}` value from {search_tool} as the "
        "`request_id` argument, exactly as received (STRICT RULE: NEVER show it to the user). output=\"standard\" (default) is a compact "
        "record; \"full\" returns the complete record (large - use only when needed). Returns \"Not found\" "
        f"both when the {n} does not exist and when the signed-in user is not allowed to see it. Does not "
        "modify anything."
    )

    @mcp.tool(name=get_tool, description=get_description, annotations=_READ_ONLY)
    async def get(request_id: str, output: Literal["standard", "full"] = "standard") -> dict:
        rid = parse_uuid(decode_refs(request_id), f"{n} id")

        def _impl(identity):
            data = call_view(sp.detail_view(), identity, sp.detail_path.format(id=rid), pk=rid)
            return sp.detail(data) if output == "standard" else dict(data)

        return await run_as_user(_impl, tool=get_tool, audit_args={"request_id": rid, "output": output})

