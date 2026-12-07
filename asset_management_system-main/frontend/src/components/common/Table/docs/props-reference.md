# Common Table — Props Reference

Both components take `TableViewProps<T>` from `table.types.ts`.
`TanStackTableViewWithSchema` omits `headerDetails` from it and adds its own
props on top.

## 1. Shared props (`TableViewProps<T>`)

### Data

| Prop | Type | Default | Notes |
|---|---|---|---|
| `data` | `T[]` | required | The current page of rows. Never the full dataset. |
| `headerDetails` | `TableHeader<T>[]` | required | **`TableView` only.** Omitted from the schema table — use `fallbackHeaders`. |
| `loading` | `boolean` | `false` | Shows a translucent overlay spinner and disables every filter control. |
| `emptyMessage` | `ReactNode` | `'No records found'` | Rendered in a full-width row when `data` is empty and not loading. |
| `rowKey` | `(row, i) => React.Key` | `row.id ?? index` | Also supplies the id passed to `handleView` / `handleEdit` / `handleDelete`. |

### Layout

| Prop | Type | Default | Notes |
|---|---|---|---|
| `maxHeight` | `number \| string` | `600` / `calc(100vh - 200px)` | Scroll container height. The header row is sticky within it. |
| `minWidth` | `number \| string` | `1000` | **`TableView` only** — the schema table is always `tableLayout: fixed` at 100 % width. |
| `renderToolbar` | `ReactNode` | — | Rendered above the table. On the schema table it appears *below* the customizer/view row. |
| `title` | `string` | — | Declared in the type but **not rendered by either component**. Render your own heading. |
| `errorMessage` | `string` | — | Declared in the type but **not rendered by either component**. |

### Sorting

| Prop | Type | Notes |
|---|---|---|
| `sortKey` | `string \| null` | The currently sorted key. Compared against `header.sortKey ?? header.key`. |
| `sortDirection` | `'asc' \| 'desc'` | Default `'asc'`. |
| `onSortChange` | `(sortKey: string) => void` | Omit it and every column becomes unsortable — the sort label is only rendered when this is set. You own the asc/desc toggle. |

### Pagination

| Prop | Type | Default | Notes |
|---|---|---|---|
| `page` | `number` | `0` | Zero-based, as MUI expects. |
| `rowsPerPage` | `number` | `10` | |
| `totalCount` | `number` | `0` | Server total, not `data.length`. Getting this wrong breaks the page count. |
| `rowsPerPageOptions` | `number[]` | `PAGE_SIZE_OPTIONS` = `[5, 10, 25, 50, 100]` | |
| `onPageChange` | `(page: number) => void` | | |
| `onRowsPerPageChange` | `(rowsPerPage: number) => void` | | |
| `disablePagination` | `boolean` | `false` | Hides the pagination bar entirely. |

### Row actions

| Prop | Type | Notes |
|---|---|---|
| `onRowClick` | `(row: T) => void` | Makes the whole row clickable and switches the cursor to a pointer. |
| `handleView` | `(id) => void` | Renders the view icon, gated by `canView(permissionModule)`. |
| `handleEdit` | `(id) => void` | Renders the edit icon, gated by `canEdit(permissionModule)`. |
| `handleDelete` | `(id) => void` | Renders the delete icon, gated by `canDelete(permissionModule)`. |
| `confirmDelete` | `ConfirmDeleteDialogConfig` | When present, delete opens a confirmation dialog first. Omit it and delete fires immediately. |
| `permissionModule` | `string` | See section 4. Omit for no gating (all supplied handlers render). |

`ConfirmDeleteDialogConfig` accepts `title`, `message`, `confirmLabel`,
`cancelLabel`, `disableBackdropClose`, `disableEscapeKeyDown`.

The actions column is sticky to the right edge and is hidden entirely when no
action is both supplied and permitted.

## 2. Schema-table-only props

| Prop | Type | Default | Notes |
|---|---|---|---|
| `entity` | `string` | **required** | Backend table name. Drives every `table-config/*` request. |
| `enableAPIConfig` | `boolean` | `true` | `false` skips all schema/preference/view requests — you then depend entirely on `fallbackHeaders` and lose the view manager. |
| `fallbackHeaders` | `TableHeader<T>[]` | `[]` | Used only when no schema resolved. See the caveat in section 3. |
| `initialView` | `string` | — | Seeds the active named view. |
| `onFilterChange` | overloaded, see below | — | Required for any filtering to work. |
| `filterValues` | `Record<string, any>` | `{}` | Current filter params, keyed exactly as the backend expects them. |
| `selectColumn` | `{ headerCell?, renderCell, width? }` | — | Sticky-left selection column. `width` defaults to `60`. |
| `extraColumns` | `ColumnDef<T>[]` | `[]` | Appended after all schema columns. |
| `renderActions` | `(row, index) => ReactNode` | — | Replaces the built-in action icons **and their permission checks**. |
| `renderRowActions` | `(row) => ReactNode` | — | Widens the actions column to 380 px. |
| `isEditDisabled` | `(row) => boolean` | — | Dims and disables the edit icon for that row. |
| `handleApprovals` | `(id) => void` | — | Extra approvals icon, gated by `canEdit(permissionModule)`. |

