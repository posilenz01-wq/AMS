# Use System-Defined Roles

**User Story Reference:** [US-USM-RM-07]

**Feature Reference:** [F-USM-RM-07]

## Overview
This task involves implementing system-defined roles ("Owner" and "Member") with predefined permissions that cannot be modified, ensuring basic system functionality is guaranteed.

## Backend Tasks

### Database Changes
- Update `roles` table to include:
  - `is_system_role` (Boolean, default false)
  - `role_type` (String, e.g., 'owner', 'member', 'custom')

### API Endpoints
- Modify all role-related endpoints to prevent modification of system-defined roles
- Create `GET /api/system-roles` endpoint
  - Response schema:
    ```json
    {
      "roles": [
        {
          "id": "uuid",
          "name": "string",
          "description": "string",
          "role_type": "string",
          "is_system_role": true,
          "permissions": [
            {
              "action": "string",
              "entity_type": "string"
            }
          ]
        }
      ]
    }
    ```

### Business Logic
- Create seed data for system-defined roles:
  1. "Owner" role:
     - Full permissions for all entity types
     - Access to all categories
     - Access to all locations
     - Visibility of all asset statuses
  2. "Member" role:
     - Basic view permissions for assets, locations, categories
     - Limited edit permissions
     - No delete permissions
     - No user management permissions
- Implement logic to prevent modification or deletion of system-defined roles
- Ensure system-defined roles are automatically created for each new company
- Implement logic to assign the appropriate system role when users are created:
  - Users created through admin portal get "Owner" role
  - SSO users get "Member" role by default
- Add role information to the user's token upon authentication

## Frontend Tasks

### UI Components
- Update Role Management Dashboard to:
  - Clearly distinguish system-defined roles from custom roles
  - Disable edit/delete actions for system-defined roles
  - Show tooltip explaining that system roles cannot be modified
- Implement visual indicators for system roles:
  - Special icon or badge
  - Different background color or styling
- Update Role Details view to:
  - Show read-only view of permissions for system roles
  - Disable permission editing controls for system roles
  - Show informational message explaining system roles

### API Calls
- Update API service methods to handle system roles:
  - getSystemRoles()
  - Check for isSystemRole flag in role objects

### User Flows
- Role viewing flow:
  - Display system roles with visual distinction
  - Show tooltip or info message explaining system roles
  - Disable modification actions for system roles
- User creation flow:
  - Automatically assign "Owner" role to users created through admin portal
  - Automatically assign "Member" role to SSO users
- Permission inheritance:
  - Ensure users with system roles have appropriate permissions
  - Reflect system role permissions in UI elements and actions

## Dependencies & Assumptions
- US-USM-RM-01 (Create Custom Roles) is completed
- US-USM-RM-05 (Configure Granular Permissions) is completed
- User management functionality is already implemented
- SSO integration is already implemented
- Access token contains company_ids list
- Company-specific data filtering is already implemented
- Frontend will need to extract company_id and role information from the authenticated user's token
- Backend will need to validate user permissions based on their role

## Additional Implementation Details

### System Role Seed Data
```javascript
// Pseudocode for system role seed data
const systemRoles = [
  {
    name: 'Owner',
    description: 'Full access to all system features and data',
    role_type: 'owner',
    is_system_role: true,
    permissions: [
      // All possible permission combinations
      ...generateAllPermissions()
    ]
  },
  {
    name: 'Member',
    description: 'Basic access for SSO users',
    role_type: 'member',
    is_system_role: true,
    permissions: [
      { action: 'view', entity_type: 'asset' },
      { action: 'view', entity_type: 'location' },
      { action: 'view', entity_type: 'category' },
      { action: 'view', entity_type: 'manufacturer' },
      { action: 'view', entity_type: 'model' },
      { action: 'view', entity_type: 'department' },
      { action: 'edit', entity_type: 'asset' }
      // No delete permissions
      // No user management permissions
    ]
  }
];

function generateAllPermissions() {
  const actions = ['add', 'edit', 'delete', 'view'];
  const entityTypes = ['asset', 'location', 'category', 'user', 'manufacturer', 'model', 'department'];
  
  const allPermissions = [];
  
  for (const action of actions) {
    for (const entityType of entityTypes) {
      allPermissions.push({ action, entity_type: entityType });
    }
  }
  
  return allPermissions;
}
```

### Role Assignment Logic
```javascript
// Pseudocode for role assignment during user creation
async function assignRoleToNewUser(user, company, isAdminCreated) {
  // Get the appropriate system role based on how the user was created
  const roleType = isAdminCreated ? 'owner' : 'member';
  
  // Find the system role with this type for the company
  const role = await findSystemRoleByType(company.id, roleType);
  
  // Assign the role to the user
  await assignRoleToUser(user.id, role.id, company.id);
  
  return role;
}
```

### Token Enhancement with Roles
```javascript
// Pseudocode for adding roles to token
async function enhanceTokenWithRoles(user, token) {
  // Get all companies the user has access to
  const companies = await getUserCompanies(user.id);
  
  // For each company, get the user's roles
  const enhancedToken = {
    ...token,
    company_ids: [],
    roles: {},
    permissions: {}
  };
  
  for (const company of companies) {
    enhancedToken.company_ids.push(company.id);
    
    // Get roles for this user in this company
    const roles = await getUserRoles(user.id, company.id);
    
    // Add to token
    enhancedToken.roles[company.id] = roles.map(r => ({
      id: r.id,
      name: r.name,
      is_system_role: r.is_system_role,
      role_type: r.role_type
    }));
    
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