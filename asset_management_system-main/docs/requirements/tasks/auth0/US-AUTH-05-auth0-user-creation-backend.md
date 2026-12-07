# Task: Auth0 User Creation via Backend (Superadmin Initiated)

**Task ID:** US-AUTH-05

## 🎯 Objective

Implement backend functionality to allow superadmin users to create new Auth0 users via the Django backend using the Auth0 Management API.

---

## 🔍 Context

- Current backend uses a traditional login implementation; Auth0 is not yet integrated.
- No changes will be made to the existing login system.
- This feature will add user creation in Auth0, scoped to a company context.

---

## 🆕 Feature Overview

Superadmin initiates user creation via frontend. Backend:
1. Authenticates with Auth0 Management API (client credentials).
2. Creates user in Auth0 under "Username-Password-Authentication" connection.
3. Assigns "user" role.
4. Returns response to frontend.

---

## 🛠️ Requirements

### 1. Authentication with Auth0 Management API

- Use client credentials flow to get access token.
- Use secure environment variables:
  - `AUTH0_DOMAIN`
  - `AUTH0_CLIENT_ID`
  - `AUTH0_CLIENT_SECRET`
  - `AUTH0_AUDIENCE`
- Cache access token (valid for 24h) to avoid frequent re-authentication.

### 2. User Creation

- Auth0 Endpoint: `POST /api/v2/users`
- Use `"connection": "Username-Password-Authentication"`
- Required fields: email, password, name, metadata
- get `org_id` from request access token 
- Attach `org_id` in `app_metadata`

### 3. Role Assignment

- Endpoint: `POST /api/v2/users/{user_id}/roles`
- Assign default `"user"` role
- Role assignment must happen immediately after user creation

### 4. Security & Authorization

- Only allow superadmin users to trigger this flow
- Validate all request fields and format
- Implement basic rate-limiting (optional but preferred)
- Log all user creation attempts (success/failure) with `companyId` context

---

## 🧪 Acceptance Criteria

- User created successfully in Auth0 under correct connection
- Role assigned immediately after creation
- `companyId` metadata is stored with user
- Superadmins only are authorized to use this API
- Logs maintained for auditing

---

## 🗂️ Django Code Structure

```
backend/
└── asset_management_system/
  ├── core/middleware/
  │ └── auth0_management.py # NEW - client credential token + API calls
  ├── core/
  │ └── users/
    │ └── api/
    │ └── views.py # New POST endpoint /api/users/
```
---

## 📦 Deliverables

- Auth0 client in `auth0_management.py`
- API to create user and assign role
- Token caching and error handling
- Logging and access control