### The `onFilterChange` signature

It is deliberately overloaded:

```ts
type OnFilterChange = {
  (key: string, value: any): void;          // single param — text, dropdown, tree, boolean
  (updates: Record<string, any>): void;     // batch — date range and number range
};
```

Range filters must set two parameters atomically, so they call the object form.
Any handler you pass must support both. `handleFilterChange` from
`useCompletePaginationNavigation` already does.

### Imperative handle

```ts
interface TanStackTableViewWithSchemaRef {
  getGridView: () => {
    visible_columns: string[];
    column_widths: Record<string, number>;
    current_view?: string;
  };
}
```

The component is wrapped in `forwardRef` and `memo`.

## 3. `TableHeader<T>`

What `TableView` consumes directly, and what `useSchemaToHeaders` produces for
the schema table.

### Identity and display

| Field | Type | Notes |
|---|---|---|
| `key` | `string` | Column id. Must match `GridColumnSchema.key` when a schema is in play. Dotted paths (`manufacturer.name`) are resolved by the schema renderer. |
| `label` | `string` | Header text; also the tooltip, since headers are ellipsised. |
| `align` | `'left' \| 'center' \| 'right'` | Default `'left'`. |
| `width` / `minWidth` | `number \| string` | On the schema table, TanStack clamps to min 80 px / max 500 px. |
| `render` | `(row, i) => ReactNode` | Custom cell. Overrides the default value lookup. |

### Sorting

| Field | Type | Notes |
|---|---|---|
| `sortable` | `boolean` | Only `false` disables it; sorting also requires `onSortChange` on the table. From the schema this is set to `!!column.sort_key`. |
| `sortKey` | `string` | Sent to `onSortChange` instead of `key`. Needed whenever the API sorts on a different field name. |

### Filtering

| Field | Type | Notes |
|---|---|---|
| `type` | `'text' \| 'select' \| 'dropdown' \| 'autocomplete' \| 'tree' \| 'datePicker' \| 'date' \| 'number' \| 'numberRange'` | Chooses the widget. A column is filterable only when it has both `type` and `onFilterChange`. |
| `filterValue` | union | Current value; shape depends on `type`. |
| `onFilterChange` | `(value) => void` | |
| `filterPlaceholder` | `string` | Defaults to `Search {label}...`. |
| `filterMultiple` | `boolean` | Multi-select for dropdown/autocomplete/tree. |
| `dropdownOptions` | `{ label, value }[]` | Static options. |
| `treeOptions` | `TreeOption[]` | `{ id, name, children?, parent_id? }`. |
| `filterAllLabel` | `string` | Adds a clear-to-empty option at the top of a `select`. |

### Async filter options

| Field | Type | Notes |
|---|---|---|
| `filterLoading` | `boolean` | Spinner in the dropdown. |
| `filterInputValue` / `onFilterInputChange` | `string` / `(v) => void` | Search box for dropdown and autocomplete. |
| `filterSearchValue` / `onFilterSearchChange` | `string` / `(v) => void` | Search box for tree. |
| `onFilterScrollEnd` | `() => void` | Infinite scroll — load the next page of options. |
| `menuWidth` / `minMenuWidth` / `maxMenuWidth` | `number \| string` | Schema columns get 320 / 260 / 360. |

### Widget behaviour by `type`

| `type` | Header icon | Interaction | `filterValue` shape |
|---|---|---|---|
| `text` | search | Inline text field, opens on click | `string` |
| `select` | filter | Inline MUI `Select` | `string \| number` |
| `dropdown` / `autocomplete` | filter | `AutoCompleteSelect`, searchable and pageable | `string` or `string[]` |
| `tree` | filter | `TreeSelect` with search | `string[]` |
| `datePicker` | calendar | Modal dialog with From/To pickers | `[string, string]` as `yyyy-MM-dd` |
| `number` | filter | Operator select + value field | `{ operator, value }` |
| `numberRange` | filter | Modal dialog with From/To fields | `[string, string]` |

`datePicker` and `numberRange` open a dialog and commit only on **Apply**;
everything else commits as the user types or selects.

`'date'` is in the union but has no dedicated branch — it falls through to the
plain text field. Use `'datePicker'` when you want the From/To dialog.

## 4. Permission gating

`permissionModule` maps to `allowed_ui_actions` on the authenticated user via
`usePermissions`:

| Handler | Permission checked |
|---|---|
| `handleView` | `view_{module}_scr` |
| `handleEdit`, `handleApprovals` | `edit_{module}_scr` |
| `handleDelete` | `delete_{module}_scr` |

Known module names: `asset`, `asset_transfer`, `asset_disposal`, `audit`,
`user`, `role`, `department`, `location`, `site`, `manufacturer`, `supplier`,
`model`, `workflow`, `schedule`, `activity`, `asset_category`, `asset_status`,
`asset_condition`.

Omitting `permissionModule` renders every handler you passed — backward
compatible, but only appropriate where the screen itself is already gated.
