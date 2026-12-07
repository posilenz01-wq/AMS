# Tenant Management API Reference

## Overview

The Tenant Management API provides endpoints for creating, managing, and provisioning client organizations in the multi-tenant system.

**Base URL**: `/api/multi-tenancy/`

**Authentication**: Bearer token (Auth0 JWT)

---

## Endpoints

### 1. Organization Management

#### Create Organization with Admin
Creates a new tenant organization and its initial admin user.

```http
POST /api/multi-tenancy/organizations/
```

**Request Body:**
```json
{
  "organization": {
    "name": "Acme Corporation",
    "slug": "acme-corp",
    "description": "Leading provider of innovative solutions",
    "contact_email": "info@acme.com",
    "contact_phone": "+1-555-0123",
    "sso_enabled": false,
    "infra_config": {
      "provider": "azure",
      "region": "eastus",
      "resources": {
        "database": {
          "compute_sku": "GP_Standard_D2s_v3",
          "storage_quota_gb": 128,
          "backup_retention_days": 14
        }
      }
    }
  },
  "admin": {
    "email": "admin@acme.com",
    "first_name": "John",
    "last_name": "Doe",
    "password": "SecurePassword123!",
    "mobile_number": "+1-555-0124"
  }
}
```

**Response (201 Created):**
```json
{
  "organization": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "Acme Corporation",
    "slug": "acme-corp",
    "provisioning_status": "pending",
    "created_at": "2023-10-28T10:00:00Z",
    "organization_id": "org_abc123",
    "is_active": false
  },
  "admin": {
    "id": "660e8400-e29b-41d4-a716-446655440000",
    "email": "admin@acme.com",
    "first_name": "John",
    "last_name": "Doe",
    "auth0_user_id": "auth0|123456789"
  },
  "provisioning": {
    "started": true,
    "steps": [
      {
        "name": "ap_tenant_creation",
        "status": "pending",
        "description": "Create tenant in Auth0 & Admin Portal"
      },
      {
        "name": "database_creation",
        "status": "pending",
        "description": "Create tenant database in Infra Cloud"
      }
    ]
  },
  "message": "Organization created successfully. Provisioning started."
}
```

#### List Organizations
Get paginated list of organizations.

```http
GET /api/multi-tenancy/organizations/
```

**Query Parameters:**
- `page` (int): Page number (default: 1)
- `page_size` (int): Items per page (default: 20, max: 100)
- `search` (string): Search by name or slug
- `status` (string): Filter by provisioning status
- `is_active` (boolean): Filter by active status

**Response (200 OK):**
```json
{
  "count": 150,
  "next": "http://api.example.com/multi-tenancy/organizations/?page=2",
  "previous": null,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Acme Corporation",
      "slug": "acme-corp",
      "provisioning_status": "completed",
      "is_active": true,
      "created_at": "2023-10-28T10:00:00Z",
      "admin_count": 2,
      "last_activity": "2023-10-30T15:30:00Z"
    }
  ]
}
```

#### Get Organization Details
Retrieve detailed information about a specific organization.

```http
GET /api/multi-tenancy/organizations/{id}/
```

