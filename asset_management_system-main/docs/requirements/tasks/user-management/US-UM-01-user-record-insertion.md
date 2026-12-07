# User Record Insertion Tasks

This document outlines the tasks related to user record insertion in the Asset Management System.

## User Story
As an administrator, I want to create user records in the system so that new users can access the application with appropriate permissions.

## Acceptance Criteria
- Users can be created with basic information (email, name, etc.)
- Users are assigned to the correct company/organization
- Users are assigned appropriate roles
- User creation is secure and validated

## Backend Tasks

### API Endpoints

1. **Auth0 User Creation Endpoint**
   - Endpoint: `POST /api/users/auth0/create/`
   - Request Schema:
     ```json
     {
       "email": "user@example.com",
       "password": "SecurePassword123!",
       "first_name": "John",
       "last_name": "Doe",
       "company_id": "uuid-of-company" // Optional if provided in token
     }
     ```
   - Response Schema:
     ```json
     {
       "message": "User created successfully in Auth0",
       "user": {
         "email": "user@example.com",
         "name": "John Doe",
         "auth0_user_id": "auth0|user-id",
         "company_id": "uuid-of-company"
       }
     }
     ```
   - Permissions: Requires superadmin privileges

2. **Auth0 User Invitation Endpoint**
   - Endpoint: `POST /api/users/auth0/invite/`
   - Request Schema:
     ```json
     {
       "email": "user@example.com",
       "first_name": "John",
       "last_name": "Doe",
       "company_id": "uuid-of-company" // Optional if provided in token
     }
     ```
   - Response Schema:
     ```json
     {
       "message": "Invitation sent successfully",
       "invitation_url": "https://auth0-invitation-url",
       "email": "user@example.com",
       "org_id": "org-id" // Auth0's org_id maps to company_id in our system
     }
     ```
   - Permissions: Requires authenticated user

3. **Auth0 Organization Creation with Admin Invitation Endpoint**
   - Endpoint: `POST /api/users/auth0/organizations/create-and-invite`
   - Request Schema:
     ```json
     {
       "org_name": "organization-name",
       "org_display_name": "Organization Display Name",
       "admin_email": "admin@example.com"
     }
     ```
   - Response Schema:
     ```json
     {
       "organization_id": "org-id",
       "user_id": "user-id",
       "invitation_id": "invitation-id",
       "message": "Organization created and admin invited successfully"
     }
     ```
   - Permissions: Requires authenticated user

### Database Models

1. **User Model**
   - Fields:
     - id (UUID, primary key)
     - email (unique)
     - username
     - first_name
     - last_name
     - phone_number
     - department
     - position
     - employee_id
     - company (ForeignKey to Company model)
     - reporting_manager (ForeignKey to self)
     - is_staff, is_superuser, is_active (from AbstractUser)

2. **UserRole Model**
   - Fields:
     - id (UUID, primary key)
     - name (unique)
     - description

3. **UserProfile Model**
   - Fields:
     - id (UUID, primary key)
     - user (OneToOneField to User)
     - profile_picture
     - bio
     - date_of_birth
     - address

4. **NotificationPreference Model**
   - Fields:
     - id (UUID, primary key)
     - user (OneToOneField to User)
     - email_notifications
     - push_notifications
     - sms_notifications
     - asset_assignment
     - maintenance_due
     - asset_movement

### Business Logic

1. **User Creation Process**
   ```python
   # Create user in Auth0
   auth0_client = get_auth0_management_client()
   auth0_user = auth0_client.create_user_with_role(
       email=email,
       password=password,
       name=name,
       company_id=company_id,
       role_name='user'
   )
   
   # The Auth0 client handles:
   # 1. Creating the user in Auth0
   # 2. Getting the role ID for the specified role
   # 3. Assigning the role to the user
   ```

2. **User Invitation Process**
   ```python
   # Invite user to Auth0 organization
   auth0_client = get_auth0_management_client()
   invitation = auth0_client.invite_user_to_org(
       email=email,
       name=name,
       org_id=org_id,
       inviter_email=request.user.email,
       role_name='admin'
   )
   ```

3. **Admin User Creation via Management Command**
   ```python
   # Create admin user
   admin_user = User.objects.create_superuser(
       email=credentials["email"],
       password=credentials["password"],
       first_name=credentials["first_name"],
       last_name=credentials["last_name"],
   )
   ```

## Frontend Tasks

1. **User Creation Form**
   - Create form component with fields for email, password, first name, last name
   - Add validation for all fields, especially password complexity
   - Implement company selection dropdown if user has access to multiple companies

2. **API Integration**
   - Implement API call to `POST /api/users/auth0/create/`
   - Handle success and error responses
   - Show appropriate feedback to user

3. **User Invitation Form**
   - Create form component with fields for email, first name, last name
   - Add validation for all fields
   - Implement company selection dropdown if user has access to multiple companies

4. **User List View**
   - Display list of users with pagination
   - Show user details (name, email, company, role)
   - Add filters for company, role, etc.
   - Add actions for edit, delete, etc.

## Dependencies & Assumptions

1. **Prerequisites**
   - Auth0 tenant must be properly configured
   - Auth0 roles ('user', 'admin') must be created
   - Auth0 connection 'Username-Password-Authentication' must exist
   - Auth0 Management API credentials must be configured in settings

2. **Cross-team Dependencies**
   - Frontend team needs API contract for user creation endpoints
   - Design team must provide mockups for user creation and invitation forms
   - Security team must review and approve user creation process

## Implementation Notes

1. The system uses Auth0 for user authentication and management
2. User records are created in both Auth0 and the local database
3. User roles are managed in Auth0
4. Company/organization membership is stored in Auth0 metadata (as "org_id") and mapped to "company_id" in our local database
5. Rate limiting is applied to user creation and invitation endpoints to prevent abuse
6. Auth0 uses "org_id" in its API responses and metadata, which we consistently map to "company_id" in our local database