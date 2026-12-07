# User & Role Management

**Module:** User Management, Role Management &nbsp;|&nbsp; **Audience:** Admin, Owner

---

## Table of Contents

- [Overview](#overview)
- [User List](#user-list)
- [Inviting a User](#inviting-a-user)
  - [Add Role Pop-up](#add-role-pop-up)
  - [What Happens After Submission](#what-happens-after-submission)
- [Resending an Invitation](#resending-an-invitation)
- [Editing a User](#editing-a-user)
  - [Reset Password](#reset-password)
- [User Detail View](#user-detail-view)
- [Role Management](#role-management)
  - [Role Types](#role-types)
  - [Role List](#role-list)
  - [Creating a Role](#creating-a-role)
  - [Role Detail View](#role-detail-view)
  - [Permission Configuration](#permission-configuration)
  - [Data Access Restrictions](#data-access-restrictions)
- [Reporting Hierarchy](#reporting-hierarchy)
- [Master Data Used by This Module](#master-data-used-by-this-module)

---

## Overview

User Management handles user onboarding, profile management and organizational assignment. Role Management defines **what** each user may do (permissions) and **which data** they may see (categories, locations, statuses and departments). Together they implement the system's **Role-Based Access Control (RBAC)**.

The two ideas to keep apart:

| Concept | Question it answers | Where it is set |
|---|---|---|
| **Permission** | *What actions* may this person perform on each type of record (view, add, edit, delete, …)? | Role → **Permissions** |
| **Data access restriction** | *Which records* of those types may they see? | Role → **Categories / Locations / Status / Departments** |

Both are attached to a **role**; users get access only by being assigned a role. There is no per-user permission setting.

---

## User List

**Path:** Sidebar → User Management → **User List** &nbsp;|&nbsp; **URL:** `/users` &nbsp;|&nbsp; **Permission:** View User

A paginated table of every user in your organization. It uses the shared grid, so columns can be shown, hidden, reordered and saved as views (see [Grid & Table Customization](19-grid-customization.md)), and every column with a filter icon can be filtered.

| Column | Shown by default | Notes |
|---|---|---|
| First Name, Last Name, Email | Yes | |
| Position | Yes | Job title |
| **Application Access** | Yes | Whether the user can log in (see [Inviting a User](#inviting-a-user)) |
| Role | Yes | Filterable by role name; not sortable (a user may hold several roles) |
| Created At | Yes | |
| Employee ID, Phone Number, Updated At | Hidden | Turn on from **Customize Columns** |
| Invitation Sent At, Invitation Accepted At | Hidden | Use these to find invitations still waiting to be accepted |
| Custom fields | Hidden / optional | Any non-hidden custom field defined for users (see [Custom Forms](19-custom-forms.md)) |

**Controls**

| Control | Behavior |
|---|---|
| **Add User** (top right) | Opens the invite form. Shown only if you have *Add User* permission. |
| **Clear Filters** (top left) | Enabled only while a filter is active |
| **View** (eye) icon | Opens the [User Detail View](#user-detail-view) |
| **Edit** (pencil) icon | Opens the [edit form](#editing-a-user); shown only with *Edit User* permission |
| **Resend Invitation** (paper-plane) icon | Appears only on rows whose invitation was sent but **not yet accepted**, and only with *Add User* permission. See [Resending an Invitation](#resending-an-invitation). |

> **There is no Delete action for users.** To stop someone using the system, switch **Active User** off in the edit form. Records are kept so that history, audits and approvals that mention the user remain intact.

---

## Inviting a User

**Path:** User Management → **Invite User** (or **Add User** on the User List) &nbsp;|&nbsp; **URL:** `/users/invite` &nbsp;|&nbsp; **Permission:** Add User

The form title is **Invite New User**. It reads **Create New User** if your organization creates users directly with a password, and **Invite New Owner** when a Super Admin is using it.

> **Access check:** in addition to the *Add User* permission, this screen verifies that your role is named **Admin** or **SuperAdmin**; anyone else is sent to the Access Denied page.

| Field | Type | Required | Validation | Depends On |
|---|---|---|---|---|
| First Name | Text | **Yes** | Letters, spaces, hyphens and apostrophes only | — |
| Last Name | Text | **Yes** | Same rule as First Name | — |
| Email Address | Email | **Yes** | Valid email; must be unique across the system (case-insensitive) | — |
| Employee Id | Text | **Yes** | Letters, digits, underscore and hyphen only; must be unique | — |
| Role | Searchable dropdown | **Yes** | One role. The **+** button beside it opens the [Add Role pop-up](#add-role-pop-up). | **Roles** |
| Contact Number | Phone | **Yes** | Country-code selector plus digits; stored as an international number (for example `+971 501234567`) | — |
| Reporting Manager | Searchable dropdown | No | Must be an existing user **with application access** | **Users** |
| Enable Application Access | Switch | — | Default **on**. See below. | — |
| Password | Password | Only in *direct* creation mode, and only when access is enabled | Min. 8 characters with an uppercase letter, a lowercase letter, a number and a special character. An eye icon shows/hides it. | — |

Buttons: **Reset** (clears the form) and **Invite User** (or **Create User** in direct mode). Errors returned by the server are shown under the field concerned; "Too many invitation requests. Please try again later." appears if you exceed the invitation rate limit.

**Why Enable Application Access exists:** some people need to be recorded in AMS (for example as the custodian an asset is assigned to, or an auditor name) but never need to log in. Switching access **off** creates a *profile-only* user: no login account, no invitation, no password. This choice can only be made at creation time. Because a reporting manager must be able to review and approve, profile-only users **cannot be chosen as Reporting Manager**.

**Why a Password field sometimes appears:** your organization is set to either *Invite* mode (the new user gets an email and sets their own password: the field is not shown) or *Direct* mode (you type the password). On-premises deployments are always Direct. In Direct mode, once the user is created the system downloads a **credentials spreadsheet** (organization, email, password). That is the only time the password is visible, so hand it to the user securely.

### Add Role Pop-up

The **+** (*Add Role*) button next to the Role field opens an **Add Role** dialog so you can create a role without leaving the form. It contains **Role Name\*** (required), **Description**, **Permissions**, **Categories**, **Locations** and **Statuses**. On success ("Role created successfully") the role list refreshes. The dialog has no *Departments* field; open the role afterwards in [Role Management](#role-management) to add department access. The button is only usable with *Add Role* permission.

### What Happens After Submission

1. If your organization has a **Workflow Template** that applies to creating a User, the form is submitted as an **approval request**, and the user is created only after approval (the approver may be allowed to correct some fields). See [Workflow Management](11-workflow-management.md). Otherwise the user is created straight away.
2. The user record is created and a success toast appears ("User invited successfully", "User created successfully" or "Owner invited successfully"). You are returned to the User List.
3. **Invite mode:** an invitation email is sent. The user's **Invitation Sent** date is filled and **Invitation Accepted** stays blank until they set a password (see [Accepting an Invitation](01-getting-started.md#accepting-an-invitation)). Invitations are valid for **7 days**.
4. **Direct mode:** the user is active immediately and can sign in with the supplied password.
5. **Access disabled:** the user appears in lists and dropdowns but has no login.

---

## Resending an Invitation

An invitation can lapse or be lost. **Resend Invitation** issues a fresh link and replaces the previous one.

- **From the list:** click the paper-plane icon on the row. A toast confirms "Invitation resent successfully".
- **From the detail page:** click **Resend Invitation** (button labelled *Resending…* while working). It needs *Edit User* permission.

Rules: it is offered only while the invitation is **pending** (sent, not accepted); it is not available on on-premises deployments (there are no invitations there); and if you press it repeatedly you will see "Too many invitation requests. Please try again later."

---

## Editing a User

**Path:** User List → **Edit** icon (or User Detail → **Edit**) &nbsp;|&nbsp; **URL:** `/users/:userId/edit` &nbsp;|&nbsp; **Permission:** Edit User

The page header shows the user's saved name and email, and, where it applies, a **Reset Password** button.

| Section | Fields |
|---|---|
| **Basic Information** | First Name\*, Last Name\*, Position, Employee ID\*, Contact Number\*, **Role\*** (single select), Department (drop-down of departments), Reporting Manager (drop-down of users; the user cannot be their own manager), **Active User** switch |
| **System Information** (read-only) | Email, Invitation Sent, Invitation Accepted |
| **Change Reason** | Appears after you click **Update User** with changes: **Reason for Changes** (required text) |

Buttons: **Cancel** and **Update User** (*Updating…* while saving). On success "User updated successfully" is shown and you return to the list.

**Why Email cannot be changed:** the email is the user's identity at the identity provider. Create a new user instead.

**Why a reason is requested:** edits to people (role changes, deactivation, manager changes) affect access and approval routing, so the reason is stored with the change in the user's history for later audit.

**Active User:** switching it off blocks the user without deleting any record. Switching it back on restores access.

> Like creation, an update may be routed through a Workflow Template if one is configured for Users; then the change applies only after approval.

### Reset Password

Shown only for users who already have a password-based login: users created directly, or invited users who have accepted. A user with a pending invitation has no password yet; use [Resend Invitation](#resending-an-invitation) instead.

1. Click **Reset Password**. A confirmation dialog titled **Reset Password** explains that a new password will be generated, the current one invalidated immediately, and that the action cannot be undone.
2. Click **Reset Password** in the dialog. The administrator never types or sees the new password on screen; it is generated by the system and downloaded **once** as a credentials spreadsheet ("Password reset successfully. New credentials downloaded.").
3. Share that file with the user out-of-band.

---

## User Detail View

**Path:** User List → **View** icon &nbsp;|&nbsp; **URL:** `/users/:userId`

Title: **User Details**, with a back arrow. Buttons (top right): **Resend Invitation** (only while an invitation is pending) and **Edit**; both need *Edit User* permission.

| Section | Content |
|---|---|
| **Header** | Avatar, full name, email |
| **Status row** | **Status** (Active / Inactive badge), **Employee ID**, **Contact Number** |
| **Organization row** | **Position**, **Reporting Manager** |
| **Invitation row** | **Invitation Sent**, **Invitation Accepted** (shows `--` when not applicable) |

Two tabs with their own pagination (5 / 10 / 25 rows):

| Tab | Content |
|---|---|
| **Roles** | Role Name, Description, Type (**System Role** or **Custom Role**) |
| **Permissions** | Permission Name, Description and the **Role** that grants it. Use this tab to answer "why can this person do (or not do) X?". |

---

## Role Management

**Path:** Sidebar → User Management → **Role Management** &nbsp;|&nbsp; **URL:** `/role-management` &nbsp;|&nbsp; **Permission:** View Role

### Role Types

| Role | Kind | Editable | Notes |
|---|---|---|---|
| **Admin** | System | No | All permissions; **not restricted** by the data restrictions below. Assigned to the organization admin created with the organization |
| **Member** | System | No | All *View* permissions plus *Edit Asset*. Assigned automatically to users who sign in through SSO |
| **Custom** | Custom Role | Yes | Created by you with any permissions and restrictions |

Only these two system roles (**Admin** and **Member**) are created automatically with each organization. If you try to open a system role in the edit form you are returned to the list with the message "System roles cannot be modified". Role names must be unique within the organization.

### Role List

A shared grid (see [Grid & Table Customization](19-grid-customization.md)) with default columns **Name, Description, Role Type, System Role, Created At**. The **Add Role** button (top right) needs *Add Role* permission; the row icons are **View** and **Edit** (Edit needs *Edit Role*). **Clear Filters** resets column filters. There is no delete action in the screen.

### Creating a Role

**Path:** Role Management → **Add Role** &nbsp;|&nbsp; **URL:** `/role-management/create` &nbsp;|&nbsp; **Permission:** Add Role

Title: **Create New Role**. Editing uses the same form, titled **Edit Role: <name>**.

| Section / Field | Type | Required | Validation |
|---|---|---|---|
| **Basic Information → Role Name** | Text | **Yes** | Maximum 50 characters; unique per organization ("A role with this name already exists in this company.") |
| **Basic Information → Description** | Text area | No | Maximum 200 characters |
| **Permissions and Access → Permissions** | Searchable multi-select | No | Pick as many permissions as needed |
| **Categories** | Tree multi-select with search | No | Asset categories this role may see |
| **Locations** | Tree multi-select with search | No | Locations this role may see |
| **Status** | Searchable multi-select | No | Asset statuses this role may see |
| **Departments** | Searchable multi-select | No | Departments this role may see |

Buttons: **Cancel** and **Create Role** (**Update Role** when editing). Toasts: "Role created successfully" / "Role updated successfully".

### Role Detail View

**Path:** Role Management → **View** icon &nbsp;|&nbsp; **URL:** `/role-management/details/:roleId`

Title **Role View**; an **Edit** button appears for custom roles only. The header card shows the role name, **Type** (System Role / Custom Role), **Role Type**, **Company**, **User Count**, **Description**, and created / updated details. Five tabs list what the role grants:

| Tab | Columns |
|---|---|
| **Permissions** | Permission Name, Description, Action, Entity Type |
| **Categories** | Category Name, Parent Category |
| **Locations** | Location Name, Parent Location |
| **Statuses** | Status Name, Status ID |
| **Departments** | Department Name |

### Permission Configuration

Permissions are chosen in the **Permissions** multi-select of the role form (there is no grid of ticks). Each permission is an **action** on an **entity type**. Because they are explicit, granting *Add* does **not** automatically grant *View*; give both if users need to see what they create.

| Entity type group | Actions that exist |
|---|---|
| Most entities (Asset, Location, Asset Category, Site, Asset Status, Asset Condition, Department, Supplier, Manufacturer, Model, User, Role, User Group, Asset Transfer, Asset Disposal, Schedule, Activity Type, Checklist Template, Cost Template, Audit, Reader, Vehicle, Custom Form) | Add, Edit, Delete, View |
| Activity | Add, View, Execute |
| Audit Task | View, Execute |
| Workflow | View, Override (act on any open approval task) |
| Workflow Template | Add, View, Delete |
| Floor Plan | View, Add, Manage, Delete |
| Bulk Upload | Add, View |
| Report, Permit | View only |
| Dashboard | Manage (one permission covering add/edit/delete) |

How they show up in the product: they decide which sidebar sections appear ([Permission-Based Menu Access](01-getting-started.md#permission-based-menu-access)), which action buttons are enabled, and which Dashboard cards and charts you see.

### Data Access Restrictions

Permissions say *what* a role can do; restrictions say *which records* it can see. They apply to roles that are **not** Owner/Admin type.

| Restriction | Effect |
|---|---|
| **Categories** | Only assets in the listed categories |
| **Locations** | Only assets at the listed locations |
| **Status** | Only assets with the listed statuses |
| **Departments** | Only assets in the listed departments |

Rules that follow from how the server applies them:

- The restrictions are combined with **AND**: an asset is visible only if its category, location, status **and** department are each allowed.
- **An empty restriction hides everything for that dimension.** A custom role with no Departments selected sees no assets, even if it has *View Asset*. Always fill in all four lists for roles that should see assets; to give a role "all", select every item.
- If a user holds **several roles**, the allowed items in each dimension are **pooled** (combined) across those roles.
- Transfers are stricter: a transfer is visible only if the user can access **every** asset in it.
- Owner and Admin roles bypass all restrictions.

> **Example:** A "Warehouse Operator" role could be restricted to:
> - Categories: "IT Equipment", "Furniture"
> - Locations: "Warehouse A", "Warehouse B"
> - Status: "In Stock", "In Transit"
> - Departments: "Operations"

---

## Reporting Hierarchy

Users are linked through the **Reporting Manager** field, creating an organizational hierarchy:

```
CEO
  ├── VP Operations
  │     ├── Warehouse Manager
  │     │     ├── Operator A
  │     │     └── Operator B
  │     └── Logistics Manager
  └── VP Finance
        └── Asset Controller
```

The reporting hierarchy is used for:
- Workflow escalation (escalate to manager at level N)
- Approval routing (route to reporting manager)
- Organizational reporting

The system follows a maximum of **8 levels** in the reporting chain. Only users with application access can be chosen as a manager, because a manager must be able to log in and act.

---

## Master Data Used by This Module

| Master Entity | Where Used | Purpose |
|---|---|---|
| **Departments** | Edit User → Department; Role → Departments | Organizational assignment; data restriction |
| **Roles** | Invite / Edit User → Role | Permission assignment |
| **Users** | Invite / Edit User → Reporting Manager | Hierarchy establishment |
| **Asset Categories** | Role → Categories | Data restriction |
| **Locations** | Role → Locations | Data restriction |
| **Asset Statuses** | Role → Status | Data restriction |

---

**Related:** [Getting Started](01-getting-started.md) · [Notifications](15-notifications.md) · [Workflow Management](11-workflow-management.md) · [Admin Portal](16-admin-portal.md)
