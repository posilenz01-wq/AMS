# Getting Started & Navigation

**Module:** Platform Overview &nbsp;|&nbsp; **Audience:** All Users

---

## Table of Contents

- [Logging In](#logging-in)
- [Accepting an Invitation](#accepting-an-invitation)
- [Screen Layout](#screen-layout)
- [Dashboard](#dashboard)
- [User Profile](#user-profile)
- [Notification Preferences](#notification-preferences)
- [Sidebar Navigation](#sidebar-navigation)
- [Permission-Based Menu Access](#permission-based-menu-access)
- [Common UI Patterns](#common-ui-patterns)
- [Access Denied, Page Not Found and Logging Out](#access-denied-page-not-found-and-logging-out)

---

## Logging In

1. Open the AMS application URL in a supported browser (Chrome, Edge, Firefox, Safari).
2. If you are not signed in, AMS automatically sends you to your organization's **identity provider** login page. You do not need to find a "Login" button. The progress messages you may briefly see are *Checking authentication…*, *Redirecting to login…*, *Preparing your session…* and *Loading your profile…*.
3. Enter your credentials (or choose your corporate **SSO** provider if your organization has SSO enabled).
4. After successful sign-in you are returned to the page you originally asked for. If you opened the bare application URL, you land on the **Dashboard**.

**Why the login page looks different between deployments:** authentication is handled by an external identity provider, not by AMS itself. Cloud deployments use **Auth0**; on-premises deployments use **Authentik**. The AMS screens described in this guide are the same in both cases; only the login/password pages differ.

> **First-time users:** You will receive an invitation email (cloud) or a set of credentials from your administrator (see below). Until you have completed that step you cannot log in.

---

## Accepting an Invitation

How a new user gets access depends on the setting your organization uses when administrators add users:

| Creation mode | What the new user receives | What the user does |
|---|---|---|
| **Invite** (default for cloud organizations) | An invitation email with a link | Opens the link and sets a password (steps below) |
| **Direct** (always the case for on-premises) | A credentials spreadsheet handed over by the administrator; no email | Signs in with the supplied email and password |

For the invite flow:

1. Click the link in the invitation email. It opens the **Set Up Your Password** page, which shows your email address and the organization you are joining.
2. Type a **Password** and a **Confirm Password**. A strength indicator checks five rules: at least 8 characters, an uppercase letter, a lowercase letter, a number and a special character. The **Set Password** button stays disabled until every rule is met and both fields match (otherwise you see "Passwords do not match").
3. Click **Set Password**. After a short pause you are redirected to the login page to sign in with the new password.

**Why invitations expire:** an invitation link is single-use and valid for **7 days**, so that a forwarded or forgotten email cannot be used long after the user was added. If the page shows one of the following titles, ask your administrator to use **Resend Invitation** (see [User & Role Management](14-user-role-management.md#resending-an-invitation)):

| Page title | Meaning |
|---|---|
| **Invitation Expired** | More than 7 days since the invitation was sent |
| **Invitation Already Used** | The password was already set; just log in |
| **Invalid Invitation** | The link is incomplete or wrong (copy the full link from the email) |
| **Too Many Attempts** | Rate limit reached; wait and retry |

> **Note:** On-premises (Authentik) deployments have no invitation links. Administrators create users with a password and hand over the credentials directly.

---

## Screen Layout

Every screen after login shares the same frame:

| Area | What it contains |
|---|---|
| **Header (top bar)** | Company logo (your organization's logo if one is configured, otherwise the default), a **company name** button, the **Help** icon, the **bell** (notifications) and your **account** avatar |
| **Sidebar (left)** | An **Add Asset** button (only if you may add assets) and the navigation menu |
| **Content area** | The screen you opened |
| **Footer (bottom)** | Copyright line and a **Privacy Policy** link |

### Header icons

| Control | Behavior |
|---|---|
| **Company button** | Shows the name of the organization you are signed in to. Its dropdown only repeats the name; **there is no organization switching in this screen**. Your account is tied to the organization shown. |
| **Help (?)** | Opens this user guide in a **new browser tab**, on the chapter that matches the screen you are on (for example, on the Users or Role Management screens it opens [User & Role Management](14-user-role-management.md)). On screens with no matching chapter (such as the Dashboard, Profile or Notifications list) it opens the guide's home page. |
| **Bell** | Shows the unread-notification count and opens the notification panel. See [Notifications](15-notifications.md). |
| **Account avatar** | Opens the account menu (below). The avatar shows your initials. |

### Account menu

| Item | Behavior |
|---|---|
| Company (greyed out) | Shows the current company; informational only |
| **Your name** | Opens your [User Profile](#user-profile) |
| **Settings** | Present in the menu but currently has no action |
| **Logout** | Signs you out of AMS and, where applicable, of the identity provider's single-sign-on session |

### Sidebar behavior

- Click a parent item (for example **Master Data**) to expand or collapse its sub-menu; clicking a child opens that screen.
- The **chevron button** at the edge of the sidebar collapses it to an icon-only rail (tooltips show the names; sub-menus open as a fly-out panel next to the icon) and expands it again.
- On narrow screens (tablet/phone widths) the sidebar is hidden; the **hamburger (menu) icon** at the left of the header opens and closes it.
- The **Add Asset** button at the top is a shortcut to the asset creation wizard. It appears only when your role includes both access to **Assets Listing** and permission to add assets.

---

## Dashboard

**Path:** Sidebar → **Dashboard** &nbsp;|&nbsp; **URL:** `/dashboard`

The Dashboard is the landing page. It has two layers: fixed **summary cards** at the top and your own **custom dashboards** below.

### Summary cards

Each card is a shortcut: clicking it opens the underlying list already filtered.

| Card | Subtitle | Opens |
|---|---|---|
| **Total Assets** | Assets in the system | Assets Listing |
| **New Assets** | Created this month | Assets Listing filtered to new assets |
| **Asset Transferred** | this month | Asset Transfer, filtered to this month |
| **Assets Disposed** | this month | Asset Disposal, filtered to this month |
| **Pending Audits** | Awaiting action | Pending Audits |
| **Workflow Approved** | this month | Approval Tasks, *approved* tab |
| **Pending Workflow Approvals** | Awaiting action | Approval Tasks, *pending* tab |
| **Pending Activities** | Awaiting action | Activities filtered to *Pending* |

**Why you may see fewer cards than a colleague:** the server decides which card groups you may see from your role. Assets, Transfers, Disposals, Audits, Workflows and Activities each need **View** permission on that module. With none of them you see "No metrics available to display". The numbers are also limited to the data your role is allowed to see (see [Data Access Restrictions](14-user-role-management.md#data-access-restrictions)).

### Custom dashboards

Beneath the cards you can build personal dashboards made of chart **widgets**.

- Each dashboard is shown as a **tab**. Dashboards are **private to you**; they are not shared with other users, and names must be unique per user.
- The **+** button (tooltip *Create New Dashboard*) next to the tabs, or the **Create Dashboard** button on an empty page, opens a dialog with **Dashboard Name** (required) and **Description (Optional)**.
- For the selected dashboard you see its name, description and *Last updated* time, then these controls:

| Control | Purpose |
|---|---|
| **Grid / List** toggle | Show widgets two per row or one per row |
| **Refresh** | Reload the widgets' data |
| **⋮ menu** | **Export as PNG**, **Export as PDF** (the whole dashboard, summary cards included), **Edit Dashboard** (rename / change description) and **Delete Dashboard** (confirmation required; all its widgets are deleted too) |
| **Add Widget** (**+**) | Opens the widget builder |

**Widget builder** (dialog *Create New Widget* / *Edit Widget*, four steps with **Back / Next**):

1. **Data Source:** Asset, Asset Transfer, Asset Disposal, Audit, Workflow or Activity / Schedule.
2. **Chart Type:** Bar, Pie, Line or Area.
3. **Configuration:** optional **Widget Title**, **Metric (Y-Axis)** (what is measured), **Group By (X-Axis)** (how it is split), **Sort By** (Highest First, Lowest First, Label A → Z, Label Z → A), optional **Top N** (limit the chart to the top N items) and a **Show Legend** switch. Metric and Group By are mandatory; the options offered depend on the data source.
4. **Filters (Optional):** informational only for now ("Advanced filtering options will be available in a future update"). Click **Create** (or **Update** when editing).

Each widget card has a **Download Chart** icon (PNG or PDF) and a **⋮** menu with **Edit** and **Delete** (confirmation required).

**Why charts respect your role:** widget data is filtered on the server to the categories, locations, statuses and departments your role may see; users with the Owner or Admin role type are not restricted.

---

## User Profile

**Path:** Account avatar menu (top-right) → **your name**, or Sidebar → **Profile** &nbsp;|&nbsp; **URL:** `/profile`

The page is titled **My Profile**. It shows your avatar (initials), name, email and a **Bio** card, followed by the details below.

| Field | Description | Editable by you |
|---|---|---|
| First Name / Last Name | Your display name | Yes |
| Email | Your login identity | No |
| Bio | Free-text "about me" | Yes |
| Status | **Active** or **Inactive** badge | No |
| Employee ID | Your organization employee identifier | Yes |
| Contact Number | Phone number with a country-code selector | Yes (must be a valid number) |
| Position | Job title, maintained by an administrator | No |
| Department | Assigned department | No |
| Company | Your organization | No |
| Address | Postal address | Yes |
| Date of Birth | Date picker | Yes |
| Invitation Sent / Invitation Accepted | When your invitation was sent and when you accepted it (blank for users created directly) | No |

**To edit:** click **Edit Profile**, change the fields, then **Save Changes** (or **Cancel** to discard). Saving shows "Profile updated successfully!". The button reads *Saving…* while the request runs. Leaving the page while editing discards the unsaved edits.

Two tabs at the bottom are read-only and explain **why you can or cannot do something**:

| Tab | Content |
|---|---|
| **Roles** | Each assigned role with its description and type (**System Role** or **Custom Role**) |
| **Permissions** | Every permission you hold (name, description and the **role** that grants it). If an action is missing for you, check here first. |

> **Not on this page:** there is no profile-photo upload, language selector or reporting-manager field. Department, position and reporting manager are changed by an administrator through [User & Role Management](14-user-role-management.md#editing-a-user).

---

## Notification Preferences

**Path:** Bell icon → **gear icon** (*Notification settings*), or go directly to `/notification-preferences`

Here you decide, per notification type, whether you get notified and through which channels. The page shows **Delivery Channels (all notifications)** switches for **In-App, Email, SMS and Push** and a **Notification Types** table with a checkbox per channel, a **Frequency** drop-down and an **Enabled** switch for each type.

The full explanation, including which channels are actually delivered today and what each setting does behind the scenes, is in [Notifications](15-notifications.md#notification-preferences).

---

## Sidebar Navigation

The sidebar is the primary navigation element. A menu entry only appears if your role allows it. Below is the complete menu tree in the order shown on screen.

```
├── Dashboard
├── User Management
│   ├── User List
│   ├── Invite User
│   └── Role Management
├── Assets Listing
├── Asset Transfer
├── Asset Disposal
├── Asset Tag Template
├── Floor Plan Management
│   ├── Floor Plans
│   └── Interactive Editor
├── Depreciation
├── Reports
│   └── All Reports
├── Audit Management
│   ├── Audit Requests
│   ├── Pending Audits
│   ├── Reverifier Audits
│   └── RFID Scanner
├── RFID Management
│   ├── RFID Readers
│   └── Vehicle Management
├── Schedule Management
│   ├── Schedules
│   ├── Activities
│   ├── User Groups
│   ├── Activity Types
│   ├── Checklist Templates
│   └── Cost Templates
├── Master Data
│   ├── Sites
│   ├── Locations
│   ├── Asset Categories
│   ├── Departments
│   ├── Asset Status
│   ├── Asset Conditions
│   ├── Manufacturers
│   ├── Models
│   └── Suppliers
├── Custom Forms Management
│   ├── Custom Forms
│   └── List Masters
├── Workflow Management
│   ├── Workflow Templates
│   ├── Approval Tasks
│   └── Workflow Transactions
├── Bulk Upload
│   ├── Sites, Locations, Asset Categories, Departments
│   ├── Asset Status, Asset Condition, Manufacturer, Model, Supplier
│   └── Users, Assets, Asset Images, RFID Reader, Vehicle
└── Profile
```

Notes on screens that are reachable but **not** listed in the menu:

- **Reader Types**, **Asset Scans** and the reader **Activity Logs** are reached from inside the RFID screens, not from the sidebar. See [RFID Management](09-rfid-management.md).
- **Permits** have no menu; they are downloaded from Transfer, Disposal and Activity detail pages. See [Permits](17-permits.md).
- **Notifications** (the full list) is opened from the bell: [Notifications](15-notifications.md).
- **Asset Tag Template** has no permission key of its own in the sidebar, so it appears for every signed-in user. See [Asset Tag Printing](18-asset-tag-printing.md).

---

## Permission-Based Menu Access

Every role is a collection of **permissions**, each being an *action* on an *entity* (for example "View Asset" or "Add Location"). The sidebar is built from those permissions, so the menu is a direct picture of what your role is allowed to do.

**The rule:** a top-level menu appears when your role holds **any** permission (view, add, edit, delete, …) on **at least one** of the entities that menu covers. In general a child entry then appears only when you also hold the **View** permission for that specific screen (a few entries, such as RFID Scanner and Asset Tag Template, are not individually gated in the menu). Opening a URL directly without the permission sends you to the [Access Denied](#access-denied-page-not-found-and-logging-out) page, so hiding a menu is never the only protection.

| Menu Section | Appears when your role has permissions on… | Screen permission key |
|---|---|---|
| Dashboard | Always shown | `dashboard_menu` |
| User Management | Users or Roles | `user_mgmt_menu` |
| Assets Listing | View Asset | `view_asset_scr` |
| Asset Transfer | Asset Transfer | `asset_transfer_menu` |
| Asset Disposal | Asset Disposal | `asset_disposal_menu` |
| Floor Plan Management | Floor Plan | `floor_plan_menu` |
| Depreciation | View or Edit Asset | `depreciation_menu` |
| Reports | Report | `reports_menu` |
| Audit Management | Audit or Audit Task | `audit_mgmt_menu` |
| RFID Management | Reader or Vehicle | `rfid_mgmt_menu` |
| Schedule Management | Schedule, Activity, User Group, Activity Type, Checklist Template or Cost Template | `schedule_mgmt_menu` |
| Master Data | Asset Category, Status, Condition, Site, Location, Department, Supplier, Manufacturer or Model | `master_menu` |
| Custom Forms Management | Custom Form | `custom_form_menu` |
| Workflow Management | Workflow or Workflow Template | `workflow_mgmt_menu` |
| Bulk Upload | Bulk Upload | `bulk_upload_menu` |
| Profile | Always shown | `user_profile_menu` |

Within a section, each child needs its own View permission. For example, **Invite User** needs *Add User*, **User List** needs *View User*, **Role Management** needs *View Role*, and each Master Data entry needs the View permission of that entity.

### Default system roles

Every organization is created with two system roles (they cannot be edited):

| Role | Type | What it holds |
|---|---|---|
| **Admin** | `admin` | All permissions; not restricted by data scoping. Assigned to the organization admin created with the organization |
| **Member** | `member` | All **View** permissions plus **Edit Asset**. Assigned automatically to users who sign in through SSO |

Administrators can create **custom roles** with any combination of permissions and data restrictions. See [User & Role Management](14-user-role-management.md).

---

## Common UI Patterns

| Pattern | Description |
|---|---|
| **List View** | Paginated table (rows per page: 5, 10, 25, 50 or 100) with column sorting, per-column filters and an **Actions** column (View, Edit, Delete as permitted). Page, sort and filters are kept in the browser address, so a refresh or a *Back* from a detail page returns you to the same view, and you can share the link. "No records found" is shown when nothing matches. |
| **Clear Filters** | Button at the top-left of many lists; enabled only when a filter is active. |
| **Grid Customization** | Show/hide, reorder, and resize columns, and save the layout as a named view. See [Grid & Table Customization](19-grid-customization.md). |
| **Create / Edit Form** | Multi-field form with validation. Required fields are marked with an asterisk (*). Server-side errors appear under the field concerned. |
| **Detail View** | Read-only view of a record with a back arrow in the title, an **Edit** button (if permitted) and tabs for related data (history, documents, etc.). |
| **Tree Selector** | Hierarchical picker used for categories and locations (parent → child navigation). |
| **Searchable Dropdown** | Type-ahead dropdown that searches the server; loads more results as you scroll. |
| **Toast Notifications** | Temporary alerts for success, error, and warning messages. |
| **Confirmation Dialog** | Modal dialog before destructive actions (delete, cancel, dispose). |
| **Multi-Step Wizard** | Sequential form steps (e.g., asset creation) with back/next navigation. |
| **Bulk Actions** | Select multiple rows via checkbox, then apply an action to all selected items. |
| **Change Reason** | When you save edits to some records (for example a user), a **Reason for Changes** box appears and must be filled; it is stored in the record's history. |
| **Approval-controlled changes** | If your organization has a workflow template for a record type (for example Users), submitting the form creates an approval request instead of changing the data immediately. See [Workflow Management](11-workflow-management.md). |

---

## Access Denied, Page Not Found and Logging Out

| Situation | What you see | What to do |
|---|---|---|
| You open a screen your role does not permit | **Access Denied**: "You don't have permission to access this page." with a **Go to Dashboard** button | Ask your administrator for the permission (check your [Profile → Permissions tab](#user-profile)) |
| The address does not exist | **404 Page Not Found** with a **Go to Home** button | Use the sidebar |
| You choose **Logout** (or open `/logout`) | A "Signing out…" screen, then the identity provider's sign-out page | Close the browser tab or log in again |

---

**Next:** [Master Data Configuration](02-master-data-configuration.md): set up the foundational data before creating assets.
