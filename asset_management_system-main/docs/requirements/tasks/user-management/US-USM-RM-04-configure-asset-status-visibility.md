# Configure Asset Status Visibility

**User Story Reference:** [US-USM-RM-04]

**Feature Reference:** [F-USM-RM-04]

## Overview
This task involves implementing the ability for organization owners to assign asset status visibility to roles, allowing users to only view assets with specific statuses.

## Backend Tasks

### Database Changes
- Create `role_status_visibility` table with the following fields:
  - `id` (Primary Key)
  - `role_id` (Foreign Key to roles table)
  - `status_id` (Foreign Key to asset_statuses table or enum value if statuses are not in a separate table)
  - `company_id` (Foreign Key to companies table)
  - `created_at` (Timestamp)
  - `updated_at` (Timestamp)
  - `created_by` (Foreign Key to users table)
  - `updated_by` (Foreign Key to users table)
  - Add unique constraint on (role_id, status_id, company_id)

### API Endpoints
- Create `POST /api/companies/{company_id}/roles/{role_id}/statuses` endpoint
  - Request schema:
    ```json
    {
      "status_ids": ["uuid", "uuid", ...] // or string values if statuses are enum
    }
    ```
  - Response schema:
    ```json
    {
      "role_id": "uuid",
      "visible_statuses": [
        {
          "id": "uuid", // or string if statuses are enum
          "name": "string",
          "description": "string"
        }
      ]
    }
    ```

- Create `GET /api/companies/{company_id}/roles/{role_id}/statuses` endpoint
  - Response schema:
    ```json
    {
      "role_id": "uuid",
      "visible_statuses": [
        {
          "id": "uuid", // or string if statuses are enum
          "name": "string",
          "description": "string"
        }
      ]
    }
    ```

- Create `DELETE /api/companies/{company_id}/roles/{role_id}/statuses/{status_id}` endpoint
  - Response: 204 No Content

- Create `GET /api/companies/{company_id}/asset-statuses` endpoint
  - Add parameter to indicate whether to include visibility information for a specific role
  - Response schema:
    ```json
    {
      "statuses": [
        {
          "id": "uuid", // or string if statuses are enum
          "name": "string",
          "description": "string",
          "is_visible": "boolean" // Only included when role_id is provided
        }
      ]
    }
    ```

### Business Logic
- Extract company_id from the authenticated user's token
- Validate that the user has permission to manage roles for the specified company
- Implement logic to filter assets based on status visibility in all asset-related queries
- Add middleware or service layer to check status visibility for all asset operations
- Ensure system-defined roles have appropriate default status visibility

## Frontend Tasks

### UI Components
- Create Status Visibility tab in the Role Management interface
- Implement status selection UI with:
  - Checkboxes for each asset status
  - Status description or tooltip for clarity
  - Select/deselect all functionality
- Implement visible statuses list with:
  - Status name and description
  - Remove button for each status
  - Clear indication of which statuses are visible

### API Calls
- Implement API service methods for:
  - assignStatusesToRole(companyId, roleId, statusIds)
  - getRoleStatuses(companyId, roleId)
  - removeStatusFromRole(companyId, roleId, statusId)
  - getAssetStatuses(companyId, includeRoleVisibility, roleId)

### User Flows
- Navigation to Role Management section and Status Visibility tab
- Status assignment flow:
  - Display status list with checkboxes
  - Allow selection of multiple statuses
  - Submit selections and handle success/error states
  - Show success confirmation message
- Visible statuses view:
  - Display list of currently visible statuses
  - Allow removal of individual statuses
  - Confirm removal with dialog
  - Prevent removal of all statuses (at least one status should be visible)

## Dependencies & Assumptions
- US-USM-RM-01 (Create Custom Roles) is completed
- Asset status management is already implemented (either as a separate table or as an enum)
- Access token contains company_ids list
- Company-specific data filtering is already implemented
- Frontend will need to extract company_id from the authenticated user's token
- Backend will need to validate user permissions for role management
- Asset queries will need to be modified to filter based on status visibility
- System will need to handle the case where a user has no visible statuses (should show appropriate message)