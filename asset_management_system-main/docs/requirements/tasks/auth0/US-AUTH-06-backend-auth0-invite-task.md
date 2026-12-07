# Task: Auth0 Organization Invitation Integration

**Task ID:** US-AUTH-06

## 🎯 Objective

Implement backend functionality to invite new users to the application using Auth0's Organization Invitation API, ensuring a user record is created in the local database before sending the invitation.Already related class and funciton are avilable that not required

---

## 📦 Prerequisites

- Auth0 Management API credentials (client ID, client secret)
- If `company_id` is in the payload, use it.
- Else, extract `org_id` from JWT in `Authorization` header.
- If neither is available, use default values from .env_docker (COMPANY_UUID and ORG_ID).
- Create a user record in the local database with "Invite Sent" status.
- Trigger [Auth0 Organization Invitation API](https://auth0.com/docs/api/management/v2/organizations/post-invitations).
- Auth0 will send invitation email.
- When user accepts, the account is created and role is assigned.

---

## 🧩 Key API Used

**Endpoint:** `POST /api/v2/organizations/{id}/invitations`  
**Docs:** [Auth0 Org Invitation API](https://auth0.com/docs/api/management/v2/organizations/post-invitations)

---

## 🛠️ Backend Workflow

1. **Receive API request from frontend**:
### Request Payload
```json
{
  "email": "user@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "company_id": "COMPANY123" // Optional if token contains `org_id`
}
```

## Required Implementation Steps

### 1. Decode JWT from header if company_id is missing
```python
auth_header = request.META.get('HTTP_AUTHORIZATION', '')
if not auth_header.startswith('Bearer '):
    return Response({"error": "Authorization token required"}, status=400)

token = auth_header.split(' ')[1]
payload = validate_jwt(token)
org_id = payload.get('org_id')

# If org_id is not found in token, use default from settings
if not org_id:
    from django.conf import settings
    org_id = getattr(settings, 'ORG_ID', None)
    if not org_id:
        return Response({"error": "org_id missing in token and no default available"}, status=400)
```

### 2. Create user record in local database
```python
from django.utils import timezone
from asset_management_system.apps.assets.models import Company

# Try to find the company using the org_id
company = Company.objects.filter(organization_id=org_id).first()

# If company not found, try to use default company UUID from settings
if not company:
    from django.conf import settings
    import uuid
    company_uuid = getattr(settings, 'COMPANY_UUID', None)
    if company_uuid:
        try:
            company = Company.objects.filter(id=uuid.UUID(company_uuid)).first()
        except (ValueError, TypeError):
            # Invalid UUID format or None value
            pass

# Create user in local database with "Invite Sent" status
user = User.objects.create(
    email=email,
    username=email,  # Use email as username
    first_name=first_name,
    last_name=last_name,
    is_active=False,  # "Invite Sent" status
    invitation_sent_at=timezone.now(),
    company=company  # Set the company if found
)
```

### 3. Call Auth0 Management API
```python
auth0_client = get_auth0_management_client()
invitation = auth0_client.invite_user_to_org(
    email=email,
    name=f"{first_name} {last_name}",
    org_id=company_id or org_id,
    inviter_email=request.user.email,  # optional
    first_name=first_name,
    last_name=last_name,
    company_id=org_id  # Use org_id as company_id
)
```

### 4. **Trigger Auth0 Invitation API**:
```ts
POST https://<auth0-domain>/api/v2/organizations/{org_id}/invitations
Headers:
  Authorization: Bearer <management-api-token>

Body:
{
  "invitee": {
    "email": "user@example.com"
  },
  "inviter": {
    "name": "System Administrator"
  },
  "client_id": "<your-auth0-client-id>",
  "connection_id": "<your-auth0-db-connection-id>",
  "roles": ["rol_abc123"] // optional
}
```

### 5. Update local user with Auth0 invitation data
```python
# Update user with Auth0 invitation data
user.auth0_invitation_id = invitation.get('id')
user.save()
```

### 6. Return Response
```json
{
  "message": "Invitation sent successfully",
  "invitation_url": "https://auth0.com/...",
  "email": "user@example.com",
  "org_id": "ORG123",
  "local_user_id": "USER_UUID"
}
```

---

## 🔐 Security

- Ensure only authenticated users can trigger this API
- Validate email format before request
- Add rate-limiting to prevent abuse
- Log all attempts (successful or failed) for auditing

---

## 🧪 Testing Scenarios

- [ ] Invite new email address → should receive invite email and create local user record
- [ ] Invite existing email (already user) → should return proper error
- [ ] Unauthorized user triggers invite → must be blocked
- [ ] Missing fields in request → must return validation error
- [ ] Email already invited but not accepted → optional handling

---

## ✅ Deliverables

- [ ] New Django API endpoint (e.g., `POST /api/users/invite/`)
- [ ] Auth0 Management API client (with token caching)
- [ ] Org ID resolution logic via `companyId`
- [ ] Local user creation with "Invite Sent" status
- [ ] Role assignment included in invite payload
- [ ] Success and error response handling
- [ ] Unit tests for invitation logic
- [ ] Audit logging for invites

---

## 📋 User Model Structure

The User model includes the following Auth0-related fields:

```python
# Auth0 fields
auth0_user_id = models.CharField(
    _("Auth0 user ID"),
    max_length=255,
    blank=True,
    null=True,
    unique=True,
)
auth0_invitation_id = models.CharField(
    _("Auth0 invitation ID"),
    max_length=255,
    blank=True,
    null=True,
)
invitation_sent_at = models.DateTimeField(
    _("Invitation sent at"),
    blank=True,
    null=True,
)
invitation_accepted_at = models.DateTimeField(
    _("Invitation accepted at"),
    blank=True,
    null=True,
)
```

## 📋 Company Model Structure

The Company model includes the following Auth0-related field:

```python
# Auth0 fields
organization_id = models.CharField(
    _("Organization ID"),
    max_length=255,
    blank=True,
    null=True,
    help_text=_("Auth0 organization ID"),
)
```

## 📝 Notes

- Auth0 uses "org_id" in its API responses and metadata, which we consistently map to "company_id" in our local database.
- When a user accepts an invitation, their status will be updated from "Invite Sent" (is_active=False) to "Invite Accepted" (is_active=True).
- The invitation process creates a user record in the local database before sending the invitation to Auth0, ensuring we have a record of all invited users even before they accept.
- Default values for COMPANY_UUID and ORG_ID are available in the .env_docker file and can be used as fallbacks when company_id or org_id is not provided in the request or token.
