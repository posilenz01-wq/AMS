# Depreciation Management

**Module:** Depreciation &nbsp;|&nbsp; **Audience:** Admin, Owner

---

## Table of Contents

- [Overview](#overview)
- [Depreciation Dashboard](#depreciation-dashboard)
- [Asset Depreciation Detail](#asset-depreciation-detail)
- [Depreciation Calculation Method](#depreciation-calculation-method)
- [Setting Up Depreciation for an Asset](#setting-up-depreciation-for-an-asset)
- [Category-Level Defaults](#category-level-defaults)
- [Depreciation Statuses](#depreciation-statuses)
- [Parameter Change History](#parameter-change-history)
- [Master Data Used by This Module](#master-data-used-by-this-module)

---

## Overview

AMS provides a **straight-line depreciation** engine that calculates asset depreciation based on purchase value, residual value, useful life, and depreciation rate. The module includes a dashboard for portfolio-level analytics and asset-level drill-down for individual depreciation history.

---

## Depreciation Dashboard

**Path:** Sidebar → **Depreciation** &nbsp;|&nbsp; **URL:** `/depreciation` or `/depreciation/dashboard` (requires the `depreciation_menu` permission)

The page has three parts.

**1. Header - Refresh.** The page loads the latest saved analytics snapshot and shows *Last updated: hh:mm* when it has loaded. **Refresh** triggers a new analytics calculation for today's date and then reloads the figures. If no snapshot has ever been generated, an info banner reads "Depreciation analytics have not been generated yet. Click Refresh to generate them." - the cards below stay at 0 until you refresh.

**2. Summary cards** (portfolio-wide, from the snapshot, so they are only as fresh as the last Refresh):

| Card | Description |
|---|---|
| **Total Assets** | Count of assets included in the depreciation analytics |
| **Total NBV** | Sum of current net book value across those assets |
| **Total Accumulated Depreciation** | Sum of all depreciation to date |
| **Fully Depreciated Assets** | Assets whose NBV has reached their residual value |

**3. Asset List tab** - "Assets with Depreciation":

| Element | Description |
|---|---|
| Search box | *Search assets...* - filters by asset text, applied after you stop typing (about half a second); the search term is kept in the URL |
| Columns | Asset Tag, Asset Name, Category, Purchase Value, Current NBV, Depreciation Rate |
| **View Depreciation Details** (eye icon) | Opens the asset's depreciation detail page |
| Pagination | Rows per page selector; returning from a detail page restores your page and search |

> The charts for monthly trend, category, location and NBV distribution exist in the application code but are currently switched off; the portal shows only the summary cards and the Asset List tab. Import and bulk-update of depreciation parameters are likewise not reachable from this page.

---

## Asset Depreciation Detail

**Path:** Depreciation Dashboard → eye icon on an asset &nbsp;|&nbsp; **URL:** `/depreciation/asset/:assetId`

A **Select Asset** search box at the top ("Type asset tag or name...") lets you switch to another asset without going back; the URL updates to the chosen asset. Until an asset is selected the page shows "Please select an asset to view its depreciation details."

**Asset Information** card: Asset Tag, Asset Name, Category, Purchase Value, Current NBV, Location (hierarchy).

**Key metrics** (top of the depreciation panel): Current NBV, Accumulated Depreciation, Depreciation Rate, Residual Value.

**Parameter Sources banner:** shows where each effective parameter (Depreciation Rate, Residual Value, End Date) comes from - the asset's own setting or the **category default** - together with the category defaults (rate, useful life in years, residual %). Use it to understand why a value was pre-filled.

**Action buttons**

| Button | What it does |
|---|---|
| **Edit Parameters** | Opens the *Edit Depreciation Parameters* dialog (below) |
| **Recalculate NBV** | Re-runs the NBV calculation for today and refreshes the figures; toasts "NBV recalculated successfully" |
| **Refresh Data** | Re-reads the stored parameters; toasts "Depreciation parameters retrieved successfully" |

**Tabs**

| Tab | Content |
|---|---|
| **Current Parameters** | *Depreciation Parameters* card (Depreciation Rate, Start Date, Expected End Date, Residual Value, Opening Balance) and *Asset Information* card (Asset Tag, Asset Name, Purchase Value, Purchase Date) |
| **NBV History** | Table of Date, Net Book Value, Accumulated Depreciation and Change (green when NBV rose, red when it fell), with an **As of Date** picker to view history up to a date |
| **Projections** | Line chart of projected Net Book Value and Accumulated Depreciation; the **Years** selector offers 1, 3, 5 or 10 years. Shows "No projection data available" until depreciation parameters are configured |
| **Change History** | Table of Date, Field, Old Value, New Value, Changed By, Reason - see [Parameter Change History](#parameter-change-history) |

### Edit Depreciation Parameters dialog

Opens from **Edit Parameters**, pre-filled with the stored values.

| Field | Type | Validation |
|---|---|---|
| Depreciation Rate (%) | Number | 0 - 100, 2 decimals |
| Residual Value | Currency amount | 0 or more |
| Depreciation Start Date | Date | Clearable |
| Expected End Date | Date | Clearable |
| Opening Balance | Currency amount | 0 or more - accumulated depreciation already booked before AMS |

Buttons:

- **Preview Changes** - does **not** save. It opens *Preview Depreciation Recalculation*, showing the asset name and report date, **old vs. new** parameter values, a **Calculation Summary** (Asset Cost, Depreciable Amount, Annual Depreciation, Daily Depreciation, Elapsed Days, Period Depreciation, Accumulated Depreciation, Net Book Value) and a **Differences** block. Use it to see the financial impact before committing.
- **Confirm Changes** (in the preview dialog) - applies the parameters and recalculates depreciation; both dialogs close and the figures refresh.
- **Save Changes** - saves the parameters directly from the edit dialog.
- **Cancel** - closes without saving.

Every saved change is written to the Change History (who, when, old/new value, reason), so parameter edits are auditable.

---

## Depreciation Calculation Method

AMS uses the **straight-line method**:

```
Annual Depreciation    = (Purchase Value − Residual Value) × (Depreciation Rate / 100)

Daily Depreciation     = Annual Depreciation / 365

Period Depreciation    = Daily Depreciation × Elapsed Days

Accumulated Depreciation = Sum of all Period Depreciation amounts

Net Book Value (NBV)   = Purchase Value − Accumulated Depreciation
```

**Stopping Condition:** Depreciation stops when NBV reaches the Residual Value. The system sets `residual_value_reached = true` and no further depreciation is calculated. Elapsed days are also capped at the Expected End Date, and before the Depreciation Start Date no depreciation accrues (NBV = purchase value minus the opening balance, never below residual).

### Calculation Example

| Parameter | Value |
|---|---|
| Purchase Value | $100,000 |
| Residual Value | $10,000 |
| Depreciation Rate | 20% |
| **Annual Depreciation** | ($100,000 − $10,000) × 20% = **$18,000** |
| **Daily Depreciation** | $18,000 / 365 = **$49.32** |
| **Year 1 NBV** | $100,000 − $18,000 = **$82,000** |
| **Year 5 NBV** | $100,000 − $90,000 = **$10,000** (residual reached) |

---

## Setting Up Depreciation for an Asset

Depreciation parameters are configured in **Step 4 (Financial Information)** of the asset creation wizard. See [Asset Management — Step 4](03-asset-management.md#step-4-financial-information-depreciation).

| Field | Type | Required | Validation | Notes |
|---|---|---|---|---|
| Depreciation Rate (%) | Number (percentage) | Yes (if section used) | > 0 and ≤ 100 | Annual depreciation rate as a percentage |
| Depreciation Start Date | Date | Yes (if section used) | Cannot be a future date; must be before Expected End Date | — |
| Expected End Date | Date | Yes (if section used) | Must be after Depreciation Start Date | — |
| Residual Value | Currency (amount) | No | ≥ 0 | Currency amount — not a percentage (see note below) |
| Depreciation Status | Dropdown | No | Active, Inactive, Completed | — |
| Accumulated Depreciation (Opening Balance) | Currency (amount) | No | For imported assets with existing depreciation | — |

> **% vs. Currency:** Depreciation Rate is always a **percentage**. Residual Value at the asset level is always a **currency amount**. At the category level, Default Residual Value is set as a percentage of purchase price, which is then converted to a currency amount when pre-populating the asset.

---

## Category-Level Defaults

Asset categories can define default depreciation settings (see [Master Data — Asset Categories](02-master-data-configuration.md#asset-categories)):

| Category Setting | Type | Required | Effect |
|---|---|---|---|
| Default Depreciation Rate (%) | Percentage | **Yes** | Pre-populates the annual depreciation rate when creating an asset in this category |
| Default Useful Life (Years) | Integer | **Yes** | Pre-populates expected end date calculation |
| Default Residual Value (%) | Percentage | **Yes** | Entered as a **percentage of purchase price** (e.g., 10 for 10%). When an asset is created, this percentage is converted to a **currency amount** based on the asset's purchase value. |

> **Tip:** Configure category defaults to reduce manual entry and ensure consistent depreciation policies across similar assets.

---

## Depreciation Statuses

| Status | Description |
|---|---|
| **Active** | Asset is currently being depreciated |
| **Inactive** | Depreciation paused (e.g., asset under major repair) |
| **Completed** | Asset has reached its residual value or expected end date |

---

## Parameter Change History

Every change to an asset's depreciation parameters is tracked:

| Tracked Field | What's Recorded |
|---|---|
| Depreciation Rate | Previous and new rate |
| Depreciation Start Date | Previous and new start date |
| Expected End Date | Previous and new end date |
| Residual Value | Previous and new value |
| Accumulated Depreciation Opening Balance | Previous and new balance |
| Change Reason | Explanation shown in the *Reason* column of the Change History tab |
| Changed By / Changed At | User and timestamp |

This audit trail supports compliance and financial reporting requirements.

---

## Master Data Used by This Module

| Master Entity | Where Used | Purpose |
|---|---|---|
| **Asset Categories** | Category-level defaults | Pre-populate depreciation parameters |
| **Assets** | Financial info section | Source of purchase value and depreciation parameters |

---

**Related:** [Asset Management](03-asset-management.md) · [Asset Disposal](05-asset-disposal.md) · [Reports](12-reports.md)
