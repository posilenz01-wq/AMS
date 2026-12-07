# Common Table UI Component — Documentation Index

Developer documentation for `src/components/common/Table` — the shared listing
table used across the Asset Management System frontend.

Ticket: [VAMSG-1106](https://voyagecontrol.atlassian.net/browse/VAMSG-1106)
(component itself: [VAMSG-1010](https://voyagecontrol.atlassian.net/browse/VAMSG-1010)).

| Document | What it covers |
|---|---|
| [overview.md](overview.md) | Architecture, the two components, data flow, when to use which |
| [usage-guide.md](usage-guide.md) | Step-by-step — put the grid table on a new listing page |
| [props-reference.md](props-reference.md) | Every prop on both components, plus `TableHeader<T>` |
| [filters-and-columns.md](filters-and-columns.md) | Schema → header mapping, filter types, URL params, async options |
| [grid-customization.md](grid-customization.md) | Column visibility/order/width, saved views, preference APIs |
| [troubleshooting.md](troubleshooting.md) | Known constraints, gotchas, and how to debug them |

Backend counterpart (schema, registry, preference storage) is documented in
`backend/apps/table_config/docs/`. Read
[`overview.md`](../../../../../../backend/apps/table_config/docs/overview.md)
there before adding a brand-new entity table.

---

### Quick orientation

```
src/components/common/Table/
├── index.ts                        # Public exports — import from here
├── TableView.tsx                   # Presentational MUI table (headers supplied by caller)
├── TanStackTableViewWithSchema.tsx # The "grid" table — schema-driven, resizable, customizable
├── table.types.ts                  # TableHeader<T>, TableViewProps<T>, ConfirmDeleteDialog types
├── grid.types.ts                   # GridSchema, GridColumnSchema, GridColumnState
├── hooks.tsx                       # useTableView — header cell, sort label, inline filter controls
├── useSchemaToHeaders.ts           # GridSchema -> TableHeader<T>[] (filters + cell renderers)
├── useGridCustomizationWithAPI.ts  # Schema + preferences + views, merged into column state
├── useDynamicFilterData.ts         # Async dropdown/tree filter options (search + paging)
├── ColumnCustomizer.tsx            # Right-hand drawer: show/hide, reorder, width, reset, save
├── ViewManager.tsx                 # Named-view picker, create (clone), delete
└── ConfirmDeleteDialog.tsx         # Delete confirmation used by both tables
```

Related files outside this folder:

| File | Role |
|---|---|
| `src/store/api/tableConfigApi.ts` | RTK Query slice for all `table-config/*` endpoints |
| `src/hooks/usePermissions.ts` | Backs the `permissionModule` action gating |
| `src/utils/autoPaginationNavigation.ts` | `useCompletePaginationNavigation` — URL-backed page/sort/filter state |
