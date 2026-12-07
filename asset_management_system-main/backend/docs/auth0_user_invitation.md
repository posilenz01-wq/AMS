# Auth0 User Invitation API

This document describes the Auth0 Organization Invitation API integration in the Asset Management System.

## Overview

The Auth0 Organization Invitation API allows inviting users to join an organization in Auth0. Instead of directly creating users, this approach sends an invitation email to the user, who can then accept the invitation and create their account.

## API Endpoint

```
POST /api/users/auth0/invite/
```

### Request Payload

```json
{
  "email": "user@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "company_id": "COMPANY123" // Optional if token contains `org_id`
}
```

### Response

```json
{
  "message": "Invitation sent successfully",
  "invitation_url": "https://auth0.com/...",
  "email": "user@example.com",
  "org_id": "ORG123"
}
```

## Implementation Details

### Authentication and Authorization

- The endpoint is protected and requires authentication
- Only SuperAdmin users (users with both is_staff=True and is_superuser=True) can access this endpoint
- Rate limiting is applied (10 requests per hour)

### Organization ID Resolution

The API supports two methods for determining the organization ID:

1. From the request payload (`company_id` field)
2. From the JWT token (`org_id` claim)

If `company_id` is provided in the request, it will be used. Otherwise, the API will attempt to extract the `org_id` from the JWT token in the Authorization header.

### Auth0 Management API Integration

The API uses the Auth0 Management API to send invitations. The following steps are performed:

1. Validate the request data
2. Determine the organization ID (from request or JWT)
3. Get an Auth0 Management API token
4. Get the connection ID for "Username-Password-Authentication"
5. Get the role ID for the "user" role
6. Send the invitation to the Auth0 Organization Invitations API
7. Return the invitation details to the client

### Error Handling

The API handles various error scenarios:

- Invalid request data (400 Bad Request)
- Missing organization ID (400 Bad Request)
- User already exists or already invited (409 Conflict)
- Auth0 API errors (500 Internal Server Error)

### Logging

All invitation attempts (successful or failed) are logged for auditing purposes. The logs include:

- Email address
- Organization ID
- User who initiated the invitation
- Result of the invitation (success/failure)
- Error details (if applicable)

## Auth0 Invitation Flow

1. SuperAdmin sends invitation request to the API
2. API validates the request and sends invitation to Auth0
3. Auth0 sends invitation email to the user
4. User clicks the invitation link in the email
5. User completes registration on Auth0's Universal Login page
6. User is added to the organization with the specified role

## Testing

The invitation functionality can be tested using the following scenarios:

- Invite new email address → should receive invite email
- Invite existing email (already user) → should return proper error
- Unauthorized user triggers invite → must be blocked
- Missing fields in request → must return validation error
- Email already invited but not accepted → should return conflict error

## Security Considerations

- Only SuperAdmin users (users with both is_staff=True and is_superuser=True) can trigger this API
- Email format is validated before sending the request
- Rate-limiting prevents abuse
- All attempts (successful or failed) are logged for auditing