---
name: asset-vision-search
description: How to find and read assets with the Asset Vision MCP tools (search schema, filter options, search_assets, get_asset). Use whenever the user asks to find, list, filter or look up assets in Asset Vision.
---
# Searching assets in Asset Vision

The Asset Vision tools return exactly what the signed-in user is allowed to see. Follow this order.

1. **Learn the filters.** Call `get_asset_search_schema` once per conversation. It lists every filter (exact names and
   operators) and sortable field, including this tenant's custom fields. Use only names from it.
2. **Resolve names to values.** For reference filters (status, category, location, custom choice fields) call
   `find_filter_options(filter, search)` and use the returned values. Do not guess values.
3. **Search.** `search_assets(filters, sort, output, limit, page)`. Filters are AND-ed. There is no free-text
   parameter: use text filters, for example `{"asset_name__icontains": "laptop"}`.
4. **Read one asset.** `get_asset(asset_id, output)` with a value returned by a previous call.

## Choosing `output` (cheapest that answers the question)
| output | Use for |
|---|---|
| `minimal` | just names |
| `brief` | tag + name lists |
| `summary` | tag, name, category, status, assigned to, location, department |
| `standard` (default) | the above plus serial, RFID, values and custom fields |
| `full` | everything; large, only when asked |

## Rules
- Keep `limit` small (max 50) and tell the user when more pages exist.
- Identifiers are opaque references: pass them back unchanged, never show them to the user. Refer to assets by tag and
  name.
- An empty or "not found" result may mean the asset is not visible to this user. Say that; do not retry with
  different access.
- Do not compute totals or averages from rows. Report counts only if a tool returns them.
- The tools are read-only. If the user wants to change an asset, tell them to use the Asset Vision application.
