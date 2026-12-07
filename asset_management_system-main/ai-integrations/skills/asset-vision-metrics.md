---
name: asset-vision-metrics
description: How to get counts, totals and breakdowns (assets by location, purchase value by category, transfers by month, disposals by status) with the Asset Vision MCP tools get_metric_schema and query_metric. Use whenever the user asks "how many", "how much", "by location/category/status/month", trends or top-N in Asset Vision, instead of listing rows and counting them.
---
# Metrics in Asset Vision

`query_metric` computes one live figure the way a dashboard chart does: a metric (count or a sum) broken down by one
dimension, optionally per day, week, month or year. Nothing is saved. It returns only what the signed-in user may see.

| Step | Tool |
|---|---|
| 1. Learn what can be measured | `get_metric_schema` |
| 2. Learn filter names and values | `get_metric_schema(source=...)`, then `find_metric_filter_options` |
| 3. Compute | `query_metric` |

1. **Learn what can be measured** once per conversation. It lists each source (asset, transfer, disposal, audit,
   workflow, activity) with its metrics, group-bys (including this company's custom fields, named `cf_<slug>`),
   whether date grouping works for it, and whether it takes filters. Use only the exact ids it returns. Not every metric and
   group-by pair is valid for every source; the API rejects invalid ones, so adjust and retry instead of guessing.
2. **Learn filter names and values** when you filter (see Filters below). Resolve references (a location, status or
   category) with `find_metric_filter_options` and pass the option ids back unchanged.
3. **Compute** with `query_metric(source, metric, group_by, filters, date_grouping, sort, top_n)`.

## Filters
`filters` is `{param: value}` in the same style as the search tools (operators such as `__icontains` / `__gte`,
dates as YYYY-MM-DD, text and custom-field filters all work), but the names come from `get_metric_schema(source=...)`
(`filter_catalog`), not from the search tools' schemas. For transfer and disposal the filters describe the REQUEST
(for example `status`, `to_location`, `created_at`), which is what is counted; the names the search tools use
(`transfer_request__status`, `asset__asset_tag`, ...) do not apply here. Asset-line filters are `details__...`, and a
request is counted when any of its assets matches. Get reference ids from `find_metric_filter_options(source, filter)`.
Filters are AND-ed. A source whose overview says `filters: false` (audit, workflow, activity) takes none: leave
`filters` empty and say the figure is not filtered. A filter the API rejects (for example a bad date or custom-field
value) is an error, not an unfiltered result: fix the value and retry.

## Reading the result
`labels` and `datasets[0].data` line up one to one. `meta.total` is how many groups there were; `meta.truncated` is true
when `top_n` cut the list. Say so when it is true.

## Choosing the right tool
- A number, a breakdown, a trend or a top-N: `query_metric`.
- The records themselves: `search_assets`, `search_transfers`, `search_disposals`. Do not count rows to produce a
  total.

## Rules
- Quote figures exactly as returned. Never add, average, round or compute percentages yourself.
- Name the scope with every figure (source, filters, period) and say the figures reflect the user's access.
- Identifiers are opaque references: pass them back unchanged, never show them to the user. Show labels.
- The tools are read-only.
