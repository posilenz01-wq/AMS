# Authentik Initial Setup — On-Premises AMS

This guide covers the complete Authentik configuration for the AMS on-premises deployment. Follow every section in order on a fresh Authentik instance.

---

## Overview

| Item | Value |
|------|-------|
| Authentik version | `2026.5.3` |
| Admin UI | `http://<host>:9080/if/admin/` |
| Initial setup wizard | `http://<host>:9080/if/flow/initial-setup/` |
| Applications | `admin_portal`, `tenant_portal` |
| Auth method | Username / password only (no SSO, no invitations) |
| Organization model | Authentik **Group** = AMS Organization (group name = org slug) |

### Two Applications, Two Flows

```
admin_portal  →  ams-admin-authentication  →  Identification → Password → Login
                  (no org screen)

tenant_portal →  ams-tenant-authentication →  Org Slug → Identification → Password → Login
                  (org slug is screen 1)
```

- Admin Portal users **cannot** log in to the Tenant Portal and vice versa.
- Only users created by AMS (via Admin Portal) are allowed to authenticate.
- The org slug entered at login is validated against Authentik groups and attached to the token.

---

## Prerequisites

- Docker Compose stack is up: `docker compose -f docker-compose.onprem.yml up -d`
- Authentik server is healthy: `http://<host>:9080/`
- `.env.onprem` file exists (copied from `.env.onprem.example`)
- Backend has `INFRA_PROVIDER=onpremise`

---

## Step 1 — First Boot: Create the Admin Account

1. Open `http://<host>:9080/if/flow/initial-setup/` in your browser.
2. Fill in the form:
   - **Email**: your devops admin email (e.g. `devops.admin@example.com`)
   - **Password**: strong password
3. Click **Continue**. You are now logged into the Authentik Admin UI.

> This creates the built-in `akadmin` superuser. Keep these credentials safe.

---

## Step 2 — Disable Self-Enrollment and Invitations

AMS manages all user creation through the Admin Portal. Authentik must not allow anyone to self-register.

### Disable the default enrollment flows

Authentik ships with two enrollment flows. Disable both:

1. Go to **Flows & Stages → Flows**.
2. Find **default-enrollment** → click the **Edit** (pencil) icon → toggle **Enabled** to **off** → **Update**.
3. Find **default-source-enrollment** → click **Edit** → toggle **Enabled** to **off** → **Update**.

> In Authentik 2026.x, invitation stages (`default-source-enrollment-invitation`) do **not** have an "Active" toggle at the stage level. Invitations are individual objects created under **Directory → Invitations** — disabling the enrollment flow above is sufficient to block all enrollment paths.

### Confirm invitations are disabled

1. Go to **Flows & Stages → Stages → Invitations**.
2. You should see **"No objects found"** and a yellow warning banner:
   > _Warning: No invitation stage is bound to any flow. Invitations will not work as expected._
3. This warning is the **desired state** — it confirms that no invitation flow is active and no one can be enrolled via invitation links.
4. If any invitation objects exist, delete them.
5. Do not create new invitations — AMS does not use the Authentik invitation flow.

> After completing steps above, only users already in the directory (created by AMS via the Admin Portal) can authenticate.

---

## Step 3 — Create an API Token

The AMS backend uses the Authentik REST API for user and group management.

1. Go to **Directory → Tokens and App passwords**.
2. Click **New Token**.
3. Fill in the dialog:
   - **Identifier**: `ams-backend-api-token`
   - **User**: `akadmin`
   - **Intent**: `API Token` _(Used to access the API programmatically)_
   - **Expiring**: toggle **off** _(it is ON by default — turn it off so the token never rotates)_
4. Click **Create Token**.
5. Back on the token list, click the **copy** icon in the Actions column to copy the secret key.
6. Set in `.env.onprem`:
   ```
   AUTHENTIK_API_TOKEN=<paste token here>
   ```

> You may see a pre-existing token named `ak-outpost-*` in the list. That token is managed by Authentik internally (for outpost communication) — leave it alone and create your own separate token as above.

---

## Step 4 — Password Management

There are three ways to manage user passwords in AMS. Understanding all three prevents confusion later.

### Path A — Direct password set (admin action, immediate)

Use this to set or reset a user's password directly from the Authentik Admin UI. No flow, no email, no link.

1. Go to **Directory → Users**.
2. Click on the user.
3. Click **Edit User**.
4. Fill in the **Password** and **Password (repeat)** fields.
5. Click **Update**.

The password takes effect immediately.

---

### Path B — "Set password" recovery link (admin-generated one-time link)

The **Set password** button on a user's profile page generates a one-time URL that the user visits to choose their own new password. The button is visible in the Admin UI but **does nothing until a recovery flow is configured on the brand**.

> Without a recovery flow, clicking "Set password" shows: _"To create a recovery link, set a recovery flow for the current brand."_ — this is the expected state before configuration.

#### Configure the recovery flow (do this once)

**Step 4a — Create a Password Change Stage**

1. Go to **Flows & Stages → Stages → Create**.
2. Type: **Password Stage**
3. **Name** (required): `ams-password-change`
4. Under **Stage-specific settings**, fill in the two required fields:

| Field | Value | Notes |
|-------|-------|-------|
| **Backends** (required) | Check **User database + standard password** only. Uncheck **User database + app passwords**, **User database + LDAP password**, and **User database + Kerberos password**. | All four are checked by default. On-prem AMS only uses the internal user database + standard password (same as Stage C `ams-password`), so remove the three unused backends. |
| **Configuration flow** (required) | Leave as `default-password-change (Change Password)` (pre-filled default). | This is the flow the user follows to actually set their new password. **Do not clear it** — if empty, the user will not be able to change their password. |

5. Click **Create**.

> In Authentik 2026.x the Password Stage form has no "Change flow / Stage type (Change vs Validate)" selector. The two required fields are **Backends** and **Configuration flow** as shown above.

**Step 4b — Create a User Write Stage**

1. Go to **Flows & Stages → Stages → Create**.
2. Type: **User Write Stage**
3. **Name** (required): `ams-user-write`
4. Under **Stage-specific settings**, set:

| Field | Value | Notes |
|-------|-------|-------|
| **User creation mode** | `Never create users` (default) | This stage is only bound into the recovery flow (Step 4c), where a user already exists — it should never create one. If no pending user is present, the stage should fail rather than silently create an account. |
| **Create users as inactive** | Off (default) | |
| **User type** | `External` | Default is **Internal**. AMS end users are not Authentik/enterprise staff, so this must be switched to **External**. |
| **User path template** | Leave blank (default) | |
| **Group** | Leave blank (default) | |

5. Click **Finish**.

**Step 4c — Create the Recovery Flow**

1. Go to **Flows & Stages → Flows → Create**.
2. Fill in the main fields (all marked `*` are required):

| Field | Value | Notes |
|-------|-------|-------|
| **Flow Name** (required) | `AMS Password Recovery` | |
| **Title** (required) | `AMS Password Recovery` | Shown as the title on the flow pages. |
| **Slug** (required) | `ams-recovery` | Visible in the URL. Must match exactly — it is referenced by the brand's Recovery flow. |
| **Designation** (required) | `Recovery` | Decides what the flow is used for. |
| **Authentication** (required) | `No requirement` | Required authentication level for this flow. A user following a recovery link is unauthenticated. |

3. Expand **Behavior settings** and leave all defaults:

| Field | Value |
|-------|-------|
| **Compatibility mode** | Off (default) |
| **Denied action** | `MESSAGE_CONTINUE` (default) |
| **Policy engine mode** | `ANY` (default) |

4. Expand **Appearance settings** and leave all defaults (Layout `Stacked`, Background empty).
5. Click **Create Flow**.
6. Open the flow → **Stage Bindings** tab → add:
   - Order `10` → `ams-password-change`
   - Order `20` → `ams-user-write`

**Step 4d — Assign recovery flow to the brand**

1. Go to **System → Brands**.
2. Click **Edit** on the default brand.
3. Set **Recovery flow** → `ams-recovery`.
4. Click **Update**.

After this, the **Set password** button on any user profile generates a working one-time link. Copy the link and send it to the user out-of-band (email, Slack, etc.).

> This is **not** self-service. Users do not see a "Forgot password?" link on the login page. Only an Authentik admin can generate the recovery link.

---

### Path C — Programmatic reset via AMS backend

When an admin resets a user's password through the AMS Admin Portal, the backend calls the Authentik REST API directly:

```
POST /api/v3/core/users/{id}/set_password/
Authorization: Bearer <AUTHENTIK_API_TOKEN>
Content-Type: application/json

{"password": "new_password"}
```

This is handled by `AuthentikManagementClient` in [backend/middleware/authentik_management.py](../../middleware/authentik_management.py). No Authentik UI action is required.

