# Backend Tasks for US-AUTH-15: Create Organization and Admin User

## API Endpoints

### 1. Create Organization with Admin User
- **Endpoint:** `POST /api/organizations/create-with-admin`
- **Description:** Creates a new organization in Auth0 and a new admin user with direct password setup
- **Request Schema:**
  ```json
  {
    "organization": {
      "name": "string",
      "code": "string",
      "description": "string",
      "address": "string",
      "contactEmail": "string",
      "contactPhone": "string",
      "status": "active|inactive"
    },
    "admin": {
      "firstName": "string",
      "lastName": "string",
      "email": "string",
      "password": "string",
      "mobileNumber": "string",
      "roleId": "string"
    }
  }
  ```
- **Response Schema:**
  ```json
  {
    "organization": {
      "id": "string",
      "auth0_org_id": "string",
      "name": "string",
      "code": "string",
      "status": "string"
    },
    "admin": {
      "id": "string",
      "auth0_user_id": "string",
      "email": "string"
    },
    "message": "string"
  }
  ```

## Database Changes

### 1. Update User Model (if needed)
- Ensure the User model has the following fields:
  - `auth0_user_id` (string) - ID from Auth0
  - `is_active` (boolean) - User status
  - `organization_id` (foreign key) - Link to organization

### 2. Update Organization Model (if needed)
- Ensure the Organization model has:
  - `auth0_org_id` (string) - ID from Auth0
  - `status` (string) - Organization status

### 3. UserRoles Assignment
- Ensure there's a mechanism to assign roles to users in the `userroles` table

## Business Logic

### 1. Auth0 Organization Creation
- Auth0OrganizationCreateView function already in place which is working well for orgnization creations we can reuse that pat for org creations
```python
def create_auth0_organization(name, display_name):
    """
    Create an organization in Auth0 using Management API
    """
    auth0_client = get_auth0_management_client()
    
    # Slugify the name for Auth0 organization name (no spaces, special chars)
    import re
    from django.utils.text import slugify
    
    # Slugify and ensure it only contains allowed characters
    slug_name = slugify(name)
    # Further clean to ensure only alphanumeric, hyphens, and underscores
    slug_name = re.sub(r'[^a-zA-Z0-9_-]', '', slug_name)
    
    # Get connection ID for Username-Password-Authentication
    connection_id = auth0_client._get_connection_id('Username-Password-Authentication')
    
    org_data = {
        "name": slug_name,  # Slugified name as unique identifier
        "display_name": display_name,  # Human-readable name
        "enabled_connections": [
            {
                "connection_id": connection_id,
                "assign_membership_on_login": True
            }
        ]
    }
    
    response = auth0_client.organizations.create(org_data)
    return response
```

### 2. Auth0 User Creation with Password
```python
def create_auth0_user(email, password, first_name, last_name):
    """
    Create a user in Auth0 with direct password setup
    """
    auth0_client = get_auth0_management_client()
    user_data = {
        "email": email,
        "password": password,
        "given_name": first_name,
        "family_name": last_name,
        "connection": "Username-Password-Authentication",
        "email_verified": True  # Set to true to avoid verification step
    }
    
    response = auth0_client.users.create(user_data)
    return response
```

### 3. Assign User to Organization with Role
```python
def assign_user_to_organization(auth0_user_id, auth0_org_id, role_id):
    """
    Assign user to organization with specific role
    """
    auth0_client = get_auth0_management_client()
    
    # Get Auth0 role ID that corresponds to the local role_id
    auth0_role_id = get_auth0_role_id(role_id)
    
    # Add user to organization
    auth0_client.organizations.add_members(auth0_org_id, [auth0_user_id])
    
    # Assign role to user in organization
    auth0_client.organizations.add_member_roles(
        auth0_org_id, 
        auth0_user_id, 
        [auth0_role_id]
    )
```

### 4. Create Local Database Records
```python
def create_local_records(org_data, admin_data, auth0_org_id, auth0_user_id):
    """
    Create organization and user records in local database
    """
    # Create organization
    organization = Organization.objects.create(
        name=org_data["name"],
        code=org_data["code"],
        description=org_data.get("description", ""),
        address=org_data.get("address", ""),
        contact_email=org_data.get("contactEmail", ""),
        contact_phone=org_data.get("contactPhone", ""),
        status=org_data.get("status", "active"),
        auth0_org_id=auth0_org_id
    )
    
    # Create user
    user = User.objects.create(
        email=admin_data["email"],
        first_name=admin_data["firstName"],
        last_name=admin_data["lastName"],
        mobile_number=admin_data.get("mobileNumber", ""),
        auth0_user_id=auth0_user_id,
        is_active=True,
        organization=organization
    )
    
    # Assign role
    role_id = admin_data["roleId"]
    role = Role.objects.get(id=role_id)
    UserRole.objects.create(
        user=user,
        role=role
    )
    
    return organization, user
```

### 5. Main API Handler
```python
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsSuperAdmin])
def create_organization_with_admin(request):
    """
    Create organization and admin user in both Auth0 and local database
    """
    try:
        # Extract data
        org_data = request.data.get("organization", {})
        admin_data = request.data.get("admin", {})
        
        # Validate data
        # ... (validation logic)
        
        # Create in Auth0
        auth0_org = create_auth0_organization(
            org_data["name"], 
            org_data.get("display_name", org_data["name"])
        )
        auth0_org_id = auth0_org["id"]
        
        # Create user in Auth0
        auth0_user = create_auth0_user(
            admin_data["email"],
            admin_data["password"],
            admin_data["firstName"],
            admin_data["lastName"]
        )
        auth0_user_id = auth0_user["user_id"]
        
        # Assign user to organization with role
        assign_user_to_organization(
            auth0_user_id, 
            auth0_org_id, 
            admin_data["roleId"]
        )
        
        # Create local records
        organization, user = create_local_records(
            org_data, 
            admin_data, 
            auth0_org_id, 
            auth0_user_id
        )
        
        # Return response
        return Response({
            "organization": {
                "id": str(organization.id),
                "auth0_org_id": auth0_org_id,
                "name": organization.name,
                "code": organization.code,
                "status": organization.status
            },
            "admin": {
                "id": str(user.id),
                "auth0_user_id": auth0_user_id,
                "email": user.email
            },
            "message": "Organization and admin user created successfully"
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        # Handle errors
        return Response({
            "error": str(e)
        }, status=status.HTTP_400_BAD_REQUEST)
```

## Dependencies & Assumptions

- Auth0 Management API credentials are properly configured
- Auth0 tenant has Organizations feature enabled
- Roles are pre-defined in both Auth0 and local database
- Password policy is enforced by Auth0

## Prerequisites

- Auth0 Management API token with proper scopes:
  - `create:organizations`
  - `create:users`
  - `update:users`
  - `read:roles`
  - `create:organization_members`
  - `create:organization_member_roles`

## Security Considerations

- Ensure password is transmitted securely (HTTPS)
- Do not log or store plain text passwords
- Implement rate limiting to prevent abuse
- Validate all inputs thoroughly
- Ensure proper authorization checks (only super admins should access this endpoint)