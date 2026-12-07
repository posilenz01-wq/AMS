"""
Asset search: catalog + input handling. The AI-facing contract for "List Asset".

Source of truth is the SAME table schema the list view uses (`GET /api/v1/table-config/asset/schema/`,
built from the table_config registry + this tenant's CustomFieldDefinitions). We use it for FILTERING and
SORTING only: from it we derive a *catalog* of which filter params and sort keys exist. The grid-display
parts of the schema (visible, order, width, cell_type, column keys) are deliberately ignored.

MCP adds no behaviour of its own on top of the standard list view, except:
  * Allow-list: the AI can only send filter params / sort keys that exist in the schema, so it cannot send
    `paginate`, `limit`, `cf`, `dropdown`, `ordering`... (reserved params are set by the tool, with caps).
  * Transport encoding of values (list -> comma list, bool -> true/false) and size caps.
Validating *values* is the API's job; where the API is lenient or inconsistent that is documented in
FOLLOWUP.md and intentionally not compensated for here.

Param conventions (apps/table_config/services/runtime_filter.py, cf=true path):
  text/number/date     ?{filter_key}__{operator}=value
  boolean              ?{filter_key}=true
  fk / tree / choices  ?{filter_key}=id1,id2         (comma list, IN)
  custom fields        same rules, filter_key = custom_fields__{slug}

This module does not import Django models at import time and is unit-testable without a DB.
"""

import difflib
from dataclasses import dataclass, field
from typing import Any

from fastmcp.exceptions import ToolError

MAX_FILTERS = 20
MAX_LIST_VALUES = 50
MAX_TEXT = 200
MAX_SORT_KEYS = 3

CF_FILTER_PREFIX = "custom_fields__"

_CF_OPS_DEFAULT = ["exact", "gte", "lte"]


# ----------------------------------------------------------------------------- catalog

@dataclass
class FilterSpec:
    param: str                    # exact query-param name sent to the view
    group: str                    # schema filter_key (what find_filter_options takes)
    label: str
    kind: str                     # text | number | date | boolean | choice | reference (for the AI's benefit)
    operator: str | None = None
    custom_field: bool = False
    choices: list[dict] | None = None   # inline [{label, value}] for static choices


@dataclass
class Catalog:
    filters: dict[str, FilterSpec] = field(default_factory=dict)
    lookups: dict[str, dict] = field(default_factory=dict)    # group -> {path,label_key,value_key}
    sorts: dict[str, str] = field(default_factory=dict)       # sort_key -> label


def _safe_datasource(path: Any) -> bool:
    # Only internal, query-less API paths declared by our own schema; never AI-supplied.
    return isinstance(path, str) and path.startswith("/api/v1/") and "?" not in path and "empty-options" not in path


def build_catalog(schema: dict) -> Catalog:
    """Param names follow the runtime_filter.py conventions above."""
    cat = Catalog()
    for col in schema.get("columns", []):
        label = col.get("label") or col.get("key") or col.get("filter_key") or col.get("sort_key")
        if col.get("sort_key") and col.get("relation_type") != "o2m":
            cat.sorts[col["sort_key"]] = label

        fkey, ftype = col.get("filter_key"), col.get("filter_type")
        if not fkey or not ftype:
            continue
        cfg = col.get("filter_config") or {}
        ops = list(cfg.get("operators") or [])
        is_cf = fkey.startswith(CF_FILTER_PREFIX)

        def add(param, kind, operator=None, choices=None):
            cat.filters[param] = FilterSpec(param, fkey, label, kind, operator, is_cf, choices)

        if ftype == "boolean":
            add(fkey, "boolean")
        elif ftype in ("select", "tree", "json_select", "json_multiselect"):
            add(fkey, "reference")
            if _safe_datasource(cfg.get("api_datasource")):
                cat.lookups[fkey] = {
                    "path": cfg["api_datasource"],
                    "label_key": cfg.get("label_key") or "name",
                    "value_key": cfg.get("value_key") or "id",
                }
        elif ftype == "select_choice":
            add(fkey, "choice", choices=cfg.get("options") or [])
        elif ftype in ("text", "json_text"):
            op = ops[0] if ops else "icontains"
            add(f"{fkey}__{op}", "text", op)
        elif ftype in ("number", "json_number"):
            for op in ops or (_CF_OPS_DEFAULT if ftype == "json_number" else []):
                add(f"{fkey}__{op}", "number", op)
        elif ftype in ("date", "json_date"):
            for op in ops or (_CF_OPS_DEFAULT if ftype == "json_date" else []):
                add(f"{fkey}__{op}", "date", op)
    return cat