**Response (200 OK):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Acme Corporation",
  "slug": "acme-corp",
  "description": "Leading provider of innovative solutions",
  "provisioning_status": "completed",
  "provisioning_started_at": "2023-10-28T10:00:00Z",
  "provisioning_completed_at": "2023-10-28T10:15:00Z",
  "is_active": true,
  "organization_id": "org_abc123",
  "contact_email": "info@acme.com",
  "contact_phone": "+1-555-0123",
  "sso_enabled": false,
  "subscription_plan": "enterprise",
  "created_at": "2023-10-28T10:00:00Z",
  "updated_at": "2023-10-30T15:30:00Z",
  "infra_provider": {
    "provider": "azure",
    "region": "eastus",
    "identifier": "azure-acme-corp-rg",
    "resources": {
      "database": {
        "server_fqdn": "acme-corp-db.postgres.database.azure.com",
        "database_name": "asset_management",
        "provisioned": true
      },
      "storage": {
        "account_name": "acmecorpstorage",
        "provisioned": true
      }
    }
  },
  "admin_users": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440000",
      "email": "admin@acme.com",
      "first_name": "John",
      "last_name": "Doe",
      "is_active": true
    }
  ]
}
```

#### Update Organization
Update organization information and admin user details.

```http
PATCH /api/multi-tenancy/organizations/{id}/
```

**Request Body:**
```json
{
  "organization": {
    "name": "Acme Corporation Ltd",
    "description": "Updated description",
    "contact_email": "contact@acme.com"
  },
  "admin": {
    "first_name": "Jonathan",
    "mobile_number": "+1-555-9999"
  }
}
```

**Response (200 OK):**
```json
{
  "organization": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "Acme Corporation Ltd",
    "description": "Updated description",
    "contact_email": "contact@acme.com"
  },
  "message": "Organization and admin updated successfully"
}
```

#### Delete Organization
Soft delete an organization (sets `is_active=False`).

```http
DELETE /api/multi-tenancy/organizations/{id}/
```

**Response (204 No Content)**

---

### 2. Provisioning Management

#### Get Provisioning Status
Check the current provisioning status and step details.

```http
GET /api/multi-tenancy/organizations/{id}/provisioning-status/
```

**Response (200 OK):**
```json
{
  "organization_id": "550e8400-e29b-41d4-a716-446655440000",
  "provisioning_status": "in_progress",
  "started_at": "2023-10-28T10:00:00Z",
  "estimated_completion": "2023-10-28T10:20:00Z",
  "progress": {
    "completed_steps": 4,
    "total_steps": 7,
    "percentage": 57
  },
  "steps": [
    {
      "name": "ap_tenant_creation",
      "status": "completed",
      "started_at": "2023-10-28T10:00:00Z",
      "completed_at": "2023-10-28T10:02:00Z",
      "description": "Create tenant in Auth0 & Admin Portal"
    },
    {
      "name": "database_creation",
      "status": "in_progress",
      "started_at": "2023-10-28T10:05:00Z",
      "description": "Create tenant database in Infra Cloud",
      "progress_message": "Creating Azure PostgreSQL server..."
    },
    {
      "name": "storage_creation",
      "status": "pending",
      "description": "Create tenant storage account in InfraCloud"
    }
  ],
  "logs": [
    {
      "timestamp": "2023-10-28T10:02:00Z",
      "level": "info",
      "message": "Auth0 organization created successfully",
      "step": "ap_tenant_creation"
    }
  ]
}
```

#### Retry Failed Provisioning
Retry provisioning for organizations with failed status.

```http
POST /api/multi-tenancy/organizations/{id}/retry-provisioning/
```

**Request Body:**
```json
{
  "steps": ["database_creation", "storage_creation"], // Optional: specific steps
  "force": false // Optional: force retry even if not failed
}
```

**Response (202 Accepted):**
```json
{
  "message": "Provisioning retry initiated",
  "task_id": "celery-task-uuid",
  "steps_queued": ["database_creation", "storage_creation"]
}
```

---

### 3. Admin User Management

#### List Admin Users
Get admin users for a specific organization.

```http
GET /api/multi-tenancy/organizations/{id}/admins/
```

**Response (200 OK):**
```json
{
  "results": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440000",
      "email": "admin@acme.com",
      "first_name": "John",
      "last_name": "Doe",
      "phone_number": "+1-555-0124",
      "is_active": true,
      "auth0_user_id": "auth0|123456789",
      "last_login": "2023-10-30T09:15:00Z",
      "created_at": "2023-10-28T10:00:00Z"
    }
  ]
}
```

#### Add Admin User
Add a new admin user to an organization.

```http
POST /api/multi-tenancy/organizations/{id}/admins/
```

**Request Body:**
```json
{
  "email": "newadmin@acme.com",
  "first_name": "Jane",
  "last_name": "Smith",
  "password": "SecurePassword123!",
  "mobile_number": "+1-555-0125"
}
```

**Response (201 Created):**
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440000",
  "email": "newadmin@acme.com",
  "first_name": "Jane",
  "last_name": "Smith",
  "auth0_user_id": "auth0|987654321",
  "invitation_sent": true,
  "message": "Admin user created and invitation sent"
}
```

