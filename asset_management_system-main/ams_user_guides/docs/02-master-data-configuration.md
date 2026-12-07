# Master Data Configuration

**Module:** Master Data &nbsp;|&nbsp; **Audience:** Admin, Owner

---

## Table of Contents

- [Overview](#overview)
- [Recommended Setup Order](#recommended-setup-order)
- [Countries](#countries)
- [States](#states)
- [Sites](#sites)
- [Locations](#locations)
- [Departments](#departments)
- [Asset Categories](#asset-categories)
- [Asset Statuses](#asset-statuses)
- [Asset Conditions](#asset-conditions)
- [Manufacturers](#manufacturers)
- [Models](#models)
- [Suppliers](#suppliers)
- [Activity Types](#activity-types)
- [User Groups](#user-groups)
- [Checklist Templates](#checklist-templates)
- [Cost Templates](#cost-templates)

---

## Overview

Master data forms the foundation of AMS. **Assets, transfers, audits, schedules and workflows all pick their values from these lists**, so configure them before creating assets or performing transactions. Each master entity has dependencies on other entities — follow the recommended setup order below.

For a visual dependency map, see [Appendix A — Master Data Dependencies](appendix-a-master-data-dependencies.md). To load many records at once, see [Bulk Upload](13-bulk-upload.md).

**Where to find them:** the left menu **Master Data** group contains Sites, Locations, Asset Categories, Departments, Asset Status, Asset Conditions, Manufacturers, Models and Suppliers. Activity Types, User Groups, Checklist Templates and Cost Templates live under **Schedule Management**.

### Common screens for every master

Every master above has the same set of screens:

| Screen | What it gives you |
|---|---|
| **List** (`/<master>`) | Paged, sortable table. Column headers have search/filter controls; **Clear Filters** resets them (enabled only while a filter is active). The **Add <Master>** button (top right) opens the create form. Each row has **View**, **Edit** and **Delete** actions. Visible columns can be personalised — see [Grid Customization](19-grid-customization.md). |
| **Create** (`/<master>/create`) | The form described in each section below. After saving you return to the list. |
| **View / Detail** (`/<master>/<id>`) | Read-only details plus **Created At / Created By / Updated At / Updated By**. Buttons: **Edit** and **View History**. |
| **Edit** (`/<master>/<id>/edit`) | Same form as create, pre-filled, with an **Update** button. |
| **History** (`/<master>/history/<id>`) | Field-by-field change log (who, when, old value, new value, reason). |

> **Who can do what:** the List, Add, Edit and Delete controls only appear if your role has the matching permission for that master (for example *View Site*, *Add Site*, *Edit Site*, *Delete Site*). Permissions are assigned in **Role Management**. If you cannot see a master in the menu, ask an administrator to grant the *View* permission.

> **Common UI Pattern — Reason for Change:** When you edit a record and click **Update**, AMS first compares your changes with the saved values. If something changed, a required **Reason for Change** field appears; enter a reason and click **Update** again to save. The reason is stored in the record's History. If nothing changed, no reason is asked.

> **Common UI Pattern — Delete is a soft delete:** Clicking **Delete** on a row asks for confirmation. The record is marked deleted (it disappears from lists and dropdowns but remains in History and in historical transactions) and its **name can be reused** later. Deletion is **blocked** when other records still depend on it — the exact rules are listed under each master. The Master Data forms have no "Active / Inactive" toggle; to retire a value, delete it (when allowed) and stop using it.

> **Common UI Pattern — Add from the Asset form:** When creating an asset you can add a missing Category, Department, Location, Manufacturer, Model or Supplier in a pop-up without leaving the asset form. The pop-up is the same form described below; the new value is selected automatically after saving.

> **Names are not case-sensitive:** "Laptop" and "laptop" count as the same name for uniqueness checks.

---

## Recommended Setup Order

```
 1. Countries & States (pre-loaded reference data — no screen)
 2. Sites (depends on Countries, States)
 3. Locations (depends on Sites) — hierarchical
 4. Departments
 5. Asset Categories — hierarchical
 6. Asset Statuses
 7. Asset Conditions
 8. Manufacturers
 9. Models (depends on Manufacturers)
10. Suppliers
11. Activity Types
12. User Groups
13. Checklist Templates
14. Cost Templates
```

> **Important:** You cannot create a **Model** without first creating its **Manufacturer**, and you cannot create a **Location** without first creating a **Site**. The very first location of a site must be a **Building**.

---

## Countries

**Reference data — there is no Countries screen in the portal.**

The list of countries is loaded into AMS by the platform team when your tenant is provisioned. You only *select* a country (for example on a Site). If a country you need is missing, contact your AMS administrator or support.

---

## States

**Reference data — there is no States screen in the portal.**

States (provinces/regions) are loaded together with Countries. Each state belongs to exactly one country, which is why the **State** dropdown on a Site is empty until you choose a **Country**. If a state is missing, contact your AMS administrator or support.

---

## Sites

**Path:** Master Data → Sites &nbsp;|&nbsp; **URL:** `/sites`

A **Site** is the physical address (campus, plant, branch, warehouse) that your locations hang under. Create a Site first, then build its location tree.

| Field | Label on Screen | Type | Required | Validation | Depends On |
|---|---|---|---|---|---|
| Site Name | "Site Name" | Text | **Yes** | Max 100 characters; unique per company (not case-sensitive) | — |
| Address Line 1 | "Address Line 1" | Text | **Yes** | Max 255 characters | — |
| Address Line 2 | "Address Line 2" | Text | No | Max 255 characters | — |
| City | "City" | Text | **Yes** | Max 100 characters | — |
| ZIP/Postal Code | "ZIP/Postal Code" | Text | **Yes** | 3–10 characters; letters, numbers and spaces only | — |
| Country | "Country" | Searchable dropdown | **Yes** | Must select a country | **Countries** |
| State | "State" | Searchable dropdown | **Yes** | Disabled until a Country is chosen; lists only that country's states; changing the Country clears the State | **States** (filtered by **Country**) |

The Site belongs to your company automatically — there is no Company field on the form.

**Site detail page** (Site View) shows: Site Name, **Number of Locations**, Address Line 1/2, City, State, Country, Zip Code and the audit fields. Buttons: **Edit**, **View History**.

**Edit:** all fields above can be changed; a **Reason for Change** is requested when you click **Update Site** with changes.

**Delete rules:** a Site **cannot be deleted while it still has locations**. Delete or move its locations first.

**Business notes**
- The State must belong to the chosen Country; otherwise the save is rejected.

---

## Locations

**Path:** Master Data → Locations &nbsp;|&nbsp; **URL:** `/locations`

Locations describe *where inside a site* an asset sits. They form a tree:

```
BUILDING
  └── BLOCK
       └── FLOOR
            └── ZONE
                 └── ROOM
                      └── SUB_LOCATION
```

The list is a table with the same search/filter and row actions as the other masters. The detail page shows the full **Hierarchy Path**, Location Name, Location Type, Site, Latitude, Longitude, Address, **Parent Location**, number of **Child Locations**, number of **Assets**, Description and the audit fields.

The form is organized into two sections:

### Location Information

| Field | Label on Screen | Type | Required | Validation | Depends On |
|---|---|---|---|---|---|
| Location Name | "Location Name" | Text | **Yes** | Max 100 characters; unique under the same Site **and** Parent Location (not case-sensitive) | — |
| Site | "Site" | Dropdown (searchable) | **Yes** | Select from configured Sites | **Sites** |
| Location Type | "Location Type" | Dropdown | **Yes** | Building, Block / Wing / Tower, Floor / Level, Zone / Area, Room, Sub-location / Position / Point | — |
| Parent Location Type | "Parent Location Type" | Dropdown | Conditional | Shown only when Location Type is **not** Building; lists the levels allowed above the chosen type | **Location Type** |
| Parent Location | "Parent Location" | Tree Select (searchable) | Conditional | For Building: read-only ("Parent is derived from selected Site"). For all others: choose from the location tree filtered by the parent type; disabled until the Site and Parent Location Type are selected | **Site**, **Parent Location Type** |
| Description | "Description" | Text Area | No | Multi-line | — |

### Address Details

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Latitude | "Latitude" | Number | No | Decimal, up to 6 decimal places; between -180 and 180 |
| Longitude | "Longitude" | Number | No | Decimal, up to 6 decimal places; between -180 and 180 |

If your organization has added **Custom Forms** fields for locations, they appear in the form as well (see [Custom Forms & Fields](19-custom-forms.md)).

### Hierarchy rules (enforced when you save)

| Location Type | Parent allowed |
|---|---|
| Building | None — top level, sits directly under the Site |
| Block | Building |
| Floor | Building or Block |
| Zone | Building, Block or Floor |
| Room | Building, Block, Floor or Zone |
| Sub Location | Building, Block, Floor, Zone or Room |

- Levels can be **skipped** (for example a Floor directly under a Building when there are no blocks), but a child must always be of a **lower** level than its parent — a Block can never sit under a Floor.
- The **first location created for a Site must be a Building**.
- The parent must belong to the **same Site** and must not be deleted.
- A location cannot be its own parent or be moved under one of its own descendants.
- When editing, you cannot change the Type or Parent in a way that would make existing children invalid (the error names the child that would break).

### Conditional Field Behaviour

| Location Type Selected | Parent Location Type Field | Parent Location Field |
|---|---|---|
| **Building** | Hidden | Read-only: derived from the selected Site |
| **Any other type** | Visible — select the parent level | Visible — tree select filtered by that level |

**Delete rules:** a Location **cannot be deleted** if it has child locations, has assets assigned, is used by a supplier location, appears in any asset transfer request or transfer history, is used by a schedule, activity or user-group member, is used in a workflow condition, has assets in a Pending / In-Progress / Pending-Reverifier audit, or is listed in an audit configuration. Move or remove those references first.

> **Tip:** Location trees are what floor plans are attached to — see [Floor Plan Management](10-floor-plan-management.md).

---

## Departments

**Path:** Master Data → Departments &nbsp;|&nbsp; **URL:** `/departments` (page title "Department Management")

Departments let you assign assets to an owning team and use them in reports, transfers and workflow conditions.

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Department Name | "Department Name" | Text | **Yes** | Max 100 characters; unique per company |
| Department Code | "Department Code" | Text | **Yes** | Exactly 3 characters (hint "3 characters"); unique per company. The screen accepts `A-Z` and `0-9`, but the server rejects codes containing digits ("must contain only alphabets") — use **letters only** |
| Description | "Description" | Text Area | No | Multi-line |

**Delete rules:** blocked if the department is used in a workflow condition or workflow transaction, if its assets appear in audit assets, or if **any asset is currently assigned** to it. Reassign the assets first (see [Asset Transfer](04-asset-transfer.md)).

---

## Asset Categories

**Path:** Master Data → Asset Categories &nbsp;|&nbsp; **URL:** `/asset-categories`

Categories classify assets and carry the **default depreciation policy**. They support a **hierarchical tree** (parent–child).

### Category Information

| Field | Label on Screen | Type | Required | Validation | Depends On |
|---|---|---|---|---|---|
| Category Name | "Category Name" | Text | **Yes** | Max 100 characters; unique per company (not case-sensitive) | — |
| Parent Category | "Parent Category" | Tree Select | No | Placeholder "None (Top-Level Category)"; cannot select itself or any of its own descendants (circular reference prevention) | **Asset Categories** |
| Description | "Description" | Text Area | No | Multi-line | — |

### Default Depreciation Settings

These fields define the default depreciation policy for assets created under this category. They are **all mandatory** on the form.

| Field | Label on Screen | Type | Required | Validation | Helper Text on Screen |
|---|---|---|---|---|---|
| Default Depreciation Rate (%) | "Default Depreciation Rate (%)" | Number | **Yes** | 0.01–100 (2 decimals) | *"Annual depreciation rate as a percentage (e.g., 10.00 for 10%)"* |
| Default Useful Life (Years) | "Default Useful Life (Years)" | Whole number | **Yes** | Greater than 0 | — |
| Default Residual Value (%) | "Default Residual Value (%)" | Number | **Yes** | 0–100 (2 decimals) | *"Residual value as percentage of purchase price (e.g., 10.00 for 10%)"* |

If your organization has added Custom Forms fields for categories, they appear at the bottom of the form.

> **Important — Residual Value is a Percentage, not a Currency Amount:**
> At the category level, Default Residual Value is entered as a **percentage of the purchase price** (e.g., enter `10` for 10%). When an asset is created in this category, the system calculates the actual currency amount based on the asset's purchase value. For example, if an asset costs $100,000 and the category default is 10%, the asset's residual value will be pre-populated as $10,000.

> **Tip:** These defaults auto-populate the financial fields when creating new assets in this category, ensuring consistent depreciation policy. Individual asset values can still be adjusted at the asset level.

### Category detail page and "Apply to Assets"

The detail page shows Description, Parent Category, **Category Hierarchy** path, Child Categories, the three default depreciation values and the audit fields.

- **Apply to Assets** (enabled only when the category has default parameters) opens the pop-up **Confirm Apply Category Defaults**. It pushes the category's depreciation defaults onto the assets that are already in the category. The switch **Override existing asset-level parameters** controls the behaviour: leave it **off** to update only assets that have no asset-level values of their own; turn it **on** to overwrite values that were set manually on individual assets. Confirm with **Apply Changes**.
- Use this after changing a category's defaults — editing the defaults only affects assets created afterwards.

### Hierarchy view

`/asset-categories/hierarchy` shows the category tree. It is reached by entering the address (there is no menu item or button leading to it). It has a company selector, an expandable tree, a **Refresh** button and **Back to Asset Categories**. The **Include Inactive Categories** switch on this screen has no practical effect because categories have no active/inactive state.

**Delete rules:** a category **cannot be deleted** if it has child categories, has assets, is linked to a supplier's asset categories, is used in a workflow condition, appears in audit assets, or is in a detailed audit configuration.

---

## Asset Statuses

**Path:** Master Data → Asset Status &nbsp;|&nbsp; **URL:** `/asset-statuses`

The status describes where an asset is in its lifecycle (for example In Use, In Stock, Under Repair). You define the list; AMS also sets an asset's status automatically in some flows (such as transfers and disposal) using the statuses configured for those flows.

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Asset Status Name | "Asset Status Name" | Text | **Yes** | Max 100 characters; unique per company (not case-sensitive) |
| Description | "Description" | Text Area | No | Multi-line |

**Delete rules:** blocked if any asset uses the status, or it is used in a workflow condition, audit assets or a detailed audit configuration.

---

## Asset Conditions

**Path:** Master Data → Asset Conditions &nbsp;|&nbsp; **URL:** `/asset-conditions`

The condition records the physical state (for example New, Good, Damaged); it is captured at asset creation and during audits.

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Asset Condition Name | "Asset Condition Name" | Text | **Yes** | Max 100 characters; unique per company (not case-sensitive) |
| Description | "Description" | Text Area | No | Multi-line |

**Delete rules:** blocked if any asset has the condition, or it is used in a workflow condition, audit assets or a detailed audit configuration.

---

## Manufacturers

**Path:** Master Data → Manufacturers &nbsp;|&nbsp; **URL:** `/manufacturers`

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Manufacturer Name | "Manufacturer Name" | Text | **Yes** | Max 100 characters; unique |
| Description | "Description" | Text Area | No | Multi-line |
| Contact Email | "Contact Email" | Email | No | Valid email format |
| Contact Phone | "Contact Phone" | Phone Input | No | International phone number with country code selector; an invalid number blocks saving |
| Website | "Website" | Text | No | Must be a valid URL (for example `https://example.com`) |

The detail page has a **Details** tab (Name, Description, Website, Email, Phone, audit fields).

**Delete rules and cascade:** deleting a Manufacturer is **not blocked** — it **also deletes all of its Models** and clears the manufacturer/model values on assets that used them (the assets themselves are kept). The confirmation message warns: *"The model associated with this manufacturer is also deleted."* Use with care.

---

## Models

**Path:** Master Data → Models &nbsp;|&nbsp; **URL:** `/models`

| Field | Label on Screen | Type | Required | Validation | Depends On |
|---|---|---|---|---|---|
| Model Name | "Model Name" | Text | **Yes** | Max 255 characters; unique per manufacturer (not case-sensitive) | — |
| Model Code | "Model Code" | Text | No | Max 50 characters; internal reference | — |
| Manufacturer | "Manufacturer" | Searchable dropdown | **Yes** | **Locked (disabled) on edit** — cannot change manufacturer after creation | **Manufacturers** |
| Description | "Description" | Text Area | No | Multi-line | — |

> **Only two fields are essential to create a Model:** Model Name and Manufacturer.

The detail page has two tabs: **Details** (Name, Code, Manufacturer, Description, Notes, audit fields) and **Specifications** (read-only technical specifications; shows "No specifications available" when none are stored — they cannot be entered on the Model form).

**Critical Dependency:** A Model **cannot** be created without selecting a Manufacturer first. The (Name, Manufacturer) combination must be unique.

> **Inline Manufacturer Creation:** If the Manufacturer does not exist yet, click the **+ (Add Manufacturer)** button next to the dropdown (create form only). A dialog titled **Add Manufacturer** opens with Manufacturer Name, Description, Contact Email, Contact Phone and Website; save it with **Create Manufacturer** (or **Cancel**) and it is available immediately.

**Delete rules:** deleting a Model is allowed; assets that used it simply lose the model value, and workflow conditions that referenced it are removed.

---

## Suppliers

**Path:** Master Data → Suppliers &nbsp;|&nbsp; **URL:** `/suppliers`

The Supplier form is intentionally minimal.

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Supplier Name | "Supplier Name" | Text | **Yes** | Max 100 characters; unique per company (not case-sensitive) |
| Description | "Description" | Text Area | No | Multi-line; optional notes about this supplier |

> **Only Supplier Name is required.**

The detail page shows Supplier Name, Description and the audit fields, with **Edit** and **View History**.

> **Note:** Supplier–asset relationships are established when selecting a Vendor during asset creation (Purchase Details) or warranty/AMC configuration.

**Delete rules:** deleting a Supplier is allowed; it is cleared from the purchase-vendor and warranty/AMC-vendor fields of assets (the assets keep all other data), and workflow conditions that referenced it are removed.

---

## Activity Types

**Path:** Schedule Management → Activity Types &nbsp;|&nbsp; **URL:** `/activity-types`

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Activity Type Name | "Activity Type Name" | Text | **Yes** | Required; unique per company |
| Description | "Description" | Text Area | No | Multi-line |
| Payment Required | "Payment Required" | Toggle | No | Default: Off. When on, cost tracking is enabled for activities of this type. |
| Checklist Required | "Checklist Required" | Toggle | No | Default: Off. When on, a checklist must be completed during activity execution. |
| File Upload Required | "File Upload Required" | Toggle | No | Default: Off. When on, file attachments are required during activity execution. |

> **Note:** These toggles control what additional data is required when executing activities of this type. See [Schedule & Activity Management](07-schedule-activity-management.md).

**Delete rule:** an Activity Type cannot be deleted while it is used by active schedules. These four Schedule Management masters do not ask for a Reason for Change on edit.

---

## User Groups

**Path:** Schedule Management → User Groups &nbsp;|&nbsp; **URL:** `/user-groups`

| Field | Label on Screen | Type | Required | Validation | Depends On |
|---|---|---|---|---|---|
| User Group Name | "User Group Name" | Text | **Yes** | Required; unique per company | — |
| Description | "Description" | Text Area | No | Multi-line | — |
| User | "User" | Multi-Select | No | Searchable; select the members of the group | **Users** |
| External | "External" | Toggle | No | Default: Off. Marks the group as external contractors. | — |

---

## Checklist Templates

**Path:** Schedule Management → Checklist Templates &nbsp;|&nbsp; **URL:** `/checklist-templates`

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Template Name | "Template Name" | Text | **Yes** | Required; unique per company |

**Checklist Items** (dynamic list — add, remove, reorder):

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Checklist Label | "Checklist label {n}" | Text | **Yes** | Required; duplicates within the template are rejected |

- At least **one item** is required per template.
- Items are **reordered by drag-and-drop** (grab the drag handle icon on the left of each row).
- Click the **delete icon** on the right to remove an item.

---

## Cost Templates

**Path:** Schedule Management → Cost Templates &nbsp;|&nbsp; **URL:** `/cost-templates`

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Template Name | "Template Name" | Text | **Yes** | Required; unique per company |

**Cost Items** (dynamic list — add, remove, reorder):

| Field | Label on Screen | Type | Required | Validation |
|---|---|---|---|---|
| Cost Label | "Cost label {n}" | Text | **Yes** | Required; duplicates within the template are rejected |

- At least **one item** is required per template (the delete button is disabled when only one item remains).
- Items are **reordered by drag-and-drop** (grab the drag handle icon on the left of each row).
- Click the **delete icon** on the right to remove an item.

---

**Next:** [Asset Management](03-asset-management.md) — create and manage assets using the configured master data.

**See also:** [Custom Forms & Fields](19-custom-forms.md) — extend entity forms with additional fields and reusable option lists.