---

### akadmin account note

The `akadmin` user (Type: **Internal**, Superuser: **Yes**) is Authentik's built-in superuser. It is not an AMS user and cannot log in to either the Admin Portal or Tenant Portal. Its password is managed via Path A or Path B above, directly in the Authentik Admin UI.

---

## Step 5 — Create System Groups

Two groups gate access to each portal. All Admin Portal users must be in `ams-admin-users`; all Tenant Portal users must be in `ams-tenant-users`.

> Org-level groups (one per organization) are created automatically by AMS when an org is created. You only need to create these two system groups manually.

1. Go to **Directory → Groups → Create**.
2. Create group 1:
   - **Name**: `ams-admin-users`
   - **Is Superuser**: off
   - Click **Create**
3. Create group 2:
   - **Name**: `ams-tenant-users`
   - **Is Superuser**: off
   - Click **Create**

When AMS creates an Admin Portal user, the backend automatically adds them to `ams-admin-users`. Tenant users go into `ams-tenant-users` and their organization group.

---

## Step 6 — Create Policies

Policies are reusable logic blocks. Create all four below before building flows or applications.

### Policy 1: `ams-validate-org-slug`

Checks that the org slug entered on the login screen matches an existing Authentik group.

1. Go to **Customization → Policies → Create**.
2. Type: **Expression Policy**
3. Name: `ams-validate-org-slug`
4. Expression:
   ```python
   from authentik.core.models import Group

   slug = request.context.get("prompt_data", {}).get("organization_slug", "").strip().lower()

   if not slug:
       ak_message("Organization slug is required.")
       return False

   # Exclude system groups from org lookup
   SYSTEM_GROUPS = {"ams-admin-users", "ams-tenant-users"}
   if slug in SYSTEM_GROUPS:
       ak_message("Organization not found. Please check your slug.")
       return False

   if not Group.objects.filter(name=slug).exists():
       ak_message("Organization not found. Please check your slug.")
       return False

   return True
   ```
5. Click **Finish**.

---

### Policy 2: `ams-validate-user-org-membership`

After the user enters their email/username, this policy confirms they actually belong to the org they claimed.

1. Go to **Customization → Policies → Create**.
2. Type: **Expression Policy**
3. Name: `ams-validate-user-org-membership`
4. Expression:
   ```python
   from authentik.core.models import Group

   slug = request.context.get("prompt_data", {}).get("organization_slug", "").strip().lower()
   pending_user = request.context.get("pending_user")

   if not pending_user or not slug:
       ak_message("Unable to verify organization membership.")
       return False

   try:
       group = Group.objects.get(name=slug)
   except Group.DoesNotExist:
       ak_message("Organization not found.")
       return False

   if not pending_user.ak_groups.filter(pk=group.pk).exists():
       ak_message("You are not a member of this organization.")
       return False

   return True
   ```
5. Click **Finish**.

---

### Policy 3: `ams-admin-users-only`

Gates the Admin Portal application to members of `ams-admin-users`.

> **Note (Authentik 2026.x):** The "Group Membership Policy" type no longer exists. Use an **Expression Policy** instead.

1. Go to **Customization → Policies → Create**.
2. Type: **Expression Policy**
3. Name: `ams-admin-users-only`
4. Expression:
   ```python
   from authentik.core.models import Group

   try:
       group = Group.objects.get(name="ams-admin-users")
   except Group.DoesNotExist:
       return False

   return request.user.ak_groups.filter(pk=group.pk).exists()
   ```
5. Click **Finish**.

---

### Policy 4: `ams-tenant-users-only`

Gates the Tenant Portal application to members of `ams-tenant-users`.

> **Note (Authentik 2026.x):** The "Group Membership Policy" type no longer exists. Use an **Expression Policy** instead.

1. Go to **Customization → Policies → Create**.
2. Type: **Expression Policy**
3. Name: `ams-tenant-users-only`
4. Expression:
   ```python
   from authentik.core.models import Group

   try:
       group = Group.objects.get(name="ams-tenant-users")
   except Group.DoesNotExist:
       return False

   return request.user.ak_groups.filter(pk=group.pk).exists()
   ```
5. Click **Finish**.

---

### Policy 5: `ams-store-org-slug-in-session`

Relays the org slug entered on the login screen into the Django session so it is still reachable later, when the OAuth2 authorization/consent flow generates the token claims.

> **Why this is needed:** The org-slug Prompt stage runs inside the `ams-tenant-authentication` flow, but token claims are generated later during a separate flow execution (the provider's Authorization Flow, `default-provider-authorization-implicit-consent`) with its own independent context. `prompt_data` from the login screen is never visible there. Worse, **Scope Mappings** (used in Step 7 to build claims) are evaluated with a `PolicyRequest` as `request` — the **same wrapper Expression Policies get**, not a plain Django `HttpRequest` as earlier assumed here. `PolicyRequest` exposes a `.context` dict and an `.http_request` attribute (the real Django request, with `.session`), but does **not** expose `.session` directly — a Scope Mapping expression that tries `request.session.get(...)` throws `AttributeError: 'PolicyRequest' object has no attribute 'session'` on every evaluation (logged under **Events → Logs**, message "Failed to execute property mapping") and the claim is silently dropped **entirely** (the key is absent from the token, not merely `null`). This policy — itself an Expression Policy, evaluated with the same `PolicyRequest` wrapper — copies the slug into `request.http_request.session`, a plain Django session that both flow executions share for the same browser session. The Scope Mapping in Step 7 must read it back the same way, via `request.http_request.session.get(...)`, **not** `request.session.get(...)`.

1. Go to **Customization → Policies → Create**.
2. Type: **Expression Policy**
3. Name: `ams-store-org-slug-in-session`
4. Expression:
   ```python
   slug = request.context.get("prompt_data", {}).get("organization_slug", "").strip().lower()
   if slug:
       request.http_request.session["ams_organization_slug"] = slug
   return True
   ```
5. Click **Finish**.

> This policy always returns `True` — it exists to record a side effect, not to gate progression. When binding it in Step 9, leave **Failure Result** as `Pass` (do **not** set it to `Don't Pass`).

---

## Step 7 — Create Property Mappings (Custom Token Claims)

These inject extra claims into the OIDC token so the AMS backend receives org context.

Go to **Customization → Property Mappings → Create** for each mapping below.

> **Note (Authentik 2026.x):** In the "Choose Property Mapping Type" dialog, select **Scope Mapping** ("Map an OAuth Scope to users properties"). This is the correct type for injecting custom claims into OIDC tokens.

### Mapping 1: `ams-orgs-list`

Returns the list of organization slugs the user belongs to (excludes system groups).

- **Type**: `Scope Mapping`
- **Name**: `ams-orgs-list`
- **Scope name**: `ams_claims`
- **Description**: List of org slugs user belongs to
- **Expression**:
  ```python
  SYSTEM_GROUPS = {"ams-admin-users", "ams-tenant-users"}
  org_slugs = [
      g.name
      for g in request.user.ak_groups.all()
      if g.name not in SYSTEM_GROUPS
  ]
  return {"orgs": org_slugs}
  ```

Click **Finish**.

---

### Mapping 2: `ams-current-org`

Returns the org slug, group PK, and org UUID from the current login session (only populated in tenant_portal flow).

> **Important:** Scope Mappings receive a `PolicyRequest` as `request` — the same wrapper Expression Policies get, **not** a plain Django `HttpRequest`. Do not write `request.context.get("prompt_data", ...)` here; `PolicyRequest.context` from this flow execution never has the login screen's `prompt_data` (see Step 6, Policy 5's note for why). Also do **not** write `request.session.get(...)` directly — `PolicyRequest` has no `.session` attribute and this throws `AttributeError: 'PolicyRequest' object has no attribute 'session'` on every evaluation, silently dropping the whole claim (confirmed via **Events → Logs**, message "Failed to execute property mapping"). Instead, read the slug back from `request.http_request.session` — the real Django request nested inside `PolicyRequest` — where Policy 5 (`ams-store-org-slug-in-session`, created in Step 6) placed it earlier in the same login.

- **Type**: `Scope Mapping`
- **Name**: `ams-current-org`
- **Scope name**: `ams_claims`
- **Description**: Current login org slug, pk, and org_id
- **Expression**:
  ```python
  from authentik.core.models import Group

  slug = request.http_request.session.get("ams_organization_slug")

  if slug:
      try:
          group = Group.objects.get(name=slug)
          return {
              "current_org_slug": group.name,
              "current_org_pk": str(group.pk),
              "org_id": str(group.pk),
          }
      except Group.DoesNotExist:
          pass

  return {"current_org_slug": None, "current_org_pk": None, "org_id": None}
  ```
  `current_org_pk` and `org_id` are always equal — Authentik's `Group` model uses a UUID (`group_uuid`) as its primary key, so `str(group.pk)` is already a UUID string (unlike Authentik's `User`, which keeps an integer `pk` and stores its UUID in a separate `uuid` field). `org_id` is provided as a literal-named duplicate because `resolve_org_id_from_payload()` (`backend/apps/multi_tenancy/helper.py`) checks that key name first for every token type in the app.

