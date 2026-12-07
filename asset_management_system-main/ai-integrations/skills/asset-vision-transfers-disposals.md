---
name: asset-vision-transfers-disposals
description: How to find and read asset transfer and disposal requests with the Asset Vision MCP tools (search_transfers, get_transfer, search_disposals, get_disposal). Use whenever the user asks about asset moves, relocations, custodian changes, disposals, write-offs or sales in Asset Vision.
---
# Transfers and disposals in Asset Vision

Transfers and disposals work the same way, with one set of four tools each. The tools return exactly what the
signed-in user is allowed to see.

| Step | Transfer | Disposal |
|---|---|---|
| 1. Learn the filters | `get_transfer_search_schema` | `get_disposal_search_schema` |
| 2. Resolve names to values | `find_transfer_filter_options` | `find_disposal_filter_options` |
| 3. List | `search_transfers` | `search_disposals` |
| 4. Read one request | `get_transfer` | `get_disposal` |

1. **Learn the filters** once per conversation. Use only the exact names it returns. Asset columns are prefixed
   (for example `asset__asset_tag__icontains`) and request columns carry the request prefix (for example
   `transfer_request__status`).
2. **Resolve names to values** with `find_*_filter_options(filter, search)` for reference filters (location, status,
   category, custom choice fields). Do not guess values.
3. **List** with `search_*(filters, sort, output, limit, page)`. Filters are AND-ed; there is no free-text parameter.
4. **Read one request** with `get_transfer(request_id)` / `get_disposal(request_id)`. Pass the `transfer_id` /
   `disposal_id` from a search row as the `request_id` argument.

## One row per asset
A request can contain several assets. Search returns one row per asset, and rows of the same request share the same
`transfer_id` / `disposal_id`. Do not count rows as requests: count distinct ids, or use `get_*` to see a whole
request. `total` in the result counts rows (assets), not requests.

## Choosing `output`
| output | Use for |
|---|---|
| `summary` | browsing: request id, asset tag and name, status, and the main location (transfer) or disposal date and sold value (disposal) |
| `standard` (default) | all request fields: reason, cost, custodian, department, dates, who created it |
| `full` | everything; large, only when asked |

`get_*` accepts `standard` or `full`.

## Rules
- Keep `limit` small (max 50) and tell the user when more pages exist.
- Identifiers are opaque references: pass them back unchanged, never show them to the user. Refer to assets by tag and
  name.
- "Not found" can mean the request is not visible to this user. Say that; do not retry with different access.
- Do not compute totals, gain or loss from rows. Quote sold value and calculated depreciation value as returned.
- The tools are read-only. Creating, approving or cancelling a transfer or disposal is done in the Asset Vision
  application, and whether to dispose of an asset is a decision for a person.
