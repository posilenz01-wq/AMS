# Reports

**Module:** Reports &nbsp;|&nbsp; **Audience:** Admin, Owner

---

## Table of Contents

- [Overview](#overview)
- [Reports List](#reports-list)
- [Asset Live Report](#asset-live-report)
- [Asset Valuation Report](#asset-valuation-report)
- [Asset Tagging Report](#asset-tagging-report)
- [Asset Transfer Report](#asset-transfer-report)
- [Asset Disposal Report](#asset-disposal-report)
- [Asset Utilization Report](#asset-utilization-report)
- [Audit Report](#audit-report)
- [Activity Cost Report](#activity-cost-report)
- [Activity SLA Report](#activity-sla-report)
- [Asset Location Mismatch Report](#asset-location-mismatch-report)
- [Reader-wise Asset Report](#reader-wise-asset-report)
- [Unregistered Asset Movement Report](#unregistered-asset-movement-report)
- [Common Report Features](#common-report-features)
- [Dashboard](#dashboard)

---

## Overview

AMS provides pre-built reports for operational and financial analysis. Every report opens as a grid with filtering, sorting, pagination, column customization and **asynchronous export** to Excel or PDF.

**Path:** Sidebar → **Reports** &nbsp;|&nbsp; **URL:** `/reports` (requires the `view_report_scr` permission; each report additionally checks the matching asset / transfer / disposal / audit / activity report permission on the server)

**Who sees which rows:** for the asset-based reports (Live, Valuation, Tagging, Utilization, Audit Asset, Location Mismatch) non-admin users only see assets that fall inside their role's **location, category, department and status** access. For the Transfer and Disposal reports a request is hidden completely if **any** asset in it is outside the user's access. Admins see everything. Disposed assets are excluded from the asset-based reports.

---

## Reports List

The landing page shows one card per report (name and description). Click a card to open the report.

| Report | URL | Description |
|---|---|---|
| Asset Live Report | `/reports/asset-live` | Current state of all live (not disposed) assets |
| Asset Transfer Report | `/reports/asset-transfers` | One row per asset in every transfer request, with source/destination and approval info |
| Asset Disposal Report | `/reports/asset-disposals` | One row per asset in every disposal request, with financial impact |
| Asset Utilization Report | `/reports/asset-utilization` | Utilization % per asset based on status history |
| Asset Valuation Report | `/reports/asset-valuation` | Current net book value of each asset |
| Asset Tagging Report | `/reports/asset-tagging` | Tagging details, including RFID EPC IDs |
| Audit Asset Report | `/reports/audit-asset` | Latest audit outcome of every asset, including extras found during audit |
| Audit Request Report | `/reports/audit-request` | All audit requests and their statuses |
| Activity Cost Report | `/reports/activity-cost` | Costs of completed activities |
| Activity SLA Compliance Report | `/reports/activity-sla` | Whether activities finished by their due date |
| Asset Location Mismatch Report | `/reports/asset-location-mismatch` | Assets whose last RFID-scanned location disagrees with their assigned location |
| Reader-wise Asset Report - Entry and Exit | `/reports/reader-wise-asset` | Authorized gate-scan movements, per reader |
| Unregistered Asset Movement Report | `/reports/unregistered-asset-movement` | Gate scans that matched no open Transfer/Activity |

> `/reports/audit-reports` is an older combined audit page with two tabs, **Asset Level** and **Request Level**, showing the same two audit datasets; it is not a card on the Reports list.

Columns below are the system defaults; you can show/hide further columns (including [custom fields](19-grid-customization.md#custom-fields-as-columns)) with **Customize Columns**.

---

## Asset Live Report

**URL:** `/reports/asset-live`

Current state of every live asset you are allowed to see.

| Default Columns | Description |
|---|---|
| S.No | Row number |
| Asset Tag, Asset Name | Identifiers |
| Asset Category, Department, Location | Classification and place |
| Asset Status, Manufacturer, Model | Status and make/model |
| Custodian | Assigned user |
| Creation Date, Created By | When/who created the asset |
| Parent Asset Name | Hidden by default; available via Customize Columns |

---

## Asset Valuation Report

**URL:** `/reports/asset-valuation`

| Default Columns | Description |
|---|---|
| Asset Tag, Asset Name, Description | Identifiers |
| Asset Category, Location | Classification and place |
| Purchase Value, Current Value | Recorded values |
| **Valuation** | Net book value **calculated today** by the depreciation engine (see [Depreciation Management](08-depreciation-management.md)); shows 0 if it cannot be calculated. Not sortable or filterable |
| Creation Date, Created By | Audit info |

---

## Asset Tagging Report

**URL:** `/reports/asset-tagging`

Use it to find assets that have not yet been RFID-tagged and to verify tag assignments.

| Default Columns | Description |
|---|---|
| Asset Tag, Asset Name, Description | Identifiers |
| Asset Category, Location | Classification and place |
| RFID EPC ID | The tag assigned to the asset (blank if untagged) |
| Creation Date, Created By | Audit info |

---

## Asset Transfer Report

**URL:** `/reports/asset-transfers`

One row per asset per transfer request.

| Default Columns | Description |
|---|---|
| Asset Tag, Asset Name, Category | Asset |
| Transfer Status | The asset's status |
| Request Date, Requestor | When and who requested |
| Source Location, Source Custodian, Source Department | Where it came from |
| Destination Location, Destination Custodian, Destination Department | Where it goes |
| Transfer Reason, Request Status | Reason and status of the request |
| Approver, Approved On | Last approver from the workflow and when (blank when no workflow was involved) |
| Comments | Hidden by default |

---

## Asset Disposal Report

**URL:** `/reports/asset-disposals`

One row per asset per disposal request.

| Default Columns | Description |
|---|---|
| Asset Tag, Asset Name, Category, Location, Department | Asset |
| Purchase Value | Original cost |
| Requestor | Who raised the disposal |
| Sold Value | Revenue from disposal |
| Acc. Depreciation | Accumulated depreciation at disposal |
| Difference | Accumulated depreciation minus sold value (blank if either is missing) |
| Date of Disposal | When disposed |
| Approver, Approved On | Last approver and when |

---

## Asset Utilization Report

**URL:** `/reports/asset-utilization`

| Default Columns | Description |
|---|---|
| Asset Tag, Asset Name, Description | Identifiers |
| Asset Category, Department, Location | Classification and place |
| Creation Date | When created |
| **Utilization %** | Share of the asset's life (creation date to today) spent in statuses flagged **Include in Utilization**, from its status history. Not sortable or filterable |

> **Note:** Utilization is controlled by the **"Include in Utilization"** toggle on each Asset Status. See [Master Data - Asset Statuses](02-master-data-configuration.md#asset-statuses). Changing the toggle changes the percentage for the whole history, because it is recalculated on every load.

---

## Audit Report

**URLs:** `/reports/audit-asset` (Audit Asset Report) and `/reports/audit-request` (Audit Request Report)

**Audit Asset Report** - one row per asset showing its most recent audit.

| Default Columns | Description |
|---|---|
| Asset Code, Asset Name, Category, Location | Asset |
| Audit Name, Audit Type | Latest audit the asset was in |
| Audited By, Audited Date | Who verified it and when (the re-verification, if any, takes precedence) |
| Outcome | Audit result for the asset: Present, Not Present, Invalid, "Extra Asset", "No Action", or **"Not Audited"** if the asset has never been in an audit |

**Audit Request Report** - one row per audit request.

| Default Columns | Description |
|---|---|
| Audit ID, Audit Name, Audit Type | Identification |
| Auditor, Re-Verifier | Assigned users |
| Outcome | The audit's status |
| Start Date, End Date, Created By | Schedule and ownership |

---

## Activity Cost Report

**URL:** `/reports/activity-cost`

Only **completed activities that have cost entries** appear.

| Default Columns | Description |
|---|---|
| Schedule ID, Schedule Name | Parent schedule ("N/A" / "One-Off Activity" for one-offs) |
| Activity ID | Activity identifier |
| Activity Type | Type |
| Asset Tag, Asset Name | Asset worked on |
| Completion Date | When it was completed |
| Total Cost | Sum of all the activity's cost entries |

---

## Activity SLA Report

**URL:** `/reports/activity-sla`

Lists activities that are **completed, or whose due date has already passed**.

| Default Columns | Description |
|---|---|
| Schedule ID, Schedule Name | Parent schedule |
| Activity ID, Activity Type | Identification |
| Asset | Asset worked on |
| Due Date | Deadline |
| Executed On | Completion date |
| **SLA Compliance** | **Yes** only if the activity is Completed and was completed on or before its due date; otherwise **No** (late, or still open past due) |

> The report is a Yes/No compliance view. The finer-grained On Time / At Risk / Breached label is shown on the activity itself - see [SLA Tracking](07-schedule-activity-management.md#sla-tracking).

---

## Asset Location Mismatch Report

**URL:** `/reports/asset-location-mismatch`

Lists assets whose last RFID-scanned location (from a [Warehouse reader's periodic beat-sync](09-rfid-management.md#warehouse-readers-and-location-tracking)) no longer agrees with their assigned Location, or that have a scanned location but no assigned location - i.e., assets flagged as **mislocated**. Assets never scanned are not listed. Newest scan first.

| Default Columns | Description |
|---|---|
| Asset ID, Asset Name | Asset identifiers |
| Asset Location | The asset's assigned location |
| Scanned Location | Where a reader last actually detected the asset |
| Scanned Timestamp | When that scan occurred |

---

## Reader-wise Asset Report

**URL:** `/reports/reader-wise-asset` (title *Reader-wise Asset Report - Entry and Exit*)

Every **authorized** gate-scan movement recorded at **Entry/Exit** readers (movements tied to an open Transfer or Activity), one row per asset, newest first - useful for auditing which assets moved through a given gate and when. Movements resolved from a vehicle show the vehicle too.

| Default Columns | Description |
|---|---|
| Reader ID, Reader Description | The reader that recorded the movement |
| Location | Reader's location |
| Timestamp | When the movement was recorded |
| Reader Type | Entry or Exit |
| Vehicle Tracking | Yes when the movement was vehicle-tracked |
| Vehicle Type | Vehicle name when vehicle-tracked |
| Asset ID, Asset EPC ID | The matched asset |
| Movement Type | Asset or Vehicle tracking |
| Force Closed By, Force Closure Comments | Populated when the step was manually force-closed instead of coming from a real scan |

---

## Unregistered Asset Movement Report

**URL:** `/reports/unregistered-asset-movement`

The counterpart to the Reader-wise Asset Report: gate scans at Entry/Exit readers that matched an asset or vehicle but had **no** open Transfer/Activity expecting that movement (unauthorized). Vehicle-only scans are included. Each of these also generates an **Unauthorized Asset Movement** notification to the asset's assigned user - see [RFID-Driven Notifications](09-rfid-management.md#rfid-driven-notifications).

| Default Columns | Description |
|---|---|
| Reader ID, Reader Description, Location | The reader that saw the scan |
| Timestamp | When it was scanned |
| Reader Type | Entry or Exit |
| Asset EPC ID, Asset ID | The tag read and matched asset |
| Vehicle RFID, Vehicle | Populated for vehicle scans |

---

## Common Report Features

All reports open on a standard page: a **back arrow** to the Reports list, the report title, **Clear Filters** (enabled when a filter is active) and a **three-dot menu** at the right.

| Feature | Description |
|---|---|
| **Filtering** | Filters are set from the column headers of the grid (text, date, yes/no or dropdown filters depending on the column) and combine with AND. Computed columns (Valuation, Utilization %, Total Cost, SLA Compliance) cannot be filtered |
| **Sorting / Pagination** | Click a column header to sort; page through results. Your page, filters and sort are restored when you come back from another screen |
| **Column Visibility** | Show/hide, reorder, and resize columns, and save the layout as a named view. See [Grid & Table Customization](19-grid-customization.md) |
| **Three-dot menu - Refresh** | Reloads the data with the current filters |
| **Three-dot menu - Export as Excel / Export as PDF** | Starts an **asynchronous export** of the report with the current filters and the columns of your **currently selected view**. A toast confirms the start; when the file is ready a **notification with the download link** is created in the [Notification Center](15-notifications.md) - the file is not downloaded automatically. Large reports can take minutes; if it takes longer than about five minutes you are told to check Notifications later |

---

## Dashboard

**Path:** Sidebar → **Dashboard** &nbsp;|&nbsp; **URL:** `/dashboard`

The dashboard is a set of **your own dashboards**, each containing chart widgets built from system data.

| Element | Description |
|---|---|
| Dashboard chips | One chip per dashboard you own; click to switch. The **+** (*Create New Dashboard*) button opens a dialog with **Dashboard Name** and **Description (Optional)** |
| Empty state | "No dashboards yet - Create your first dashboard" with a **Create Dashboard** button |
| Layout toggle | Switch between grid and list layout |
| **Refresh** | Reloads the widgets |
| Dashboard menu | **Export as PNG**, **Export as PDF**, **Edit Dashboard** (name/description) and **Delete Dashboard** (with confirmation) |
| **Add Widget** | Opens the widget builder (below). Empty dashboards show "No widgets yet - Add Your first widget" |
| Widget card | Title plus a **Download Chart** menu (PNG / PDF) and a widget menu with **Edit** and **Delete** |

**Widget builder** (*Create New Widget* / *Edit Widget*) is a four-step wizard with **Back** / **Next** and **Cancel**:

1. **Data Source** - the dataset to chart (the list comes from the system).
2. **Chart Type** - Bar, Pie, Line or Area.
3. **Configuration** - Title, Metric (Y-axis), Group By (X-axis), Sort By (Highest First, Lowest First, Label A to Z, Label Z to A), an optional limit to the top N items, and **Show Legend**.
4. **Filters (Optional)** - advanced filters are announced as a future update; nothing to configure yet.

---

**Related:** [Asset Management](03-asset-management.md) · [Asset Transfer](04-asset-transfer.md) · [Asset Disposal](05-asset-disposal.md) · [Audit Management](06-audit-management.md) · [Schedule & Activity Management](07-schedule-activity-management.md) · [Depreciation Management](08-depreciation-management.md) · [RFID Management](09-rfid-management.md) · [Grid & Table Customization](19-grid-customization.md)