Click **Finish**.

---

## Step 8 — Create Stages

Stages are the individual steps inside an authentication flow.

### Stage A: `ams-org-slug-prompt` (Prompt Stage)

This is the first screen in the Tenant Portal login — the org slug field.

**First, create the prompt field:**

1. Go to **Flows & Stages → Stages → Prompts → Create**.
2. Fill in:
   - **Field key**: `organization_slug`
   - **Label**: `Organization Slug`
   - **Type**: `Text: Simple Text input` _(in older versions this was called "Text (short)")_
   - **Placeholder**: `Enter your organization slug`
   - **Required**: on
   - **Order**: `0`
3. Click **Finish**.

**Then, create the Prompt Stage:**

1. Go to **Flows & Stages → Stages → Create**.
2. Type: **Prompt Stage**
3. Name: `ams-org-slug-prompt`
4. **Fields** — the UI auto-moves all available fields into "Selected". You must fix this:
   - Use the `«` (remove all) button to move everything back to "Available".
   - Then select **only** `ams-org-slug-prompt ("organization_slug" …)` and use `>` to move it to "Selected".
   - All password/invitation/setup fields should remain in "Available" (not selected).
5. **Validation Policies** — similarly, the UI may show pre-selected items. Fix this:
   - Ensure "Selected Policies" contains **only** `ams-validate-org-slug`.
   - If `ams-validate-org-slug` is in "Available", select it and click `>` to move it to "Selected".
   - Remove any other policies that were auto-selected.
6. Click **Create**.

---

### Stage B: `ams-identification` (Identification Stage — shared)

Standard username/email entry, no SSO sources.

1. Go to **Flows & Stages → Stages → Create**.
2. Type: **Identification Stage**
3. **Name**: `ams-identification`

**Stage-specific settings:**

| Field | Value |
|-------|-------|
| **User Fields** | Check **Username** and **Email**. Leave **UPN** unchecked. |
| **Password stage** | Leave empty (password is a separate stage, not inline). |
| **Captcha stage** | Leave empty. |
| **Case insensitive matching** | On (default — leave as-is). |
| **Pretend user exists** | On (default — leave as-is; prevents username enumeration). |
| **Show matched user** | On (default — leave as-is). |
| **Enable "Remember me on this device"** | Off (default — leave as-is). |

**Source settings:**

| Field | Value |
|-------|-------|
| **Sources** | Leave "Selected Sources" empty (0 items). Do not move anything from Available to Selected. |
| **Show sources' labels** | Off (default). |

**Flow settings:**

| Field | Value |
|-------|-------|
| **Passwordless flow** | Leave empty. |
| **Enrollment flow** | Leave empty. |
| **Recovery flow** | Leave empty. |

4. Click **Create**.

---

### Stage C: `ams-password` (Password Stage — shared)

Standard password input.

1. Go to **Flows & Stages → Stages → Create**.
2. Type: **Password Stage**
3. **Name**: `ams-password`

**Stage-specific settings:**

| Field | Value |
|-------|-------|
| **Backends** | Check **User database + standard password** only. Uncheck **User database + app passwords**, **User database + LDAP password**, and **User database + Kerberos password**. All four are checked by default — remove the three that are not needed. |
| **Configuration flow** | Leave as `default-password-change (Change Password)` (pre-filled default). |
| **Failed attempts before cancel** | `5` (default — leave as-is). |
| **Allow Show Password** | Off (default — leave as-is). |

4. Click **Create**.

---

### Stage D: `ams-user-login` (User Login Stage — shared)

Creates the authenticated session.

1. Go to **Flows & Stages → Stages → Create**.
2. Type: **User Login Stage**
3. **Name**: `ams-user-login`

**Stage-specific settings:**

| Field | Value | Notes |
|-------|-------|-------|
| **Session duration** | `seconds=0` | Session expires when the browser is closed (default). |
| **Stay signed in offset** | `seconds=0` | No "stay signed in" option is shown to the user (default). |
| **Remember device** | `days=30` | Leave as default. |
| **Network binding** | `No binding` | Change from the default "Bind ASN". On-premises users may be behind NAT or VPN; ASN binding would invalidate sessions on network changes. |
| **GeoIP binding** | `No binding` | Change from the default "Bind Continent". GeoIP binding is not meaningful in an on-premises intranet deployment. |
| **Terminate other sessions** | Off | Default — leave as-is. |

4. Click **Create**.

---

### Stage E: `ams-user-logout` (User Logout Stage — shared)

Ends the Authentik SSO session on logout. Bound into the shared invalidation flow created in Step 9, Flow 3 — see that section for why this stage is required.

1. Go to **Flows & Stages → Stages → Create**.
2. Type: **User Logout Stage**
3. **Name**: `ams-user-logout`
4. Leave all defaults (this stage has no required stage-specific settings).
5. Click **Create**.

---

## Step 9 — Create Authentication Flows

### Flow 1: `ams-admin-authentication` (Admin Portal — no org screen)

1. Go to **Flows & Stages → Flows → Create**.
2. Fill in the main fields:

| Field | Value |
|-------|-------|
| **Flow Name** | `AMS Admin Authentication` |
| **Title** | `ams-admin-authentication` _(shown as the heading on the login page)_ |
| **Slug** | `ams-admin-authentication` |
| **Designation** | `Authentication` |
| **Authentication** | `Require no authentication` _(was "Require unauthenticated" in older versions)_ |

3. Expand **Behavior settings** and set:

| Field | Value |
|-------|-------|
| **Compatibility mode** | Off (default) |
| **Denied action** | `MESSAGE_CONTINUE` (default) |
| **Policy engine mode** | `ANY` (default) |

4. Expand **Appearance settings** and leave all defaults:

| Field | Value |
|-------|-------|
| **Layout** | `Stacked` (default) |
| **Background** | Leave empty |

5. Click **Create Flow**.

**Add Stage Bindings** — open `ams-admin-authentication` → **Stage Bindings** tab → **Create** (repeat for each row below).

The binding dialog is a 2-step wizard:

**Step 1 — Choose Stage Type:**
- Select **Bind existing stage** (already selected by default) → click **Next**.

**Step 2 — Create Binding:** fill in the fields per the table below, leave everything else at its default, then click **Create**.

| Order | Stage | Evaluate when flow is planned | Evaluate when stage is run | Invalid response behavior |
|-------|-------|-------------------------------|----------------------------|---------------------------|
| 10 | `ams-identification` | Off (default) | On (default) | `RETRY` (default) |
| 20 | `ams-password` | Off (default) | On (default) | `RETRY` (default) |
| 30 | `ams-user-login` | Off (default) | On (default) | `RETRY` (default) |

> "Evaluate when stage is run" is the renamed form of the old "Evaluate on request" option.

---

### Flow 2: `ams-tenant-authentication` (Tenant Portal — org slug first)

1. Go to **Flows & Stages → Flows → Create**.
2. Fill in the main fields:

| Field | Value |
|-------|-------|
| **Flow Name** | `AMS Tenant Authentication` |
| **Title** | `ams-tenant-authentication` |
| **Slug** | `ams-tenant-authentication` |
| **Designation** | `Authentication` |
| **Authentication** | `Require no authentication` |

3. Expand **Behavior settings** and leave all defaults:

| Field | Value |
|-------|-------|
| **Compatibility mode** | Off (default) |
| **Denied action** | `MESSAGE_CONTINUE` (default) |
| **Policy engine mode** | `ANY` (default) |

4. Expand **Appearance settings** and leave all defaults:

| Field | Value |
|-------|-------|
| **Layout** | `Stacked` (default) |
| **Background** | Leave empty |

5. Click **Create Flow**.

**Add Stage Bindings** — open `ams-tenant-authentication` → **Stage Bindings** tab → **Create** (repeat for each row below).

The binding dialog is a 2-step wizard:

**Step 1 — Choose Stage Type:**
- Select **Bind existing stage** (already selected by default) → click **Next**.

**Step 2 — Create Binding:** fill in the fields per the table below, leave everything else at its default, then click **Create**.

| Order | Stage | Evaluate when flow is planned | Evaluate when stage is run | Invalid response behavior |
|-------|-------|-------------------------------|----------------------------|---------------------------|
| 10 | `ams-org-slug-prompt` | Off (default) | On (default) | `RETRY` (default) |
| 20 | `ams-identification` | Off (default) | On (default) | `RETRY` (default) |
| 30 | `ams-password` | Off (default) | On (default) | `RETRY` (default) |
| 40 | `ams-user-login` | Off (default) | On (default) | `RETRY` (default) |

