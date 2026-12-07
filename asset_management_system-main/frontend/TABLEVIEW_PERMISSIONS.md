# TableView Permission-Based Actions

> Part of the common table documentation set. Full developer docs for the
> shared table live in [`src/components/common/Table/docs/`](src/components/common/Table/docs/README.md).
> This page covers permission gating only; it applies to both `TableView`
> and `TanStackTableViewWithSchema`.

## Usage

Simply add the `permissionModule` prop to your TableView component:

```tsx
import TableView from '@/components/common/Table/TableView';

const AssetList = () => {
  return (
    <TableView
      data={assets}
      headerDetails={columns}
      handleView={handleView}
      handleEdit={handleEdit}
      handleDelete={handleDelete}
      permissionModule="asset"  // Add this line
      // ... other props
    />
  );
};
```

## Module Names

Use these module names for different screens:

- `asset` - Assets
- `asset_transfer` - Asset Transfers
- `asset_disposal` - Asset Disposals
- `audit` - Audits
- `user` - Users
- `role` - Roles
- `department` - Departments
- `location` - Locations
- `site` - Sites
- `manufacturer` - Manufacturers
- `supplier` - Suppliers
- `model` - Models
- `workflow` - Workflows
- `schedule` - Schedules
- `activity` - Activities
- `asset_category` - Asset Categories
- `asset_status` - Asset Statuses
- `asset_condition` - Asset Conditions

## How It Works

The TableView will automatically:
1. Check if user has `view_{module}_scr` permission → Show/Hide View button
2. Check if user has `edit_{module}_scr` permission → Show/Hide Edit button
3. Check if user has `delete_{module}_scr` permission → Show/Hide Delete button

If no buttons are visible, the Actions column is hidden entirely.

## Examples

### Asset List
```tsx
<TableView
  permissionModule="asset"
  handleView={(id) => navigate(`/assets/${id}`)}
  handleEdit={(id) => navigate(`/assets/${id}/edit`)}
  handleDelete={handleDelete}
/>
```

### User List
```tsx
<TableView
  permissionModule="user"
  handleView={(id) => navigate(`/users/${id}`)}
  handleEdit={(id) => navigate(`/users/${id}/edit`)}
  handleDelete={handleDelete}
/>
```

### Department List
```tsx
<TableView
  permissionModule="department"
  handleView={(id) => navigate(`/departments/${id}`)}
  handleEdit={(id) => navigate(`/departments/${id}/edit`)}
  handleDelete={handleDelete}
/>
```

## Without Permission Module

If you don't provide `permissionModule`, all action buttons will be shown (backward compatible):

```tsx
<TableView
  handleView={handleView}
  handleEdit={handleEdit}
  handleDelete={handleDelete}
  // No permissionModule - all buttons shown
/>
```
