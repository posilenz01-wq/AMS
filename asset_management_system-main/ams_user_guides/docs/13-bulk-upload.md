# Bulk Upload

**Module:** Bulk Upload &nbsp;|&nbsp; **Audience:** Admin, Owner

---

## Table of Contents

- [Overview](#overview)
- [Supported Entity Types](#supported-entity-types)
- [Bulk Create vs. Bulk Update](#bulk-create-vs-bulk-update)
- [Multi-Value Update](#multi-value-update)
- [Step-by-Step Process](#step-by-step-process)
- [Asset Images — Mapping Template](#asset-images-mapping-template)
- [Users — Application Access](#users-application-access)
- [Upload Statuses](#upload-statuses)
- [Error Handling](#error-handling)
- [Workflow Integration](#workflow-integration)
- [Tips for Successful Uploads](#tips-for-successful-uploads)

---

## Overview

Bulk upload enables importing large volumes of data via file upload (Excel template). This is useful for initial data migration, periodic data loads, and batch operations. In addition to creating new records, Bulk Upload also supports **bulk updates** to existing records and, for Assets and Locations, **multi-value updates** of multiple-choice custom fields — see [Bulk Create vs. Bulk Update](#bulk-create-vs-bulk-update) and [Multi-Value Update](#multi-value-update).

**Path:** Sidebar → **Bulk Upload** &nbsp;|&nbsp; **URL:** `/bulk-upload` (opens on Assets; each entity has its own address such as `/bulk-upload/sites`, and its upload screen is `/bulk-upload/<entity>/upload`)

**Who can use it:** you need the *View* **Bulk Upload** permission to open the screen and the *Add* **Bulk Upload** permission to upload. On top of that you need the permission of the entity itself — *Add* <entity> for a create upload, *Edit* <entity> for an update or multi-value update, *View* <entity> to see its upload history. Without both, the entity is not usable for you.

---

## Supported Entity Types

The left-hand **Bulk Upload** list shows these entities, in this order:

| Entity Type | Description | Key Required Fields (create) |
|---|---|---|
| **Sites** | Import site (physical facility) records | Name, Address Line 1, City, ZIP/Postal Code, Country (State depends on Country) |
| **Locations** | Import location data | Name, Site, Location Type, Parent Location (not for Buildings) |
| **Asset Categories** | Import asset categories | Name, Default Depreciation Rate, Default Useful Life (Years), Default Residual Value (%) |
| **Departments** | Import department data | Name (Department Code is optional on bulk but, if given, must follow the code rules) |
| **Asset Status** | Import asset status master data | Name |
| **Asset Condition** | Import asset condition master data | Name |
| **Manufacturer** | Import manufacturer data | Name |
| **Model** | Import model data | Name, Manufacturer |
| **Supplier** | Import supplier data | Name |
| **Users** | Import user records | First Name, Email, Phone Number, Role (see the template; a Password column appears only when your organization creates users directly) |
| **Assets** | Import new asset records | Asset Name, Asset Tag (when not auto-generated), Serial Number, Category, Status, Department, Location |
| **Asset Images** | Attach image files to existing assets | Asset (lookup), Image Name |
| **RFID Reader** | Import RFID readers | Reader Name, Device ID, Reader Type, Location |
| **Vehicle** | Import vehicles | Vehicle Name, Registration Number |

> **Notes**
> - **Asset Images** works differently from the rest — see [Asset Images — Mapping Template](#asset-images-mapping-template).
> - Header cells of required columns are **shaded light red** in the downloaded template, dropdown columns have an in-cell dropdown, and any **Custom Forms** fields you have defined for that entity are appended as extra columns at the end (with their own mandatory rules). The template you download is always the authoritative list of columns for your organization.
> - Fields that the system fills in itself (IDs, created/updated stamps, hierarchy paths, company) never appear in the template.
> - Field-level rules (lengths, uniqueness, allowed values) are the same as when entering a record on screen — see [Appendix B](appendix-b-field-validation-reference.md).

### Dependency order for first-time loads

Bulk uploads resolve every dropdown column against records that **already exist**, so load in the same order as manual setup (see [Appendix A](appendix-a-master-data-dependencies.md)):

1. Sites → 2. Locations (parents before children in the same file is **not** enough — a Parent Location must already exist, so upload Buildings first, then Blocks/Floors/…) → 3. Departments, Asset Categories (upload top-level categories first, then children), Asset Status, Asset Condition → 4. Manufacturers → Models → 5. Suppliers → 6. Users → 7. Assets → 8. Asset Images.

Country and State are pre-loaded reference data; the State dropdown in the Sites template is filtered by the Country chosen in the same row.

---

## Bulk Create vs. Bulk Update

Every entity type except **Asset Images** supports two modes (plus Multi-Value for Assets and Locations), switched using the **Action** dropdown above the file list:

| Action | Effect |
|---|---|
| **Add (Create)** | Imports the rows as brand-new records. |
| **Edit (Update)** | Patches existing records with the values provided. |
| **Multi-Value Update** | Only for **Assets** and **Locations** — see [Multi-Value Update](#multi-value-update). |

### How Bulk Update works

- Select **Edit (Update)** and click **Download Update Template**. This is a different file from the create template.
- The first column of the update template is an **`id`** lookup column — a dropdown listing the existing records for that entity (you only see records you are allowed to see). Use it to identify which record each row updates.
- The remaining columns only include fields that are actually editable in bulk. Identity or system fields are excluded from the update template.
- **Blank cells are treated as "don't care."** If you leave a column blank on a row, that field is left unchanged on the existing record — it is not cleared. (There is therefore no way to *clear* a value through bulk update.)
- Each record may appear **only once** per file; duplicate lookup values flag every duplicated row as an error.
- Values are validated with the same rules as the edit screen. Dropdown values must be ones you have access to (locations, categories and statuses outside your role's visibility are rejected).
- If any row fails validation, **nothing** is updated (all-or-nothing validation).
- After a Locations or Asset Categories update, the tree is recalculated.

> **Important:** Uploading a create template through Bulk Update (or an update template through Bulk Create) is rejected with an error asking you to download the correct template — the two file formats are not interchangeable (the update template starts with an `id` column; the create template does not).

---

## Multi-Value Update

**Available for:** Assets and Locations, and only if the entity has **multiple-choice custom fields** (see [Custom Forms & Fields](19-custom-forms.md)).

**Why it exists:** one Excel cell can hold only one dropdown value, so to give a record several choices for a multiple-choice field you repeat the same `id` on several rows, one value per row.

1. Select **Multi-Value Update** in the Action dropdown and click **Download Multi-Value Template**.
2. For each record, add one row per value you want to add; repeat the same `id` on each row.
3. Click **Upload**; the screen is titled **Bulk Multi-Value Update** with the chip **Multi-Value Update Mode**. Choose the file and click **Apply**.

**Behaviour:** new selections are **merged** with what is already saved — existing selections are **never removed**. An unknown option, a missing/unknown `id` or an invalid value rejects that row and, as with other uploads, any error stops the whole file from being applied.

---

## Step-by-Step Process

### Step 1 — Select Entity Type and Action

From the bulk upload sidebar, select the type of data you want to import. Then choose the **Action**: **Add (Create)**, **Edit (Update)** or (Assets/Locations only) **Multi-Value Update**. Asset Images has no Action dropdown.

### Step 2 — Download Template

Click **Download Create Template** (or **Download Update Template** / **Download Multi-Value Template**, depending on the Action) to get the pre-formatted Excel file. The template contains:
- A single data sheet with column headers (required columns shaded light red)
- In-cell dropdowns for master-data columns (filled from your current master data; dependent dropdowns such as State-by-Country filter automatically)
- Date columns formatted **DD/MM/YYYY**, yes/no columns with a Yes/No dropdown, numeric columns with number formats
- A hidden helper sheet (`_Lists`) that feeds the dropdowns — do not delete it

The template has **headers only** — it contains no sample rows.

> **Important:** Always use a freshly downloaded template for the mode you intend to upload. Master-data lists inside the template are a snapshot, so re-download after adding new masters. Custom file formats or the wrong template variant will cause import failures.

### Step 3 — Fill Data

Populate the template with your data:
- Follow the column headers exactly; do not rename, reorder or remove columns
- Use the expected data formats (dates as DD/MM/YYYY, numbers without text)
- For dropdown fields (Category, Status, Location, etc.), pick the value from the dropdown — names must match master data exactly
- Leave optional fields blank if not applicable (on an update template, a blank field means "leave unchanged")

### Step 4 — Upload File

Return to the bulk upload page and:
1. Click **Upload** (or **Upload File** in the empty state) — this opens the upload screen for that entity (titled **Bulk Upload**, **Bulk Update** or **Bulk Multi-Value Update**, with a chip showing **Create Mode / Update Mode / Multi-Value Update Mode**).
2. Click **Browse Files** or drag-and-drop the completed file. Only `.xlsx` (the template format) and `.csv` are processed; other types are rejected on screen ("Invalid file type").
3. Click **Submit** (create), **Update** (edit) or **Apply** (multi-value). **Cancel** returns to the list without uploading.
4. The file is queued and processed in the background; you return to the file list where the new row appears with status *Pending* / *Processing*.

### Step 5 — Review

The system validates every row before changing anything. For create and update, if any row fails validation the whole file is rejected — no records are created or updated. Error messages indicate the row and the field that failed and why.

### Step 6 — Track Status

Monitor the upload in the **Files** table on the entity's page. Columns come from your grid configuration (see [Grid Customization](19-grid-customization.md)) and typically include:

| Column | Description |
|---|---|
| File Name / Entity | Uploaded file name and the type of data |
| Uploaded Date / Uploaded Time / Uploaded By | Who uploaded and when |
| Status | Current processing status |
| Total Records / Success Count / Failure Count | Row-level outcome counts |
| **View Error** (red icon) | Opens the error page for that upload; disabled while status is Success, Pending or Processing |
| **View File** (eye icon in Actions) | Opens/downloads the originally uploaded file |

Column headers have sort and filter controls; **Clear Filters** resets them. The **error page** lists the file name and, for each failed row, the messages prefixed with `Row <n>` (row numbers match the spreadsheet row, header = row 1) — use it to correct the file and re-upload.

---

## Asset Images — Mapping Template

**Asset Images** is a create-only flow with its own two-file upload — it does not use the Action dropdown or the standard single-file template.

### Step 1 — Prepare Images

Place all image files in the **root** of a single ZIP file. Sub-folders are not scanned. The ZIP can be up to 1 GB.

### Step 2 — Download the Mapping Template

Click **Download Create Template** to get the **Asset Image Mapping** template — a dedicated Excel file (separate from the standard entity templates) with:
- An **Instructions** sheet explaining the process
- An **Asset Image Mapping** data sheet with two columns: **id** (asset lookup dropdown) and **image_name** (free text)

### Step 3 — Fill the Mapping Sheet

For each image you want to attach:
- **id** — select the target asset from the dropdown.
- **image_name** — enter the exact filename of the image as it appears in your ZIP (e.g. `photo1.jpg`).

> **Tip:** You can repeat the same `image_name` on multiple rows to attach the same image file to multiple assets. Each row creates an independent copy in storage — deleting one does not affect the others.

### Step 4 — Upload

On the Asset Images upload screen, provide both files:
1. **Step 1 — Images ZIP**: drop the `.zip` file ("Files must be in the root (no sub-folders)").
2. **Step 2 — Image Mapping File (Excel)**: the filled-in mapping template (`.xlsx` / `.xls`).
3. Click **Upload Images** (enabled only when both files are chosen).

Every row is validated first (asset exists, image name present and found in the ZIP root, file extension and type allowed — images only — and within the size limits); if any row fails, no images are uploaded.

---

## Users — Application Access

The Users **create** template has an optional **Application Access** column (Yes / No). It works like the **Enable Application Access** switch on the Invite User form. Hover over the column header, or select a cell in the column, to see the same guidance inside the template.

| Value | Result |
|---|---|
| **Yes** | Portal user: can log in. An invitation is sent, or, if your organization creates users directly, the row needs a **Password**. |
| **No** | Profile-only user: no login, no invitation, and any **Password** in the row is ignored. The user can still be picked in fields such as Asset **Assigned To**, but not as an approver, auditor or reporting manager. |
| *(blank)* | Treated as **Yes**. |

- Yes / No are not case-sensitive. Any other value fails the row with "Application Access must be Yes or No."
- Application Access can only be set when the user is created, so the column is not on the update template.
- **Reporting Manager** is optional; **Position** is saved as entered.

---

## Upload Statuses

| Status | Description |
|---|---|
| **Pending** | File uploaded; awaiting processing |
| **Processing** | System is importing records |
| **Success** | All rows imported successfully |
| **Partial Success** | Some rows imported, others failed while being saved (for example a user that could not be created). Open **View Error** for the rows affected |
| **Failed** | Nothing was imported — one or more rows failed validation, the template was wrong, or a system error occurred |

---

## Error Handling

Common error categories:

| Error Type | Example | Resolution |
|---|---|---|
| **Missing Required Field** | "This field is required" on a row | Fill in the required field |
| **Invalid Reference** | "Invalid <field> ID", "Category 'XYZ' not found" | Ensure the referenced master data exists, is spelled exactly, and that your role may use it |
| **Duplicate Record** | "A location with name 'X' already exists under the same site and parent location" | Use a unique value or update the existing record instead |
| **Invalid Format** | Date not DD/MM/YYYY | Correct the format |
| **Validation Failure** | "Department code must contain only alphabets" | Follow field validation rules (see [Appendix B](appendix-b-field-validation-reference.md)) |
| **Update lookup problems** | "No matching record found for '…'", "Duplicate entry: '…' appears in multiple rows" | Pick the record from the `id` dropdown and list each record once |
| **Wrong Template** | "Wrong template: you uploaded a bulk update template. Please download and use the bulk create template." | Download the template matching your selected Action |
| **Asset Image Mapping Error** | "Asset not found for value" / "Image 'photo1.jpg' not found in the uploaded ZIP root directory" / "File extension … is not allowed" | Confirm the asset is selected from the dropdown and the image file is at the ZIP root with a matching filename and allowed type/size |

> **Tip:** Open the error page (red icon) to see all issues at once. Fix them in the template and re-upload — a rejected file created nothing, so you can re-upload the full corrected file.

---

## Workflow Integration

> **Important:** Bulk-uploaded and bulk-updated records do **not** currently trigger workflow transactions, even if a workflow template is configured for that entity's Create or Update event. Bulk operations write records directly in batches and bypass the normal per-record workflow trigger path. If a record needs to go through an approval workflow, create or edit it individually through its regular module screen instead of via Bulk Upload.

---

## Tips for Successful Uploads

| Tip | Detail |
|---|---|
| **Always use the template** | Download a fresh template for each upload, matching both the entity type and the selected Action, so column headers and dropdown lists are current |
| **Create master data first** | All referenced entities (categories, locations, etc.) must exist before upload |
| **Use the dropdowns** | Dropdown values must match master data names exactly; typing a value by hand risks a mismatch |
| **Load hierarchies level by level** | Upload parent Locations / Categories before their children, because a parent must already exist |
| **Validate before upload** | Review your data in the template for completeness and accuracy |
| **Start small** | Test with a small batch (5–10 rows) before uploading thousands |
| **Check the error report** | After a failed or partial-success upload, view the error details via the red icon |
| **Leave blanks on update templates intentionally** | On a bulk update, a blank cell means "don't change this field" |

---

**Related:** [Master Data Configuration](02-master-data-configuration.md) · [Asset Management](03-asset-management.md) · [Workflow Management](11-workflow-management.md)