**Policy Binding 1 — Validate org exists (bind to order-20 identification):**

> Runs **after** the user submits the org slug and **before** the identification (email) screen appears. Blocks progression if the org slug does not match any group. Uses `ams-validate-org-slug` (already created in Step 6).

1. On the **Stage Bindings** tab, expand the **order-20 `ams-identification`** row (`>` chevron).
2. Click **Create or bind...** → under **Bind Existing...** select **Bind an existing policy** → **Next**.
3. Fill in:

| Field | Value | Notes |
|-------|-------|-------|
| **Policy** | `ams-validate-org-slug` | Type to search. |
| **Enabled** | On | |
| **Negate Result** | Off | |
| **Order** | `0` | |
| **Timeout** | `30` (default) | |
| **Failure Result** | `Don't Pass` | Explicitly select — default may be "Pass". |

4. Click **Create**.

---

**Policy Binding 1b — Store org slug in session (same order-20 binding, runs after the slug is validated):**

> Copies the org slug into the Django session so it survives into the separate authorization/consent flow that generates token claims (see Step 6, Policy 5, and Step 7, Mapping 2 for why this is necessary).

1. On the **Stage Bindings** tab, expand the **order-20 `ams-identification`** row (`>` chevron) if not already expanded.
2. Click **Create or bind...** → under **Bind Existing...** select **Bind an existing policy** → **Next**.
3. Fill in:

| Field | Value | Notes |
|-------|-------|-------|
| **Policy** | `ams-store-org-slug-in-session` | Type to search. |
| **Enabled** | On | |
| **Negate Result** | Off | |
| **Order** | `10` | Runs after `ams-validate-org-slug` (order 0), so only a confirmed-valid slug is stored. |
| **Timeout** | `30` (default) | |
| **Failure Result** | `Pass` | This policy always returns `True` — leave as `Pass`, do **not** set `Don't Pass`. |

4. Click **Create**.

---

**Policy Binding 2 — Validate user ↔ org membership (bind to order-30 password):**

> Runs **after** the user submits their email/username and **before** the password screen appears. At this point `pending_user` is set and org membership can be checked. Uses `ams-validate-user-org-membership` (already created in Step 6).
>
> **Do not bind this to order-20 (identification).** Policies on a stage binding run before that stage is shown, so at order-20 the user has not yet entered their username — `pending_user` is always `None` and the policy always fails.

1. On the **Stage Bindings** tab, expand the **order-30 `ams-password`** row (`>` chevron).
2. Click **Create or bind...** → under **Bind Existing...** select **Bind an existing policy** → **Next**.
3. Fill in:

| Field | Value | Notes |
|-------|-------|-------|
| **Policy** | `ams-validate-user-org-membership` | Type to search. |
| **Enabled** | On | |
| **Negate Result** | Off | |
| **Order** | `0` | |
| **Timeout** | `30` (default) | |
| **Failure Result** | `Don't Pass` | Explicitly select — default may be "Pass". |

4. Click **Create**.

After both bindings are in place, the tenant login flow enforces checks at every transition:

```
Screen 1: org slug entered
  → ams-validate-org-slug (stage binding on order-20, policy order 0): org must exist
  → ams-store-org-slug-in-session (stage binding on order-20, policy order 10): slug saved to session
Screen 2: email/username entered
  → ams-validate-user-org-membership (stage binding on order-30): user must be in that org
Screen 3: password entered → login
```

---

### Flow 3: `ams-invalidation` (shared logout flow)

Both providers (`ams-admin-provider`, `ams-provider`) are assigned this flow as their **Invalidation Flow** in Step 10.

> **Why a custom flow, not a built-in one:** app-initiated ("RP-initiated") OIDC logout always runs the *provider's* Invalidation Flow. The pre-filled default, `default-provider-invalidation-flow`, has **no stages bound** — it ends only the application session, leaves the main Authentik SSO cookie alive (so the next visit silently re-authenticates), and shows its own "You've logged out of `<app>`" page instead of redirecting back to the portal. Do **not** switch the provider to `default-invalidation-flow` either — that flow is meant for logout initiated *from within Authentik itself* and does not reliably end the session when assigned to a provider ([goauthentik/authentik#16489](https://github.com/goauthentik/authentik/issues/16489)). The supported fix is a **custom Invalidation flow with a User Logout stage**, assigned to the provider.

1. Go to **Flows & Stages → Flows → Create**.
2. Fill in the main fields:

| Field | Value | Notes |
|-------|-------|-------|
| **Flow Name** (required) | `AMS Invalidation` | |
| **Title** (required) | `ams-invalidation` | |
| **Slug** (required) | `ams-invalidation` | Referenced by both providers' Invalidation Flow field in Step 10. |
| **Designation** (required) | `Invalidation` | |
| **Authentication** (required) | `No requirement` | Matches the built-in `default-provider-invalidation-flow` (source value `authentication: none`) — a user reaching this flow is still logged in to the app being logged out of, so no re-authentication should be demanded. |

3. Expand **Behavior settings** and leave all defaults (same as the other AMS flows: Compatibility mode Off, Denied action `MESSAGE_CONTINUE`, Policy engine mode `ANY`).
4. Expand **Appearance settings** and leave all defaults.
5. Click **Create Flow**.
6. Open `ams-invalidation` → **Stage Bindings** tab → **Bind existing stage** → Stage `ams-user-logout` (created in Step 8, Stage E) → Order `0` → leave the rest at default → **Create**.

After this, one `ams-invalidation` flow (with `ams-user-logout` bound) serves **both** the admin and tenant providers — set as the Invalidation Flow for each in Step 10.

---

## Step 10 — OAuth2 Provider Reference Values

> **Important (Authentik 2026.x):** Do NOT create providers here as a standalone step. The Application wizard in Step 11 creates the provider inline in Wizard Step 3. If you create a provider here first with the same name, the wizard in Step 11 will fail because it cannot create a second provider with the same name — and there is no "select existing provider" option in the wizard.
>
> Use the tables below as a **reference** when filling in the provider form inside the Step 11 wizard (Wizard Step 3). Do not navigate to Applications → Providers → Create.

### Provider 1: `ams-admin-provider` (Admin Portal)

1. Go to **Applications → Providers → Create**.
2. Type: **OAuth2/OpenID Provider** → click **Next**.

**Main fields:**

| Field | Value | Notes |
|-------|-------|-------|
| **Provider Name** | `ams-admin-provider` | |
| **Authorization Flow** | `default-provider-authorization-implicit-consent` | Required field at the top — must be set. |

**Protocol settings:**

| Field | Value | Notes |
|-------|-------|-------|
| **Client Type** | `Public` | **Must be Public, not Confidential.** The admin frontend is a browser SPA — it cannot securely store a client_secret. Using Confidential causes `invalid_client` on every token exchange because the SPA sends no secret. PKCE (enforced automatically for Public clients) provides the security instead. |
| **Client ID** | (auto-generated — leave as-is) | The UI generates a secure random string. **Do not overwrite it.** Copy the generated value and set it as `VITE_AUTHENTIK_CLIENT_ID` in `admin_frontend/.env.onprem`. |
| **Client Secret** | (not shown — Public clients have no secret) | Public clients use PKCE instead of a client secret. |
| **Grant Types** | `Authorization Code`, `Refresh token` only | All 7 are checked by default. Uncheck: **Implicit**, **Hybrid**, **Client credentials**, **Password**, **Device-code**. Keep only **Authorization Code** and **Refresh token**. |
| **Redirect URIs/Origins** | Add each URL as a separate entry using **+ Add entry**: | |

Redirect URIs to add (click **+ Add entry** once per line):
```
http://<ADMIN_FRONTEND_HOST>/
http://<ADMIN_FRONTEND_HOST>/callback
http://<ADMIN_FRONTEND_HOST>/silent-renew.html
http://<ADMIN_FRONTEND_HOST>/admin/
http://<ADMIN_FRONTEND_HOST>/admin/callback
http://<ADMIN_FRONTEND_HOST>/admin/silent-renew.html
```

