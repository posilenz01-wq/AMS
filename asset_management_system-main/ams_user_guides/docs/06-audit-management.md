# Audit Management

**Module:** Audit Management &nbsp;|&nbsp; **Audience:** Admin, Owner

---

## Table of Contents

- [Overview](#overview)
- [Audit Request List](#audit-request-list)
- [Creating an Audit Request](#creating-an-audit-request)
- [Audit Scoping Logic](#audit-scoping-logic)
- [Audit Statuses](#audit-statuses)
- [Pending Audits — Audit Execution](#pending-audits--audit-execution)
- [RFID Scanner](#rfid-scanner)
- [Re-Verification](#re-verification)
- [Audit Detail View](#audit-detail-view)
- [Master Data Used by This Module](#master-data-used-by-this-module)

---

## Overview

Audits verify the physical existence, location, and condition of assets. AMS supports:

- **Self Audits** — the creator performs the audit themselves
- **Aided Audits** — an **Assigned To** auditor (and optionally a **Re-Verifier**) performs and reviews the verification

Audits can be scoped to specific assets (**Specific Asset Audit**) or dynamically defined by category, location, department, status, and condition filters (**Detailed Audit**). The list of assets to verify is **fixed when the audit is created**; changing an asset later does not add or remove it from an existing audit unless the audit is edited while still Pending.

**Who sees what:** unless you are a super user, you only see audits where you are the creator, the assigned auditor, or the re-verifier.

---

## Audit Request List

**Path:** Sidebar → Audit Management → **Audit Requests** &nbsp;|&nbsp; **URL:** `/audit/requests`

Columns: **Name**, **Type** (Self Audit / Aided Audit), **Start Date**, **End Date**, **Status**, **Created By**, **Created At**. Name, Type, Status and Created By can be filtered from the column headers.

| Control | What it does |
|---|---|
| **Clear Filters** | Enabled only when a filter is active |
| **Add Audit Request** | Opens the create form (needs *Add Audit* permission) |
| Row **View** | Opens the [Audit Detail View](#audit-detail-view) |
| Row **Edit** | Only works while the audit is **Pending** (a started audit cannot be edited) |
| Row **Delete** | Only works while the audit is **Pending**. Confirmation dialog **Delete Audit Request**: *Are you sure you want to delete this audit request? This action cannot be undone.* |

---

## Creating an Audit Request

**Path:** Audit Requests → **Add Audit Request** &nbsp;|&nbsp; **URL:** `/audit/requests/create`

The page is titled **Create Audit Request** (**Edit Audit Request** when editing) and has a **Basic Information** card, a configuration card, and optional custom fields ("Additional Information"). Buttons: **Cancel** and **Create Audit Request** (**Update Audit Request** when editing).

### Basic Information

| Field (label on screen) | Type | Required | Validation | Depends On |
|---|---|---|---|---|
| Audit Name | Text | **Yes** | Must be unique across audits (max 255 characters). Locked when editing. | — |
| Audit Type | Dropdown | **Yes** | **Self Audit** or **Aided Audit** (default Self Audit) | — |
| Start Date | Date | **Yes** | Cannot be in the past (*Start date cannot be in the past*) | — |
| End Date | Date | **Yes** | Disabled until a Start Date is chosen; cannot be before the Start Date. Changing the Start Date past the End Date clears the End Date | **Start Date** |
| Specific Asset Audit (if unchecked, this will be a Detailed Audit) | Checkbox | No | Default off. Locked when editing | — |
| Visible Fields | Multi-select (searchable) | Configurable | Which asset fields the auditor sees while verifying: Asset Name, Asset Tag, Category, Location, Department, Asset Status, Asset Condition, Serial Number, Manufacturer, Model, Purchase Date, Cost, Warranty Expiration, Assigned To, RFID Tag. If none are chosen the auditor sees the default columns | — |
| Assigned To | Dropdown (searchable) | **Yes, for Aided Audit** | Shown only for Aided Audit. You cannot assign yourself (your own user is hidden in the list). Error: *Assigned user is required for aided audits* | **Users** |
| Re-Verifier | Dropdown (searchable) | No | Shown only for Aided Audit. Cannot be yourself | **Users** |

Both the assigned auditor and the re-verifier must be users who have app access.

Administrators can hide fields, rename labels, or make some of these mandatory through [Custom Forms](19-custom-forms.md); any custom fields appear in an **Additional Information** section and mandatory ones must be filled.

### Configuration card

The heading and content depend on the checkbox:

| Mode | Heading | What you provide |
|---|---|---|
| Specific Asset Audit **on** | **Specific Asset Configuration** | Pick the assets with the asset selector (search with 3+ characters, filter by Category / Location / Department, tick rows, **Clear Selection**). At least one asset is required: *At least one asset must be selected for specific asset audit* |
| Specific Asset Audit **off** | **Detailed Configuration** | **Categories**, **Locations**, **Departments**, **Asset Statuses**, **Asset Conditions** (all multi-select). **At least one filter must be selected**: *At least one filter must be selected for detailed audit* |

### Conditional Field Logic

```
Audit Type = Self Audit
  → Assigned To, Re-Verifier: hidden (the creator performs the audit; no re-verification step)

Audit Type = Aided Audit
  → Assigned To: visible and REQUIRED
  → Re-Verifier: visible, optional

Specific Asset Audit = ON  → asset selector shown (REQUIRED)
Specific Asset Audit = OFF → five scope filters shown (at least ONE required)
```

### Server-side checks

- A Detailed audit is rejected if **no assets match** the filters (*No matching assets found for the specified detailed audit configuration*).
- A Specific audit is rejected if any chosen asset does not exist.
- Editing is allowed **only while the audit is Pending** (*Cannot update an audit that is not in PENDING state*). Saving an edit replaces the scope configuration.

---

## Audit Scoping Logic

| Scope Mode | Configuration | Assets Included |
|---|---|---|
| **Specific** | Checkbox on; select individual assets | Only the explicitly selected assets |
| **Detailed** | Checkbox off; use filter combinations | All assets matching **all** the selected filter groups (categories, locations, departments, statuses, conditions). Within one group any selected value matches. |

> **Note:** A detailed audit cannot be created without at least one filter, so it never silently covers the whole register.

---

## Audit Statuses

| Status (label) | Description | Next Possible Statuses |
|---|---|---|
| **Pending** | Audit created; no asset verified yet | In Progress, Completed / Pending with Re-verifier (if closed), Expired |
| **In Progress** | At least one asset has been verified, but not all | Pending with Re-verifier or Completed (automatically when every asset is verified, or when the audit is closed), Expired |
| **Pending with Re-verifier** | Every asset is verified (or the audit was closed) and a re-verifier is assigned; awaiting their decision | Completed (approved), Pending (declined), Expired |
| **Completed** | All verifications done (and approved, if a re-verifier exists) | *(terminal)* |
| **Expired** | End date passed before the audit finished (a scheduled background check marks it) | *(terminal)* |

The first verification of any asset moves the audit from Pending to In Progress. When the last asset is verified the audit goes to **Pending with Re-verifier** if a re-verifier is assigned, otherwise straight to **Completed**.

---

## Pending Audits — Audit Execution

**Path:** Sidebar → Audit Management → **Pending Audits** &nbsp;|&nbsp; **URL:** `/audit/pending`

Lists your audits whose status is **Pending** or **In Progress**. Each row shows a **Progress** bar (verified / total assets, with a percentage) and three buttons: **All**, **Verified** and **Unverified**, which open the asset list filtered accordingly (`/audit/:id/assets`, `/audit/:id/assets/verified`, `/audit/:id/assets/unverified`). Requires *View Audit Task* permission.

### The asset verification screen

The page title is *"{Audit name} - All Assets / Verified Assets / Unverified Assets"*. It has a search box (asset name or category) with a **Search** button, and a table with the audit's **Visible Fields** (or the default columns Asset Name, Asset Tag, Category, Location, Department, Asset Status, Asset Condition), followed by **Scanned Tag**, **Scan Type**, **Status**, **Verified By**, **Remarks** and, for the person allowed to verify, **Actions**.

Who can verify: for a **Self audit** the creator; for an **Aided audit** only the **assigned auditor**. Others see the table without action buttons (the server also refuses their requests).

| Action | Resulting status | Description |
|---|---|---|
| **Present** | Present | Asset physically found and matches records |
| **Not Present** | Not Present | Asset not found at the expected location |

Clicking either opens a confirmation dialog (**Mark Asset as Present** / **Mark Asset as Not Present**) with an optional **Remarks** field (e.g. "Found in storage room B instead of Room 101"), then **Confirm** (or **Cancel**). The action buttons only appear for assets still **Pending** (not yet verified). Each verification is recorded as a **Manual** scan with your name and time.

### Other statuses an asset can have

| Status | Meaning | How it arises |
|---|---|---|
| **Pending** (No Action) | Not verified yet | Initial state |
| **Invalid** | The scanned tag does not match any asset in AMS | Created by the scan-validation service when an unknown tag is scanned |
| **Extra** | A known asset that is **not in the audit scope**, or is in scope but was scanned from the wrong location (more than about 100 m from its registered location) | Created by the scan-validation service. Re-scanning an in-scope asset at the right place turns it back to Present |

The manual **Present / Not Present** buttons on this screen do not create Invalid or Extra entries; adding assets to an audit after it is created is done by editing the audit while Pending.

### Transferring misplaced assets

An asset that is **Extra**, has a recorded scanned location, and which you are permitted to transfer shows a checkbox. Tick one and click **Add Transfer** to open the transfer form with the destination fixed to the scanned location (see [Asset Transfer](04-asset-transfer.md)). Because the system currently accepts only one asset per transfer request, transfer **one asset at a time**; submitting several together is rejected.

### Closing an audit

From the [Audit Detail View](#audit-detail-view), **Close Audit** ends a Pending or In Progress audit early. It marks every still-unverified asset **Not Present** (recorded as a System scan), then moves the audit to **Pending with Re-verifier** (if a re-verifier is assigned) or **Completed**.

---

## RFID Scanner

**Path:** Sidebar → Audit Management → **RFID Scanner** &nbsp;|&nbsp; **URL:** `/audit/rfid-scanner`

Requires *View RFID* permission. The screen has two halves:

- **Select Audit** — click one of your pending audits (shown with its status and due date). *No pending audits available. Please create an audit first.* appears if there are none.
- **RFID Scanner panel** (disabled until an audit is selected) — a **Connect Scanner / Disconnect Scanner** button with a Connected/Disconnected indicator, a **Batch Scanning Mode** switch, a **Manual Asset ID Entry** switch with an **Asset ID** box and **Add Asset ID** button.
- **Scanned Assets (n)** — list of captured IDs with a status chip (Pending, Verified, Error), a delete icon each, **Clear All** and **Process Assets**.

**Process Assets** looks up each scanned ID in the selected audit and marks the matching audit asset **Present** with the remark *Verified via RFID scanner*. An ID that is not part of the audit shows as **Error** (*Failed to verify asset*) and is **not** added as an Extra asset.

> **Important:** the scanner connection on this screen is currently a demonstration connector (connecting can randomly fail and scans are simulated). For dependable results use **Manual Asset ID Entry**, or verify with the Present / Not Present buttons. Location-aware RFID/barcode validation (Present / Extra / Invalid by scan position) is performed by the audit scan-validation service used by scanning clients.

> **Prerequisite:** RFID readers must be configured and connected. See [RFID Management](09-rfid-management.md).

---

## Re-Verification

**Path:** Sidebar → Audit Management → **Reverifier Audits** &nbsp;|&nbsp; **URL:** `/audit/reverifier`

Lists audits with status **Pending with Re-verifier** (progress bar plus a **Review** button per row, requires *View Audit Task* permission). **Review** opens **Re-verify Audit** (`/audit/:id/reverify`), which shows the **Audit Details** (name, type), the **Audit Assets** table (Asset Tag, Asset Name, Status, Verification Date, Verified By, Remarks) and the **Reverification Decision** buttons:

| Action | Dialog | Result |
|---|---|---|
| **Approve** | **Approve Audit** — *This will mark the audit as completed.* Optional **Comments** | Audit becomes **Completed** |
| **Decline** | **Decline Audit** — *This will reset all asset statuses and return the audit to pending status.* Requires **Revised End Date \*** (error *Please select a revised end date*); optional **Comments** | **All** asset results are cleared, the audit returns to **Pending** with the new end date, and the auditor must verify everything again |
| **Cancel** | — | Returns to the list |

Only the assigned re-verifier can approve or decline, and only while the audit is Pending with Re-verifier. If the audit is not in that state the page shows *This audit is not currently pending re-verification*.

---

## Audit Detail View

**Path:** Audit Requests → Click an audit row &nbsp;|&nbsp; **URL:** `/audit/requests/:id`

The page is titled **Audit Request Details**, with the audit name as heading and two header buttons:

| Button | Condition | Description |
|---|---|---|
| **Close Audit** | Status = Pending or In Progress | Opens dialog **Close Audit**: *This will mark all unmarked assets as "Not Present" and complete the audit. This action cannot be undone.* **Confirm Close** / **Cancel** |
| **Download Report** | Always | Starts report generation in the background; a message says you will be notified when it is ready for download |

| Section | Content |
|---|---|
| **Header block** | Audit Name, Audit Type, Status chip, Audit Scope (Specific Asset Audit / Detailed Audit), Start Date, End Date, Assigned To (aided only), Re-verifier, Visible Fields (as chips), Created At, Last Updated, custom field values |
| **Reverification Required** | Banner shown when status = Pending with Re-verifier: *This audit has been completed by the assigned auditor and is awaiting review by the re-verifier.* |
| **Detailed Configuration** | For Detailed audits: the Categories, Locations, Departments, Asset Statuses and Asset Conditions used as the scope |
| **Audit Assets (n)** | Paged table: Asset Name, Asset Tag, Category, Location, Department, Asset Status, Asset Condition, Scanned Tag, Scan Type, Status, Verification Date, Verified By, Remarks. **View All Assets** opens the full verification screen. Transferable Extra assets show a checkbox and **Add Transfer** |
| **Audit Summary** | Below the page: status chip, Total Assets, Verification %, Auditor, Re-verifier, counts of Verified, Missing and Discrepancy (invalid) assets, and the Latest Status Change (status, changed by, time, comments). A blue banner shows progress while In Progress |

---

## Master Data Used by This Module

| Master Entity | Where Used | Purpose |
|---|---|---|
| **Asset Categories** | Scope filter | Filter audit scope by category |
| **Locations** | Scope filter | Filter audit scope by location |
| **Departments** | Scope filter | Filter audit scope by department |
| **Asset Statuses** | Scope filter | Filter audit scope by status |
| **Asset Conditions** | Scope filter | Filter audit scope by condition |
| **Users** | Assigned To, Re-Verifier | Personnel assignment |
| **Custom Forms** | Audit form | Extra fields and field visibility |

---

**Related:** [Asset Management](03-asset-management.md) · [Asset Transfer](04-asset-transfer.md) · [RFID Management](09-rfid-management.md) · [Reports](12-reports.md)
