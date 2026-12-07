# Common Table — Grid Customization and Saved Views

Implemented in `useGridCustomizationWithAPI.ts`, `ColumnCustomizer.tsx`,
`ViewManager.tsx` and `src/store/api/tableConfigApi.ts`. Applies to
`TanStackTableViewWithSchema` only.

## 1. What the user can change

| Control | Where | Persisted |
|---|---|---|
| Show / hide a column | Column Customizer drawer, checkbox | On **Save** |
| Reorder a column | Column Customizer drawer, up/down arrows | On **Save** |
| Column width | Drag the divider in the column header | **Automatically**, ~1 s after the drag ends |
| Active named view | View Manager dropdown | Client-side only (see section 4) |

The asymmetry there is deliberate but easy to trip over: **resizing by dragging
auto-saves, everything else in the drawer waits for the Save button.** A user
who hides three columns and navigates away without saving loses the change.

Width is only adjustable by dragging. `ColumnCustomizer` declares an
`onWidthChange` prop and the table passes `setWidth` into it, but the drawer
never renders a width control — the prop is currently dead. Wiring a numeric
width field into the drawer would be a small change if the need comes up.

## 2. The three merge layers

```
GridSchema.columns              backend defaults (visible, order, width, label)
        │
        ├── sorted by `order`, mapped to GridColumnState[]
        ▼
ColumnPreferences               per-user, per-view delta
        │                       { [key]: { visible?, order?, width? } }
        ├── applied per key, then re-sorted by `order`
        ▼
local component state           unsaved drawer edits
```

`useGridCustomizationWithAPI` returns the merged `columns` array. The schema
table then:

- builds TanStack column defs from `columns.filter(c => c.visible)`, in order;
- passes the same visibility map into `useSchemaToHeaders` as
  `visibilityOverrides`, so hidden columns also stop fetching their async filter
  options.

Reordering re-numbers `order` as `(index + 1) * 10`, leaving gaps so a later
single-column insert does not have to renumber everything.

## 3. Preference API

All via the `tableConfigApi` RTK Query slice (`keepUnusedDataFor: 300`).

| Hook | Request |
|---|---|
| `useGetTableSchemaQuery({ entity, view })` | `GET table-config/{entity}/schema/?view=` |
| `useGetColumnPreferencesQuery({ entity, view })` | `GET table-config/{entity}/preferences/?view=` |
| `useUpdateColumnPreferencesMutation()` | `PATCH table-config/{entity}/preferences/?view=` |
| `useResetColumnPreferencesMutation()` | `DELETE table-config/{entity}/preferences/?view=` |
| `useGetViewsQuery(entity)` | `GET table-config/{entity}/views/` |
| `useCloneViewMutation()` | `POST table-config/{entity}/views/clone/` |
| `useDeleteViewMutation()` | `DELETE table-config/{entity}/views/{viewName}/` |

The PATCH body is the full `ColumnPreferences` map for every column, not a
partial delta:

```json
{
  "asset_name":        { "visible": true,  "order": 10, "width": 240 },
  "manufacturer.name": { "visible": false, "order": 20, "width": 160 }
}
```

Cache tags are keyed `{entity}-{view}`, so saving preferences for one view does
not invalidate another.

Full request/response detail lives in
`backend/apps/table_config/docs/api-reference.md`.

## 4. Named views

A view is a named preference set over the same schema — "My open transfers"
versus "Finance columns" — not a different query.

- The View Manager only renders when `enableAPIConfig` is `true` **and** a schema
  actually came back from the API (`hasAPISchema`).
- Creating a view **clones** the current one: `POST views/clone/` with
  `source_view` defaulting to `'default'` and `target_view` set to the new name.
  The new view becomes active immediately.
- Deleting the active view falls back to the default view.
- `switchView` changes local state only; it re-keys the schema and preference
  queries, which refetch. There is no "remember my last view" persistence — pass
  `initialView` if a screen needs to open on a specific one.
- The manage-views dialog excludes `default`, so the default view cannot be
  deleted.

## 5. Save, reset, and what each one means

| Action | Effect |
|---|---|
| Drawer **Save** (`savePreferencesToAPI`) | PATCHes all current columns. Toast: "Column preferences saved successfully". |
| Drawer **Reset** (`resetToSchema`) | Local only — reverts to schema defaults without touching the server. Reloading brings the saved preferences back. |
| Drawer **Reset to default** (`resetPreferencesToAPI`) | DELETEs the stored preferences for this entity + view, then reverts local state. Toast: "Column preferences reset to default". Only offered when `hasAPISchema`. |

`resetToSchema` and `resetPreferencesToAPI` sound the same and do very different
things. If a user reports "reset did not stick", they used the local one.

## 6. Column resize

Resizing runs through TanStack with `columnResizeMode: 'onChange'`, so widths
update live during the drag. Each change calls `setWidth` and schedules the
debounced save; the timer restarts on every change, so one PATCH goes out about
a second after the user lets go.

Constraints enforced per column: `minSize: 80`, `maxSize: 500`. The header sets
`tableLayout: fixed` and drops CSS transitions while
`columnSizingInfo.isResizingColumn` is true, which is what keeps the drag from
lagging.

A failed auto-save is logged to the console and otherwise swallowed — the user
sees no error. If widths mysteriously fail to persist, check the network tab for
a rejected PATCH.

## 7. Reading grid state from the page

```tsx
const { visible_columns, column_widths, current_view } = tableRef.current.getGridView();
```

Report exports use this so the generated file contains the columns the user is
actually looking at. It reflects **current local state**, including unsaved
drawer edits.