> **Post-logout redirect:** each entry in this list has its own **Type**
> dropdown (`Authorization` or `Post Logout`) — Authentik 2026.5.x validates
> `post_logout_redirect_uri` **only** against entries typed `Post Logout`, not
> against any matching URL that happens to be typed `Authorization`. Adding
> `http://<ADMIN_FRONTEND_HOST>/admin/` once as `Authorization` (for the app's
> normal redirect/CORS-origin needs) is **not enough** — you must also **click
> "+ Add entry" again** and add a **second, separate row with the identical
> URL but Type set to `Post Logout`**. On logout the admin frontend sends
> `VITE_AUTHENTIK_POST_LOGOUT_REDIRECT_URI` (default
> `http://<ADMIN_FRONTEND_HOST>/admin/`), which must **exactly** match a
> `Post Logout`-typed entry — otherwise Authentik silently drops it and falls
> back to its own default target, which strands the user in one of two ways:
> a `/if/session-end/ams-admin/` "Not Found" page, **or** — if the provider's
> Invalidation Flow is the custom `ams-invalidation` flow (see Step 9, Flow 3)
> — a bounce to Authentik's generic `default-authentication-flow` login screen
> with `?next=%2F`, since the session was already ended by the `ams-user-logout`
> stage before the (dropped) redirect target could be used. Keep both the
> `Authorization`-typed and `Post Logout`-typed entries for
> `http://<ADMIN_FRONTEND_HOST>/admin/` in the list.

| Field | Value | Notes |
|-------|-------|-------|
| **Logout URI** | Leave empty | This is the OIDC **back-channel** logout endpoint, not the browser post-logout redirect — leave it empty. |
| **Signing Key** | `authentik Self-signed Certificate` | Pre-filled — leave as-is. |

**Advanced flow settings** (expand this section):

