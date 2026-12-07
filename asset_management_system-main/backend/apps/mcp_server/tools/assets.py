"""
Asset tools (read-only). Disabled unless MCP_ENABLE_ASSET_TOOLS=true.

  get_asset_search_schema  what can be filtered / sorted (incl. this tenant's custom fields)
  find_filter_options      look up ids for reference filters (status, category, location, custom choices...)
  search_assets            "List Asset": filters, sorting, paging (same as the list view in cf=true mode)
  get_asset                one asset by id (incl. custom field values)

Authorization / visibility: every call goes through `rest_bridge.call_view`, i.e. the SAME views the
web app uses (list: AssetListCreateView in cf=true runtime mode; detail: AssetDetailView; options: the
dropdown views named in the table_config schema). HasAssetPermission, role location/category/status/
department access and the disposed-asset filter all apply exactly as in the REST API. Output fields are
picked from the serializer payload, never added. The AI never sends raw query params: filter names and
sort keys are allow-listed against the schema catalog (asset_search.py); values are validated by the API itself. The table schema is used for filtering/sorting only;
rows come back in one fixed compact shape (grid column settings are not used).

Rules for tools added here (see .claude/rules/mcp-server.md):
  1. Reuse an existing view/service via rest_bridge; no raw ORM.
  2. Honest ToolAnnotations (readOnlyHint / destructiveHint).
  3. Bound output (limit <= 50), compact dicts.
  4. Descriptions are prompts for an LLM - say what is NOT supported.
  5. Write tools need their own scope (ams:assets:write) + audit log; not built yet.
"""

from typing import Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations

from apps.mcp_server import asset_search as s
from apps.mcp_server.refs import decode_refs
from apps.mcp_server.rest_bridge import call_view, label, parse_uuid, pick
from apps.mcp_server.runtime import run_as_user

_READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)

MAX_LIMIT = 50
SCHEMA_PATH = "/api/v1/table-config/{table}/schema/"

_LIST_FIELDS = (
    "id", "asset_tag", "asset_name", "serial_number", "rfid_epc_id",
    "purchase_date", "purchase_value", "current_value",
)
_DETAIL_FIELDS = _LIST_FIELDS + ("description",)
# serializer `*_detail` object -> output key
_LABELLED = {
    "asset_category_detail": "category",
    "asset_status_detail": "status",
    "asset_condition_detail": "condition",
    "location_detail": "location",
    "department_detail": "department",
    "assigned_to_detail": "assigned_to",
    "manufacturer_detail": "manufacturer",
}


def _load_catalog(identity, table_name: str = "asset") -> s.Catalog:
    """Table schema (same as the list view uses), used for filtering/sorting only. Includes this tenant's custom fields."""
    from apps.table_config.views import TableSchemaView

    schema = call_view(
        TableSchemaView.as_view(), identity, SCHEMA_PATH.format(table=table_name), table_name=table_name
    )
    return s.build_catalog(schema)


def _filter_options(cat: s.Catalog, identity, filter: str, search: str, limit: int, schema_tool: str) -> dict:
    """Selectable values of one filter: inline choices, else the dropdown view named in OUR schema. Shared by the
    find_*_filter_options tools (assets, transfers, disposals)."""
    from django.urls import Resolver404, resolve

    inline = next((f.choices for f in cat.filters.values() if f.group == filter and f.choices), None)
    if inline is not None:
        needle = search.lower()
        return {"filter": filter, "options": [
            {"id": c.get("value"), "label": c.get("label")} for c in inline
            if not needle or needle in str(c.get("label")).lower()
        ][:limit]}

    ds = cat.lookups.get(filter)
    if ds is None:
        raise ToolError(
            f"'{filter}' has no selectable options. {s._suggest(filter, cat.lookups).strip()} "
            f"See {schema_tool} (filters with 'values_via')."
        )
    try:
        match = resolve(ds["path"])         # path comes from OUR schema, never from the AI
    except Resolver404:
        raise ToolError("Options for this filter are not available.") from None
    data = call_view(match.func, identity, ds["path"], {"search": search, "limit": limit}, **match.kwargs)
    rows = data.get("results", []) if isinstance(data, dict) else data
    return {"filter": filter, "options": [
        {"id": r.get(ds["value_key"]),
         "label": r.get(ds["label_key"]) or r.get("name") or r.get("label")}
        for r in rows[:limit]
    ]}


def _shape(row: dict, fields: tuple[str, ...]) -> dict:
    """Pick fields from the serializer payload (never adds any) + labelled FKs + custom field values."""
    out = pick(row, fields)
    for src, dst in _LABELLED.items():
        if src in row:
            out[dst] = label(row[src])
    if row.get("custom_fields_detail"):
        out["custom_fields"] = row["custom_fields_detail"]
    return out


