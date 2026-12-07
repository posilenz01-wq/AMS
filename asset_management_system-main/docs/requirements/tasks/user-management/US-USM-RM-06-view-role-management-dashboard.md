# View Role Management Dashboard

**User Story Reference:** [US-USM-RM-06]

**Feature Reference:** [F-USM-RM-06]

## Overview
This task involves implementing a comprehensive role management dashboard that allows organization owners to view and manage all roles in their organization, including filtering, searching, and seeing the number of users assigned to each role.

## Backend Tasks

### API Endpoints
- Enhance `GET /api/companies/{company_id}/roles` endpoint
  - Add user count to each role in the response
  - Add filtering and search capabilities
  - Response schema:
    ```json
    {
      "roles": [
        {
          "id": "uuid",
          "name": "string",
          "description": "string",
          "company_id": "uuid",
          "is_system_role": false,
          "user_count": "number",
          "created_at": "timestamp",
          "updated_at": "timestamp"
        }
      ],
      "total": "number",
      "page": "number",
      "limit": "number"
    }
    ```

- Create `GET /api/companies/{company_id}/roles/{role_id}/users` endpoint
  - Response schema:
    ```json
    {
      "role_id": "uuid",
      "users": [
        {
          "id": "uuid",
          "name": "string",
          "email": "string",
          "created_at": "timestamp"
        }
      ],
      "total": "number",
      "page": "number",
      "limit": "number"
    }
    ```

### Business Logic
- Extract company_id from the authenticated user's token
- Validate that the user has permission to view roles for the specified company
- Implement efficient query to count users per role
- Implement search and filtering logic for roles
- Ensure system-defined roles are clearly distinguished

## Frontend Tasks

### UI Components
- Create Role Management Dashboard page with:
  - Header with title and "Create Role" button
  - Search bar for filtering roles
  - Filter dropdown for role types (system/custom)
  - Sortable table/list of roles with columns:
    - Role Name
    - Description
    - Type (System/Custom)
    - Number of Users
    - Actions (Edit, Delete, View Users)
  - Pagination controls
- Implement Role Details modal/page with:
  - Role information (name, description, type)
  - Tabs for different role settings:
    - Category Access
    - Location Access
    - Status Visibility
    - Permissions
  - List of users assigned to the role with pagination

### API Calls
- Implement API service methods for:
  - getRoles(companyId, page, limit, filters, search)
  - getRoleUsers(companyId, roleId, page, limit)

### User Flows
- Dashboard navigation:
  - Access role management dashboard from admin portal
  - View list of all roles with key information
  - Search and filter roles
- Role management:
  - Create new role (navigate to role creation form)
  - Edit existing role (navigate to role edit form)
  - Delete role (with confirmation dialog)
  - View role details (navigate to role details page)
- User assignment view:
  - View users assigned to a specific role
  - Navigate to user management to assign/remove users from roles

## Dependencies & Assumptions
- US-USM-RM-01 (Create Custom Roles) is completed
- User management functionality is already implemented
- Access token contains company_ids list
- Company-specific data filtering is already implemented
- Frontend will need to extract company_id from the authenticated user's token
- Backend will need to validate user permissions for role management
- System will need to handle the case where there are no roles (should show appropriate message)
- System will need to handle the case where there are no users assigned to a role (should show appropriate message)

## Additional Implementation Details

### Dashboard Layout
The dashboard should be designed with a clean, modern interface that makes it easy to scan and manage roles. The layout should include:

1. Top section:
   - Page title "Role Management"
   - "Create Role" button (primary action)
   - Search and filter controls

2. Main section:
   - Table/list of roles with the following columns:
     - Role Name (sortable)
     - Description
     - Type (System/Custom) with visual indicator
     - Number of Users (sortable)
     - Actions (Edit, Delete, View Users)
   - Pagination controls at the bottom

3. Role details view (accessed by clicking on a role):
   - Role information at the top
   - Tabbed interface for different role settings
   - List of assigned users with pagination

### Search and Filter Implementation
```javascript
// Pseudocode for role search and filter in frontend
function searchAndFilterRoles(search, filters, page, limit) {
  const queryParams = new URLSearchParams();
  
  if (search) {
    queryParams.append('search', search);
  }
  
  if (filters.roleType) {
    queryParams.append('role_type', filters.roleType);
  }
  
  queryParams.append('page', page.toString());
  queryParams.append('limit', limit.toString());
  
  return api.get(`/companies/${companyId}/roles?${queryParams.toString()}`);
}