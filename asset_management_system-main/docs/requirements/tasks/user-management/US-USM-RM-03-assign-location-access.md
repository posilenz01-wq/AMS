# Assign Location Access to Roles

**User Story Reference:** [US-USM-RM-03]

**Feature Reference:** [F-USM-RM-03]

## Overview
This task involves implementing the ability for organization owners to assign location access to roles, allowing users to only view and manage assets in specific locations.

## Backend Tasks

### Database Changes
- Create `role_location_access` table with the following fields:
  - `id` (Primary Key)
  - `role_id` (Foreign Key to roles table)
  - `location_id` (Foreign Key to locations table)
  - `company_id` (Foreign Key to companies table)
  - `created_at` (Timestamp)
  - `updated_at` (Timestamp)
  - `created_by` (Foreign Key to users table)
  - `updated_by` (Foreign Key to users table)
  - Add unique constraint on (role_id, location_id, company_id)

### API Endpoints
- Create `POST /api/companies/{company_id}/roles/{role_id}/locations` endpoint
  - Request schema:
    ```json
    {
      "location_ids": ["uuid", "uuid", ...]
    }
    ```
  - Response schema:
    ```json
    {
      "role_id": "uuid",
      "assigned_locations": [
        {
          "id": "uuid",
          "name": "string",
          "site_id": "uuid",
          "parent_id": "uuid|null"
        }
      ]
    }
    ```

- Create `GET /api/companies/{company_id}/roles/{role_id}/locations` endpoint
  - Response schema:
    ```json
    {
      "role_id": "uuid",
      "assigned_locations": [
        {
          "id": "uuid",
          "name": "string",
          "site_id": "uuid",
          "parent_id": "uuid|null"
        }
      ]
    }
    ```

- Create `DELETE /api/companies/{company_id}/roles/{role_id}/locations/{location_id}` endpoint
  - Response: 204 No Content

- Modify `GET /api/companies/{company_id}/locations` endpoint
  - Add parameter to indicate whether to include access information for a specific role
  - Response schema:
    ```json
    {
      "locations": [
        {
          "id": "uuid",
          "name": "string",
          "site_id": "uuid",
          "parent_id": "uuid|null",
          "has_access": "boolean" // Only included when role_id is provided
        }
      ]
    }
    ```

### Business Logic
- Extract company_id from the authenticated user's token
- Validate that the user has permission to manage roles for the specified company
- Implement logic to filter assets based on location access in all asset-related queries
- Add middleware or service layer to check location access for all asset operations
- Consider location hierarchy when determining access (if a user has access to a parent location, they may also have access to child locations)

## Frontend Tasks

### UI Components
- Create Location Access tab in the Role Management interface
- Implement location selection UI with:
  - Checkboxes for each location
  - Visual indication of location hierarchy (if applicable)
  - Select/deselect all functionality
  - Search and filter functionality for large location lists
  - Grouping by site (if applicable)
- Implement assigned locations list with:
  - Location name and site information
  - Remove button for each location
  - Clear indication of which locations are assigned

### API Calls
- Implement API service methods for:
  - assignLocationsToRole(companyId, roleId, locationIds)
  - getRoleLocations(companyId, roleId)
  - removeLocationFromRole(companyId, roleId, locationId)
  - getLocations(companyId, includeRoleAccess, roleId)

### User Flows
- Navigation to Role Management section and Location Access tab
- Location assignment flow:
  - Display location list with checkboxes
  - Allow selection of multiple locations
  - Submit selections and handle success/error states
  - Show success confirmation message
- Assigned locations view:
  - Display list of currently assigned locations
  - Allow removal of individual locations
  - Confirm removal with dialog
- Location search and filter:
  - Allow searching for specific locations
  - Filter location list based on search terms
  - Filter by site or other location attributes
  - Clear search and reset filters

## Dependencies & Assumptions
- US-USM-RM-01 (Create Custom Roles) is completed
- Location management is already implemented
- Location hierarchy is already implemented in the database
- Access token contains company_ids list
- Company-specific data filtering is already implemented
- Frontend will need to extract company_id from the authenticated user's token
- Backend will need to validate user permissions for role management
- Asset queries will need to be modified to filter based on location access