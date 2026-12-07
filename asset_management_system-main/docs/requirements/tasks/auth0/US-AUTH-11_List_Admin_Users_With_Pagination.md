# Tasks for US-AUTH-11: List Admin Users with Pagination from Auth0

**User Story:**  
As a System Administrator, I want to retrieve a paginated list of users with the "Admin" role from Auth0, so I can manage administrative access and ensure proper permissions are in place.

**Acceptance Criteria:**  
- Given I am an authenticated backend service  
- When I call the user list API with pagination and role filter it should always set as admin  
- Then I should receive a paginated list of users who have the Admin role assigned  
- And the response should include pagination metadata (total, start, limit)  
- And the frontend should be able to filter and navigate through the list of admin users  

---

## Backend Tasks

- **API Endpoint**
  - `GET /api/v1/auth0/organizations/admin-users`
    - Query Params:  
      - `page` (integer, optional, defaults to 0)  
      - `per_page` (integer, optional, defaults to 10)
    - Response:  
      - List of users with "Admin" role  
      - Pagination metadata: `total`, `start`, `limit`

- **Auth0 Integration**
  - Use Auth0 Management API to fetch users by role:
    - Step 1: Get the `role_id` for "Admin"
      - `GET /api/v2/roles?name_filter=Admin`
    - Step 2: Get users with the Admin role
      - `GET /api/v2/roles/{role_id}/users?page=0&per_page=10`
  - Required Headers:
    - `Authorization: Bearer <MGMT_API_TOKEN>`

- **Sample Response**
  ```json
  {
    "start": 0,
    "limit": 10,
    "length": 10,
    "total": 30,
    "users": [
      {
        "user_id": "auth0|abc123",
        "email": "admin@example.com",
        "name": "Admin User",
        "created_at": "2024-01-01T00:00:00Z"
      }
    ]
  }
  ```

- **Business Logic**
  - Validate pagination inputs
  - Cache or persist the role_id of Admin role for performance
  - Transform Auth0 user data into lightweight format for frontend
  - Handle expired token or rate limiting errors gracefully

- **Dependencies & Assumptions**
  - "Admin" role must be predefined in Auth0
  - Role name is unique
  - API token has `read:roles` and `read:users` scopes

- **Prerequisites**
  - Working Auth0 Management API token
  - Known role name for "Admin"

- **Cross-team Needs**
  - UI/UX to provide clean table layout for user browsing

---

## Frontend Tasks

- **UI Components**
  - Admin User List Page
    - Paginated table layout
    - Columns: Name, Email, Created At
    - Page navigation (next/prev or page numbers)
    - Optional: Search bar (if API supports filtering)

- **API Call**
  - `GET /api/v1/auth0/organizations/admin-users?page=0&per_page=10`
  - Show loading state while fetching
  - Handle errors and empty states

- **UI Guidelines**
  - Floow exisiting Location List screen design guidelines use with proper spacing and alignment
  - Highlight current page
  - Disable navigation buttons if on first/last page
  - Sort users by created date (latest first)
  - Show total users and current page info at the top or bottom

- **User Flows**
  - Create new screen under the admin folder namely 'Organization Admin Users'
  - Super Admin navigates to Organization Admin Users section and new menu for superadmin role
  - Sees list of users with pagination controls
  - Clicks next/prev to move through pages
  - Views user details like email and join date

- **Events, Validation, Error States**
  - Validate page input before fetching
  - Show API errors clearly if call fails
  - Disable page controls if no data

---
