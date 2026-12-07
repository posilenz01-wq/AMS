# Assign Category Access to Roles

**User Story Reference:** [US-USM-RM-02]

**Feature Reference:** [F-USM-RM-02]

## Overview
This task involves implementing the ability for organization owners to assign category access to roles, allowing users to only view and manage assets in specific categories.

## Backend Tasks

### Database Changes
- Create `role_category_access` table with the following fields:
  - `id` (Primary Key)
  - `role_id` (Foreign Key to roles table)
  - `category_id` (Foreign Key to asset_categories table)
  - `company_id` (Foreign Key to companies table)
  - `created_at` (Timestamp)
  - `updated_at` (Timestamp)
  - `created_by` (Foreign Key to users table)
  - `updated_by` (Foreign Key to users table)
  - Add unique constraint on (role_id, category_id, company_id)

### API Endpoints
- Create `POST /api/companies/{company_id}/roles/{role_id}/categories` endpoint
  - Request schema:
    ```json
    {
      "category_ids": ["uuid", "uuid", ...]
    }
    ```
  - Response schema:
    ```json
    {
      "role_id": "uuid",
      "assigned_categories": [
        {
          "id": "uuid",
          "name": "string",
          "parent_id": "uuid|null"
        }
      ]
    }
    ```

- Create `GET /api/companies/{company_id}/roles/{role_id}/categories` endpoint
  - Response schema:
    ```json
    {
      "role_id": "uuid",
      "assigned_categories": [
        {
          "id": "uuid",
          "name": "string",
          "parent_id": "uuid|null"
        }
      ]
    }
    ```

- Create `DELETE /api/companies/{company_id}/roles/{role_id}/categories/{category_id}` endpoint
  - Response: 204 No Content

- Modify `GET /api/companies/{company_id}/asset-categories` endpoint
  - Add parameter to indicate whether to include access information for a specific role
  - Response schema:
    ```json
    {
      "categories": [
        {
          "id": "uuid",
          "name": "string",
          "parent_id": "uuid|null",
          "has_access": "boolean" // Only included when role_id is provided
        }
      ]
    }
    ```

### Business Logic
- Extract company_id from the authenticated user's token
- Validate that the user has permission to manage roles for the specified company
- When assigning categories, handle both main categories and sub-categories
- Implement logic to filter assets based on category access in all asset-related queries
- Add middleware or service layer to check category access for all asset operations

## Frontend Tasks

### UI Components
- Create Category Access tab in the Role Management interface
- Implement hierarchical category selection UI with:
  - Checkboxes for each category and sub-category
  - Visual indication of parent-child relationships
  - Select/deselect all functionality
  - Search and filter functionality for large category lists
- Implement assigned categories list with:
  - Category name and hierarchy information
  - Remove button for each category
  - Clear indication of which categories are assigned

### API Calls
- Implement API service methods for:
  - assignCategoriesToRole(companyId, roleId, categoryIds)
  - getRoleCategories(companyId, roleId)
  - removeCategoryFromRole(companyId, roleId, categoryId)
  - getAssetCategories(companyId, includeRoleAccess, roleId)

### User Flows
- Navigation to Role Management section and Category Access tab
- Category assignment flow:
  - Display hierarchical category list with checkboxes
  - Allow selection of multiple categories
  - Submit selections and handle success/error states
  - Show success confirmation message
- Assigned categories view:
  - Display list of currently assigned categories
  - Allow removal of individual categories
  - Confirm removal with dialog
- Category search and filter:
  - Allow searching for specific categories
  - Filter category list based on search terms
  - Clear search and reset filters

## Dependencies & Assumptions
- US-USM-RM-01 (Create Custom Roles) is completed
- Asset categories management is already implemented
- Category hierarchy is already implemented in the database
- Access token contains company_ids list
- Company-specific data filtering is already implemented
- Frontend will need to extract company_id from the authenticated user's token
- Backend will need to validate user permissions for role management
- Asset queries will need to be modified to filter based on category access