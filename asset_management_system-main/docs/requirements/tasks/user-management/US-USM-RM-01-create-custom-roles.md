# Create Custom Roles

**User Story Reference:** [US-USM-RM-01]

**Feature Reference:** [F-USM-RM-01]

## Overview
This task involves implementing the ability for organization owners to create custom roles with specific names and descriptions to organize users based on their responsibilities.

## Backend Tasks

### Database Changes
- Create `roles` table with the following fields:
  - `id` (Primary Key)
  - `name` (String, unique per company)
  - `description` (Text)
  - `company_id` (Foreign Key to companies table)
  - `is_system_role` (Boolean, default false)
  - `created_at` (Timestamp)
  - `updated_at` (Timestamp)
  - `created_by` (Foreign Key to users table)
  - `updated_by` (Foreign Key to users table)

### API Endpoints
- Create `POST /api/companies/{company_id}/roles` endpoint
  - Request schema:
    ```json
    {
      "name": "string",
      "description": "string"
    }
    ```
  - Response schema:
    ```json
    {
      "id": "uuid",
      "name": "string",
      "description": "string",
      "company_id": "uuid",
      "is_system_role": false,
      "created_at": "timestamp",
      "updated_at": "timestamp"
    }
    ```
  - Validation: Ensure role name is unique within the company

- Create `GET /api/companies/{company_id}/roles` endpoint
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
          "created_at": "timestamp",
          "updated_at": "timestamp"
        }
      ],
      "total": "number",
      "page": "number",
      "limit": "number"
    }
    ```
  - Support pagination, filtering, and sorting

- Create `GET /api/companies/{company_id}/roles/{role_id}` endpoint
  - Response schema: Same as single role object

- Create `PUT /api/companies/{company_id}/roles/{role_id}` endpoint
  - Request schema: Same as POST
  - Response schema: Same as single role object
  - Validation: Ensure role name is unique within the company

- Create `DELETE /api/companies/{company_id}/roles/{role_id}` endpoint
  - Validation: Prevent deletion of system roles

### Business Logic
- Extract company_id from the authenticated user's token
- Validate that the user has permission to manage roles for the specified company
- Implement uniqueness validation for role names within a company
- Prevent modification of system-defined roles

## Frontend Tasks

### UI Components
- Create Role Management section in the admin portal
- Implement Role Creation form with the following fields:
  - Role Name (text input with validation)
  - Role Description (textarea)
  - Submit and Cancel buttons
- Implement Role List component with:
  - Role name and description
  - Edit and Delete buttons
  - Pagination controls
  - Search and filter functionality

### API Calls
- Implement API service methods for:
  - createRole(companyId, roleData)
  - getRoles(companyId, page, limit, filters)
  - getRole(companyId, roleId)
  - updateRole(companyId, roleId, roleData)
  - deleteRole(companyId, roleId)

### User Flows
- Navigation to Role Management section
- Role creation flow:
  - Fill out role creation form
  - Validate inputs (required fields, name uniqueness)
  - Submit form and handle success/error states
  - Show success confirmation message
- Role listing flow:
  - Display roles in a table/list
  - Support pagination, filtering, and sorting
  - Show visual indicators for system roles
- Role editing flow:
  - Pre-fill form with existing role data
  - Validate inputs
  - Submit form and handle success/error states
- Role deletion flow:
  - Show confirmation dialog
  - Handle success/error states
  - Prevent deletion of system roles

## Dependencies & Assumptions
- Auth0 integration is already completed
- User authentication and company association is already implemented
- Access token contains company_ids list
- Company-specific data filtering is already implemented
- Frontend will need to extract company_id from the authenticated user's token
- Backend will need to validate user permissions for role management