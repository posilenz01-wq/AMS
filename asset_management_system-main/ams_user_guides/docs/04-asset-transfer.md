# Asset Transfer

**Module:** Asset Transfer &nbsp;|&nbsp; **Audience:** All Users

---

## Table of Contents

- [Overview](#overview)
- [Transfer List](#transfer-list)
- [Creating a Single Asset Transfer](#creating-a-single-asset-transfer)
- [Creating a Bulk Asset Transfer](#creating-a-bulk-asset-transfer)
- [Transfer Statuses](#transfer-statuses)
- [Transfer Detail View](#transfer-detail-view)
- [Managing Transfers](#managing-transfers)
- [Transfer Dashboard](#transfer-dashboard)
- [RFID-Based Movement Tracking](#rfid-based-movement-tracking)
- [Master Data Used by This Module](#master-data-used-by-this-module)

---

## Overview

Asset transfers move an asset from its current location (and optionally department and custodian) to a new destination. Use a transfer instead of editing the asset directly whenever you need an audit trail, an approval, a permit, or physical movement verification.

What a transfer gives you:

- **Workflow approval** — if a workflow template matches the request, it goes to approvers; if none matches, the transfer is **auto-approved** at once.
- **A permit** — an Asset Transfer Permit PDF is generated when the transfer becomes Approved (see [Permits](17-permits.md)).
- **Optional RFID movement tracking** — check-out and check-in are verified by RFID readers.
- **History** — when a transfer completes, the asset's location (and custodian/department, if you specified them) is updated and a record is added to the asset's **Transfer History** tab.

---

## Transfer List

**Path:** Sidebar → **Asset Transfer** &nbsp;|&nbsp; **URL:** `/asset-transfer`

The list shows **one row per asset in a transfer request**. The default columns are: Asset Tag, Asset Name, Category, Asset Status, Source Location, Source Custodian, Source Department, Destination Location, Destination Custodian, Destination Department, Transfer Status and Request Date. Additional columns (Reason, Comments, Transfer Cost, Completed Date, Serial Number, Purchase Value, Asset Location, Asset Department and any custom fields) can be turned on from the column chooser.

| Control | What it does |
|---|---|
| Column filters / search | Narrow the list by any visible column |
| **Clear Filters** | Enabled only when a filter is active; resets all filters |
| **Add Transfer** | Opens the single-asset transfer screen (requires *Add Asset Transfer* permission) |
| **Bulk Transfer** | Shown but **disabled** (tooltip: *Under RFID development*) — see [Creating a Bulk Asset Transfer](#creating-a-bulk-asset-transfer) |
| Click a row | Opens the transfer detail view |

Dashboard links can open this list pre-filtered to *today*, *this week*, *this month* or *this year* by request date.

> **Visibility:** You only see transfers you are allowed to access under your role (location/department visibility rules).

---

## Creating a Single Asset Transfer

**Path:** Asset Transfer → **Add Transfer** &nbsp;|&nbsp; **URL:** `/asset-transfer/new`

The page is titled **New Asset Transfer** and has two parts: choosing the asset, then filling the **Transfer Details** form (which appears only after an asset is selected).

### Step 1 — Select Asset

Search for the asset (type at least 3 characters) and/or narrow the list with the **Category**, **Location** and **Department** filters (**Apply Filters** / **Clear Filters**). The table shows Asset Tag, Name, Category, Location, Department and Custodian. Tick the asset's checkbox; **Clear Selection** removes it.

The picker only offers assets that **can** be transferred. It deliberately hides assets that:

- already belong to an **open transfer request** (not yet Completed, Rejected or Cancelled),
- have an **open disposal request**, or
- are tied to an **open, movement-tracked schedule activity**.

Disposed assets can never be transferred.

### Step 2 — Transfer Details

| Field (label on screen) | Type | Required | Rules | Depends On |
|---|---|---|---|---|
| Reason for Transfer | Dropdown | **Yes** | Relocation, Reassignment, Maintenance, Disposal, Other | — |
| Destination Location | Tree Select (searchable) | **Yes** | Must differ from the asset's current location unless the department or user also changes (see below) | **Locations** |
| Target Department | Dropdown | No | — | **Departments** |
| Target User | Dropdown | No | **Disabled until a Destination Location is chosen** (placeholder *Select a location first*). Lists only active users whose role has access to the destination location (admins/owners are always included). Cleared whenever the location or department changes. | Destination Location |
| Enable Movement Tracking | Checkbox | No | Default: off. Helper text: *Enable RFID movement tracking to automate the check-out and check-in process* | — |
| Tracking Type | Radio | When tracking is on | **Vehicle Tracking** (default) or **Asset Tracking**. Shown only when Movement Tracking is enabled. | Movement Tracking |
| Transport Vehicle (Required / Optional) | Dropdown | **Yes** when Movement Tracking = on and Tracking Type = Vehicle; otherwise optional | Label switches between *Required* and *Optional*. Disabled when Tracking Type = Asset. Only vehicles not already engaged in another open transfer or activity are listed. | **Vehicles** |
| Cost of Transfer | Number | No | Must be zero or positive | — |
| Comments | Text area | No | Max 500 characters | — |
| Upload Documents | **Select Files** button | No | Multiple files; each shown with size and a **Remove** button | — |
| Custom form fields | — | As configured | Any custom fields configured for Asset Transfer appear below Comments | [Custom Forms](19-custom-forms.md) |

> **Configurable fields:** Administrators can hide fields or rename their labels via Custom Forms (system fields). Reason and Destination Location are mandatory by default; the others are optional.

Buttons: **Cancel** (back to the list) and **Submit Transfer**.

### Validation rules enforced on submit

| Rule | Message / behaviour |
|---|---|
| Asset has no current location | *Can't Transfer Assets without `from_location` Details* |
| Same location, department **and** user as the asset already has | *You cannot transfer asset … to the same location, department, and user.* |
| Asset already in an open transfer | *… is already part of an open transfer request.* |
| Asset has an open disposal request | *… has an open disposal request.* |
| Asset is part of a scheduled activity involving movement | *… is part of a scheduled activity involving movement.* |
| Movement Tracking on, Tracking Type = Asset, and an asset has no RFID EPC ID | Rejected — every asset must carry an RFID tag to be tracked individually |
| Tracking Type = Vehicle and no vehicle chosen | *Vehicle is required for vehicle tracking* |
| Chosen vehicle already in another open transfer or in an open activity | Rejected with the reason |

### What happens after you submit

1. The system looks for a **workflow template** that matches the transfer.
2. **Workflow found:** the transfer is created in **Pending** status and routed to approvers (see [Approval Tasks](11-workflow-management.md)).
3. **No workflow:** the transfer is **auto-approved** immediately, and the permit is generated.
4. When approved, the system re-checks that none of the assets has since gained an open disposal or an in-progress activity; if so, approval fails with a validation error.
5. If Movement Tracking is **off**, the transfer completes right away (asset location updated). If it is **on**, the transfer stays **Approved** until RFID check-out / check-in (see [RFID-Based Movement Tracking](#rfid-based-movement-tracking)).

> **Tracking Type values:** Selecting **Vehicle Tracking** or **Asset Tracking** stores `vehicle` or `asset` (lowercase) on the transfer.

### Conditional Field Logic

```
Enable Movement Tracking = OFF
  → Tracking Type: hidden
  → Transport Vehicle: optional (may still record the transporting vehicle)

Enable Movement Tracking = ON
  → Tracking Type: visible (Vehicle Tracking | Asset Tracking)
     → Vehicle Tracking → Transport Vehicle: REQUIRED
     → Asset Tracking   → Transport Vehicle: disabled
```

---

## Creating a Bulk Asset Transfer

**URL:** `/asset-transfer/bulk`

> **Current limitation:** Multi-asset transfers are **not supported at the moment**. The **Bulk Transfer** button on the list is disabled, and the system rejects any transfer request that contains more than one asset (*Bulk asset transfer is not supported. Please submit one asset per transfer request.*). Create one transfer per asset.

The bulk screen still exists and is used when you arrive from an **audit**: when an audit finds assets in the wrong location, the audit screen opens this page with the assets pre-selected (shown as a read-only **Selected Assets** table with a remove icon per row) and the **Destination Location** pre-filled with the scanned location and locked ("Destination is set to the scanned location and cannot be changed."). The rest of the form is the same as the single transfer, with the button labelled **Submit Bulk Transfer**.

---

## Transfer Statuses

| Status | Description | Next Possible Statuses |
|---|---|---|
| **Draft** | Request saved but not yet submitted for approval. The current **Add Transfer** screen does not leave requests in Draft (they go straight to Pending or Approved), but a Draft request, if one exists, shows **Edit** and **Submit for Approval**. | Pending, Cancelled |
| **Pending** | Submitted; awaiting workflow approval | Approved, Rejected, Cancelled |
| **Approved** | All workflow approvals complete (or auto-approved). Permit generated. | Checked Out, or straight to Completed if Movement Tracking is off |
| **Checked Out** | Asset/vehicle checked out from source — by a matched RFID exit scan, or by a manual **Force Checkout** | Checked In |
| **Checked In** | Asset/vehicle checked in at destination — by a matched RFID entry scan, or by a manual **Force Check-in**. Reaching this status automatically completes the transfer. | Completed |
| **Completed** | Transfer fully complete; asset location (and custodian/department, if specified) updated | *(terminal)* |
| **Rejected** | Transfer denied by an approver | *(terminal)* |
| **Cancelled** | Transfer cancelled | *(terminal)* |

> If Movement Tracking is **not** enabled for the transfer, it skips the Checked Out / Checked In steps entirely and completes directly on approval.
>
> **Asset updates on completion:** the asset's location always becomes the destination. Custodian and department change **only if** you filled Target User / Target Department; if left blank the asset keeps its current ones. For movement-tracked transfers the asset record does **not** change until check-in completes the transfer.

---

## Transfer Detail View

**Path:** Asset Transfer → Click a transfer row &nbsp;|&nbsp; **URL:** `/asset-transfer/:id`

The page is titled **Transfer Request Details** with a coloured status chip. The header buttons depend on the status (see [Managing Transfers](#managing-transfers)); **Download Permit** is always shown to users with permit access.

| Section | Content |
|---|---|
| **Transfer Information** | Request Date, Last Updated, Status, Reason, Requested On / By, Updated At / By, Comments |
| **Edit Transfer Details** | Appears in edit mode: Reason for Transfer, Source Location (read-only), Destination Location, Current Department (read-only), Target Department, Current User (read-only), Target User, Transfer Cost, Comments |
| **Asset Information** | Table: Asset Name, Asset Tag, Category, Purchase Date, Purchase Value, Current Value, From Location, To Location, Current User, Target User, Current Department, Target Department |
| **RFID Movement Tracking** | If tracking is off: *Movement tracking is not enabled for this transfer request.* If on: a **Vehicle Tracking** / **Asset Tracking** chip, tracking type, vehicle information (vehicle tracking), a **Movement Timeline** (check-out and check-in, whether scanned at the exit/entry reader or force-closed, plus the elapsed time between them) and the **Movement Sessions** table |
| **Documents** | Supporting files with a **Download** button each (*No documents attached* if none) |
| **Workflow Status** | Workflow ID, Template, Status, Initiator, Submission Date, Current Step, Expected Completion, Completed (*No workflow information available* when auto-approved) |
| **Custom Form Details** | Values of any custom fields configured for transfers |

**Movement Sessions** columns: Timestamp, Event (Check-out / Check-in / force variants), Reader / Location (*Force-closed (no RFID scan)* when no reader), Authorized / Unauthorized, and Notes (who force-closed it and their comment).

---

## Managing Transfers

| Action | Condition | Description |
|---|---|---|
| **Edit** | Status = Draft or Pending | Switches the details card to edit mode. In edit mode **Destination Location, Target Department, Target User and Reason are all required**. Use **Save** or **Cancel** to finish. |
| **Submit for Approval** | Status = Draft | Sends the request into its workflow; on success it moves to Pending |
| **Cancel** | Status = Pending | A **Cancel** button is displayed, but cancelling from this screen is not yet wired up (it takes no action). The underlying service only allows cancelling Draft or Pending requests. |
| **Approve / Reject** | You are the assigned approver | Done from [Approval Tasks](11-workflow-management.md), not from this page |
| **Force Checkout** | Status = Approved, Movement Tracking enabled | Opens a dialog titled **Force Checkout**: *This manually closes the checkout step of this transfer without waiting for an RFID scan. Please provide a reason.* **Comments** is mandatory; **Confirm** stays disabled until filled. |
| **Force Check-in** | Status = Checked Out, Movement Tracking enabled | Same dialog titled **Force Check-in**; also completes the transfer |
| **Download Permit** | Permit permission; permit exists | Downloads the Asset Transfer Permit. If the transfer is not yet approved a warning says the permit is generated once the request is approved. See [Permits](17-permits.md). |

Every manual status change notifies the user who created the transfer.

---

## Transfer Dashboard

There is no separate transfer dashboard screen in the portal at present. Transfer counts and trends are available from the main **Dashboard** and from the [Reports](12-reports.md) module (Asset Transfers report); dashboard links open the transfer list pre-filtered by date range.

---

## RFID-Based Movement Tracking

When Movement Tracking is **off**, an approved transfer completes immediately — the asset's location (and custodian/department, if specified) update straight away, with no checkout/checkin step.

When Movement Tracking is **on**, the transfer adds two real-world steps between Approved and Completed:

1. **Check-Out:** A reader configured as an **Exit** reader (see [RFID Management](09-rfid-management.md#reader-types-and-what-they-drive)) scans the asset (or, for Vehicle tracking, the vehicle) leaving the source location. The transfer moves from `Approved` to `Checked Out`.
2. **Check-In:** A reader configured as an **Entry** reader scans it arriving at the destination. The transfer moves from `Checked Out` to `Checked In` and is automatically completed.
3. **Tracking Type — Asset vs. Vehicle:**
   - **Asset Tracking** requires *every* asset in the transfer to be individually scanned in each direction before the transfer advances, so every asset must have an RFID EPC ID.
   - **Vehicle Tracking** advances the transfer as soon as the vehicle's own RFID tag is scanned — the assets riding in it aren't scanned individually. A vehicle with an EPC ID is required. A vehicle can only be on one open transfer or activity at a time.
4. **If a scan never arrives:** an authorized user can use **Force Checkout** / **Force Check-in** (with a required comment) to manually close the step. This is recorded in the Movement Sessions list the same way a real scan would be, just marked as force-closed and attributed to the user who closed it.

Every checkout/checkin event — real or forced — is visible on the transfer's **RFID Movement Tracking** panel (see [Transfer Detail View](#transfer-detail-view)).

> **Prerequisite:** Entry/Exit readers must be configured at the relevant locations, and the asset's `rfid_epc_id` (or the vehicle's EPC ID) must match what the physical tag actually transmits. See [RFID Management — How RFID Scan Processing Works](09-rfid-management.md#how-rfid-scan-processing-works).

---

## Master Data Used by This Module

| Master Entity | Where Used | Purpose |
|---|---|---|
| **Locations** | Destination Location field | Transfer destination |
| **Departments** | Target Department field | Destination department |
| **Users** | Target User field | New custodian (limited to users with access to the destination location) |
| **Vehicles** | Transport Vehicle field | Vehicle tracking / transport |
| **Workflow Templates** | Automatic | Approval routing (if configured) |
| **Custom Forms** | Transfer form | Extra fields and field visibility/labels |

---

**Related:** [Asset Management](03-asset-management.md) · [Permits](17-permits.md) · [Workflow Management](11-workflow-management.md) · [RFID Management](09-rfid-management.md) · [Reports](12-reports.md)
