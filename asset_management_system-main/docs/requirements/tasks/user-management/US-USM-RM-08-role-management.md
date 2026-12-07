# Role Management

**User Story Reference:** [US-USM-RM-08]

**Feature Reference:** [F-USM-RM-08]

## Overview
This task involves implementing a complete Role Management system for the frontend, including the ability to create, update, list, and delete roles with associated permissions, categories, locations, and statuses.

## Frontend Tasks

### UI Components

#### Role List Component
- Implement Role List component with:
  - Role name and description
  - Permissions column (clickable to navigate to "Add permission" page)
  - Edit and Delete buttons
  - Pagination controls
  - Search and filter functionality

#### Role Form Component
- Implement Role Creation/Edit form with the following fields:
  - Role Name (text input with validation)
  - Role Description (textarea)
  - Permissions (multi-select dropdown)
  - Categories (multi-select dropdown)
  - Locations (multi-select dropdown)
  - Statuses (multi-select dropdown)
  - Submit and Cancel buttons

### API Calls
- Implement API service methods for:
  - `getRoles(companyId)`: GET /users/roles/companies/{company_id}/manage-roles/
  - `getRole(companyId, roleId)`: GET /users/roles/companies/{company_id}/manage-roles/{role_id}
  - `createRole(companyId, roleData)`: POST /users/roles/companies/{company_id}/manage-roles/
  - `updateRole(companyId, roleId, roleData)`: PUT /users/roles/companies/{company_id}/manage-roles/{role_id}
  - `deleteRole(companyId, roleId)`: DELETE /users/roles/companies/{company_id}/manage-roles/{role_id}
  - `getPermissions()`: GET /users/roles/permissions/
  - `getCategories()`: GET /assets/asset-categories/
  - `getLocations()`: GET /assets/locations/
  - `getStatuses()`: GET /assets/addon/asset-statuses/

### Data Models
- Role model:
  ```typescript
  interface Role {
    id: string;
    name: string;
    description: string;
    permission_ids: string[];
    category_ids: string[];
    location_ids: string[];
    status_ids: string[];
  }
  ```

- Create/Update Role Request model:
  ```typescript
  interface RoleRequest {
    name: string;
    description: string;
    permission_ids: string[];
    category_ids: string[];
    location_ids: string[];
    status_ids: string[];
  }
  ```

### User Flows

#### Role Listing Flow
- Display roles in a table/list
- Support pagination, filtering, and sorting
- Show visual indicators for system roles
- Make permission column values clickable to navigate to "Add permission" page
- Provide Edit and Delete buttons for each role

#### Role Creation Flow
- Navigate to Role Creation form
- Fill out role details (name, description)
- Select permissions from multi-select dropdown
- Select categories from multi-select dropdown
- Select locations from multi-select dropdown
- Select statuses from multi-select dropdown
- Validate inputs (required fields, name uniqueness)
- Submit form and handle success/error states
- Show success confirmation message

#### Role Editing Flow
- Navigate to Role Edit form
- Pre-fill form with existing role data
- Update role details and selections
- Validate inputs
- Submit form and handle success/error states
- Show success confirmation message

#### Role Deletion Flow
- Show confirmation dialog
- Handle success/error states
- Prevent deletion of system roles

## Implementation Details

### Role List Page
- Replace existing `RoleManagement.tsx` component
- Fetch roles using the GET /users/roles/companies/{company_id}/manage-roles/ API
- Display roles in a table with columns for name, description, permissions, etc.
- Make the permission column value clickable to navigate to "Add permission" page
- Implement pagination, search, and filtering

### Role Creation Page
- Replace existing `CreateRole.tsx` component
- Create a form with fields for name, description, and multi-select dropdowns for permissions, categories, locations, and statuses
- Fetch options for dropdowns from respective APIs
- Implement form validation
- Submit form data to create role API

### Role Edit Page
- Replace existing `EditRole.tsx` component
- Fetch role data and populate form fields
- Fetch options for dropdowns from respective APIs
- Implement form validation
- Submit form data to update role API

### Role Form Component
- Replace existing `RoleForm.tsx` component
- Implement form with fields for name, description, and multi-select dropdowns
- Handle form submission and validation

## Dependencies & Assumptions
- Company context is already implemented
- Authentication and authorization are already implemented
- The following APIs are available and functional:
  - GET /users/roles/companies/{company_id}/manage-roles/
  - GET /assets/asset-categories/
  - GET /assets/locations/
  - GET /users/roles/permissions/
  - GET /assets/addon/asset-statuses/