---

## Error Responses

### Common Error Codes

#### 400 Bad Request
```json
{
  "error": "Validation failed",
  "details": {
    "organization": {
      "slug": ["Organization with this slug already exists."]
    },
    "admin": {
      "email": ["This email is already registered."]
    }
  }
}
```

#### 401 Unauthorized
```json
{
  "error": "Authentication required",
  "message": "Valid Auth0 token required"
}
```

#### 403 Forbidden
```json
{
  "error": "Insufficient permissions",
  "message": "Super admin access required for this operation"
}
```

#### 404 Not Found
```json
{
  "error": "Organization not found",
  "message": "Organization with id '550e8400-e29b-41d4-a716-446655440000' does not exist"
}
```

#### 409 Conflict
```json
{
  "error": "Provisioning in progress",
  "message": "Cannot modify organization while provisioning is active",
  "current_status": "in_progress"
}
```

#### 422 Unprocessable Entity
```json
{
  "error": "Auth0 integration error",
  "message": "Failed to create Auth0 organization",
  "details": {
    "auth0_error": "Organization name already exists"
  }
}
```

---

## Authentication

All API endpoints require authentication via Auth0 JWT tokens.

### Request Headers
```http
Authorization: Bearer <auth0-jwt-token>
Content-Type: application/json
```

### Permissions

| Endpoint | Required Permission |
|----------|-------------------|
| Create Organization | `create:organizations` |
| List Organizations | `read:organizations` |
| Update Organization | `update:organizations` |
| Delete Organization | `delete:organizations` |
| Manage Admin Users | `manage:admin_users` |
| Retry Provisioning | `manage:provisioning` |

---

## Rate Limiting

- **Organization Creation**: 10 requests per hour per user
- **General Operations**: 1000 requests per hour per user
- **Provisioning Status**: 100 requests per minute per user

Rate limit headers are included in responses:
```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1635454800
```

---

## Webhooks

The system can send webhooks for provisioning events:

### Webhook Events

- `organization.created`
- `organization.updated` 
- `organization.provisioning.started`
- `organization.provisioning.step.completed`
- `organization.provisioning.completed`
- `organization.provisioning.failed`

### Webhook Payload Example

```json
{
  "event": "organization.provisioning.completed",
  "timestamp": "2023-10-28T10:15:00Z",
  "data": {
    "organization_id": "550e8400-e29b-41d4-a716-446655440000",
    "organization_name": "Acme Corporation",
    "provisioning_duration": "15m",
    "steps_completed": 7
  }
}
```

---

## SDKs and Examples

### cURL Example
```bash
# Create organization
curl -X POST "https://api.example.com/multi-tenancy/organizations/" \
  -H "Authorization: Bearer $AUTH0_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "organization": {
      "name": "Test Corp",
      "slug": "test-corp"
    },
    "admin": {
      "email": "admin@test.com",
      "first_name": "Admin",
      "last_name": "User",
      "password": "SecurePass123!"
    }
  }'
```

### Python Example
```python
import requests

headers = {
    'Authorization': f'Bearer {auth0_token}',
    'Content-Type': 'application/json'
}

data = {
    "organization": {
        "name": "Test Corp",
        "slug": "test-corp"
    },
    "admin": {
        "email": "admin@test.com",
        "first_name": "Admin", 
        "last_name": "User",
        "password": "SecurePass123!"
    }
}

response = requests.post(
    'https://api.example.com/multi-tenancy/organizations/',
    json=data,
    headers=headers
)

if response.status_code == 201:
    org_data = response.json()
    print(f"Organization created: {org_data['organization']['id']}")
```

---

*For additional examples and integration patterns, see the [Developer Guide](../developer-guide.md).*