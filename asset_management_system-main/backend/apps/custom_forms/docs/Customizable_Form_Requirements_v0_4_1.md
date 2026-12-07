# System Configuration & Flexibility and Search Options – Functional Requirements
**Version 0.4**

---

## Contents

1. [Overview](#overview)
2. [Form Customization](#form-customization)
   - [Custom Field Definition](#custom-field-definition)
   - [Custom Fields](#custom-fields)
   - [Field Categories](#field-categories)
   - [Edit and Delete Behaviour](#edit-and-delete-behaviour)
   - [List Master](#list-master)
   - [Reports on Custom Fields](#reports-on-custom-fields)
   - [Charts on Custom Fields](#charts-on-custom-fields)
   - [Bulk Upload](#bulk-upload)
   - [Workflows](#workflows)
3. [Dashboard Customization](#dashboard-customization)
   - [Create Dashboard](#create-dashboard)
   - [Add Charts](#add-charts)
   - [Reports in Dashboard](#reports-in-dashboard)
   - [Download Charts and Reports](#download-charts-and-reports)
   - [Edit and Delete Dashboard](#edit-and-delete-dashboard)
4. [Grid Customization](#grid-customization)
5. [Search Customization](#search-customization)
6. [Entitlements](#entitlements)

---

## Overview

This document covers the functional requirements for the Customization features to be built in the AMS system.

Customization requirements are covered in 4 aspects:

1. Form Customization
2. Dashboard Customization
3. Grid Customization
4. Search Customization

---

## Form Customization

In addition to the existing fields in the key AMS screens, the user will be able to add additional sections and new fields.

The user will be able to add custom fields to the following screens in AMS:

- Add Assets
- Asset Transfer
- Asset Disposal
- Audit

> **Note:** Since we have a templates concept in Schedule, Schedule is not included for custom forms.

### High-Level Goals

- Fields that are mandatory and used in underlying calculations will be **fixed** and cannot be hidden.
- Other existing fields can be hidden.
- Users will be able to create additional fields as required in the screens mentioned above.
- For each screen, there can be just **one** field and screen setting. Multiple configurations are not permitted.

### Out of Scope

The solution will **not** cover the following (as these would require complex interweaving and architectural revamp):

- A completely new form cannot be created and associated with an AMS journey. A new form cannot be shown on clicking a button.
- Correlated fields (e.g., conditional dropdowns) cannot be created. All custom controls are stand-alone.

---

## Custom Field Definition

The user will be able to create any of the following types of fields:

1. Textbox
2. Multiline Text
3. Numeric Textbox
4. Choices – Dropdown *(a customized Dropdown page must be created)*
5. Date
6. Email

A new menu item **"Custom Fields"** will be created. On selection, the custom form page will open with the following sections:

| Field | Comments |
|---|---|
| **Form Name** | All aforementioned forms will be shown here as a dropdown control. |
| **Mandatory Fields** | No fields can be deleted or added to this section. This section cannot be hidden. Fields falling under this category are covered in a separate section. |
| **Other Fields** | Fields in this section can be hidden/made available. The user will have an option to hide/unhide each field. |
| **Custom Field** | Covered in detail in the section below. |

---

## Custom Fields

Users will be able to add sections and create fields under each section.

### Section Creation

The user can create a section by entering the following:

- Section Name

### Field Types and Their Properties

#### Textbox

| Property | Details |
|---|---|
| Section Name | Select from created sections |
| Label | — |
| Hint Text | — |
| Mandatory | Yes / No |
| Default Value | — |
| Max Length | — |

#### Multiline Textbox

| Property | Details |
|---|---|
| Section Name | Select from created sections |
| Label | — |
| Hint Text | — |
| Mandatory | Yes / No |
| Default Value | — |

#### Numeric Textbox

| Property | Details |
|---|---|
| Section Name | Select from created sections |
| Label | — |
| Hint Text | — |
| Mandatory | Yes / No |
| Default Value | — |
| Min Value | — |
| Max Value | — |

#### Email Textbox

| Property | Details |
|---|---|
| Section Name | Select from created sections |
| Label | — |
| Hint Text | — |
| Mandatory | Yes / No |
| Max Length | — |

> Standard email validation must be applied for this field.

#### Choices

| Property | Details |
|---|---|
| Label | — |
| Hint Text | — |
| Mandatory | Yes / No |
| Render Type | Single Select Dropdown / Multi Select Dropdown / Option Button / Checkboxes |
| Populate from List Master | Shows all lists created in List Master; user must select one. |

#### Date

| Property | Details |
|---|---|
| Label | — |
| Hint Text | — |
| Mandatory | Yes / No |
| Allow Future Date | Yes / No |
| Allow Past Date | Yes / No |
| Default to Today | Yes / No |

---

## Field Categories

### Fixed Fields

These fields must always be present and cannot be hidden or removed.

#### Add Asset

- Asset Name
- Asset Category
- Asset Status
- Asset Location
- RFID-EPC-ID
- Purchase Value
- Current Value
- Purchase Date
- Depreciation Rate
- Depreciation Start Date
- Expected Date
- Acc Depreciation Opening Balance

#### Asset Transfer

All fields **except** Reason and Cost of Transfer.

#### Asset Disposal

All fields **except** Comments.

#### Asset Audit

All existing fields will be fixed. Users can add additional fields if required. Additional fields will be common for both types of audit and will appear on the first page of the audit.

### Other Fields

Existing fields in the screen that are not in the fixed list fall under this category. These fields can be hidden.

---

## Edit and Delete Behaviour

### Mandatory Field Addition

- If a new custom field is added and made mandatory, the system must validate whether existing records exist in the entity.
  - *Example:* If a new mandatory custom text box is added to the "Add Asset" screen and assets already exist in the organization, the system must throw an error.
- The same principle applies to:
  - Changing a field from non-mandatory to mandatory.
  - Deleting an option in List Master (if the option is used in any existing assets/other screens, deletion will not be allowed).
- Optional fields can be added without restriction.

### Edit Behaviour

The following edits are **not allowed** if records have already been added to the entity:

**All Controls**
- Change Control Type
- Max Length

**Date**
- Allow Future Date (Yes/No)
- Allow Past Date (Yes/No)

**Numeric**
- Min Value
- Max Value

**Choice**
- Render Type
- Populate from List Master

### Delete Behaviour

Fields, including mandatory custom fields, can be deleted. A warning message must be shown asking the user to confirm before deletion.

- Charts created using deleted custom fields must display the message: *"Underlying Data may have been deleted."*
- Workflows defined with that field as parameters should continue to work; only the condition will be absent or unapplied.

---

## List Master

A new master screen must be added where users can add lists for use in the application. Fields include:

- List Name
- Description
- Options – Users can add as many options as they wish. The order of options must be easily changeable.

---

## Reports on Custom Fields

All custom fields must appear in the corresponding detailed reports:

- **Asset Register** – All asset-related custom fields must appear.
- **Asset Disposal Report** – All custom fields added in the asset disposal form must appear.
- **Asset Transfer Report** – All custom fields added in the asset transfer form must appear.
- **Audit History** – All custom fields added to audit must appear.

---

## Charts on Custom Fields

Charts can be created on custom fields of types **other than text boxes**. This is covered in detail in the Dashboard Customization section.

---

## Bulk Upload

All custom fields created must appear in the bulk upload template. Corresponding validations, including mandatory checks, must also apply to the bulk upload component.

---

## Workflows

Added custom fields must be present in Workflows, and users should be able to define criteria based on custom fields.

---

## Dashboard Customization

### Create Dashboard

Users will be able to create dashboards and add charts and reports to them. Dashboards are visible **only to the creating user**.

Fields required to create a dashboard:

- Dashboard Name
- Description

### Add Charts

Users can add any of the following charts to a created dashboard by filling in the following fields:

- Dashboard – Select from list of created dashboards
- Data Source
- Chart Type
- Measure / Metric
- Group By

#### Chart Configuration Options

| Data Source | Chart Type | Measure / Metric | Group By |
|---|---|---|---|
| **Asset** | Bar / Chart | N/A | Location, Category, Department, Status, Custom Fields |
| **Asset Transfer** | Bar / Chart | Total Transfers | Source Location, Source Category, Source Department, Destination Location, Destination Category, Destination Department, Asset Status, Asset Transfer Status, Custom Fields |
| | | Cost | Source Location, Source Category, Source Department, Destination Location, Destination Category, Destination Department, Asset Status, Asset Transfer Status, Custom Fields |
| **Workflow** | Bar / Chart | Total Approvals | Department, User Role, Request Type, Status |
| **Asset Disposal** | Bar / Chart | Total Disposals | Location, Category, Department, Status, Custom Fields |
| | | Cost Difference Report | Location, Category, Department, Status, Custom Fields |
| **Audit** | Bar / Chart | Asset Wise Audit Status | N/A |
| | | Audit Request Status | N/A |
| **Schedule** | Bar / Chart | Total Activities | Activity Type, User Group, Activity Status |
| | | SLA Compliance | Activity Type, User Group, Activity Status |
| | | Total Cost Breakdown | Activity Type, User Group, Activity Status |

> Lists of assets, transfers & disposals, activities, tasks, and workflows are based on the entitlements of the logged-in user.

### Reports in Dashboard

In addition to charts, reports can be attached to a dashboard. Like in the reports page, reports will be displayed as a table with pagination options. Users should be able to apply column-level filters and view filtered data in the grid.

### Download Charts and Reports

Users will be able to download individual charts or reports.

### Edit and Delete Dashboard

#### Delete Dashboard

A warning message must be shown and the user must confirm before proceeding with dashboard deletion.

#### Edit Dashboard

There is no separate edit flow. Users will be able to **add or delete** charts or reports within the dashboard. No separate entitlement is required for this.

#### Delete Charts

Individual charts can be deleted. A warning message must be shown when the user selects the delete option.

---

## Grid Customization

All grids in the application must have the following features:

- Ability to **resize columns**
- Ability to **search in each column**
- Ability to **select columns** (Column Selector)

Resizing of columns and column selection must be **persisted** and retained even after the user logs out and back in.

### Should-Have

The user should be able to create **multiple views** of a grid and save them. The user will be able to select columns specific to each view.

---

## Search Customization

- Search options in every column in every grid in the application.
- Common search option on each page.
- Ability to define field-specific filters:
  - Greater than / Less than for numeric fields
  - True / False for Boolean fields
  - Date entry options for date fields
- Ability to define multiple filters with **AND** and **OR** operators.

---

## Entitlements

| Entitlement | Asset Based | Dependent On | Comments |
|---|---|---|---|
| **Add Custom Field Configuration** | No | Add Custom Field entitlement + Add entitlement of the target feature | If a user has the Add Custom Field entitlement and Add Asset entitlement but not Create Asset Transfer entitlement: (i) the user can add custom fields for Add Asset; (ii) the user cannot add custom fields for Asset Transfer. |
| **View Custom Field Configuration** | No | View Custom Field entitlement + View entitlement of the target feature | All custom fields of a feature can be viewed if the user has the View Custom Field entitlement and the view entitlement of the underlying feature (e.g., View Asset, View Asset Transfers). |
| **Edit Custom Field Configuration** | No | Edit Custom Field entitlement + Add entitlement of the target feature | Same as Add, except the user must have the Edit Custom Field Configuration entitlement. |
| **Delete Custom Field Configuration** | No | Delete Custom Field entitlement + Add entitlement of the target feature | Same as Add, except the user must have the Delete Custom Field Configuration entitlement. |
| **Manage Dashboard** | Yes | Entitlement only for Dashboard. Reports are based on specific feature access (e.g., Asset Reports → View Assets; Audit Reports → View Audit). | Users with this access can add, edit, and delete dashboards. Individual charts and reports are based on access to the assets or features corresponding to the report type. |