def describe(cat: Catalog, options_tool: str = "find_filter_options") -> dict:
    """AI-facing description of what can be filtered and sorted. `options_tool` = the tool that lists reference values."""
    groups: dict[str, dict] = {}
    for spec in cat.filters.values():
        g = groups.setdefault(spec.group, {
            "label": spec.label, "type": spec.kind, "params": [],
            **({"custom_field": True} if spec.custom_field else {}),
        })
        entry = spec.param if not spec.operator else {"param": spec.param, "operator": spec.operator}
        g["params"].append(entry)
        if spec.choices:
            g["choices"] = [c.get("label") if c.get("label") == c.get("value") else
                            {"label": c.get("label"), "value": c.get("value")} for c in spec.choices]
        if spec.group in cat.lookups:
            g["values_via"] = f'{options_tool}(filter="{spec.group}")'
    return {
        "filters": list(groups.values()),
        "sortable": [{"sort": k, "label": v} for k, v in cat.sorts.items()],
    }


# ----------------------------------------------------------------------------- input handling

def _suggest(name: str, options) -> str:
    close = difflib.get_close_matches(name, list(options), n=3, cutoff=0.5)
    return f" Did you mean: {', '.join(close)}?" if close else ""


def _encode(param: str, value: Any) -> str:
    """Transport encoding only (no semantic validation - that is the API's job)."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, dict):
        raise ToolError(f"Filter '{param}': objects are not supported; use a value or a list of values.")
    if isinstance(value, (list, tuple)):
        items = [str(i).strip() for i in value if str(i).strip()]
        if len(items) > MAX_LIST_VALUES:
            raise ToolError(f"Filter '{param}': at most {MAX_LIST_VALUES} values.")
        return ",".join(items)
    return str(value).strip()[:MAX_TEXT]


def normalize_filters(cat: Catalog, filters: dict | None, schema_tool: str = "get_asset_search_schema") -> dict[str, str]:
    out: dict[str, str] = {}
    for param, value in (filters or {}).items():
        if param not in cat.filters:
            raise ToolError(
                f"Unknown filter '{param}'.{_suggest(param, cat.filters)} "
                f"Call {schema_tool} to see the valid filters."
            )
        encoded = "" if value is None else _encode(param, value)
        if encoded:
            out[param] = encoded
    if len(out) > MAX_FILTERS:
        raise ToolError(f"Too many filters (max {MAX_FILTERS}).")
    return out


def normalize_sort(cat: Catalog, sort: str | list[str] | None, schema_tool: str = "get_asset_search_schema") -> str | None:
    if not sort:
        return None
    items = [s.strip() for s in (sort if isinstance(sort, list) else str(sort).split(",")) if s.strip()]
    if len(items) > MAX_SORT_KEYS:
        raise ToolError(f"Sort by at most {MAX_SORT_KEYS} fields.")
    for item in items:
        base = item.lstrip("-")
        if base not in cat.sorts:
            raise ToolError(f"'{base}' is not sortable.{_suggest(base, cat.sorts)} See {schema_tool} 'sortable'.")
    return ",".join(items) or None


# ----------------------------------------------------------------------------- output levels

@dataclass(frozen=True)
class OutputSpec:
    """How to make the standard list view answer with a given serializer (see AssetListCreateView.list)."""
    serializer: str                                   # serializer the view then uses (documentation + tests)
    params: dict = field(default_factory=dict)        # extra query params the view reads
    headers: dict = field(default_factory=dict)       # request headers the view reads
    trim: bool = False                                # MCP compacts the payload (only for "standard")


# The view picks its serializer from `?dropdown=true` and the `requesting-client` / `view` headers. We reuse that
# existing mechanism - MCP does not add serializers. Cheapest first.
OUTPUT_LEVELS: dict[str, OutputSpec] = {
    "minimal":  OutputSpec("AssetMobileDropdownSerializer", headers={"requesting-client": "mobile", "view": "short"}),
    "brief":    OutputSpec("AssetWebDropdownSerializer", params={"dropdown": "true"}),
    "summary":  OutputSpec("AssetMobileListSerializer", headers={"requesting-client": "mobile"}),
    "standard": OutputSpec("AssetListSerializer", trim=True),
    "full":     OutputSpec("AssetListSerializer"),
}


def output_spec(level: str) -> OutputSpec:
    spec = OUTPUT_LEVELS.get(level)
    if spec is None:
        raise ToolError(f"Unknown output '{level}'. Use one of: {', '.join(OUTPUT_LEVELS)}.")
    return spec


def get_search_view():
    """The real, unmodified AssetListCreateView (we only ever issue GET)."""
    from apps.assets.views import AssetListCreateView

    return AssetListCreateView.as_view()
