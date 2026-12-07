# Common Table — Architecture Overview

## 1. Purpose

Before this component every listing screen shipped its own table markup, so
sorting, filtering, pagination and the actions column looked and behaved
differently on every page. The common table exists so that a listing screen
declares *what* it lists and the shared component decides *how* it looks and
behaves.

## 2. The two components

`index.ts` exports two tables. They share a props type but solve different
problems — pick deliberately.

| | `TableView<T>` | `TanStackTableViewWithSchema<T>` |
|---|---|---|
| Column definitions | You pass `headerDetails` | Fetched from the backend schema |
| Column show/hide, reorder, resize | No | Yes (`ColumnCustomizer` drawer) |
| Saved named views | No | Yes (`ViewManager`) |
| Per-user persisted preferences | No | Yes (`table-config` preference API) |
| Table layout | `auto`, honours `minWidth` | `fixed`, always 100% width |
| Default `maxHeight` | `600` | `calc(100vh - 200px)` |
| Underlying engine | MUI `<Table>` only | `@tanstack/react-table` + MUI |
| Extra column slots | No | `selectColumn`, `extraColumns`, `renderActions` |

**Use `TanStackTableViewWithSchema` for any main listing screen.** This is what
VAMSG-1096 … VAMSG-1105 rolled out across assets, transfers, disposals, audits,
users, RFID, master data, workflow and schedule management. It is the component
people mean when they say "the grid table".

**Use `TableView` only for small embedded tables** — a table inside a dialog, a
detail-page sub-list, a preview — where a backend schema does not exist and
column customization would be noise.

Both are generic over the row type `T` and both are *fully server-driven*:
`manualPagination` and `manualSorting` are on, so the table never sorts,
filters or paginates in the browser. The page owns data fetching.

## 3. Data flow (grid table)

```
                    ┌──────────────────────────────────────────┐
   entity="asset"   │ useGridCustomizationWithAPI              │
   ────────────────►│  GET table-config/{entity}/schema/       │──► GridSchema
                    │  GET table-config/{entity}/preferences/  │──► ColumnPreferences
                    │  GET table-config/{entity}/views/        │──► ViewInfo[]
                    │  merge ──────────────────────────────────│──► GridColumnState[]
                    └──────────────────────────────────────────┘
                                     │
                                     ▼
                    ┌──────────────────────────────────────────┐
   filterValues     │ useSchemaToHeaders                       │
   onFilterChange   │  filter_type  -> header.type + URL param │──► TableHeader<T>[]
   ────────────────►│  cell_type    -> header.render           │
                    │  async filter -> useDynamicFilterData    │
                    └──────────────────────────────────────────┘
                                     │
                                     ▼
                    ┌──────────────────────────────────────────┐
                    │ useTableView                             │
                    │  sort label, filter icon, inline control │──► makeHeader(column)
                    │  date / number-range dialogs             │
                    └──────────────────────────────────────────┘
                                     │
                                     ▼
                    ┌──────────────────────────────────────────┐
   data, page,      │ useReactTable (manual pagination/sorting)│──► rendered MUI table
   totalCount  ────►│  column resizing, sizing state           │
                    └──────────────────────────────────────────┘
```

Three layers decide what a column looks like, in this order:

1. **Backend schema** (`GridSchema.columns`) — the default label, order, width,
   visibility, cell type, sort key and filter configuration.
2. **User preferences** (`ColumnPreferences`) — a per-user, per-view delta over
   the schema covering `visible`, `order` and `width` only.
3. **Local UI state** — unsaved changes the user is making right now in the
   Column Customizer drawer.

Everything else — how a cell renders, which filter widget appears, how a filter
maps to a query parameter — is derived from the schema and is *not* user
editable.

## 4. Where filter and pagination state lives

The table is a controlled component. It holds no filter, page or sort state of
its own; it renders what you pass and calls back when the user acts.

Listing pages get that state from `useCompletePaginationNavigation`
(`src/utils/autoPaginationNavigation.ts`), which keeps page, rows-per-page,
sort key/direction and every filter in the URL. That is what makes a listing
screen survive a browser refresh and a back-navigation from a detail page.

The one exception is text and plain-number filters: `useSchemaToHeaders` keeps
the keystrokes in local state and only writes to the URL after a 500 ms debounce,
so typing does not push a history entry per character.

## 5. Startup cost

`useGetTableSchemaQuery`, `useGetColumnPreferencesQuery` and `useGetViewsQuery`
all fire on mount, keyed by `entity` + `view`. The RTK Query slice sets
`keepUnusedDataFor: 300`, so re-entering a listing screen within five minutes
serves the schema from cache instead of re-fetching. While the schema request is
in flight the component renders a centred spinner instead of the table.
