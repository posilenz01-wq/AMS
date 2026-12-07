# Common Table — Troubleshooting and Known Constraints

## 1. Rendering states

`TanStackTableViewWithSchema` returns early, before any table markup, in three
cases:

| Condition | What renders |
|---|---|
| `schemaLoading` | A centred spinner in a 200 px box |
| `schemaError` | `Alert severity="error"` — "Failed to load table configuration. Please try again later." |
| No schema **and** empty `fallbackHeaders` | `Alert severity="info"` — "No table configuration available for this entity." |

Seeing the info alert on a screen you just built almost always means `entity`
does not match a registered backend table name.

## 2. Props that are accepted but ignored

`TanStackTableViewWithSchema` takes `Omit<TableViewProps<T>, 'headerDetails'>`,
so TypeScript accepts several props it never reads:

| Prop | Reality |
|---|---|
| `title` | Not rendered by either component. Render your own heading. |
| `errorMessage` | Not rendered by either component. Render your own `Alert`. |
| `minWidth` | Ignored by the schema table — layout is `fixed` at 100 % width. Honoured by `TableView`. |

The compiler will not warn you. If a prop appears to do nothing, check this
list first.

## 3. Frequently hit issues

### A filter changes the URL but the list does not change

The table only emits the parameter; it never filters. Confirm your fetch effect
depends on `filters` and that you are spreading them into the request. Then
confirm the emitted parameter key is the one the API expects — see the mapping
table in [filters-and-columns.md](filters-and-columns.md). A `select_choice`
column sent as `__icontains` is the classic case.

### The filter input closes while I type

`activeFilterKey` is deliberately lifted out of `useTableView` and owned by the
schema table, precisely so that recomputed headers do not close the open input.
If you are composing `useTableView` yourself, pass `activeFilterKey` and
`setActiveFilterKey` in from outside — leaving it internal reintroduces the bug.

Relatedly, `onFilterChange` is intentionally excluded from the `headers` memo
dependencies in `useSchemaToHeaders` (it is read through a ref). Adding it back
recomputes headers on every URL change and closes the input again. The comment
above the dependency array says so; leave it alone.

### A dropdown menu renders behind the sticky header

Already handled: the component forces `z-index: 1400` on `MuiPopover`, `MuiMenu`,
`MuiAutocomplete-popper` and `MuiPopper` inside the table. If you add a new
popup-bearing control to a cell and it clips, it needs the same treatment.

### Column widths do not persist

Dragging auto-saves after ~1 s; the drawer's width field does not until Save is
pressed. A failed PATCH is only logged to the console. See
[grid-customization.md](grid-customization.md) section 6.

### Hiding columns then reloading loses the change

Expected: visibility and order changes require the drawer's **Save** button.
Only drag-resize auto-saves.

### Dotted column keys render blank

The schema render path resolves nested paths (`manufacturer.name`). The
**fallback** path does not — it does a flat `row[key]` lookup. If you are
relying on `fallbackHeaders` for a nested field, supply an explicit `render`.

### Numbers show unexpected grouping

Both tables run finite numbers through `toLocaleString('en-US')`. Any value that
must not be grouped — an asset tag, a serial, a year — should either come back
from the API as a string or get an explicit `render`.

### Empty cells show `-`

By design, for `null`, `undefined` and `''`. Supply a `render` if a column needs
something else.

### Pagination shows the wrong number of pages

`totalCount` must be the server-side total, not `data.length`. The table is in
`manualPagination` mode and cannot infer it.

### Sorting does nothing

Two independent requirements: the table needs `onSortChange`, and the column
needs a `sort_key` in the schema (or `sortable !== false` on a hand-written
header). Missing either renders a plain, non-clickable header.

## 4. Performance notes

- The component is wrapped in `memo`. Passing inline object or arrow props
  (`filterValues={{ ...filters }}`, a fresh `confirmDelete` object each render)
  defeats it. Memoise anything non-primitive you pass down.
- Async filter options are fetched per visible column on mount. A schema with
  many async dropdowns means many parallel requests on first paint; hiding
  unused columns by default in the backend config is the lever for that.
- Schema, preferences and views are cached for 300 s by RTK Query, so navigating
  between listing screens is cheap after the first visit.

## 5. When changing this component

It is shared by roughly 30 listing screens. Before changing shared behaviour:

- `grep -rl "TanStackTableViewWithSchema" src` to see the blast radius.
- Prefer adding an opt-in prop over changing a default.
- Check both paths — with a schema and with `fallbackHeaders` — since they build
  columns and render cells through separate code.
- Verify against at least one screen with async tree filters (Location) and one
  with a select column (any bulk-selection screen); those exercise the parts most
  likely to break.
