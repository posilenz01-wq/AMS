# Configure Granular Permissions

**User Story Reference:** [US-USM-RM-05]

**Feature Reference:** [F-USM-RM-05]

## Overview
This task involves implementing the ability for organization owners to configure granular permissions for roles, controlling exactly what actions users can perform on different entity types.

## Backend Tasks

### Database Changes
- Create `permissions` table with the following fields:
  - `id` (Primary Key)
  - `name` (String, unique)
  - `description` (Text)
  - `action` (String: 'add', 'edit', 'delete', 'view')
  - `entity_type` (String: 'asset', 'location', 'category', 'user', 'manufacturer', 'model', 'department')
  - `created_at` (Timestamp)
  - `updated_at` (Timestamp)

- Create `role_permissions` table with the following fields:
  - `id` (Primary Key)
  - `role_id` (Foreign Key to roles table)
  - `permission_id` (Foreign Key to permissions table)
  - `company_id` (Foreign Key to companies table)
  - `created_at` (Timestamp)
  - `updated_at` (Timestamp)
  - `created_by` (Foreign Key to users table)
  - `updated_by` (Foreign Key to users table)
  - Add unique constraint on (role_id, permission_id, company_id)

### API Endpoints
- Create `POST /api/companies/{company_id}/roles/{role_id}/permissions` endpoint
  - Request schema:
    ```json
    {
      "permission_ids": ["uuid", "uuid", ...]
    }
    ```
  - Response schema:
    ```json
    {
      "role_id": "uuid",
      "permissions": [
        {
          "id": "uuid",
          "name": "string",
          "description": "string",
          "action": "string",
          "entity_type": "string"
        }
      ]
    }
    ```

- Create `GET /api/companies/{company_id}/roles/{role_id}/permissions` endpoint
  - Response schema:
    ```json
    {
      "role_id": "uuid",
      "permissions": [
        {
          "id": "uuid",
          "name": "string",
          "description": "string",
          "action": "string",
          "entity_type": "string"
        }
      ]
    }
    ```

- Create `DELETE /api/companies/{company_id}/roles/{role_id}/permissions/{permission_id}` endpoint
  - Response: 204 No Content

- Create `GET /api/permissions` endpoint
  - Response schema:
    ```json
    {
      "permissions": [
        {
          "id": "uuid",
          "name": "string",
          "description": "string",
          "action": "string",
          "entity_type": "string"
        }
      ]
    }
    ```
  - Support filtering by action and entity_type

### Business Logic
- Extract company_id from the authenticated user's token
- Validate that the user has permission to manage roles for the specified company
- Implement permission checking middleware for all API endpoints
- Create seed data for all possible permission combinations (4 actions × 7 entity types = 28 permissions)
- Implement logic to check permissions before allowing any action on any entity
- Add permissions to the user's token upon authentication
- Ensure system-defined roles have appropriate default permissions

## Frontend Tasks

### UI Components
- Create Permissions tab in the Role Management interface
- Implement permission configuration UI with:
  - Matrix layout with entity types as rows and actions as columns
  - Checkboxes at each intersection
  - Select/deselect all functionality for rows and columns
  - Visual grouping by entity type
- Implement assigned permissions list with:
  - Grouped by entity type
  - Clear indication of which permissions are assigned
  - Option to remove individual permissions

### API Calls
- Implement API service methods for:
  - assignPermissionsToRole(companyId, roleId, permissionIds)
  - getRolePermissions(companyId, roleId)
  - removePermissionFromRole(companyId, roleId, permissionId)
  - getAllPermissions()

### User Flows
- Navigation to Role Management section and Permissions tab
- Permission assignment flow:
  - Display permission matrix
  - Allow selection of multiple permissions
  - Submit selections and handle success/error states
  - Show success confirmation message
- Assigned permissions view:
  - Display list of currently assigned permissions
  - Allow removal of individual permissions
  - Confirm removal with dialog
  - Prevent removal of all permissions for system roles

## Dependencies & Assumptions
- US-USM-RM-01 (Create Custom Roles) is completed
- Access token contains company_ids list
- Company-specific data filtering is already implemented
- Frontend will need to extract company_id from the authenticated user's token
- Backend will need to validate user permissions for role management
- All API endpoints will need to be modified to check permissions
- System will need to handle the case where a user has no permissions (should show appropriate message)
- Auth0 integration will need to be updated to include permissions in the token
- Frontend will need to check permissions before showing UI elements or allowing actions

## Additional Implementation Details

### Permission Checking Middleware
```javascript
// Pseudocode for permission checking middleware
function checkPermission(action, entityType) {
  return (req, res, next) => {
    const { user } = req;
    const companyId = req.params.company_id || req.query.company_id;
    
    // Check if user has the required permission for this company
    if (!user.hasPermission(companyId, action, entityType)) {
      return res.status(403).json({ error: 'Permission denied' });
    }
    
    next();
  };
}

// Usage in routes
router.post('/companies/:company_id/assets', 
  checkPermission('add', 'asset'), 
  assetController.createAsset
);
```

### Token Enhancement
```javascript
// Pseudocode for adding permissions to token
async function enhanceToken(user, token) {
  // Get all companies the user has access to
  const companies = await getUserCompanies(user.id);
  
  // For each company, get the user's roles and permissions
  const enhancedToken = {
    ...token,
    company_ids: [],
    permissions: {}
  };
  
  for (const company of companies) {
    enhancedToken.company_ids.push(company.id);
    
    // Get roles for this user in this company
    const roles = await getUserRoles(user.id, company.id);
    
    // Get permissions for these roles
    const permissions = await getRolePermissions(roles.map(r => r.id));
    
    // Add to token
    enhancedToken.permissions[company.id] = permissions.map(p => ({
      action: p.action,
      entity_type: p.entity_type
    }));
  }
  
  return enhancedToken;
}