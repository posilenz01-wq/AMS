# Permission-Based Action Button Control

## Overview
This guide shows how to hide/show action buttons based on user permissions.

## Usage

### Method 1: Using usePermissions Hook

```tsx
import usePermissions from '@/hooks/usePermissions';

const MyComponent = () => {
  const { canAdd, canEdit, canDelete } = usePermissions();

  return (
    <div>
      {canAdd('asset') && (
        <button onClick={handleCreate}>Create Asset</button>
      )}
      
      {canEdit('asset') && (
        <button onClick={handleEdit}>Edit</button>
      )}
      
      {canDelete('asset') && (
        <button onClick={handleDelete}>Delete</button>
      )}
    </div>
  );
};
```

### Method 2: Using PermissionGuard Component

```tsx
import PermissionGuard from '@/components/common/PermissionGuard';

const MyComponent = () => {
  return (
    <div>
      <PermissionGuard permission="add_asset_scr">
        <button onClick={handleCreate}>Create Asset</button>
      </PermissionGuard>
      
      <PermissionGuard permission="edit_asset_scr">
        <button onClick={handleEdit}>Edit</button>
      </PermissionGuard>
      
      <PermissionGuard permission="delete_asset_scr">
        <button onClick={handleDelete}>Delete</button>
      </PermissionGuard>
    </div>
  );
};
```

## Permission Format

Permissions follow the pattern: `{action}_{module}_scr`

### Actions:
- `add` - Create/Add permission
- `edit` - Edit/Update permission
- `delete` - Delete permission
- `view` - View/Read permission
- `execute` - Execute/Run permission

### Modules:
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
- `workflow` - Workflows
- `schedule` - Schedules
- `activity` - Activities
- `bulk_upload` - Bulk Uploads
- `depreciation` - Depreciation
- `reports` - Reports

## Examples

### Asset List Page
```tsx
import usePermissions from '@/hooks/usePermissions';

const AssetList = () => {
  const { canAdd, canEdit, canDelete } = usePermissions();

  return (
    <div>
      {canAdd('asset') && (
        <Button onClick={() => navigate('/assets/create')}>
          Add Asset
        </Button>
      )}
      
      <Table>
        {assets.map(asset => (
          <TableRow key={asset.id}>
            <TableCell>{asset.name}</TableCell>
            <TableCell>
              {canEdit('asset') && (
                <IconButton onClick={() => handleEdit(asset.id)}>
                  <EditIcon />
                </IconButton>
              )}
              {canDelete('asset') && (
                <IconButton onClick={() => handleDelete(asset.id)}>
                  <DeleteIcon />
                </IconButton>
              )}
            </TableCell>
          </TableRow>
        ))}
      </Table>
    </div>
  );
};
```

### User Management Page
```tsx
import PermissionGuard from '@/components/common/PermissionGuard';

const UserManagement = () => {
  return (
    <div>
      <PermissionGuard permission="add_user_scr">
        <Button onClick={handleInviteUser}>Invite User</Button>
      </PermissionGuard>
      
      <PermissionGuard permission="view_role_scr">
        <Button onClick={() => navigate('/role-management')}>
          Manage Roles
        </Button>
      </PermissionGuard>
    </div>
  );
};
```

## Best Practices

1. **Use canAdd/canEdit/canDelete for common actions** - More readable
2. **Use hasPermission for custom permissions** - More flexible
3. **Use PermissionGuard for JSX-heavy components** - Cleaner code
4. **Use usePermissions hook for conditional logic** - More control

## Implementation Checklist

For each screen with action buttons:

- [ ] Import usePermissions or PermissionGuard
- [ ] Identify all action buttons (Add, Edit, Delete, etc.)
- [ ] Determine the module name (asset, user, etc.)
- [ ] Wrap buttons with permission checks
- [ ] Test with different user roles
