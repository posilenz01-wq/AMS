# Admin Portal (Super Admin)

**Module:** Admin Portal &nbsp;|&nbsp; **Audience:** Super Admin Only

---

## Table of Contents

- [Overview](#overview)
- [Accessing the Admin Portal](#accessing-the-admin-portal)
- [Admin Dashboard](#admin-dashboard)
- [Organization Management](#organization-management)
- [Organization Admin Users](#organization-admin-users)
- [Global Configuration](#global-configuration)
- [Tenant Management](#tenant-management)
- [My Profile and Account Menu](#my-profile-and-account-menu)
- [Cloud vs On-Premises Differences](#cloud-vs-on-premises-differences)

---

## Overview

The Admin Portal is a **separate application** for platform operators (Super Admins). It is where a customer is onboarded: you create an **organization**, its first **organization admin**, and the **infrastructure** (database and file storage) that holds that organization's data. Everything the other modules do (assets, workflows, reports, users and roles) happens later, inside the isolated space created here.

Why it is separate: customer data never lives in the Admin Portal. The portal only stores the *catalogue* of organizations, their infrastructure settings, their provisioning history and the platform-wide settings (email sender, storage CORS). Each organization's business data is stored in its own database and storage account, created by the **provisioning** process described below.

> **Access:** Only users flagged as **Super Admin** can use the Admin Portal. Anyone else who signs in sees an **Access Denied** page ("You don't have permission to access this page") with a **Go to Login** button, which signs them out. Super Admin accounts are not created from the portal screens; they are set up by the platform team.

---

## Accessing the Admin Portal

The Admin Portal is opened from its own URL (configured at deployment). You sign in with the identity provider of that deployment (Auth0 for cloud deployments, Authentik for on-premises deployments). After sign-in the portal opens the **Dashboard**.

The left sidebar contains:

```
├── Dashboard
├── Organization
│   ├── Organizations
│   └── Organization Admin Users
├── Global Configuration
└── Profile
```

Other things on screen:

| Element | What it does |
|---|---|
| **Sidebar collapse arrow** (bottom of the sidebar) | Shrinks the sidebar to icons; hover an icon to see its name. The sidebar also shows the portal version. On small screens the menu opens from the hamburger icon. |
| **Logo** (top left) | Shows the logo of your own organization if one is configured; otherwise the default logo. |
| **Help icon** (top right) | Opens the user guide in a new tab, directly at the section for the screen you are on (Dashboard, Organizations, Organization Admin Users, Global Configuration, Profile). On a screen that has no mapped section it opens the guide home page. |
| **Account icon** (top right) | Opens the account menu (see [My Profile and Account Menu](#my-profile-and-account-menu)). |

Other pages you may see:

- **Access Denied** – shown to signed-in users who are not Super Admins.
- **404 Page Not Found** – shown for any address that does not exist, with a **Go to Home** button.
- **Signing out…** – the `/logout` address signs you out of the portal and of the identity provider's session.
- **Set Up Your Password** (`/invite`, cloud/Auth0 deployments only) – opened from an invitation e-mail link. The page checks the invitation and shows the invited e-mail and organization. You enter and confirm a password that has at least 8 characters with an uppercase letter, a lowercase letter, a number and a special character (a strength checklist updates as you type), then click **Set Password**. You are then redirected to the Auth0 login after a few seconds. If the link is **expired**, **already used**, **invalid** or the account was **rate limited** ("Too Many Attempts") a matching message is shown with a **Go to Login** button. On on-premises deployments invitations are handled entirely by Authentik, so this page is not used.

---

## Admin Dashboard

**Path:** **Dashboard** &nbsp;|&nbsp; **URL:** `/dashboard` (the address `/admin` opens the same page)

The dashboard answers two questions: *how many customers do we have and in what state?* and *is anything stuck in provisioning?*

### Dashboard Metrics

Six cards, refreshed with the **Refresh** button (a "Last updated" time is shown):

| Card | What it counts | Why it matters |
|---|---|---|
| **Active Organizations** | Organizations switched on (Active) | Customers who can currently use the system |
| **Inactive Organizations** | Organizations switched off | New organizations start inactive until provisioning finishes and you enable them; disabled customers also appear here |
| **Pending Provisioning Organizations** | Organizations whose provisioning has not started or is waiting | Needs attention if it stays above zero for long |
| **Provisioning Organizations** | Organizations whose provisioning is running right now | Normal while a customer is being set up |
| **Total Admin Users** | Active organization-admin assignments (one per organization) | Number of customer admins |
| **Total Organizations** | All organizations | Overall size of the platform |

### Analytics Dashboard

- **Organizations by Status** pie chart: share of organizations per *provisioning* status (Pending, In Progress, Completed, Failed, Archived). Statuses with zero organizations are left out; with no data the card says "No metrics found". Hover a slice to see the count. The card has its own refresh icon.
- **Grid / List** toggle: switches the chart layout. The choice is not remembered after you reload the page.
- **Refresh** button: reloads both the metrics and the chart.
- **Export menus** (the three-dot icons, one for the page: PNG / PDF / Excel, one on the chart card: PNG / PDF / CSV / Excel): the options are present, but in the current version they download a **placeholder file**, not real dashboard data. Use the Organizations list for real data.

---

## Organization Management

**Path:** **Organization → Organizations** &nbsp;|&nbsp; **URL:** `/admin/organization`

An **organization** is one customer. Creating it does three things at once: it registers the customer in the identity provider, creates their first admin, and starts the provisioning of their dedicated database and storage.

### Organization List

A paginated table (5, 10 or 25 rows per page, default 10). The page number and rows per page are kept in the address bar, so after opening an organization and coming back you return to the same page.

| Column | Meaning |
|---|---|
| **Name** | Organization name |
| **Slug** | Short, URL-safe identifier, also used in the names of the resources created for the customer |
| **Description** | Free text |
| **SSO** | Yes / No – whether the customer signs in with their own company identity (cloud only) |
| **SSO Provider** | Identity provider type when SSO is on |
| **Active** | Active / Inactive – whether the customer is switched on |
| **Provisioning Status** | In Progress, Pending, Completed, Failed (see [Provisioning](#provisioning-how-a-customer-environment-is-built)) |
| **Organization ID** | The identifier of the organization in the identity provider |
| **Users** | Number of users in the organization (display only) |
| **Created At** | Creation date and time |
| **Actions** (always visible on the right) | **View Details** (eye icon) and **Edit** (pencil icon) |

**Finding organizations.** Click the search icon in a column header to filter by that column: text columns (Name, Slug, Description, SSO Provider, Organization ID) filter as you type; **SSO** offers All / Yes / No; **Active** offers All / Active / Inactive; **Provisioning Status** offers All / In Progress / Pending / Completed / Failed. The **Created At** calendar icon opens a **Filter by Date Range** popup with **From Date** and **To Date** fields and **Clear**, **Cancel** and **Apply** buttons; the chosen range is printed under the column title. The page title shows "(N filters active)" and a **Clear Filters** button resets everything. Changing any filter returns you to page 1. Click **Create Organization** (top right) to add a customer. If the list cannot be loaded you get an error with a **Retry** button.

### Creating an Organization

**Path:** Organizations → **Create Organization** &nbsp;|&nbsp; **URL:** `/admin/create-organization` (page title: *Create Organization and Admin User*)

The form has five sections. Because an organization cannot exist without somebody to administer it, the first organization admin is created on the same page.

**1. Basic Information**

| Field | Required | Rules and reasons |
|---|---|---|
| Organization Name | **Yes** | Letters, numbers, spaces, hyphens and underscores only; cannot be only digits; must be unique; maximum 100 characters. |
| Slug | **Yes** | Converted to lowercase letters, numbers and hyphens (maximum 50). Must be unique in the portal **and** free in the identity provider. It cannot be changed later, so choose it carefully. |
| Description | No | Free text. |

**2. Infrastructure Configuration**

| Field | Required | Rules and reasons |
|---|---|---|
| Infrastructure Provider | **Yes** | Fixed by the deployment: **Azure** on cloud deployments, **On-Premise** on on-premises deployments. |
| Infrastructure Region | **Yes** | Where the customer's resources live. Azure: eastus, eastus2, centralus, westeurope. On-premises: a single region called `default`. Cannot be changed after resources exist. |
| **Resources Configuration** (collapsible panels, one for *Database* and one for *Storage*) | – | The fields shown come from the platform and differ per provider (see below). Each field has a help text under it. Required fields are marked and are checked before the form is sent. |
| **Feature Configuration** | **Yes** | **User Creation Mode** – how the organization's own admins will add users: **invite** (an e-mail invitation; the user sets their own password and is inactive until accepted) or **direct** (the admin types a password and the user is active immediately). On-premises deployments only allow **direct** because invitations are not available there. |

*Azure resources:*

| Panel | Fields |
|---|---|
| Database | Compute SKU (required), Backup Retention in days (7–35, default 7), Storage Quota (GB), High Availability, Public Network Access, Geo-Redundant Backup |
| Storage | Account Tier (required), Account Replication Type (required), Blob Soft Delete Retention in days (2–30, default 7), Container Soft Delete Retention in days (2–30, default 7), Enable Public Access |

*On-premises resources* (nothing is created for you: you point the organization at an existing PostgreSQL server and a MinIO/S3 bucket):

| Panel | Fields |
|---|---|
| Database | Database Host (required), Port (default 5432), Database Name (required), Database User (required), Database Password (required, shown masked with a show/hide icon). The user needs full rights on the database and the CREATEDB privilege so the database can be created if it does not exist. |
| Storage | **Auto-provision storage (use system MinIO)** (on by default: the bucket is created on the platform's MinIO and any keys you type are ignored), Storage Endpoint, Region, Bucket Name, Use TLS (HTTPS), Access Key, Secret Key. Turn auto-provision off only when you bring your own bucket and its keys. |

Secrets (database password, storage secret key) are kept in the vault, not in the portal's database.

**3. Enable SSO (cloud deployments only)**

Hidden on on-premises deployments, which sign everyone in through one central identity provider. When the switch is turned on, all of these become required:

| Field | Meaning |
|---|---|
| Connection Name | Internal name of the connection; must not already exist in the identity provider |
| Display Name | Name shown to users on the login page |
| Tenant Domain | The customer's Azure AD domain, e.g. `company.onmicrosoft.com` |
| Azure AD Client ID | Application (client) ID from the customer's Azure AD app registration |
| Azure AD Client Secret | Secret of that app registration (masked) |
| Use Common Endpoint | Optional checkbox |
| Identity API Version | Microsoft Identity Platform v2.0 (default) or Azure Active Directory v1.0 |

A link to the Azure AD configuration guide is shown under the fields. SSO is created as a Microsoft Azure AD (WAAD) connection.

**4. Admin User Information** – the first organization admin

| Field | Required | Rules and reasons |
|---|---|---|
| First Name | **Yes** | Letters and spaces in the form; cannot be only digits. |
| Last Name | **Yes** | – |
| Email | **Yes** | Valid e-mail that is not yet registered in the identity provider **or** in the portal. This is the admin's login. |
| Password | **Yes** | At least 8 characters with an uppercase letter, a lowercase letter, a number and a special character. Use the eye icon to show or hide it. |
| Confirm Password | **Yes** | Must match; pasting into this field is blocked on purpose. |
| Mobile Number | No | Pick the country code, then the number. |

The admin is created **already active with the password you set**: no invitation e-mail is sent, so share the credentials through a secure channel and ask the admin to change the password after the first login.

**5. Profile Settings**

| Field | Required | Rules and reasons |
|---|---|---|
| Logo | No | An image file. The form accepts up to 10 MB but the server rejects logos larger than **1 MB**, so keep it under 1 MB. A preview is shown and the red cross removes the chosen file. The logo is uploaded to the customer's storage after provisioning completes, then appears in their header. |
| Currency | **Yes** | The organization's currency (symbol and code). Choose from the list of supported currencies; it is copied to the customer's own environment. |

Click **Create Organization & Admin** (or **Cancel**). If a required resource or feature field is empty you get the message "Please fill the required field(s): …". Server-side errors (for example "slug already taken" or "A user with this email already exists") are shown in a message at the bottom. On success the message "Organization and admin user created successfully" appears and you are taken back to the list after two seconds.

**What happens behind the scenes (and why the organization starts Inactive):**

1. The input is validated (unique name and slug, free admin e-mail, valid infrastructure and feature values).
2. The organization (and the SSO connection, if any) and the admin user are created in the identity provider. On-premises the admin is also put into the organization's group and the shared tenant-users group.
3. The portal records the organization, the admin, the infrastructure settings and a set of provisioning steps. The organization is saved as **Inactive** with provisioning status **Pending**, so nobody can use a half-built environment.
4. The provisioning job is queued and runs in the background. You can leave the page and follow progress on the organization's detail page.
5. When provisioning is **Completed**, you switch the organization on with **Enable**.

### Provisioning: how a customer environment is built

Provisioning is a series of steps. Each step has a status of Pending, In Progress, Completed, Failed or Skipped.

| Step | Purpose |
|---|---|
| Tenant creation (AP tenant) | Registers the customer's infrastructure identifier |
| Database creation | Creates (cloud) or connects (on-premises) the customer's database |
| Storage creation | Creates or connects the customer's file storage |
| Database schema setup | Applies the initial database structure |
| Tenant setup | Creates the organization and its admin inside the customer's database |
| Post-tenant setup jobs | Final tasks, including uploading the logo |
| Database migration | Applies later product updates to the database (run on demand with **Run Migrations**) |

The organization's **Provisioning Status** is derived from its required steps: if any step is running the status is **In Progress**; else if all steps are done (completed or skipped) it is **Completed**; else if any step failed it is **Failed**; otherwise it is **Pending**. The **Provisioning Started At / Completed At** times are recorded when the status first reaches In Progress / Completed.

### Organization Detail View

**Path:** Organizations → **View Details** &nbsp;|&nbsp; **URL:** `/admin/organization/:id` (page title: *Organization View*)

**Action buttons (top right):**

| Button | What it does and when to use it |
|---|---|
| **Enable / Disable** | Asks for confirmation, then switches the organization on or off. **Enable is only possible when Provisioning Status is Completed** (the button is greyed out with a tooltip otherwise, and the server refuses too). Disable is always allowed. The change is copied to the customer's own environment once their database schema exists. Disabling is also required before infrastructure settings can be edited. |
| **Select Action** + **Trigger** | Runs a one-off maintenance action (no confirmation and no pop-up message; check the **Audit Log** tab for the outcome). Actions: *Run Tenant Permission Sync* (re-creates/updates the permission list in the customer's database), *Sync Organization to Tenant* (copies name, description, SSO, active flag and currency to the customer's database), *Sync Admin User to Tenant* (copies the admin's name, phone, active flag and password), *Run Post Tenant Setup Jobs*, *Reset Storage Provisioning Step* (moves a skipped storage step back to pending so Run Provisioning can execute it), *Adjust Inconsistency* (starts a background consistency check; results go to the Audit Log), *Setup Cors for Current Domain* (allows the portal's current web address to access this organization's storage). |
| **Run Migrations** | After confirmation, queues the database migration for this organization so it receives the latest product structure. Check progress in the **Migration History** tab. |
| **Run Provisioning** | After confirmation, starts (or resumes) provisioning. Steps already completed are skipped; failed steps are retried. If provisioning is already running, the background worker refuses to start a second run. Use it after a failure or after correcting infrastructure settings. |
| **Edit** | Opens the edit form. |

A red banner **"Tenant Provisioning is in progress"** is shown while the database step is running. Success and error messages appear briefly at the top of the page. The back arrow returns to the previous page.

**Sections on the page:**

| Section | Content |
|---|---|
| **Organization Details** | Organization ID, Status (Active/Inactive), Currency, Description, Slug, SSO Enabled, Provisioning Status, Provisioning Started At, Provisioning Completed At, **Migration Lock Status** (Locked/Unlocked), Migration Locked At, Migration Lock Expires At, Created At, Last Updated, User Count |
| **Created By** / **Updated By** | Who created and last updated the organization (name, e-mail, username, mobile, role, account status) |
| **SSO Configuration** | SSO Enabled, SSO Provider and, when SSO is on, connection name, display name, tenant domain, client ID, common-endpoint flag and API version (the client secret is never shown) |
| **Infrastructure Configuration** | Provider, Region and the saved settings of each resource (database, storage) |

The **migration lock** is a safety switch: while a migration runs, the organization is locked so a second migration cannot start at the same time; the lock expires automatically so a crashed job does not block it forever.

**Tabs at the bottom (5 / 10 / 25 rows per page):**

| Tab | Content |
|---|---|
| **Provisioning** | One row per step: Step Name, Description, Status, Started At, Completed At, Retry Count. Use it to see which step failed. |
| **Audit Log** | Action, Action Type, Resource Type, User Details (name, e-mail, role), IP Address, Messages (copy icon), Timestamp, Error Details (hover the red info icon to read it; the copy icon copies it to the clipboard, ready to send to support). Newest first. |
| **Migration History** | Every database migration of the product with App, Migration Name and Status (**applied** or pending). Loading this tab connects to the customer's database. |

### Editing an Organization

**Path:** Organization Detail → **Edit** (or the pencil icon in the list) &nbsp;|&nbsp; **URL:** `/admin/organization/:id/edit` (page title: *Edit Organization*)

The form is pre-filled. Cancel and a successful save return you to the list at the page you left (or the previous page).

What **Update Organization** actually saves:

| Saved | Notes |
|---|---|
| Organization Name, Description | Same rules as at creation (unique, allowed characters). |
| Admin First Name, Last Name, Mobile Number | The admin's e-mail and password cannot be changed here. |
| Currency and a new Logo | Logo limit 1 MB. The logo is uploaded in the background. |
| Feature Configuration (User Creation Mode) | Can still be changed after provisioning. |
| Resources Configuration (database / storage) | Only while the organization is **Disabled** and only the fields that are not locked (see below). |

Not changed by this form even though they appear on it: **Slug**, **Infrastructure Provider and Region**, the **SSO** settings (once SSO is enabled its fields are read-only) and the **Active** switch. To switch an organization on or off use **Enable / Disable** on the detail page.

**Why infrastructure fields are locked.** An info banner explains: *"Disable the organization to edit its infrastructure configuration. Changes require re-running provisioning."* Changing the database or storage of a live customer would disrupt them, so:

- While the organization is Active, every infrastructure field is read-only.
- Cloud (Azure): once a resource is provisioned, all its fields stay locked; the panel title shows **(Provisioned)**.
- On-premises: after provisioning, host, port, user, password and storage connection details can still be changed (credentials rotate), but the **Database Name** and the **Auto-provision** switch stay locked; for auto-provisioned storage the endpoint, bucket and keys are also locked because the platform manages them. Saving a changed database or storage resets only that resource's provisioning step; click **Run Provisioning** afterwards to reconnect it. Other steps are not reset, so make sure the new database/storage is compatible with what is already installed.
- Leaving a secret (such as the database password) blank keeps the stored value. The server rejects an on-premises infrastructure change while the organization is Active ("Disable the organization before editing its infrastructure configuration.").

Changes to name, description, currency, SSO flags and the admin's details are copied to the customer's own environment automatically (once its database schema exists). Field errors from the server appear under the matching field; other errors appear in a message at the bottom.

---

## Organization Admin Users

**Path:** **Organization → Organization Admin Users** &nbsp;|&nbsp; **URL:** `/admin/organization-admin-users`

A **read-only list** of the administrator of every organization: the bridge between the platform-level Super Admin and each customer's own admin. Each organization has exactly one admin assignment, so the list has one row per organization admin. There are no assign or remove buttons here: the admin is created together with the organization, and the admin's name/phone are changed from the organization's **Edit** screen.

A line above the table shows **"Total: N admin users"**.

| Column | Meaning | Filter |
|---|---|---|
| **Name** | Display name / username | Text search |
| **First Name** / **Last Name** | – | Text search |
| **Email** | Login e-mail | Text search |
| **Phone** | Dial code and number | – |
| **Company** | Organization the user administers | Text search |
| **Active** | Yes/No – can sign in | All / Yes / No |
| **Staff** / **Superuser** | Platform flags (Yes/No) | – |
| **Created At** | Date the assignment was created | Date range popup (From / To, Clear / Cancel / Apply) |

Filters work like those on the Organizations list (search icon in the header, typed text is applied after a short pause, "(N filters active)" and **Clear Filters** in the title). Page sizes are 5, 10, 25 or 50. With no results the table says "No admin users found" or "No admin users match your filters". If loading fails you get an error with a **Retry** button; one possible message is *"Admin role not found in Auth0. Please ensure the "Admin" role is created in Auth0 before using this feature."*

---

## Global Configuration

**Path:** **Global Configuration** &nbsp;|&nbsp; **URL:** `/admin/global-config`

Platform-wide settings that apply to **all** organizations. The page has three collapsible panels (only one open at a time, **Email Sender Configuration** open by default): Email Sender Configuration, Storage Configuration and Environment.

### Email Sender Configuration

All system e-mail (invitations, notifications, password messages) leaves the platform through **one** active provider. Choose the provider with the radio buttons; the form below shows that provider's settings. **Saving a provider's settings also makes it the active provider.** Switching the radio button alone does not change what is used until you save (or send a test, which activates the selected provider first).

| Provider | Notes |
|---|---|
| **SMTP** | Direct SMTP server credentials |
| **SendGrid** | SendGrid API key |
| **Mailchimp (Mandrill)** | Mandrill/Mailchimp API key |
| **SMTP with OAuth2 (Microsoft)** | Microsoft 365 mailbox via OAuth2; requires a one-time **Connect with Microsoft** authorization |
| **Microsoft Graph API** | Sends through the Microsoft Graph API; no authorization step |

**SMTP fields**

| Field | Required | Notes |
|---|---|---|
| SMTP Host | **Yes** | e.g. `smtp.gmail.com` |
| Port | **Yes** | 1–65535 |
| Username | **Yes** (Cloud) / No (On-Premises) | On-Premises: leave Username and Password both blank for an SMTP server that does not require login. If one is filled, the other is required. |
| Password | **Yes** (Cloud) / No (On-Premises) | Masked; leave `***` to keep the saved password. To switch to no login On-Premises, clear both Username and Password. |
| From Email | **Yes** | Must be a valid e-mail |
| From Name | No | – |
| Use TLS | No | On by default. Turn it off if the SMTP server does not support STARTTLS (common for internal relays on port 25). |

**SendGrid / Mailchimp fields:** API Key (required, masked – `***` keeps the saved key), From Email (required), From Name (optional).

**SMTP OAuth2 (Microsoft) / Microsoft Graph API fields**

| Field | Required | Notes |
|---|---|---|
| Application (Client) ID | **Yes** | From the Azure app registration |
| Directory (Tenant) ID | **Yes** | Azure tenant ID |
| Client Secret | **Yes** | Masked; `***` keeps the saved secret |
| From Email | **Yes** | Valid e-mail (the mailbox mail is sent from) |
| From Name | No | – |
| Redirect URI | **SMTP OAuth2 only** | Must be a valid URL and registered in the Azure app as an allowed redirect URI; not used by Microsoft Graph |

For **SMTP with OAuth2 (Microsoft)**: save the credentials first, then click **Connect with Microsoft**. Microsoft's consent page opens in a new tab; when you finish, you return to this page and a message says whether the connection succeeded. A chip shows **Connected** / **Not Connected** (or *Checking…*). Server-side field errors are shown under the matching field.

**Send Test Email:** enter a **Recipient Email** and click **Send Test**. A message is sent through the selected provider (it becomes the active provider if it was not) and the result is shown in a pop-up message. Always test after changing the provider.

### Storage Configuration (CORS)

Browsers are only allowed to read files from an organization's storage if the address of the web application is on that storage's **CORS allowed-origins** list. This panel keeps one platform-wide list and pushes it to every organization.

1. Type a web address (e.g. `https://app.client.com`) and press **Enter** (or click away) to add it; it appears as a chip. Addresses with spaces are ignored and duplicates are merged. Remove a chip with its cross.
2. Click **Save** (enabled only when the list changed). Saving only stores the list; nothing changes in storage yet.
3. Click **Apply to Storage** (disabled while there are unsaved changes, while it is running, or when the list is empty). A confirmation pop-up **"Apply CORS configuration?"** warns that the list **replaces** (does not merge with) the CORS rules of every **active** organization's storage, including rules set earlier with the *Setup Cors for Current Domain* action, and cannot be undone. Click **Apply** to continue or **Cancel**.
4. The job runs in the background and the panel waits for it. When done, **Apply Results** lists each organization with **Applied**, **Unsupported** (that storage type has no CORS support) or **Failed** (hover for the reason). Each organization gets an audit-log entry.

Disabled organizations are skipped, so re-apply after enabling a new customer, or use the per-organization *Setup Cors for Current Domain* action.

### Environment

A read-only health check of the server configuration, useful when something does not work after a deployment.

- **Deployment mode** chip (cloud provider or on-premises) and an overall chip: **All required variables set** or **Missing required variables**.
- Groups of expected environment variables. Each one shows **Required / Optional** and whether it is **set**, **set as empty** or **not defined** (green tick, amber warning, red cross for a missing required variable, grey circle for an optional one). Values of secrets are never displayed.
- **Infra Status** (checked live each time the panel opens): **Key Vault · Availability** (Available, Not available, Not configured or Not applicable, with a reason when there is a problem) and **Key Vault · Seal state** (Sealed, Unsealed, Unknown or Not applicable). A sealed state applies only to the on-premises vault; cloud deployments show Not applicable. A sealed or unavailable vault stops provisioning from reading secrets.

---

## Tenant Management

**There are no separate tenant screens in the Admin Portal.** A *tenant* is the isolated database and storage that belong to one organization, and it is managed entirely from the organization:

| Need | Where |
|---|---|
| Create a tenant | Created automatically with the organization, see [Creating an Organization](#creating-an-organization) |
| See tenant status and steps | Organization detail → **Provisioning** tab and **Provisioning Status** |
| Change tenant database/storage settings | Organization → **Edit** → Infrastructure Configuration (organization must be disabled) |
| Rebuild or retry the tenant | Organization detail → **Run Provisioning** |
| Update the tenant's database structure | Organization detail → **Run Migrations** and **Migration History** tab |
| Switch the tenant on or off | Organization detail → **Enable / Disable** |
| Check tenant-side data sync | Organization detail → **Select Action** (sync actions) and **Audit Log** tab |

> Older versions referred to `/tenants` pages. They no longer exist; opening such an address shows the 404 page.

---

## My Profile and Account Menu

**Path:** **Profile** (sidebar) or Account icon → your name &nbsp;|&nbsp; **URL:** `/profile`

The account menu (top-right icon) shows the current organization (greyed out), your name (opens the profile) and **Logout**. Logout ends the portal session and the identity provider's session.

**My Profile** shows your initials, first and last name and:

| Section | Content |
|---|---|
| Account Information | Account Status (Active/Inactive), Email Address (read only), Contact Number |
| User Permissions | Administrator Access (Yes/No) and Staff Access (Yes/No), read only |

Click **Edit Profile** to change **First Name**, **Last Name** and **Contact Number**, then **Save Changes** ("Profile updated successfully!"). **Refresh** reloads your data. E-mail and permissions cannot be changed here.

---

## Cloud vs On-Premises Differences

The portal adapts to the deployment it is installed in:

| Area | Cloud | On-premises |
|---|---|---|
| Sign-in / identity provider | Auth0 (organizations and invitations) | Authentik (organizations are groups; invitations are not used) |
| Infrastructure provider | Azure | On-Premise (existing PostgreSQL and MinIO/S3) |
| Regions | eastus, eastus2, centralus, westeurope | `default` |
| Database and storage | Created for you in Azure from the SKU/tier you choose | You supply connection details; the database is created on your server if missing and storage can be auto-created on the system MinIO |
| SSO for an organization | Optional (Azure AD connection per organization) | Not available; always off |
| User Creation Mode | Invite or Direct | Direct only |
| Organization invitation page (`/invite`) | Available | Not used |
| After provisioning | Infrastructure settings locked | Connection details and credentials can be updated while the organization is disabled |
| Key Vault seal state in **Environment** | Not applicable | Sealed / Unsealed shown |

---

**Related:** [User & Role Management](14-user-role-management.md) · [Getting Started](01-getting-started.md)
