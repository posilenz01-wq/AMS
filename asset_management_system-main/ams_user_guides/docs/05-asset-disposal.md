# Asset Disposal

**Module:** Asset Disposal &nbsp;|&nbsp; **Audience:** Admin, Owner

---

## Table of Contents

- [Overview](#overview)
- [Disposal List](#disposal-list)
- [Creating a Disposal Request](#creating-a-disposal-request)
- [Bulk Disposal](#bulk-disposal)
- [Disposal Statuses](#disposal-statuses)
- [Disposal Detail View](#disposal-detail-view)
- [Financial Impact](#financial-impact)
- [Master Data Used by This Module](#master-data-used-by-this-module)

---

## Overview

Asset disposal retires assets from the active register (sold, scrapped, donated, recycled, written off). Use it instead of deleting an asset so the register keeps a permanent record of what happened, when, and for how much.

A disposal request:

- captures per-asset details (reason, date, sold value, comments, documents),
- records the depreciation accumulated up to the disposal date,
- goes through **workflow approval** if a matching workflow template exists (otherwise it is processed immediately),
- generates an **Asset Disposal Permit** when it is approved (see [Permits](17-permits.md)),
- and, once processed, flags each asset as disposed (`is_disposed = true`).

Disposed assets are **excluded by default** from asset lists and pickers across the portal and cannot be used in new transfers.

---

## Disposal List

**Path:** Sidebar → **Asset Disposal** &nbsp;|&nbsp; **URL:** `/asset-disposal`

The page is titled **Asset Disposal List**. It shows **one row per asset per disposal request**. Default columns: Asset Tag, Asset Name, Category, Location, Department, Disposal Reason, Requested By, Date of Disposal and Request Status. Optional columns (turn them on from the column chooser): Request Date, Sold Value, Depreciation Value, Comments, Serial Number, Purchase Value and any custom fields.

| Control | What it does |
|---|---|
| Column filters / search | Narrow the list (search matches asset name and tag) |
| **Clear Filters** | Enabled only when a filter is active |
| **Add Disposal** | Opens the single-asset disposal form (needs *Add Asset Disposal* permission) |
| **Bulk Disposal** | Opens the multi-asset disposal form (same permission) |
| Click a row | Opens the request detail page |

---

## Creating a Disposal Request

**Path:** Asset Disposal → **Add Disposal** &nbsp;|&nbsp; **URL:** `/asset-disposal/new`

The form is titled **Create Asset Disposal Request** and allows **one asset**. (Selecting another asset replaces the previous choice.)

### Step 1 — Select Assets

Use the filters to narrow the asset table, then tick the asset(s):

| Filter | Type | Source |
|---|---|---|
| Category | Tree Multi-Select (searchable) | **Asset Categories** |
| Location | Tree Multi-Select (searchable) | **Locations** |
| Department | Multi-Select (searchable) | **Departments** |

There is also a search box (type at least 3 characters) and **Clear Filters** button. The table shows Asset Tag, Name, Category, Location, Department and Status.

The picker only lists assets that **can** be disposed. Assets that are already disposed, part of an **open transfer request**, already **awaiting disposal**, or tied to an **open movement-tracked schedule activity** are not offered. If nothing is selected the form shows *Please select at least one asset*.

### Step 2 — Individual Asset Details

Each selected asset gets its own row under **Individual Asset Details**:

| Column (label on screen) | Type | Required | Validation | Depends On |
|---|---|---|---|---|
| Asset | Read-only | — | Asset name and tag | — |
| Reason * | Dropdown | **Yes** | Obsolete, Damaged, Sold, Donated, Recycled, Other. Error: *Reason is required* | — |
| Disposal Date * | Date picker | **Yes** | Defaults to today. **Cannot be in the past.** Error: *Disposal date is required* | — |
| Sold Value | Number | No | Zero or positive (*Sold value cannot be negative*) | — |
| Calculated Depreciation Value | Number (read-only) | — | Pre-filled from the asset's accumulated depreciation; recalculated by the system for the chosen disposal date when the request is saved | Asset financial data |
| Comments | Text area | No | — | — |
| Supporting Documents | File upload | No | Multiple files per asset; PDF, DOC, DOCX, JPG, JPEG, PNG | — |

Administrators can hide any of these columns, or add extra **custom fields**, through [Custom Forms](19-custom-forms.md); custom fields appear below the table and any mandatory ones must be filled.

### Step 3 — Submit

Click **Submit Disposal Request** (or **Cancel** to return to the list). What happens next:

1. The request is created and the system looks for a **workflow template** that matches.
2. **Workflow found:** the request becomes **Pending** and goes to the approvers ([Approval Tasks](11-workflow-management.md)).
3. **No workflow (or the workflow could not be started):** the request is **auto-approved** and processed immediately — permit generated, assets flagged as disposed, request set to **Completed**.
4. When a request is approved (by workflow or automatically) the system re-checks every asset: if one now has an **open transfer request** or an **activity in progress**, approval fails with an error naming the asset. Resolve the conflict and retry.
5. On approval, the request is processed at once: every asset is flagged disposed, its depreciation value is refreshed, and the request moves to **Completed**.

---

## Bulk Disposal

**Path:** Asset Disposal → **Bulk Disposal** &nbsp;|&nbsp; **URL:** `/asset-disposal/bulk`

The page is titled **Bulk Asset Disposal** (card title *Create Bulk Asset Disposal Request*). It works exactly like single disposal but you can tick any number of assets (a select-all checkbox is available) and each gets its own row of disposal details (reason, date, sold value, comments, documents). Submit with **Submit Bulk Disposal Request**.

All assets share **one** disposal request, one workflow approval and one permit. Approval is all-or-nothing: if any asset has a conflict at approval time, the whole request fails.

---

## Disposal Statuses

| Status | Description | Next Possible Statuses |
|---|---|---|
| **Draft** | Request exists but has not been submitted for approval. The normal create screens move requests straight on, but a Draft request (if one exists) shows **Submit for Approval** and allows uploading extra documents | Pending |
| **Pending** | Submitted; awaiting workflow approval | Approved / Completed, Rejected |
| **Approved** | All approvals complete; permit generated. Processing is automatic, so this status is normally brief | Completed |
| **Rejected** | Disposal denied by an approver; assets are unchanged | *(terminal)* |
| **Completed** | Assets flagged as disposed; removed from active lists | *(terminal)* |
| **Cancelled** | Status exists in the system, but there is no Cancel action on the disposal screens | *(terminal)* |

---

## Disposal Detail View

**Path:** Asset Disposal → Click a disposal row &nbsp;|&nbsp; **URL:** `/asset-disposal/:id`

The page is titled **Disposal Request Details**, with a coloured status chip (orange Pending, green Approved, red Rejected, blue Completed) and, in the header, **Download Permit** (for users with permit access; if the request is not yet approved a warning says the permit is generated once it is) and, for Draft requests only, **Submit for Approval**.

| Section | Content |
|---|---|
| **Request Information** | Request ID, Created At / By, Updated At / By, Disposal Date, Reason for Disposal, Sold Value and Comments. These last four show the **first asset's** details only, so for a bulk request check each asset's values in the list view |
| **Workflow Status** | Workflow status chip and current approval step (*No workflow information available* when auto-approved) |
| **Assets to be Disposed** | Table: Asset Tag, Asset Name, Category, Location (full hierarchy), Department |
| **Custom Form Details** | Appears only when custom fields have values |
| **Documents** | Supporting files across all assets, each with **Download**; if the request has several assets the asset tag is shown under each file. In Draft there is also **Upload New Document** with a **Submit** button |

If the request cannot be loaded the page shows *Disposal request not found* with a **Retry** button.

---

## Financial Impact

When a disposal is processed:

| Action | Description |
|---|---|
| **Asset flagged** | `is_disposed` set to `true`; asset is excluded from the default asset list and from transfer/disposal pickers |
| **Depreciation value captured** | The total depreciation to the disposal date (net-book-value calculation) is stored on the disposal line as *Calculated Depreciation Value* |
| **Sold Value recorded** | The sold value you entered is stored on the disposal line |
| **Reporting** | Disposal lines appear in the Asset Disposals report and depreciation reports; see [Depreciation Management](08-depreciation-management.md) |

---

## Master Data Used by This Module

| Master Entity | Where Used | Purpose |
|---|---|---|
| **Asset Categories** | Asset selection filters | Filter assets for disposal |
| **Locations** | Asset selection filters | Filter assets by location |
| **Departments** | Asset selection filters | Filter assets by department |
| **Workflow Templates** | Automatic | Approval routing (if configured) |
| **Custom Forms** | Disposal form | Extra fields and field visibility |

---

**Related:** [Asset Management](03-asset-management.md) · [Permits](17-permits.md) · [Depreciation Management](08-depreciation-management.md) · [Workflow Management](11-workflow-management.md) · [Reports](12-reports.md)
