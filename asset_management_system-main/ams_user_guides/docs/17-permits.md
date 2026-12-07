# Permits

**Module:** Permits &nbsp;|&nbsp; **Audience:** All Users

---

## Table of Contents

- [Overview](#overview)
- [Permit Types & Numbering](#permit-types--numbering)
- [How a Permit Is Generated](#how-a-permit-is-generated)
- [Downloading a Permit](#downloading-a-permit)
- [Permit Contents](#permit-contents)
  - [Asset Transfer Permit](#asset-transfer-permit)
  - [Asset Disposal Permit](#asset-disposal-permit)
  - [Activity Permit](#activity-permit)
- [Permissions Required](#permissions-required)

---

## Overview

A **Permit** is an official, system-generated PDF document that authorizes the execution of a specific operational event — an asset transfer, an asset disposal, or a maintenance/inspection activity. Permits are produced automatically when the triggering event occurs (the request becomes **Approved**, or a one-off activity is created) and are downloadable directly from the relevant detail page.

Permits serve as authorization documents that staff can present when carrying out operations in the field or when responding to an audit.

> **Note:** There is no standalone Permits menu. Permits are accessed from the detail pages of Asset Transfers, Asset Disposals, and Activities.

---

## Permit Types & Numbering

| Code | Permit Type | Triggering Event |
|---|---|---|
| **AT** | Asset Transfer Permit | Transfer request becomes **Approved** (by workflow approval, or automatically when no workflow is configured) |
| **AD** | Asset Disposal Permit | Disposal request becomes **Approved** (same rule) |
| **AC** | Activity Permit | One-off activity created |

### Permit Number Format

```
{ORG_CODE}-PER-{TYPE_CODE}-{YEAR}-{SEQUENCE}
```

| Segment | Example | Description |
|---|---|---|
| `ORG_CODE` | `GWC` | Your organization's name/code as registered in the system |
| `PER` | `PER` | Constant — identifies a permit |
| `TYPE_CODE` | `AT` / `AD` / `AC` | Permit type (see table above) |
| `YEAR` | `2026` | Year the permit was created |
| `SEQUENCE` | `000001` | 6-digit counter, per permit type per year |

**Example:** `GWC-PER-AT-2026-000001`

---

## How a Permit Is Generated

Permit generation is fully automatic — no user action is required to create a permit.

| Module | Trigger | Behaviour |
|---|---|---|
| **Asset Transfer** | Transfer request reaches **Approved** status | Permit record created; PDF generated in the background. This happens whether the approval came from a workflow or because no workflow applies (auto-approved). |
| **Asset Disposal** | Disposal request reaches **Approved** status | Same as above. |
| **Activity** | A **one-off activity** is created | Permit record created; PDF generated in the background. |

The PDF is produced asynchronously by a background job. Once generation is complete, an in-app notification (document download) is sent to the user who triggered the event, with a download link. If generation fails, that user receives a "report generation failed" notification instead. See [Notifications](15-notifications.md).

> **Note:** One permit is issued **per request**, not per asset. A bulk asset transfer or bulk asset disposal produces a single permit listing every asset in the request.

---

## Downloading a Permit

A **Download Permit** button is shown on the detail page of each module to users who hold the permit permission (see [Permissions Required](#permissions-required)).

| Module | Path | URL |
|---|---|---|
| Asset Transfer | Asset Transfer → select a transfer → **Download Permit** | `/asset-transfer/:id` |
| Asset Disposal | Asset Disposal → select a disposal → **Download Permit** | `/asset-disposal/:id` |
| Activity | Schedule Management → Activities → select an activity → **Download Permit** | `/schedule-management/activities/:id` |

> **Tip:** If you click **Download Permit** before a permit exists (for example, the transfer or disposal is still Pending, or the PDF is still being generated), the system shows a warning that the permit is not available yet. For transfers and disposals it is only generated once the request is approved. You will receive an in-app notification when the PDF is ready.

---

## Permit Contents

All permits share a common header. The sections below describe the type-specific fields that follow the header.

### Asset Transfer Permit

**Document title:** Asset Transfer Permit

| Section | Field | Description |
|---|---|---|
| **Header** | Organization Name | Organization name, displayed center-aligned |
| | Permit Title | "Asset Transfer Permit" |
| | Permit Number | Unique permit identifier |
| **Request Details** | Request ID | Asset transfer request reference |
| | Raised Date | Date the transfer request was created |
| | Approved Date | Date the workflow was fully approved |
| **Assets** | Asset ID, Asset Name | Table listing all assets included in the transfer |
| **Transfer Details** | Source Location, Source Department | Per-asset table: where each asset is moving from |
| | Destination Location, Destination Department | Target location and department |
| | Assigned User | New custodian after the transfer |
| **Justification** | Reason | Business reason for the transfer |
| | Comments | Additional remarks |
| **Authorization** | Requestor Name | Name of the person who raised the request |
| | Requestor Role | Role of the requestor |
| | Approvers | Name(s) of the workflow approver(s) |
| | Approver Role | Role of the approver(s) |

---

### Asset Disposal Permit

**Document title:** Asset Disposal Permit

| Section | Field | Description |
|---|---|---|
| **Header** | Organization Name | Organization name, displayed center-aligned |
| | Permit Title | "Asset Disposal Permit" |
| | Permit Number | Unique permit identifier |
| **Assets** | Asset ID, Asset Name, Location, Department | Table titled "Assets Permitted for Disposal" |
| **Request Details** | Disposal Request Date | Date the disposal request was submitted |
| **Approver Details** | Approved On | Date the disposal request was approved |
| | Requestor Role | Role of the requestor |
| | Approvers | Name(s) of the workflow approver(s) |
| | Approver Role | Role of the approver(s) |

---

### Activity Permit

**Document title:** Activity Permit

| Section | Field | Description |
|---|---|---|
| **Header** | Organization Name | Organization name, displayed center-aligned |
| | Permit Title | "Activity Permit" |
| | Permit Number | Unique permit identifier |
| **Activity Details** | Task ID | Unique identifier for the activity |
| | Schedule Name | Name of the parent schedule (blank for one-off activities) |
| | Activity Type | Type of activity (e.g., Maintenance, Inspection) |
| | Due Date | Scheduled completion date |
| **Assets** | Asset ID, Asset Name | Table listing all assets included in the activity |
| **User Group** | Users | All users assigned to the activity's user group |

---

## Permissions Required

| Module | Permission Required | Notes |
|---|---|---|
| **Asset Transfer Permit** | **Permit - View** (legacy code `download_at_permit`) | User must also be able to view asset transfers |
| **Asset Disposal Permit** | **Permit - View** (legacy code `download_at_permit`) | User must also be able to view asset disposals |
| **Activity Permit** | **Permit - View** (legacy code `download_at_permit`) | User must also be able to view activities |

"Permit" is a view-only permission entity: there is nothing else to grant or restrict for permits.

> **Important:** Permissions are configured in [User & Role Management](14-user-role-management.md). Contact your system administrator if the **Download Permit** button is not visible.

---

**Related:** [Asset Transfer](04-asset-transfer.md) · [Asset Disposal](05-asset-disposal.md) · [Schedule & Activity Management](07-schedule-activity-management.md) · [Workflow Management](11-workflow-management.md) · [Notifications](15-notifications.md)
