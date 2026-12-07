# Common Table — Filters, Columns and the Schema Mapping

Everything here concerns `TanStackTableViewWithSchema`. It is implemented in
`useSchemaToHeaders.ts` and `useDynamicFilterData.ts`.

## 1. The schema

`GET /api/v1/table-config/{entity}/schema/` returns a `GridSchema`:

```ts
type GridSchema = {
  name: string;
  label: string;
  pagination: boolean;
  page_size: number;
  enable_multi_filter: boolean;
  content_type: number;
  updated_at: string | null;
  columns: GridColumnSchema[];
};

type GridColumnSchema = {
  key: string;            // column id; must match TableHeader.key
  label: string;
  visible: boolean;
  order: number;
  width: number;
  cell_type: string;      // how the cell renders
  sort_key?: string;      // absent => column is not sortable
  filter_key?: string;    // absent => column is not filterable
  filter_type?: string;   // which filter widget + which URL params
  relation_type?: string; // 'fk' | 'o2o' | 'o2m' — changes the param key
  filter_config?: {
    multiple?: boolean;
    async?: boolean;
    api_datasource?: string;
    label_key?: string;
    value_key?: string;
    operators?: string[];
    options?: { label?; name?; value?; id? }[];
  };
};
```

The comment at the top of `grid.types.ts` states the contract precisely: the
schema drives **visibility, order and width only**; filter config, render
functions and sort config live in the headers derived from it.

## 2. `filter_type` → widget → URL parameter

This mapping is the part most worth understanding, because a mismatch between
the parameter the table emits and the parameter the API expects looks like "the
filter does nothing".

| `filter_type` | `header.type` | URL parameter | Value written |
|---|---|---|---|
| `text`, `json_text` | `text` | `{filter_key}__icontains`, or `{filter_key}__{operators[0]}` when operators are declared | debounced string |
| `number`, `json_number` **with** `gte` and `lte` in `operators` | `numberRange` | `{filter_key}__gte` **and** `{filter_key}__lte` | two values, set together |
| `number`, `json_number` **without** range operators | `text` | `{filter_key}__{operators[0] ?? icontains}` | debounced string |
| `date`, `json_date` | `datePicker` | `{filter_key}__gte` **and** `{filter_key}__lte` | `yyyy-MM-dd`, set together |
| `select`, `select_choice`, `dropdown`, `json_select` | `dropdown` | bare `filter_key` for FK / `json_select` / `select_choice`; otherwise `{filter_key}__{operators[0] ?? icontains}` | single value, or comma-joined for multi |
| `json_multiselect` | `dropdown` (multiple defaults to `true`) | as above | comma-joined |
| `tree` | `tree` | bare `filter_key` | comma-joined ids |
| `boolean` | `select` | bare `filter_key` | `'true'` / `'false'`, with an "All" option |

### Why some parameters drop the operator suffix

A column is treated as a relation when `relation_type` is `fk`, `o2o` or `o2m`.
Relations, `json_select` / `json_multiselect`, and `select_choice` are registered
on the backend as *in*-style filters under the bare `filter_key`, so the frontend
must not append an operator. Everything else gets `__{operator}`.

`select_choice` is the subtle one: it is a `CharField` with choices, registered
as a `CharInFilter` under the bare key. Sending `status__icontains` to a
`select_choice` column silently matches nothing.

### Multi-select values in the URL

Arrays are always serialised as a comma-separated string
(`location=3,7,12`) and split back into an array when read. An empty selection
writes `null`, which removes the parameter.

## 3. Text filter debouncing

Text and plain-number filters do not write to the URL on every keystroke:

1. Keystrokes go into `localTextValues` — immediate, so the input stays responsive.
2. `useDebounce(localTextValues, 500)` waits for a pause.
3. Only the debounced value is pushed through `onFilterChange` into the URL.

The sync back from URL to local state runs once per column on mount, and after
that only when the URL value is cleared externally (a "Clear filters" button) or
changed to a different non-empty value. That is what stops a refetch mid-typing
from wiping the box.

All other filter types (dropdown, tree, boolean, date, number range) write to
the URL immediately, since they are discrete selections.

Note that `handleFilterChange` from `useCompletePaginationNavigation` resets
`page` to 1 on every filter change, in both its single-key and batch forms. If
you write your own handler, do the same — otherwise applying a filter while on
page 7 lands the user on an empty page.

## 4. Async filter options

When a column has `filter_config.async` and `filter_config.api_datasource`,
`useDynamicFilterData` fetches its options:

- The leading `/api/v1/` is stripped from `api_datasource` before the request.
- Search text is debounced 500 ms and sent as `?search=`.
- Non-tree filters page with `?limit=25` plus `?page=N`; `onFilterScrollEnd`
  loads the next page, and `hasMore` follows `response.data.next`.
- Tree filters send `?paginate=false` and fetch everything at once — there is no
  incremental loading for a tree, because a partial tree cannot be rendered
  correctly. Tree responses are then reshaped by `transformToTreeStructure`,
  which reads `parent_category`, `parent_location` and `parent_asset`.
- Options are mapped with `label_key` (default `name`) and `value_key`
  (default `id`); the original object is spread in alongside, which is how the
  tree transformer still sees the parent fields.

Options are fetched only for **visible** columns. Hiding a column through the
customizer drops its option state; showing it again refetches.

## 5. `cell_type` → cell rendering

`useSchemaToHeaders` builds a `render` for every schema column. Before the
`cell_type` switch runs, three shape rules apply:

| Value | Rendered as |
|---|---|
| `null`, `undefined`, `''` | `-` |
| Array | each item mapped to `label` / `name` / `String(item)`, joined with `, ` |
| Object | `label`, else `name`, else `String(value)` |

Then:

| `cell_type` | Rendered as |
|---|---|
| `badge` | A MUI `Chip`. For `key === 'status'` the colour comes from a fixed palette: success → teal `completed`, `partial_success` → orange, `processing` → amber `in_progress`, `pending` → grey, `failed`/`failure`/`error` → red. Otherwise the label is looked up in `filter_config.options`. |
| `select`, `dropdown` | Label looked up in `filter_config.options` by matching `value`. |
| `number` | `toLocaleString('en-US')` |
| `date` | `new Date(value).toLocaleDateString()` |
| `datetime` | `new Date(value).toLocaleString()` |
| `boolean` | `Yes` / `No` |
| anything else | `String(value)` |

Dotted `key` values (`manufacturer.name`) are resolved with a nested-path
lookup, so a schema column can point at a related object's field.

To override any of this for one column, supply your own `render` on a
`fallbackHeaders` entry — but note that a schema column always wins over a
fallback header of the same key, because `fallbackHeaders` is only consulted
when no schema resolved at all.

## 6. Sorting

`sortable` is set to `!!column.sort_key`. If the backend declares no `sort_key`,
the column head renders as plain text with no sort affordance. `sort_key` is
what gets handed to your `onSortChange`, which is why an API that sorts on
`manufacturer__name` while the column key is `manufacturer.name` still works.
