# Tasks for US-AUTH-10: List Organizations with Pagination from Auth0

**User Story:**  
As a System Administrator, I want to retrieve a paginated list of organizations from Auth0, so that I can browse and manage organizations efficiently without overloading the system with large datasets.

**Acceptance Criteria:**  
- Given I am an authenticated backend service  
- When I call the organization list API with page and per_page parameters  
- Then I should receive a paginated list of organizations from Auth0  
- And the response should include pagination metadata (total, start, limit)  
- And the frontend should be able to navigate through the organization list using pagination controls  

---

## Backend Tasks

- **API Endpoint**
  - `GET /api/v1/auth0/organizations/list`
    - Query Params:  
      - `page` (integer, optional, defaults to 0)  
      - `per_page` (integer, optional, defaults to 10)  
    - Response:  
      - List of organizations  
      - Pagination metadata: `total`, `start`, `limit`

- **Auth0 Integration**
  - Use Auth0 Management API to fetch organizations
  - Auth0 API: `GET /api/v2/organizations`
  - Required Headers:  
    - `Authorization: Bearer <MGMT_API_TOKEN>`
  - Example Request:
    ```
    GET https://{tenant_domain}/api/v2/organizations?page=0&per_page=10
    ```

- **Sample Response**
  ```json
  {
    "start": 0,
    "limit": 10,
    "length": 10,
    "total": 45,
    "organizations": [
      {
        "id": "org_123",
        "name": "acme",
        "display_name": "ACME Corp",
        "branding": { ... },
        "metadata": { ... }
      }
    ]
  }
  ```

- **Business Logic**
  - Validate and sanitize pagination inputs (`page`, `per_page`)
  - Use reasonable defaults and max limits to prevent abuse
  - Transform Auth0 response (if needed) before returning to frontend
  - Handle error cases: invalid token, expired token, API failures

- **Dependencies & Assumptions**
  - Auth0 Management API token is managed and refreshed securely
  - Pagination limits should not exceed Auth0’s max (`per_page` max 100)

- **Prerequisites**
  - Valid Auth0 tenant and management API token

- **Cross-team Needs**
  - UI/UX team to implement paginated organization list table with page navigation

---

## Frontend Tasks

- **API Call**
  - Call `GET /api/v1/auth0/organizations/list?page=0&per_page=10`

- **UI Behavior**
  - Create new component under the admin folder namely `OrganizationList`
  - already routes.tsx has update just the new component
    ```
    {
      path: 'organization',
      element: (
        <Suspense fallback={<LoadingScreen />}>
          <RequireRole allowedRoles={['superadmin']} redirectTo="/unauthorized">
            <OrganizationList />
          </RequireRole>
        </Suspense>
      )
    }
    ```
  - Display list of organizations in a table/grid
  - after logged as a superadmin prevously it was redirected to companis-list now it should redircet to this new organizationlist page
  - Show page numbers or previous/next controls
  - ensure the style guide should match existing ui
  - Show total results and current page indicator

- **User Flows**
  - Default to first page on load
  - Navigate between pages using UI controls
  - Display loading state while fetching
  - Display empty state if no organizations are found

- **Events, Validation, Error States**
  - Validate page numbers before making API call
  - Show error if API call fails (e.g. Auth0 error)
  - Disable pagination controls if only one page exists

---
