# Auth0 User Creation API

This document describes the Auth0 User Creation API integration in the Asset Management System.

## Overview

The Auth0 User Creation API allows creating new users in Auth0 directly from the application. This API creates a user in Auth0 with the 'user' role and stores company metadata with the user.

## API Endpoint

```
POST /api/users/auth0/create/
```

### Request Payload

```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!",
  "first_name": "John",
  "last_name": "Doe",
  "company_id": "COMPANY123" // Optional if token contains `org_id`
}
```

### Response

```json
{
  "message": "User created successfully in Auth0",
  "user": {
    "email": "user@example.com",
    "name": "John Doe",
    "auth0_user_id": "auth0|123456789",
    "company_id": "COMPANY123"
  }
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

The API uses the Auth0 Management API to create users. The following steps are performed:

1. Validate the request data
2. Determine the organization ID (from request or JWT)
3. Get an Auth0 Management API token
4. Create the user in Auth0 with the 'user' role
5. Return the created user details to the client

### Error Handling

The API handles various error scenarios:

- Invalid request data (400 Bad Request)
- Missing organization ID (400 Bad Request)
- User already exists (409 Conflict)
- Auth0 API errors (500 Internal Server Error)

### Logging

All user creation attempts (successful or failed) are logged for auditing purposes. The logs include:

- Email address
- Company ID
- User who initiated the creation
- Result of the creation (success/failure)
- Error details (if applicable)

## Auth0 User Creation Flow

1. SuperAdmin sends user creation request to the API
2. API validates the request and creates the user in Auth0
3. User is created in Auth0 with the 'user' role
4. User can now log in to the application

## Testing

The user creation functionality can be tested using the following scenarios:

- Create new user with valid data → should create user in Auth0
- Create user with invalid data → should return validation error
- Create user that already exists → should return conflict error
- Unauthorized user attempts to create user → must be blocked
- Create user without company_id but with org_id in token → should extract org_id from token
- Create user without company_id and no org_id in token → should return error

## Security Considerations

- Only SuperAdmin users (users with both is_staff=True and is_superuser=True) can trigger this API
- Password complexity is validated before sending the request
- Email format is validated before sending the request
- Rate-limiting prevents abuse
- All attempts (successful or failed) are logged for auditing