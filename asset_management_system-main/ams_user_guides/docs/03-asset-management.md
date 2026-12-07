# Asset Management

**Module:** Assets &nbsp;|&nbsp; **Audience:** All Users

---

## Table of Contents

- [Overview](#overview)
- [Asset List](#asset-list)
- [Creating an Asset](#creating-an-asset)
  - [Section 1 — Asset Details](#step-1-asset-details)
  - [Section 2 — Purchase Details](#step-2-purchase-details)
  - [Section 3 — Location](#step-3-location-assignment)
  - [Section 4 — Depreciation Details](#step-4-financial-information-depreciation)
  - [Section 5 — Warranty Details](#step-5-warranty-insurance-amc-details)
  - [Custom Fields](#custom-fields)
  - [Quick-Add Dialogs](#quick-add-dialogs)
  - [After You Save](#after-you-save)
- [Viewing Asset Details](#viewing-asset-details)
- [Editing an Asset](#editing-an-asset)
- [Deleting an Asset](#deleting-an-asset)
- [Asset Tag & Barcode](#asset-tag-barcode)
- [Master Data Used by This Module](#master-data-used-by-this-module)

---

## Overview

The Asset Management module is the core of AMS. It supports creating, viewing, editing, and tracking individual assets throughout their lifecycle. Each asset is linked to master data entities (categories, statuses, locations, etc.) and can be involved in transfers, disposals, audits, schedules, and workflows.

Use the asset record as the single source of truth: location, department and custodian are normally changed through an [Asset Transfer](04-asset-transfer.md) (which gives you approval, permit and history), and retirement is done through an [Asset Disposal](05-asset-disposal.md).

---

## Asset List

**Path:** Sidebar → **Assets Listing** &nbsp;|&nbsp; **URL:** `/assets`

The page is titled **Assets Listing**. It is a paginated, searchable, sortable table of all assets. Disposed assets are hidden by default.

- **Columns:** shown by default are Asset Name, Asset Tag, Serial Number, Status, Category, Location, Department, Purchase Value, Current Value, Purchase Date, Created At and Created By. Other columns (Condition, Assigned To, Manufacturer, Model, RFID EPC-ID, purchase info, warranty/AMC/insurance dates, depreciation values, custom fields) can be turned on from the column chooser.
- **Filters:** each column has its own filter in the table header (for example Category, Status, Location, Department, Assigned To); there is no separate filter panel. **Clear Filters** is enabled only while a filter is active.
- **Row actions:** view, edit and delete icons (each shown only if your role has the permission).
- **Delete:** confirm in the **Confirm Deletion** dialog (*Are you sure you want to delete this asset? This action cannot be undone.*). Success shows *Asset deleted successfully*. See [Deleting an Asset](#deleting-an-asset) for what blocks it.
- **Generate Sticker:** tick one or more assets with the checkboxes (the header checkbox selects the whole page) and click **Generate Sticker** to print asset tags. See [Asset Tag Printing](18-asset-tag-printing.md).
- **Dashboard shortcut:** a dashboard link can open this list pre-filtered to assets created this month.

The **Add Asset** button is at the top of the sidebar (shown when your role can add assets) and opens the create form.

Click a row (or the view icon) to open the asset detail view.

---

<a id="creating-an-asset-multi-step-wizard"></a>

## Creating an Asset

**Path:** Sidebar → **Add Asset** &nbsp;|&nbsp; **URL:** `/assets/create`

The page is titled **Add Asset**. It is a **single scrolling form** made of five sections (Asset Details, Purchase Details, Location, Depreciation Details, Warranty Details) followed by any custom fields. There are no Back/Next steps: fill in what you need and click **Save Asset** at the bottom (**Cancel** discards the form). If anything is invalid, a *Please fix the validation errors* message appears and every section shows its errors; server-side errors (for example a duplicate tag) are shown under the field they belong to.

> **Configurable fields:** Administrators can hide fields, rename labels and change which fields are mandatory through [Custom Forms](19-custom-forms.md) (system fields). The labels and requirements below are the defaults.

---

<a id="step-1-asset-details"></a>

### Section 1 — Asset Details

| Field (label on screen) | Type | Required | Validation | Depends On |
|---|---|---|---|---|
| Asset Name | Text | **Yes** | *Asset name is required* | — |
| Asset Tag | Text | No (auto-generated) | Letters, digits, single hyphens (`-`) and single underscores (`_`) only; no two special characters in a row; 2–50 characters. Helper text: *Leave empty for auto-generation or enter alphanumeric characters only (2-50 characters)*. **Must be unique** across assets | — |
| Serial Number | Text | No | Letters, numbers and `- / . _ *` only | — |
| Asset Category | Tree select (searchable) | **Yes** | *Asset category is required*. A **+** button (tooltip *Add Category*) next to the field creates a category without leaving the form | **Asset Categories** |
| Parent Asset | Dropdown (searchable) | No | Must be an existing asset; use it to model components of a larger asset | Assets |
| Asset Status | Dropdown | **Yes** | *Asset status is required* | **Asset Statuses** |
| Location | Tree select (searchable) | **Yes** | *Location is required*. A **+** button (*Add Location*) creates a location inline | **Locations** |
| RFID EPC-ID | Text | No | Max 24 characters; must be unique (*This RFID EPC-ID is already in use*). Used to match the physical RFID tag | — |
| Asset Condition | Dropdown | No | — | **Asset Conditions** |
| Images | File upload | No | Image files only (*Only image files are allowed*). Drop or browse (*Drop image here or browse*); several images allowed, each can be removed | — |

> **Required fields:** by default Asset Name, Asset Category, Asset Status, Location and Department (in the Location section) are mandatory.

**Auto-generation:** if the Asset Tag is left blank, the system generates one from the company's **Asset ID Configuration**.

### Uniqueness rules

- The **Asset Tag must be unique** across the company. Entering a tag that already exists is rejected, whatever the serial number is. (Technically the database rule is on *Asset Tag + Serial Number*, but the form also checks the tag on its own.)
- The **RFID EPC-ID must be unique** across assets, because a physical tag can only identify one asset.

---

<a id="step-2-purchase-details"></a>

### Section 2 — Purchase Details

| Field (label on screen) | Type | Required | Validation | Depends On |
|---|---|---|---|---|
| Manufacturer | Dropdown (searchable) | No | **+** (*Add Manufacturer*) creates one inline | **Manufacturers** |
| Model | Dropdown (searchable) | No | The list is filtered by the selected Manufacturer; **+** (*Add Model*) creates one inline | **Models** → **Manufacturer** |
| Purchase Value | Currency | No | Up to 2 decimal places; max 15 digits in total | — |
| Current Value | Currency | No | Up to 2 decimal places; max 15 digits in total | — |
| Purchase Date | Date | No | *Purchase date cannot be in the future* | — |
| Vendor Name | Dropdown (searchable) | No | **+** (*Add Supplier*) creates one inline | **Suppliers** |
| Invoice Number | Text | No | — | — |
| Invoice Date | Date | No | *Invoice date cannot be in the future* | — |

> **Tip:** pick the Manufacturer first so the Model list only shows that maker's models.

---

<a id="step-3-location-assignment"></a>

### Section 3 — Location

| Field (label on screen) | Type | Required | Validation | Depends On |
|---|---|---|---|---|
| Department | Dropdown (searchable) | **Yes** | *Department is required*. **+** (*Add Department*) creates one inline | **Departments** |
| Assigned To | Dropdown (searchable) | No | The custodian responsible for the asset | **Users** |

> **Note:** the physical location itself is chosen in Section 1; this section captures the owning department and the custodian.

---

<a id="step-4-financial-information-depreciation"></a>

### Section 4 — Depreciation Details

| Field (label on screen) | Type | Required | Validation | Depends On |
|---|---|---|---|---|
| Depreciation Rate | Number (%) | No | Greater than 0 and at most 100 (*Depreciation rate must be greater than 0*, *cannot exceed 100*). Helper: *Enter depreciation rate as a percentage* | — |
| Depreciation Start Date | Date | No | Cannot be in the future | — |
| Expected Date | Date | No | Must be after the Depreciation Start Date (*Expected end date must be after depreciation start date*) | **Depreciation Start Date** |
| Residual Value | Currency amount | No | Zero or more | — |
| Depreciation Status | Dropdown | No | Options come from the depreciation status list | — |
| Acc Depreciation - Opening Balance | Currency | No | Opening balance for assets imported with depreciation already taken | — |

**Cross-field validation:** the Expected Date must be strictly after the Depreciation Start Date; the start date cannot be in the future.

> **Category defaults vs. asset values:** you do **not** have to fill this section. When an asset-level value is blank, the depreciation calculation falls back to the defaults configured on the asset's category (rate, useful life, residual percentage). The asset's **Depreciation** summary shows which source was used. Values you enter here override the category defaults. Note the difference in units: at the category level the residual value is a **percentage** of purchase price; on the asset it is a **currency amount**. The rate is a percentage at both levels. See [Depreciation Management](08-depreciation-management.md).

---

<a id="step-5-warranty-insurance-amc-details"></a>

### Section 5 — Warranty Details

| Field (label on screen) | Type | Required | Validation | Depends On |
|---|---|---|---|---|
| Warranty From | Date | No | Must be a valid date | — |
| Warranty Till | Date | No | Cannot be before Warranty From | **Warranty From** |
| Warranty Vendor | Dropdown | No | — | **Suppliers** |
| AMC Vendor | Dropdown | No | — | **Suppliers** |
| Insurance Start Date | Date | No | Must be a valid date | — |
| Insurance End Date | Date | No | Cannot be before Insurance Start Date | **Insurance Start Date** |
| AMC Start Date | Date | No | Must be a valid date | — |
| AMC End Date | Date | No | Cannot be before AMC Start Date | **AMC Start Date** |
| Warranty Coverage Document | File upload | No | A single supporting file (policy, certificate); shows *No file selected* until chosen and can be removed | — |

**Cross-field validations:**

| Rule | Condition |
|---|---|
| Warranty Till ≥ Warranty From | Both dates provided |
| Insurance End Date ≥ Insurance Start Date | Both dates provided |
| AMC End Date ≥ AMC Start Date | Both dates provided |

---

### Custom Fields

If your administrator has defined custom fields for assets, they appear below the warranty section. Mandatory ones must be filled before saving.

---

### Quick-Add Dialogs

The **+** buttons beside Asset Category, Location, Manufacturer, Model, Vendor Name and Department (the warranty/AMC vendor dropdowns have none) open a dialog titled **Add Category**, **Add Location**, **Add Manufacturer**, **Add Model**, **Add Supplier** or **Add Department**. They contain the same form as the corresponding master-data screen (see [Master Data Configuration](02-master-data-configuration.md)). On saving, the dialog closes, the lists refresh and the new record is selected automatically in your asset form. The **+** buttons only appear if your role may add that kind of record.

---

### After You Save

Click **Save Asset**. The system then checks for a **workflow template** matching the asset:

- **No workflow:** the asset is created immediately and you return to the list.
- **Workflow matches:** the asset is **not created yet**. A workflow request is sent to the approvers ([Approval Tasks](11-workflow-management.md)); the asset appears only after approval. The same applies to edits and deletions of assets covered by a workflow.

---

## Viewing Asset Details

**Path:** Assets Listing → Click an asset row &nbsp;|&nbsp; **URL:** `/assets/:id`

The page is titled **Asset View** and is a single page (not a set of tabs) with a heading *{Asset Tag} - {Asset Name}*, a **Generate Sticker** button and the CODE 128 barcode of the asset tag, followed by these blocks:

| Block | Content |
|---|---|
| **Location-mismatch banner** | A dismissible yellow banner *We detected this asset in {location} at {time}* appears when the last RFID scan saw the asset somewhere other than its recorded location. Consider an [Asset Transfer](04-asset-transfer.md) or an audit to resolve it |
| **Summary** | Asset Category, Asset Status, Asset Condition, Image gallery |
| **Details** | Assigned To, Manufacturer, Model, Serial Number, Parent Asset, Total Expense, Current Value, Purchase Value, Department, Vendor Name, Invoice Number, Invoice Date |
| **Audit trail fields** | Purchase Date, Created At / By, Updated At / By |
| **Other** | Assigned To Email, Description, RFID-EPC ID, Location (full hierarchy), and any custom field values |
| **Depreciation Summary** | Cards: Current NBV (Net Book Value), Accumulated Depreciation, Depreciation Rate, Residual Value, Depreciation Start Date, Expected Date |

Below that are four tabs:

| Tab | Content |
|---|---|
| **Transfer History** | One row per completed transfer: Date, Transfer From, Transfer To, Department, Assigned To, Cost, Reason, Documents (downloadable) |
| **Warranty Details** | Warranty From/To, AMC Vendor, Warranty Vendor, Insurance Start/End Date, AMC Start/End Date, Documents |
| **Audit Tasks** | Audits this asset was part of: Audit Task ID, Audited By, Audit Start Date, Audit End Date, Audit Outcome (loaded when you open the tab; *No Audit Tasks found* if none) |
| **Schedule Activity** | Activities for this asset: Schedule Activity ID, Activity Type, User Group, Activity executed by, Activity Date (loaded when you open the tab) |

---

## Editing an Asset

**Path:** Assets Listing → edit icon on the row &nbsp;|&nbsp; **URL:** `/assets/:id/edit`

The page is titled **Update Asset** and shows the same form as creation with the values filled in; all validation rules apply equally. Save with **Update Asset**. If a matching workflow exists, the change is submitted for approval instead of being applied immediately.

> **Workflow Note:** When an approver edits an asset from an approval task, only the fields listed in the approval level's "Modifiable Fields" can be changed; the rest are read-only.

> **Tip:** Editing the Location, Department or Assigned To directly does not create transfer history or a permit. Use an [Asset Transfer](04-asset-transfer.md) when you need an audit trail.

---

## Deleting an Asset

Use the delete icon on the asset list. The system refuses to delete an asset that is still referenced elsewhere, with a message such as *Cannot delete asset that …*:

- has **child assets** (assets using it as Parent Asset),
- appears in any **transfer request** or **transfer history**,
- is used in a **schedule** or **activity**,
- is referenced by a **workflow condition**,
- is part of an audit that is Pending, In Progress or Pending with Re-verifier.

If a workflow covers asset deletion the delete request goes for approval. To retire an asset that has history, use [Asset Disposal](05-asset-disposal.md) instead of deleting.

---

## Asset Tag & Barcode

Each asset receives a unique **Asset Tag** that can be:
- **Auto-generated** by the system (based on company configuration)
- **Manually entered** during creation (letters, digits, single `-` or `_`, 2–50 characters)

The asset detail page displays the asset tag as a **CODE 128 barcode** for on-screen reference. It is generated in the browser and needs no configuration.

> **Note:** The on-screen barcode is display-only. To generate print-ready labels with barcode and/or QR code, use **Generate Sticker** (asset list or detail page); see the **[Asset Tag Printing](18-asset-tag-printing.md)** guide.

---

## Master Data Used by This Module

| Master Entity | Where Used | Purpose |
|---|---|---|
| **Asset Categories** | Asset Details — Asset Category | Classify the asset; supplies depreciation defaults |
| **Asset Statuses** | Asset Details — Asset Status | Track lifecycle state |
| **Asset Conditions** | Asset Details — Asset Condition | Record physical condition |
| **Locations** | Asset Details — Location | Physical placement |
| **Departments** | Location — Department | Organizational assignment |
| **Manufacturers** | Purchase Details — Manufacturer | Identify the maker |
| **Models** | Purchase Details — Model (filtered by Manufacturer) | Identify the product model |
| **Suppliers** | Purchase Details — Vendor Name; Warranty Details — Warranty/AMC Vendor | Track purchase and service providers |
| **Users** | Location — Assigned To | Custodian assignment |
| **Depreciation Statuses** | Depreciation Details — Depreciation Status | Depreciation state |

---

**Related:** [Asset Transfer](04-asset-transfer.md) · [Asset Disposal](05-asset-disposal.md) · [Depreciation Management](08-depreciation-management.md) · [Audit Management](06-audit-management.md) · [Custom Forms & Fields](19-custom-forms.md)