| Field | Value | Notes |
|-------|-------|-------|
| **Authentication Flow** | `ams-admin-authentication` | This is where the auth flow is set — it moved here in 2026.x. |
| **Invalidation Flow** | `ams-invalidation` | **Change this from the pre-filled `default-provider-invalidation-flow`.** That default flow has no stages bound to it — RP-initiated logout (react-oidc-context's `signoutRedirect()`) will show a "logged out of application" page but leave the Authentik SSO session cookie alive, so the next login silently re-authenticates. Use the custom `ams-invalidation` flow created in Step 9, Flow 3 (it has the `ams-user-logout` stage bound, which actually ends the session). **Do not** select `default-invalidation-flow` instead — see the note in Step 9, Flow 3. |

**Advanced protocol settings** (expand this section):

| Field | Value | Notes |
|-------|-------|-------|
| **Access Code Validity** | `minutes=1` | Leave as default. |
| **Access Token Validity** | `hours=1` | Default is `minutes=5` — **change to `hours=1`**. |
| **Refresh Token Validity** | `days=30` | Leave as default. |
| **Refresh Token Threshold** | `hours=1` | Leave as default. |
| **Scopes** | `ams-current-org`, `ams-orgs-list`, plus the three pre-selected default OpenID mappings (`openid`, `email`, `profile`) | The UI shows "3 items selected" by default (the standard OpenID mappings). Additionally move **`ams-current-org`** and **`ams-orgs-list`** from Available to Selected. Do not add `offline_access` here — it is a built-in scope handled by the `Refresh token` grant type. |
| **Encryption Key** | Leave empty | |
| **Subject Mode** | `Based on the User's UUID` | Default is "Based on the User's hashed ID" — **change this to "Based on the User's UUID"**. |
| **Include claims in id_token** | On (default) | Leave as-is. |
| **Issuer mode** | `Each provider has a different issuer, based on the application slug` (default) | Leave as-is. |
| **Federated OIDC Sources** | 0 selected (leave empty) | |
| **Federated OAuth2/OpenID Providers** | 0 selected (leave empty) | |

3. Click **Create**.

> After creation, open the provider and copy the **Client Secret** from the provider details page. Set it in `.env.onprem` as `OIDC_RP_CLIENT_SECRET_ADMIN`.

---

### Provider 2: `ams-provider` (Tenant Portal)

1. Go to **Applications → Providers → Create**.
2. Type: **OAuth2/OpenID Provider** → click **Next**.

**Main fields:**

| Field | Value | Notes |
|-------|-------|-------|
| **Provider Name** | `ams-provider` | |
| **Authorization Flow** | `default-provider-authorization-implicit-consent` | Required field at the top — must be set. |

**Protocol settings:**

| Field | Value | Notes |
|-------|-------|-------|
| **Client Type** | `Public` | |
| **Client ID** | (auto-generated — leave as-is) | The UI generates a secure random string. **Do not overwrite it.** Copy the generated value and set it as `VITE_AUTHENTIK_CLIENT_ID` in `frontend/.env.onprem`. |
| **Client Secret** | (not shown for public clients) | Public clients have no secret. PKCE (S256) is enforced automatically. |
| **Grant Types** | `Authorization Code`, `Refresh token` only | Uncheck: **Implicit**, **Hybrid**, **Client credentials**, **Password**, **Device-code**. |
| **Redirect URIs/Origins** | Add each using **+ Add entry**: | |

Redirect URIs to add:
```
http://<TENANT_FRONTEND_HOST>/
http://<TENANT_FRONTEND_HOST>/callback
http://<TENANT_FRONTEND_HOST>/silent-renew.html
```

> **Post-logout redirect:** each entry in this list has its own **Type**
> dropdown (`Authorization` or `Post Logout`) — Authentik 2026.5.x validates
> `post_logout_redirect_uri` **only** against entries typed `Post Logout`, not
> against any matching URL that happens to be typed `Authorization`. Adding
> `http://<TENANT_FRONTEND_HOST>/` once as `Authorization` is **not enough** —
> you must also **click "+ Add entry" again** and add a **second, separate
> row with the identical URL but Type set to `Post Logout`**. On logout the
> tenant frontend sends `VITE_AUTHENTIK_POST_LOGOUT_REDIRECT_URI` (default
> `http://<TENANT_FRONTEND_HOST>/`), which must **exactly** match a
> `Post Logout`-typed entry — otherwise Authentik silently drops it and falls
> back to its own default target, which strands the user in one of two ways:
> a `/if/session-end/ams/` "Not Found" page, **or** — if the provider's
> Invalidation Flow is the custom `ams-invalidation` flow (see Step 9, Flow 3)
> — a bounce to Authentik's generic `default-authentication-flow` login screen
> with `?next=%2F`, since the session was already ended by the `ams-user-logout`
> stage before the (dropped) redirect target could be used. Keep both the
> `Authorization`-typed and `Post Logout`-typed entries for
> `http://<TENANT_FRONTEND_HOST>/` in the list.

| Field | Value | Notes |
|-------|-------|-------|
| **Logout URI** | Leave empty | This is the OIDC **back-channel** logout endpoint, not the browser post-logout redirect — leave it empty. |
| **Signing Key** | `authentik Self-signed Certificate` | Pre-filled — leave as-is. |

**Advanced flow settings:**

| Field | Value | Notes |
|-------|-------|-------|
| **Authentication Flow** | `ams-tenant-authentication` | |
| **Invalidation Flow** | `ams-invalidation` | **Change this from the pre-filled `default-provider-invalidation-flow`.** That default flow has no stages bound to it and won't end the Authentik SSO session on logout — see the note on the `ams-admin-provider` above. Both providers share the same `ams-invalidation` flow from Step 9, Flow 3. |

**Advanced protocol settings:**

| Field | Value | Notes |
|-------|-------|-------|
| **Access Code Validity** | `minutes=1` | Leave as default. |
| **Access Token Validity** | `hours=1` | Default is `minutes=5` — **change to `hours=1`**. |
| **Refresh Token Validity** | `days=30` | Leave as default. |
| **Refresh Token Threshold** | `hours=1` | Leave as default. |
| **Scopes** | Keep the 3 pre-selected defaults + add **`ams-current-org`** and **`ams-orgs-list`** | Same as admin provider — move both AMS mappings from Available to Selected. |
| **Encryption Key** | Leave empty | |
| **Subject Mode** | `Based on the User's UUID` | **Change from default** ("Based on the User's hashed ID"). |
| **Include claims in id_token** | On (default) | Leave as-is. |
| **Issuer mode** | `Each provider has a different issuer, based on the application slug` (default) | Leave as-is. |
| **Federated OIDC Sources** | 0 selected (leave empty) | |
| **Federated OAuth2/OpenID Providers** | 0 selected (leave empty) | |

3. Click **Create**.

---

## Step 11 — Create Applications

> **Note (Authentik 2026.x):** Application creation is now a **5-step wizard** that covers the application details, provider linking, bindings, and review in one flow. The old single-form create no longer exists.

### Application 1: `ams-admin` (Admin Portal)

Go to **Applications → Applications → Create**.

---

**Wizard Step 1 — Application:**

| Field | Value | Notes |
|-------|-------|-------|
| **Application Name** | `AMS Admin` | |
| **Slug** | `ams-admin` | Auto-filled from the name — verify it matches exactly. |
| **Group** | Leave empty | |
| **Policy engine mode** | `ANY` (default) | Leave as-is. |

Expand **UI Settings**:

| Field | Value | Notes |
|-------|-------|-------|
| **Launch URL** | `http://<ADMIN_FRONTEND_HOST>/` | Replace with the actual host. If left empty, Authentik extracts it from the provider. |
| **Open in new tab** | Off (default) | Leave as-is. |
| **Hide from Application Dashboard** | Off (default) | Leave as-is. |
| **Icon** | Leave empty | |
| **Publisher** | Leave empty | |
| **Description** | Leave empty | |

Click **Next**.

---

**Wizard Step 2 — Choose a Provider:**

> **Note:** This step asks you to choose a **provider type to create inline** — it does not let you select an existing provider. The providers created separately in Step 10 will not appear here. You will configure the new provider in Step 3 of this wizard using the same values from Step 10. The orphaned providers from Step 10 can be deleted after completing this wizard if desired, or simply left — they will not interfere.

- Click the **OAuth2/OpenID Provider** card.

Click **Next**.

---

**Wizard Step 3 — Configure Provider:**

This step is a full provider configuration form. Fill it in using the exact same values documented in **Step 10** for this provider (`ams-admin-provider`). Refer to the Step 10 tables above for every field value.

Key fields to set (do not rely on defaults):
- **Provider Name**: `ams-admin-provider`
- **Authorization Flow**: `default-provider-authorization-implicit-consent`
- **Client Type**: `Public` (not Confidential — SPAs cannot store a client_secret; using Confidential causes `invalid_client` on token exchange)
- **Client ID**: leave the auto-generated random value — copy it for `admin_frontend/.env.onprem`
- **Grant Types**: uncheck all except **Authorization Code** and **Refresh token**
- **Authentication Flow** (under Advanced flow settings): `ams-admin-authentication`
- **Access Token Validity**: change from `minutes=5` to `hours=1`
- **Subject Mode**: change from "Based on the User's hashed ID" to **"Based on the User's UUID"**
- **Scopes**: keep the 3 defaults + add `ams-current-org` and `ams-orgs-list`

Click **Next**.

---

**Wizard Step 4 — Configure Bindings:**

This step attaches the access policy that restricts the application to admin users only.

1. Click **Bind existing policy/group/user**.
2. A form appears with three tabs at the top: **Policy** | **Group** | **User**. Click the **Policy** tab (it may already be selected).
3. Fill in:

| Field | Value | Notes |
|-------|-------|-------|
| **Policy** | `ams-admin-users-only` | Type to search and select. |
| **Enabled** | On (default) | |
| **Negate Result** | Off (default) | |
| **Order** | `0` | |
| **Timeout** | `30` (default) | |
| **Failure Result** | `Don't Pass` | Explicitly select — default may show as "Pass". |

4. Click **Save Binding**.
5. The binding appears in the list: `Policy ams-admin-users-only`, Order 0, Enabled Yes.

Click **Next**.

---

**Wizard Step 5 — Review and Submit:**

Step 5 auto-submits. If successful, you will see:

> ✅ **Your application has been saved**

Click **Finish**.

---

### Application 2: `ams` (Tenant Portal)

Go to **Applications → Applications → Create**.

---

**Wizard Step 1 — Application:**

| Field | Value | Notes |
|-------|-------|-------|
| **Application Name** | `AMS` | |
| **Slug** | `ams` | Auto-filled — verify it matches exactly. |
| **Group** | Leave empty | |
| **Policy engine mode** | `ANY` (default) | |

Expand **UI Settings**:

| Field | Value | Notes |
|-------|-------|-------|
| **Launch URL** | `http://<TENANT_FRONTEND_HOST>/` | Replace with the actual host. |
| **Open in new tab** | Off (default) | |
| **Hide from Application Dashboard** | Off (default) | |
| **Icon / Publisher / Description** | Leave empty | |

Click **Next**.

---

**Wizard Step 2 — Choose a Provider:**

- Click the **OAuth2/OpenID Provider** card.

Click **Next**.

---

**Wizard Step 3 — Configure Provider:**

Fill in the provider using the same values from **Step 10** for `ams-provider`.

Key fields to set:
- **Provider Name**: `ams-provider`
- **Authorization Flow**: `default-provider-authorization-implicit-consent`
- **Client Type**: `Public`
- **Client ID**: leave the auto-generated random value — copy it for `frontend/.env.onprem`
- **Grant Types**: uncheck all except **Authorization Code** and **Refresh token**
- **Authentication Flow** (under Advanced flow settings): `ams-tenant-authentication`
- **Access Token Validity**: change from `minutes=5` to `hours=1`
- **Subject Mode**: change to **"Based on the User's UUID"**
- **Scopes**: keep the 3 defaults + add `ams-current-org` and `ams-orgs-list`

Click **Next**.

---

**Wizard Step 4 — Configure Bindings:**

1. Click **Bind existing policy/group/user**.
2. Select the **Policy** tab.
3. Fill in:

| Field | Value | Notes |
|-------|-------|-------|
| **Policy** | `ams-tenant-users-only` | Type to search and select. |
| **Enabled** | On (default) | |
| **Negate Result** | Off (default) | |
| **Order** | `0` | |
| **Timeout** | `30` (default) | |
| **Failure Result** | `Don't Pass` | Explicitly select — default may show as "Pass". |

4. Click **Save Binding**.
5. Confirm the binding appears: `Policy ams-tenant-users-only`, Order 0, Enabled Yes.

Click **Next**.

---

**Wizard Step 5 — Review and Submit:**

Step 5 auto-submits. When you see:

> ✅ **Your application has been saved**

Click **Finish**.

---

## Step 12 — Configure Backend Environment Variables

After completing the Authentik UI setup, update `.env.onprem` with the values from the providers you just created.

```bash
# ── Authentik Management API ────────────────────────────────────────────
AUTHENTIK_URL=http://authentik-server:9000
AUTHENTIK_API_TOKEN=<token from Step 3>
AUTHENTIK_INVITATION_FLOW=            # leave empty — invitations are disabled

# ── OIDC (backend ↔ Authentik) — Tenant Portal Provider (ams) ──────────
# ⚠ The provider's "Overview" page in the Authentik admin UI shows a JWKS URL
# using the EXTERNAL host (e.g. http://<host>:9080/application/o/ams/jwks/) —
# do NOT paste that value here. OIDC_OP_JWKS_ENDPOINT is fetched server-side
# by the backend container, so it must use the internal Docker service name
# (authentik-server:9000) shown below, unlike every other URL on that page
# (Authorize/Token/Userinfo/Logout), which are correct to copy as-is since
# they're only ever used by the browser.
OIDC_RP_CLIENT_ID=<auto-generated Client ID from ams-provider>
OIDC_RP_CLIENT_SECRET=                # public client — leave empty
OIDC_OP_JWKS_ENDPOINT=http://authentik-server:9000/application/o/ams/jwks/
OIDC_OP_ISSUER=http://<host>:9080/application/o/ams/

# ── OIDC — Admin Portal Provider (ams-admin) ───────────────────────────
# The Admin Portal is a SEPARATE application/provider. Because both providers
# use "Issuer mode = based on the application slug" (Step 10), admin tokens
# carry a different `iss` and `aud` than tenant tokens. The backend accepts
# BOTH, so these MUST be set or Admin Portal login fails with 401.
OIDC_RP_CLIENT_ID_ADMIN=<auto-generated Client ID from ams-admin-provider>
OIDC_OP_ISSUER_ADMIN=http://<host>:9080/application/o/ams-admin/
# Only needed if ams-admin uses a DIFFERENT signing key than ams (the shared
# "authentik Self-signed Certificate" default means you can leave this empty).
# If you do set it, use the internal host (authentik-server:9000) — same
# warning as OIDC_OP_JWKS_ENDPOINT above, NOT the URL shown on the provider's
# Overview page:
OIDC_OP_JWKS_ENDPOINT_ADMIN=

# ── Deployment mode ─────────────────────────────────────────────────────
INFRA_PROVIDER=onpremise
```

> If the backend and Authentik are on the same Docker Compose network, use the service name `authentik-server` at port `9000` (the internal container port). Browsers hit port `9080` on the host.
>
> **Two providers, one backend:** The backend validates every OIDC token's
> signature + expiry against the JWKS, then checks its `iss`/`aud` against the
> combined whitelist built from `OIDC_OP_ISSUER` + `OIDC_OP_ISSUER_ADMIN` and
> `OIDC_RP_CLIENT_ID` + `OIDC_RP_CLIENT_ID_ADMIN`. Omitting the `_ADMIN` values
> makes Admin Portal login fail with `401 "Authentication credentials were not
> provided"` (the token's admin issuer/audience won't match the tenant-only
> config).

After updating, restart the backend:

```bash
docker compose -f docker-compose.onprem.yml restart backend worker scheduler
```

---

## Token Claims Reference

After login through the Tenant Portal, the OIDC ID token contains:

| Claim | Type | Description | Example |
|-------|------|-------------|---------|
| `sub` | string | Authentik user UUID | `"b1234abc-..."` |
| `email` | string | User email | `"alice@example.com"` |
| `name` | string | Full name | `"Alice Smith"` |
| `orgs` | array | Org slugs user belongs to | `["acme-corp", "beta-inc"]` |
| `current_org_slug` | string | Org slug used at login | `"acme-corp"` |
| `current_org_pk` | string | Authentik group PK (UUID) for that org | `"d9f3...uuid"` |
| `org_id` | string | Same UUID as `current_org_pk`, under the canonical claim name the backend checks first | `"d9f3...uuid"` |

The Admin Portal token does **not** include `current_org_slug`, `current_org_pk`, or `org_id` (no org prompt in that flow). The `orgs` claim is present but will be an empty list for admin users since they are only in `ams-admin-users` (excluded as a system group).

The backend reads `current_org_pk` via `token payload` in [backend/middleware/authentik.py](../../middleware/authentik.py). `resolve_org_id_from_payload()` in [backend/apps/multi_tenancy/helper.py](../../apps/multi_tenancy/helper.py) checks `org_id` first (the app's own exchanged-token claim name) and falls back to `current_org_pk` for onprem — `org_id` is included directly in the raw Authentik token so it's self-describing under that same name pre-exchange too.

---

## How Groups Map to Organizations

```
Authentik Group  ←→  AMS Organization
  name = org-slug      slug field
  pk (UUID)            (stored as current_org_pk in token)
```

When the AMS Admin Portal creates a new organization, `AuthentikManagementClient.create_organization()` in [backend/middleware/authentik_management.py](../../middleware/authentik_management.py) creates a matching Authentik group with the same slug as the name.

When a user is added to an organization, `assign_user_to_organization()` adds them to that Authentik group. The `orgs` token claim then reflects all groups the user belongs to (minus system groups).

---

## Security Summary

| Requirement | How it is enforced |
|-------------|-------------------|
| No SSO / social login | Identification stages have **Sources** left empty |
| No self-enrollment | `default-enrollment` flow is **disabled** |
| No invitations | Invitation stages are **disabled** |
| Only AMS-created users can log in | Users only exist in Authentik if created via `AuthentikManagementClient.create_user()` |
| Admin Portal users only access Admin Portal | `ams-admin-users-only` policy bound to `ams-admin` application |
| Tenant Portal users only access Tenant Portal | `ams-tenant-users-only` policy bound to `ams` application |
| Org membership enforced at login | `ams-validate-user-org-membership` expression policy in tenant flow |

---

## Verification Checklist

Run through these checks after completing the setup:

- [ ] **API token works**: `curl -H "Authorization: Bearer <AUTHENTIK_API_TOKEN>" http://<host>:9080/api/v3/core/users/` returns `200 OK`
- [ ] **Admin Portal login**: Navigate to `http://<host>:9080/application/o/ams-admin/` → no org slug screen → username/password → succeeds for `ams-admin-users` member
- [ ] **Admin Portal blocked**: A `ams-tenant-users` member trying to log in to the Admin Portal application receives "Permission denied"
- [ ] **Tenant Portal — invalid slug**: Entering a non-existent org slug shows "Organization not found" and blocks progression
- [ ] **Tenant Portal — valid slug, non-member**: Valid slug + email of user not in that org → "You are not a member of this organization"
- [ ] **Tenant Portal — valid slug, member**: Valid slug + correct email + correct password → successful login
- [ ] **Token claims**: After Tenant Portal login, decode the ID token and confirm `orgs`, `current_org_slug`, `current_org_pk` are present
- [ ] **Tenant Portal blocked**: An `ams-admin-users` member trying to access the Tenant Portal application receives "Permission denied"
- [ ] **Backend restart**: After setting env vars, backend logs show no OIDC / JWKS errors on startup
- [ ] **Logout returns to the portal**: Logging out of either portal redirects back to that portal's login screen — no Authentik "Not Found" page and no "You've logged out of `<app>`" interstitial
- [ ] **Logout ends the SSO session**: After logging out, reopening the portal prompts for login again rather than silently re-authenticating (confirms `ams-invalidation` + `ams-user-logout` are correctly bound)

---

## Troubleshooting

### CORS error on `/.well-known/openid-configuration` (browser console)

There are two distinct CORS failure modes. Check which one applies:

---

#### Variant A — Status 404, CORS Missing Allow Origin

**Symptom:**
```
Cross-Origin Request Blocked … http://localhost:9080/application/o/gwc/.well-known/openid-configuration … Status code: 404
```

**Root cause:** `VITE_AUTHENTIK_AUTHORITY` is set to the **Client ID** (the auto-generated random string, or an old static value like `gwc`) instead of the **application slug** (`ams` / `ams-admin`). A 404 carries no CORS headers, so the browser reports it as a CORS error — the real problem is a wrong URL.

**Fix:** Update `VITE_AUTHENTIK_AUTHORITY` to use the application slug:

```env
# Tenant portal
VITE_AUTHENTIK_AUTHORITY=http://<host>:9080/application/o/ams/

# Admin portal
VITE_AUTHENTIK_AUTHORITY=http://<host>:9080/application/o/ams-admin/
```

> The **application slug** (`ams`, `ams-admin`) is fixed and human-readable. The **Client ID** is a separate value — the auto-generated random string from the provider. Only the slug goes in the authority URL; only the Client ID goes in `VITE_AUTHENTIK_CLIENT_ID`.

---

#### Variant B — Status 200 OK, CORS Missing Allow Origin

**Symptom:** Network tab shows **200 OK** for `/.well-known/openid-configuration` but the browser still blocks the request with "CORS Missing Allow Origin". The response is missing the `Access-Control-Allow-Origin` header.

**Root cause:** Authentik adds `Access-Control-Allow-Origin` to OIDC endpoint responses only when the request's `Origin` header matches the origin of a registered **Redirect URI** on the provider. If the provider's redirect URIs still contain placeholder values (e.g. `<TENANT_FRONTEND_HOST>`) or a different host/port, no CORS header is added.

**Fix:**

1. Go to **Applications → Providers** → open `ams-provider` (or `ams-admin-provider`) → **Edit**.
2. Under **Redirect URIs/Origins**, verify that entries with the correct origin exist. For local development:
   ```
   http://localhost:3000/
   http://localhost:3000/callback
   http://localhost:3000/silent-renew.html
   ```
3. If any entries still contain `<TENANT_FRONTEND_HOST>` or the wrong port, delete them and add the correct URLs.
4. Click **Update**. The CORS header will now be included once the origin matches.

Also verify `VITE_AUTHENTIK_CLIENT_ID` in `.env.onprem`:

```env
# Tenant portal — must be the auto-generated Client ID from ams-provider, NOT the application slug
VITE_AUTHENTIK_CLIENT_ID=<auto-generated value from Authentik provider>

# Admin portal
VITE_AUTHENTIK_CLIENT_ID=<auto-generated value from Authentik provider>
```

To find the Client ID: go to **Applications → Providers** → open the provider → the Client ID is shown in the provider details.

> `VITE_AUTHENTIK_CLIENT_ID=ams` is wrong — `ams` is the application slug. The Client ID is the auto-generated random string on the provider (e.g. `7VKCBh6yWsEb8eacMXKUtfou6fSJvBuNiaZRothn`). These are two entirely different values.

---

### "Invalid redirect URI" on login

The redirect URI from the frontend must exactly match one of the entries in the provider's **Redirect URIs** list. Check for trailing slashes and `http` vs `https`.

### Logout doesn't return to the portal (session-end "Not Found", logout interstitial, or silent re-login)

This covers three related symptoms of the same misconfiguration:

- Browser ends up at `http://<host>:9080/if/session-end/<slug>/` showing **"Not Found"**, with a "Go home" button linking to Authentik's root instead of the portal.
- Browser instead lands on Authentik's own **"You've logged out of `<app>`"** interstitial (`/if/flow/default-provider-invalidation-flow/`), with buttons "Go back to overview" / "Log out of authentik" / "Log back into `<app>`" — none of which return to the portal, and "Log out of authentik" instead lands on the generic `default-authentication-flow` ("Welcome to authentik!") login screen.
- Logout appears to "work" but the user is silently re-authenticated on the next visit — the Authentik SSO session was never actually ended.

**Root cause:** app-initiated ("RP-initiated") logout always runs the *provider's* Invalidation Flow. If that's still the pre-filled `default-provider-invalidation-flow`, it has **no stages bound** — it ends only the application session (SSO cookie survives, hence the silent re-login), and it renders its own interstitial instead of completing the flow and redirecting to `post_logout_redirect_uri`. That interstitial belongs to Authentik and cannot be customized — the fix is to make the provider's own invalidation flow end the session and redirect back, so the interstitial is never reached.

**Fix — verify all four:**

1. **Provider Invalidation Flow = `ams-invalidation`** (Step 9, Flow 3 / Step 10) on both `ams-admin-provider` and `ams-provider` — not the pre-filled `default-provider-invalidation-flow` (no stages), and **not** `default-invalidation-flow` either (that flow is for logout initiated from within Authentik itself and does not reliably end the session when assigned to a provider — [goauthentik/authentik#16489](https://github.com/goauthentik/authentik/issues/16489)). Confirm `ams-invalidation` has the `ams-user-logout` User Logout stage bound at order 0.
2. **`VITE_AUTHENTIK_POST_LOGOUT_REDIRECT_URI` is set** in the frontend `.env.onprem` and **exactly matches** a Redirect URI on the provider (`http://<ADMIN_FRONTEND_HOST>/admin/` for admin, `http://<TENANT_FRONTEND_HOST>/` for tenant).
3. **That matching Redirect URI entry is typed `Post Logout`, not `Authorization`.** This is the gotcha that actually causes the exact symptom described above (confirmed in a live 2026.5.3 instance): the Redirect URIs/Origins list has a per-row **Type** dropdown. A URL that already exists in the list typed `Authorization` (e.g. added for the app's normal redirect/CORS-origin needs) does **not** satisfy the post-logout redirect check — Authentik validates `post_logout_redirect_uri` only against rows explicitly typed `Post Logout`. Without a `Post Logout`-typed row, Authentik silently drops the redirect target: the `ams-invalidation` flow still runs and the `ams-user-logout` stage still ends the session correctly, but the flow's *completion* redirect falls back to Authentik's own `/`, and since the session was just terminated, that bounces to the generic `default-authentication-flow` login screen with `?next=%2F` — easy to misread as "the Invalidation Flow isn't wired up" when it actually is. **Fix:** on each provider's Redirect URIs/Origins list, click **+ Add entry** and add a **second row with the identical URL, Type = `Post Logout`** — keep the existing `Authorization`-typed row too, both are needed.
4. **The logout request must carry `id_token_hint`.** The frontend reads the stored OIDC `id_token` at logout time; do not clear browser storage before triggering logout, or the hint is lost and Authentik can't validate the redirect.

**Version note:** Authentik 2026.5.x has had other active bugs around RP-initiated logout more broadly ([#19201](https://github.com/goauthentik/authentik/issues/19201), fixed by PR #20011 well before 2026.5.3; [#22904](https://github.com/goauthentik/authentik/issues/22904), a Nextcloud-integration documentation fix rather than an engine change). Neither matches the `Post Logout` Type gotcha in point 3 above, which is a configuration issue, not an Authentik bug — no version upgrade is needed to fix it.

### "Go home" on Permission Denied points to Authentik's own interface, not the app

**Symptom:** A user denied access — e.g. a `ams-tenant-users` member who tries to authenticate against the Admin Portal (or vice versa), and is correctly rejected by the `ams-admin-users-only` / `ams-tenant-users-only` policy binding — sees Authentik's **Permission Denied** page. Its **Go home** button links to Authentik's own `/if/user/` library ("My Applications") page, not back into `ams` or `ams-admin`.

**Root cause (verified against the pinned Authentik `2026.5.3` source):** The Permission Denied page (`authentik/policies/templates/policies/denied.html`, rendered by `AccessDeniedResponse` in `authentik/policies/denied.py`) renders its "Go home" button as `{% url 'authentik_core:root-redirect' %}` — i.e. Authentik's `RootRedirectView`. That view only redirects to the Brand's `default_application` for users whose Authentik `type` is `external`, `service_account`, or `internal_service_account`; for every other user it falls straight through to the generic `/if/user/` library. `AuthentikManagementClient.create_user()` ([backend/middleware/authentik_management.py](../../middleware/authentik_management.py)) provisions every AMS user via a plain `POST core/users/` that never sets `type`, so all AMS-created users are left at Authentik's default, `internal`. A domain-scoped Brand with `default_application` set (`Brand.domain` does support per-host matching, via `authentik/brands/utils.py::get_brand_for_request`) would therefore be a **no-op** here — it only affects `external`/`service_account`-type users, which AMS never creates.

**Why this is not fixed:** This only surfaces when a user attempts to authenticate against the wrong portal and then clicks "Go home" instead of navigating back to the correct portal URL — it does not affect the normal login/logout paths, which are already hardened via `ams-invalidation` (Step 9, Flow 3) and the policy bindings in Steps 10–11. The only way to make `default_application` take effect would be to force AMS-managed users to a non-`internal` Authentik `type`, which has unreviewed side effects elsewhere in Authentik (policy evaluation, licensing counts, Directory → Users display) that aren't justified by this UX rough edge. No Brand, flow, or backend change is planned for this — it is an accepted limitation, distinct from the "Logout doesn't return to the portal" issue above (which *is* fixed by the `ams-invalidation` flow).

### JWKS fetch fails on backend startup

The `OIDC_OP_JWKS_ENDPOINT` must be reachable from the backend container. If backend is in the same Docker network as Authentik, use the internal URL (`http://authentik-server:9000/...`), not the host-mapped URL (`http://localhost:9080/...`).

### `current_org_slug`/`current_org_pk`/`org_id` missing or `null` in token

There are two distinct symptoms here — check which one applies, they have different causes:

**Symptom A — the claim keys are completely ABSENT from the decoded token** (not present even as `null`):

The `ams-current-org` Scope Mapping is throwing an unhandled exception during evaluation, so Authentik drops its entire claim output. Confirm by checking **Events → Logs** right after a fresh tenant login for an entry with message `"Failed to execute property mapping"` referencing `ams-current-org`. The confirmed root cause: Scope Mappings evaluate with a `PolicyRequest` as `request` (the same wrapper Expression Policies get), which has **no** `.session` attribute — `request.session.get(...)` throws `AttributeError: 'PolicyRequest' object has no attribute 'session'` on every call. (An older, now-superseded theory blamed `request.context.get("prompt_data", ...)` instead — that would throw too, but for a different reason, since this flow execution's `PolicyRequest.context` never carries the login screen's `prompt_data` regardless.) Fix: update the mapping to read `request.http_request.session.get("ams_organization_slug")` per Step 7, Mapping 2 (the nested `.http_request` is the real Django request object, which does have `.session`), and make sure Policy 5 (`ams-store-org-slug-in-session`, Step 6) is bound at order-20/policy-order-10 in `ams-tenant-authentication` per Step 9 — that policy is what populates the session value in the first place.

**Symptom B — the claim keys are present but their values are `null`:**

This means the mapping ran without error but found no org slug in the session, or no matching group. Check, in order:

1. **Policy 5 is actually bound** (see Symptom A's fix, same binding — order-20/policy-order-10 in `ams-tenant-authentication`).
2. **The org slug entered at login matches an existing group name exactly.**
3. **The browser isn't sending Authentik's session cookie on the token-endpoint request** (`POST /application/o/token/`). `VITE_AUTHENTIK_AUTHORITY` is almost always a different origin than the frontend app, and `oidc-client-ts` defaults `fetchRequestCredentials` to `'same-origin'` — so by default it silently drops Authentik's session cookie on that cross-origin POST, even though the earlier browser-navigated `/authorize` step (which set that cookie) succeeded. Fix: set `fetchRequestCredentials="include"` on the `<AuthProvider>` (`react-oidc-context`) in both `frontend/src/components/AuthentikProvider.tsx` and `admin_frontend/src/components/AuthentikProvider.tsx`. Verify in the browser DevTools Network tab: the `/application/o/token/` request should now carry a `Cookie` header with Authentik's session cookie, and its response should include `Access-Control-Allow-Credentials: true` (Authentik only adds this — and a specific, non-`*` `Access-Control-Allow-Origin` — when the request's `Origin` matches a registered Redirect URI on the provider; see the CORS troubleshooting entries above). If the cookie is sent but the response is still missing that header, the provider's Redirect URIs don't match the app's actual origin — recheck Step 10/11.

**Both symptoms — testing through the Admin Portal flow:** `ams-admin-authentication` has no org-slug prompt stage, so `current_org_slug`/`current_org_pk`/`org_id` are expected to be absent there regardless. This claim is only ever populated by a login through `ams-tenant-authentication`.

### User can log in but `orgs` claim is empty

The user is not in any org group. Check **Directory → Users → \<user\> → Groups** in the Authentik UI. The AMS backend must have called `assign_user_to_organization()` during onboarding.

### Policy evaluation fails silently

Go to **Events → Logs** in the Authentik UI. Policy evaluation failures appear there with full tracebacks, which helps debug expression policy errors.