def register(mcp: FastMCP) -> None:
    @mcp.tool(annotations=_READ_ONLY)
    async def get_asset_search_schema() -> dict:
        """
        Describe how assets can be searched: every filter (with its exact parameter names and
        operators) and every sortable field. Includes this company's custom-form fields. Call
        this before using filters or sort in search_assets. Reference filters (status, category, location, custom choice fields) take
        ids - get them with find_filter_options. Does not modify anything.
        """

        def _impl(identity):
            out = s.describe(_load_catalog(identity))
            out["usage"] = (
                "search_assets(filters={param: value}, sort=['-purchase_value'], limit<=50, page). "
                "Text search: use text filters such as asset_name__icontains. "
                "Numbers/dates: use the *_gte/_lte/... params; dates are YYYY-MM-DD. "
                "Reference filters take ids (comma list or array)."
            )
            return out

        return await run_as_user(_impl, tool="get_asset_search_schema")

    @mcp.tool(annotations=_READ_ONLY)
    async def find_filter_options(filter: str, search: str = "", limit: int = 20) -> dict:
        """
        List the selectable values for a filter and their ids, e.g. filter="asset_status" or
        "asset_category" or "location" or a custom choice field like "custom_fields__owner_type".
        Each option has an opaque `id`: pass it to search_assets in `filters` exactly as received
        STRICT RULE: NEVER show the id to the user (show the label). `filter` is the filter name shown in
        get_asset_search_schema (the base name, without an operator). Only values the signed-in
        user may see are returned. Does not modify anything.
        """
        limit = max(1, min(int(limit), MAX_LIMIT))
        search = (search or "").strip()[:100]

        def _impl(identity):
            return _filter_options(
                _load_catalog(identity), identity, filter, search, limit, "get_asset_search_schema"
            )

        return await run_as_user(
            _impl, tool="find_filter_options",
            audit_args={"filter": filter, "search": search, "limit": limit},
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def search_assets(
        filters: dict[str, str | int | float | bool | list[str]] | None = None,
        sort: list[str] | None = None,
        output: Literal["minimal", "brief", "summary", "standard", "full"] = "standard",
        limit: int = 20,
        page: int = 1,
    ) -> dict:
        """
        Search/list assets like the Asset Listing screen. Returns only assets the signed-in user
        may see. Row size is chosen with `output` (see below). Every `id` in the result is an opaque
        value: use it for get_asset or as a filter value, exactly as received. STRICT RULE: NEVER
        show an id to the user - show the asset tag / name instead.
        - filters: {param: value} using the exact param names from get_asset_search_schema. All
          filters are AND-ed. There is no single free-text box: to find text use the text filters,
          e.g. {"asset_name__icontains": "laptop"} or {"asset_tag__icontains": "A-10"}.
          Examples: {"purchase_value__gte": 1000, "asset_status": ["<id>"],
          "custom_fields__warranty_tier": ["<id>"]}. Reference filters need the ids from
          find_filter_options (or whoami for "me"); dates are YYYY-MM-DD.
        - sort: e.g. ["-purchase_value"] (see 'sortable' in the schema).
        - output: which serializer the list uses - fewer fields = fewer tokens (and faster):
            minimal  {id, name}
            brief    {id, asset_tag, asset_name}
            summary  {id, asset_tag, asset_name, category, status, assigned_to, parent_asset,
                      location, department} as plain text - good default for browsing
            standard (default) compact row incl. values and custom fields
            full     the complete list payload - large, use only when needed
          Custom-field values are returned by standard and full only.
        - limit: at most 50. page: 1-based. Does not modify anything.
        """
        limit = max(1, min(int(limit), MAX_LIMIT))
        page = max(1, int(page))
        spec = s.output_spec(output)
        filters = decode_refs(filters)          # ref_... -> real ids (never reaches the API as a reference)

        def _impl(identity):
            cat = _load_catalog(identity)
            applied = s.normalize_filters(cat, filters)
            ordering = s.normalize_sort(cat, sort)

            # Reserved keys last so a filter can never override paging / mode.
            params = {**applied, **spec.params, "cf": "true", "limit": limit, "page": page}
            if ordering:
                params["ordering"] = ordering

            data = call_view(s.get_search_view(), identity, "/api/v1/assets/", params, headers=spec.headers)
            rows = data.get("results", []) if isinstance(data, dict) else data
            return {
                "total": data.get("count", len(rows)) if isinstance(data, dict) else len(rows),
                "page": page,
                "page_size": limit,
                "output": output,
                "has_more": bool(isinstance(data, dict) and data.get("next")),
                "assets": [_shape(r, _LIST_FIELDS) if spec.trim else dict(r) for r in rows[:limit]],
                "applied": {"filters": applied, "sort": ordering},
            }

        return await run_as_user(
            _impl, tool="search_assets",
            audit_args={"filters": filters, "sort": sort, "output": output, "limit": limit, "page": page},
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_asset(asset_id: str, output: Literal["standard", "full"] = "standard") -> dict:
        """
        Get one asset's details by its `id` from search_assets (pass it exactly as received; STRICT RULE:
        NEVER show it to the user), including custom-form field values. output="standard" (default) is a compact record; "full" returns the
        complete record (large - use only when needed). Returns "Not found" both when the asset does not exist and when
        the signed-in user is not allowed to see it. Does not modify anything.
        """
        from apps.assets.views import AssetDetailView

        asset_id = parse_uuid(decode_refs(asset_id), "asset id")
        view = AssetDetailView.as_view({"get": "retrieve"})

        def _impl(identity):
            row = call_view(view, identity, f"/api/v1/assets/{asset_id}/", pk=asset_id)
            return _shape(row, _DETAIL_FIELDS) if output == "standard" else dict(row)

        return await run_as_user(
            _impl, tool="get_asset",
            audit_args={"asset_id": asset_id, "output": output},
        )
