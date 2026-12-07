# Common Table — Usage Guide

## 1. Minimum viable listing page

This is the shape every migrated listing screen follows. `DepartmentList.tsx` is
the smallest complete reference implementation in the codebase.

```tsx
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const DepartmentList = () => {
  const navigate = useNavigate();

  // URL-backed page / sort / filter state
  const {
    page, rowsPerPage, sortKey, sortDirection, filters,
    handlePageChange, handleRowsPerPageChange, handleSortChange,
    handleFilterChange, toDetail, toEdit,
  } = useCompletePaginationNavigation(navigate, '/departments');

  const [departments, setDepartments] = useState<Department[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);

  // Refetch whenever page / sort / filters change — the table does none of this itself
  useEffect(() => { loadDepartments(); }, [page, rowsPerPage, sortKey, sortDirection, filters]);

  return (
    <TanStackTableViewWithSchema
      // ---- data ----
      data={departments}
      loading={loading}
      totalCount={totalCount}

      // ---- schema ----
      entity="department"
      enableAPIConfig
      fallbackHeaders={[]}

      // ---- server-driven state ----
      page={page}
      rowsPerPage={rowsPerPage}
      rowsPerPageOptions={PAGE_SIZE_OPTIONS}
      onPageChange={handlePageChange}
      onRowsPerPageChange={handleRowsPerPageChange}
      sortKey={sortKey}
      sortDirection={sortDirection}
      onSortChange={handleSortChange}
      filterValues={filters}
      onFilterChange={handleFilterChange}

      // ---- row actions ----
      permissionModule="department"
      handleView={(id) => toDetail(String(id))}
      handleEdit={(id) => toEdit(String(id))}
      handleDelete={handleDeleteDepartment}
      confirmDelete={{
        title: 'Confirm Deletion',
        message: 'Are you sure you want to delete this department? This action cannot be undone.',
      }}
    />
  );
};
```

Note what the page does **not** do: it defines no columns, no filter widgets, no
sort icons, no column customizer, no pagination bar. All of that comes from
`entity="department"` plus the backend schema.

## 2. Adding the grid table to a new screen

### Step 1 — Confirm the entity is registered on the backend

`entity` must match a table name registered in `apps.table_config`. Currently in
use from the frontend:

```
activity              asset_disposal        checklist_template   pending_audit     supplier
activity_type         asset_status          cost_template        reverifier_audit  user
approval_task         asset_tag_template    department           rfid_reader       user_group
asset                 asset_transfer        equipment_model      role              vehicle
asset_category        audit_request         floor_plan           schedule          workflow_template
asset_condition       bulk_upload           location             site              workflow_transaction
                                            manufacturer
```

Check it responds before writing any UI:

```
GET /api/v1/table-config/{entity}/schema/
```

If it 404s, the entity is not registered — follow
`backend/apps/table_config/docs/extending.md` first. Nothing on the frontend can
work around a missing schema.

### Step 2 — Wire URL-backed list state

Use `useCompletePaginationNavigation(navigate, '<list route>')`. Do not invent
local `useState` for page/sort/filters: the shared helper is what makes state
survive a refresh and a back-navigation from a detail page, and its
`handleFilterChange` already has the overloaded signature the table expects.

### Step 3 — Fetch on state change

Your effect must depend on `page`, `rowsPerPage`, `sortKey`, `sortDirection` and
`filters`. Spread `filters` straight into the request query — the keys the table
produces are already valid backend filter parameters (see
[filters-and-columns.md](filters-and-columns.md)).

### Step 4 — Render the table

Pass `entity`, the state props, and the action handlers. Set `permissionModule`
so the actions column respects the current role.

### Step 5 — Verify

- Columns, labels and widths come from the schema, not from your file.
- The column customizer icon appears top-right, and its changes survive a reload.
- Sorting a column changes the URL and refetches.
- Typing in a text filter debounces, then updates the URL and refetches.
- A user without `edit_{module}_scr` does not see the edit icon.

## 3. Common variations

### Row selection (checkbox column)

```tsx
selectColumn={{
  headerCell: <Checkbox checked={allSelected} onChange={toggleAll} />,
  renderCell: (row) => (
    <Checkbox
      checked={selectedIds.includes(row.id)}
      onChange={() => toggleOne(row.id)}
      onClick={(e) => e.stopPropagation()}
    />
  ),
  width: 60,
}}
```

The select column is sticky to the left of the data columns and is not part of
the schema, so the column customizer can never hide it. Stop click propagation
if the table also has `onRowClick`.

### Replacing the default action buttons

```tsx
renderActions={(row) => (
  <Stack direction="row" spacing={1}>
    <Button size="small" onClick={() => approve(row.id)}>Approve</Button>
    <Button size="small" color="error" onClick={() => reject(row.id)}>Reject</Button>
  </Stack>
)}
```

`renderActions` replaces the built-in view / edit / approvals / delete icons
entirely — including their permission checks. If you use it, do your own gating
with `usePermissions`. Use `renderRowActions` instead when you want a wider
(380 px) actions column; either one is enough on its own to make the actions
column appear.

### Conditionally disabling edit per row

```tsx
isEditDisabled={(row) => row.status === 'archived'}
```

The edit icon stays visible but drops to 40 % opacity, shows a "Cannot edit"
tooltip and ignores clicks.

### Appending a column the schema does not know about

```tsx
extraColumns={[
  { id: 'health', header: 'Health', cell: ({ row }) => <HealthBadge row={row.original} /> },
]}
```

`extraColumns` are TanStack `ColumnDef`s appended after all schema columns. They
cannot be reordered, resized or hidden through the customizer.

### Reading the current grid state (for exports)

```tsx
const tableRef = useRef<TanStackTableViewWithSchemaRef>(null);

const handleExport = () => {
  const { visible_columns, column_widths, current_view } = tableRef.current!.getGridView();
  downloadReport({ visible_columns, view: current_view });
};

<TanStackTableViewWithSchema ref={tableRef} ... />
```

This is how the report screens export exactly the columns the user is currently
looking at, in the order they arranged them.

## 4. Using the plain `TableView` instead

Only for embedded tables with no backend schema. You own the columns:

```tsx
import { TableView } from '@/components/common/Table';

const headers: TableHeader<AssetRow>[] = [
  { key: 'asset_name', label: 'Asset Name', sortable: true },
  { key: 'serial_no',  label: 'Serial No' },
  {
    key: 'status',
    label: 'Status',
    type: 'select',
    filterValue: statusFilter,
    onFilterChange: (v) => setStatusFilter(v as string),
    dropdownOptions: [
      { label: 'Active', value: 'active' },
      { label: 'Inactive', value: 'inactive' },
    ],
    filterAllLabel: 'All',
    render: (row) => <StatusChip value={row.status} />,
  },
];

<TableView
  data={rows}
  headerDetails={headers}
  totalCount={total}
  page={page}
  onPageChange={setPage}
  permissionModule="asset"
  handleView={(id) => navigate(`/assets/${id}`)}
/>
```

With `TableView` you also own every filter's state and its translation into query
parameters — which is exactly the work the schema table removes.
