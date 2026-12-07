# Auth0 Organization Creation and Admin Invitation

This document describes the API endpoint for creating a new organization in Auth0 and inviting an admin user to it.

## Endpoint

```
POST /api/v1/users/auth0/organizations/create-and-invite
```

## Authentication

This endpoint requires authentication with a valid JWT token. The user must have the `superadmin` role.

## Request Body

| Field | Type | Description | Required |
|-------|------|-------------|----------|
| org_name | string | The unique name of the organization. Must contain only alphanumeric characters, hyphens, and underscores. | Yes |
| org_display_name | string | The display name of the organization. | Yes |
| admin_email | string | The email of the admin user to invite. | Yes |

Example:

```json
{
  "org_name": "acme-corp",
  "org_display_name": "ACME Corporation",
  "admin_email": "admin@acme.com"
}
```

## Response

### Success Response (201 Created)

| Field | Type | Description |
|-------|------|-------------|
| organization_id | string | The ID of the created organization in Auth0. |
| user_id | string | The ID of the admin user in Auth0. |
| invitation_id | string | The ID of the invitation sent to the admin user. |
| message | string | A success message. |

Example:

```json
{
  "organization_id": "org_123456789",
  "user_id": "auth0|123456789",
  "invitation_id": "inv_123456789",
  "message": "Organization created and admin invited successfully"
}
```

### Error Responses

#### 400 Bad Request

Returned when the request body is invalid or missing required fields.

Example:

```json
{
  "org_name": ["Organization name can only contain letters, numbers, hyphens, and underscores."]
}
```

#### 401 Unauthorized

Returned when the request is not authenticated.

#### 403 Forbidden

Returned when the authenticated user does not have the required permissions.

#### 409 Conflict

Returned when the organization already exists in Auth0.

Example:

```json
{
  "error": "Organization with this name already exists in Auth0."
}
```

#### 500 Internal Server Error

Returned when an unexpected error occurs.

Example:

```json
{
  "error": "Failed to create organization in Auth0. Please try again later."
}
```

## Implementation Details

The endpoint performs the following operations:

1. Validates the request data.
2. Creates a new organization in Auth0 with the provided name and display name.
3. Checks if the admin user already exists in Auth0.
   - If the user exists, it uses the existing user.
   - If the user doesn't exist, it creates a new user with a temporary password.
4. Invites the admin user to the organization with the admin role.
5. Returns the organization ID, user ID, and invitation ID.

## Rate Limiting

This endpoint is rate limited to 5 requests per hour per user to prevent abuse.