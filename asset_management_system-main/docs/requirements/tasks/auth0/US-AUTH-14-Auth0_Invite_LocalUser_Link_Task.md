# ✅ Task: Sync `local_user_id` from Auth0 Invitation to Internal DB via Webhook

## 📌 Goal

Ensure that when a user accepts an Auth0 **Organization invitation**, their Auth0 `user_id` is linked back to an **existing `users` table row** in the internal system using `local_user_id`.

## 🎯 Background

- We invite users via Auth0 Management API (`POST /api/v2/organizations/:id/invitations`)
- At invitation time, a **local user record** is created (with no Auth0 `user_id` yet)
- We want to sync the Auth0 `user_id` back to this row **after the user accepts the invite**
- The mapping is done via a custom field: `local_user_id`

## 🧩 Flow Overview

```mermaid
graph TD
    A[Backend sends invitation with local_user_id in app_metadata] --> B[User clicks invite link]
    B --> C[User signs up via Auth0]
    C --> D[Post-Login Action runs]
    D --> E[Webhook sends local_user_id + auth0_user_id to internal API]
    E --> F[Backend links auth0_user_id in users table]
```

## 🧱 Tasks & Implementation Steps

### 🔐 1. Backend: Send `local_user_id` in `app_metadata` when inviting

- Modify the invitation payload to include:

```json
"app_metadata": {
  "local_user_id": "12345",
  "company_id": "67890"
}
```

- Sample Python code:

```python
invitation_data['app_metadata'] = {
    'local_user_id': str(user.id),
    'company_id': company_id
}
```

### ⚙️ 2. Auth0 Post-Login Action: Call webhook with user info

```js
exports.onExecutePostLogin = async (event, api) => {
  const localUserId = event.user.app_metadata?.local_user_id;
  const auth0UserId = event.user.user_id;
  const email = event.user.email;
  const invitationId = event.request.query?.invitation;

  if (localUserId) {
    await fetch('https://your-backend.com/internal/auth0/link-user', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${event.secrets.WEBHOOK_TOKEN}`
      },
      body: JSON.stringify({
        local_user_id: localUserId,
        auth0_user_id: auth0UserId,
        email,
        invitation_id: invitationId
      })
    });
  }
};
```

> 🔐 Use `WEBHOOK_TOKEN` in Auth0 Secrets tab

### 🌐 3. Backend: Expose secure webhook endpoint

- Route: `POST /internal/auth0/link-user`

```json
{
  "local_user_id": "12345",
  "auth0_user_id": "auth0|abc123",
  "email": "raj@example.com",
  "invitation_id": "inv_abc123"
}
```

### 🧪 4. Test Scenarios

| Test Case | Expected Result |
|-----------|-----------------|
| ✅ Send invite | DB entry created with `local_user_id`, no `auth0_user_id` |
| ✅ Accept invite and login | Auth0 Action triggers, webhook is called |
| ✅ Webhook call succeeds | User row updated with `auth0_user_id`, status set to `ACTIVE` |
| 🛑 Skip `local_user_id` | Webhook is not called |
| 🛡 Invalid secret | Webhook rejects with 401 Unauthorized |
| ✅ Re-login (same user) | Webhook call can be ignored (idempotent logic) |

## 🔐 Secrets & Config

| Item | Description |
|------|-------------|
| `WEBHOOK_TOKEN` | Shared secret to authenticate webhook calls from Auth0 |
| `/internal/auth0/link-user` | Endpoint to receive user linkage requests |

## 🔄 Optional Enhancements

- Add `company_id` to token (for audit/tracking)
- Write audit log entries
- Enable Auth0 Log Stream for backup logging of `si` events

## ✅ Deliverables

- [ ] Auth0 Action deployed and tested
- [ ] Webhook route implemented and protected
- [ ] Invitation logic includes `app_metadata.local_user_id`
- [ ] Users table updates on first login
- [ ] All test cases pass

---
**Generated:** 2025-06-27
