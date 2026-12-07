# Tasks for US-AUTH-09: Create New Organization and Invite Admin User via Auth0

# Task ID : US-AUTH-09

**User Story:**  
As a System Administrator, I want to create a new organization in Auth0 and invite the organization's admin user from the Python backend, so that access control can be managed centrally and consistently across all clients.

**Acceptance Criteria:**  
- Given I am an authenticated system user  
- When I trigger the organization creation from the backend  
- Then a new organization should be created in Auth0 with the provided name and display name  
- And a user record should be created in Auth0 for the admin email (if it doesn’t already exist)  
- And the admin user should receive an email invitation to join the organization with the admin role assigned  
- And the organization ID, user ID, and invitation ID should be stored in the system database for future reference  

---

## Backend Tasks

- **API Endpoints**
  - `POST /api/organizations/create-and-invite`
    - Accepts:  
      - `org_name` (string, unique)  
      - `org_display_name` (string)  
      - `admin_email` (string, must be valid email)  
    - Response:  
      - organization ID, user ID, invitation ID, status message

- **Auth0 Integration**
  - Use Auth0 Management API with the following sequence:
    1. **Create Organization**
       - `POST /api/v2/organizations`  
      - Body: `{"name": "org_name", "display_name": "org_display_name"}`


    2. **Create User (if not exists)**
      - this is create user functions already exisits in the backend code reuse if can
       - `POST /api/v2/users`  
       - Body:  
         ```json
         {
           "email": "admin_email",
           "connection": "Username-Password-Authentication",
           "password": "Temp@1234",
           "email_verified": false
         }
         ```
    3. **Invite User to Organization**
       - `POST /api/v2/organizations/{org_id}/invitations`  
       - Body:  
         ```json
         {
           "invitee": { "email": "admin_email" },
           "roles": ["<admin_role_id>"],
           "client_id": "<your_auth0_client_id>",
           "send_invitation_email": true
         }
         ```

- **Business Logic**
  - Validate that `org_name` is unique across Auth0  
  - If user already exists in Auth0, skip creation but still proceed with invitation  
  - Send error response with details on failure (e.g., user already invited, org already exists, etc.)

- **Dependencies & Assumptions**
  - Requires working Auth0 Management API credentials and permissions  
  - Admin role must be predefined in Auth0 and its ID available in config  
  - Organization feature must be enabled in Auth0 tenant

- **Prerequisites**
  - Auth0 Management API token setup with `client_credentials` flow  
  - Defualt Role is admin

- **Cross-team Needs**
  - DevOps team to securely manage Auth0 credentials and secrets  
  - UI team to expose this endpoint via an Organization Setup screen (if needed)

---

## Frontend Tasks

- **API Calls**
  - Call `POST /api/organizations/create-and-invite` with org name, display name, and admin email

- **UI Behavior**
  - Create new folder called admin inside the pages folder(this is for storing other screens only belongs to this superadmin user)
  - cretae new page/component call Orginization Creation(already route.tsx update and ensure this routes are mapped correctly)
  ```
   {
        path: 'org-users',
        element: (
          <Suspense fallback={<LoadingScreen />}>
            <RequireRole allowedRoles={['superadmin']} redirectTo="/unauthorized">
              <OrgLevelUserAdmin />
            </RequireRole>
          </Suspense>
        )
      }
  ```
  - Orginization Creation has simple creation form (if needed for testing/admin panel) for style use existing form design(Location Creations)
    - Fields: org name, display name, admin email  
    - Submit and cancel buttons  
    - Show response data and errors clearly

- **User Flows**
  - Validate inputs: email format, uniqueness of org name
  - Display success or failure notification with context
  - Disable submit button while request is in progress

- **Events, Validation, Error States**
  - Show inline errors for invalid org names or email addresses using yup validations
  - Handle backend errors like "org already exists" or "user already invited"
