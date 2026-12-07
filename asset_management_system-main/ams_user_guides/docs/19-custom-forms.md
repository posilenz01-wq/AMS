# Custom Forms & Custom Fields

**Module:** Custom Forms Management &nbsp;|&nbsp; **Audience:** Admin, Owner

---

## Table of Contents

- [Overview](#overview)
- [Supported Entities](#supported-entities)
- [Navigating to Custom Forms Management](#navigating-to-custom-forms-management)
- [List Masters](#list-masters)
  - [Creating a List Master](#creating-a-list-master)
  - [Adding Options to a List Master](#adding-options-to-a-list-master)
  - [Editing and Deleting](#editing-and-deleting)
- [Building a Custom Form](#building-a-custom-form)
  - [Step 1 — Select an Entity](#step-1-select-an-entity)
  - [Step 2 — Create a Custom Section](#step-2-create-a-custom-section)
  - [Step 3 — Add Custom Fields](#step-3-add-custom-fields)
  - [Step 4 — Reorder Sections and Fields](#step-4-reorder-sections-and-fields)
  - [Deleting Sections and Fields](#deleting-sections-and-fields)
- [Field Types Reference](#field-types-reference)
- [System Field Visibility](#system-field-visibility)
- [How Custom Fields Appear to End Users](#how-custom-fields-appear-to-end-users)
- [Permissions](#permissions)

---

## Overview

Custom Forms let administrators extend the built-in forms of core AMS entities with additional fields — without any code changes. Once configured, the custom fields appear automatically on the create and edit screens of the relevant entity for all users.

Use custom forms to capture organisation-specific data that the standard AMS fields do not cover — for example, an asset's insurance policy number, a disposal reason code, or a location's floor plan reference.

The feature has two layers:

| Layer | What it does |
|---|---|
| **Custom Sections & Fields** | Named groupings of custom input fields added to an entity's form |
| **System Field Visibility** | Show or hide built-in AMS fields per entity (fields the system requires are locked) |

---

## Supported Entities

Custom fields can be added to the following entities:

| Entity | Where the custom fields appear |
|---|---|
| **Asset** | Asset create / edit form |
| **Asset Transfer** | Transfer request create / edit form |
| **Asset Disposal** | Disposal request create / edit form |
| **Asset Category** | Asset category create / edit form |
| **Location** | Location create / edit form |
| **Audit** | Audit request create / edit form |

---

## Navigating to Custom Forms Management

**Path:** Sidebar → **Custom Forms Management** &nbsp;|&nbsp; **URL:** `/custom-forms`

The sidebar group contains two pages:

| Page | URL | Purpose |
|---|---|---|
| **Custom Forms** | `/custom-forms/entity-forms` | Build and manage custom sections and fields per entity; configure system field visibility |
| **List Masters** | `/custom-forms/list-masters` | Create and manage reusable option lists for choice-type fields |

> **Important:** Both pages require the **`view_custom_form_scr`** permission. If you do not see "Custom Forms Management" in the sidebar, contact your system administrator.

---

## List Masters

A **List Master** is a reusable named list of options (e.g. "Condition Grades", "Department Codes") that can be shared across multiple choice fields on any entity. Create your lists here before building fields that reference them.

### Creating a List Master

**Path:** Sidebar → Custom Forms Management → **List Masters** &nbsp;|&nbsp; **URL:** `/custom-forms/list-masters`

The page lists existing list masters. Click the add button (permission to add custom forms is required) and fill in the dialog:

| Field | Required | Description |
|---|---|---|
| Name | **Yes** | Unique name for the list (e.g. "Asset Grade") — hint: "Enter a unique name for this list master" |
| Description | No | Optional notes about the list's purpose |

Click the save button. The list appears in the table with zero options.

---

### Adding Options to a List Master

**Path:** List Masters → open a list master's options &nbsp;|&nbsp; **URL:** `/custom-forms/list-masters/:id/options`

Add an option with the **Create New Option** dialog (**Create Option** / **Update Option** to save):

| Field | Required | Description |
|---|---|---|
| Label | **Yes** | The option text displayed to users (e.g. "Grade A"). **Must be unique within the list master** — a duplicate label is rejected |
| Order | No | Display order (lower numbers appear first) |

Each option row also offers a **view** (details dialog), **edit** and **delete** action. To change the order of existing options click **Reorder Options**: each row shows an *Order* chip and **up / down** buttons; click save to keep the new order or cancel to discard it.

> **Tip:** Keep option labels concise. They are shown as dropdown choices or radio/checkbox labels on the end-user form.

---

### Editing and Deleting

- **Edit** a list master or option from its row's edit action.
- **Delete a list master** asks for confirmation ("This action cannot be undone. A list master that is used by a custom field cannot be deleted."). A list master that is **used by a custom field cannot be deleted** — the system refuses with a message naming the fields that use it (e.g. "Priority (Asset)"); remove or re-point those fields first.
- **Delete an individual option** from the options table using the delete action on that row (confirmation "Delete Option").

---

## Building a Custom Form

All custom form configuration is done from the **Custom Forms** page (titled *Custom Forms Administration*).

### Step 1 — Select an Entity

**Path:** Sidebar → Custom Forms Management → **Custom Forms** &nbsp;|&nbsp; **URL:** `/custom-forms/entity-forms`

The **Forms Overview** table lists the entities (columns **Screen**, **Custom Sections**, **Custom Fields**, **Action**). You only see entities that are enabled for custom forms in your organisation **and** that you have permission to view (for example you will not see *Asset Disposal* without view access to disposals). Use the row's action to open the form for that entity; the page then shows *<Entity> Custom Form* with two collapsible cards, **Standard Fields** and **Custom Fields**. Until you pick one, the page shows "Select a Screen".

---

### Step 2 — Create a Custom Section

A **Custom Section** is a named grouping of fields that appears as a panel on the entity's form. Every custom field must belong to a section.

In the **Custom Fields** card, click **Add Section** and fill the dialog:

| Field | Required | Description |
|---|---|---|
| Section Name | **Yes** | Section heading shown on the form (max 128 characters) |
| Display Order | No | Position among sections |

Save it. The section appears in the Custom Fields table (columns **Category**, **Name**, **Type**, **Actions**) as a section row; its fields are listed beneath it. Section row actions: **Add Field**, **Reorder Fields**, **Edit Section**, **Delete Section**.

> **Tip:** Group related fields into the same section to keep the end-user form readable.

---

### Step 3 — Add Custom Fields

On a section row click **Add Field**. The **Create New Field** dialog opens (**Create Field** to save; **Edit Field** / **Update Field** when editing).

#### Basic Settings

| Field | Required | Description |
|---|---|---|
| Field Label | **Yes** | Field label shown to the user (max 255 characters) |
| Field Type | **Yes** | Input type — see [Field Types Reference](#field-types-reference). **Cannot be changed after the field is created** |
| Hint Text | No | Helper text displayed with the field (max 500 characters) |
| Display Order | No | Controls the display order within the section |
| Required Field | No | If on, users must fill the field before submitting. **Not available for Multiple Choices fields** (not supported in bulk uploads). **Cannot be turned on, or added as mandatory, once the entity already has records** in your organisation — otherwise existing records would become invalid. Decide this before data exists |

#### Settings for Choice Fields

Fields of type **Choices** or **Multiple Choices** require two additional settings:

| Field | Required | Description |
|---|---|---|
| List Master | **Yes** | The option list to use — must be created in [List Masters](#list-masters) first |
| Render Type | **Yes** | How the options are displayed — see the table below |

| Render Type | Field Type | Description |
|---|---|---|
| Single Select | Choices | A dropdown; user picks one option |
| Radio Buttons | Choices | Radio buttons; user picks one option |
| Multi Select | Multiple Choices | A dropdown; user picks multiple options |
| Checkboxes | Multiple Choices | Checkboxes; user picks multiple options |

Once the entity has records, **Render Type and List Master can no longer be changed** (nor can Field Type or the field's identifier).

#### Validation Rules

An expandable **Validation Rules** section lists the rules available for the chosen type. Each rule is a switch; turning it on reveals its value box (or a nested switch/date), and turning it off removes the rule. Fields of type Email, Choices and Multiple Choices have no configurable rules (email format is always enforced).

| Field Type | Available Validation Rules |
|---|---|
| Textbox | Min length, max length, regex, allow whitespace only (default off), trim (default on) |
| Multiline Text | Min length, max length, regex, allow whitespace only (default off), trim (default on) |
| Numeric (Integer) | Min value, max value, allow negative (default on), allow zero (default on) |
| Decimal | Min value, max value, max digits, decimal places |
| Date | Allow future date, allow past date (both default on), default to today, min date, max date, max days from today |
| Email | Standard email format — always enforced automatically |
| Choices / Multiple Choices | None |

A field row also has a **View Field** action (read-only *Field Details* dialog showing label, type, whether it is required and its validation rules), **Edit Field** and **Delete Field**.

---

### Step 4 — Reorder Sections and Fields

- **Reorder Sections:** click **Reorder** in the Custom Fields card (enabled when two or more sections exist). In the *Reorder Sections* dialog move each section **up** or **down**, then **Save Order**.
- **Reorder Fields:** click **Reorder Fields** on a section row (needs at least two fields). In the *Reorder Fields* dialog use **up / down**, then **Save Order**.

The order set here is the order they appear on the end-user form. Reordering requires the custom-form reorder permission.

---

### Deleting Sections and Fields

- **Delete a field:** click **Delete Field**; confirm "Are you sure you want to delete this field? This action cannot be undone." The field definition is removed, remaining fields close the order gap, and **any workflow conditions that reference this custom field are deleted automatically** — check [Workflow Management](11-workflow-management.md) first. Values already stored on records are not purged.
- **Delete a section:** click **Delete Section**. A section that still contains fields **cannot be deleted** ("Cannot delete. Please delete the related fields first or move them to another section."), so delete its fields first.

> **Important:** Deleting a field or section is permanent. Review usage carefully before deleting, as historical records may contain data for the deleted field.

---

## Field Types Reference

| Field Type | Input shown to user | Notes |
|---|---|---|
| **Textbox** | Single-line text input | Supports min/max length and regex validation |
| **Multiline Text** | Multi-line text area | Supports min/max length and regex validation |
| **Numeric (Integer)** | Number input (whole numbers only) | Supports min/max value, allow negative / zero |
| **Decimal** | Number input with decimal places | Supports min/max value, max digits and decimal places |
| **Choices** | Single-value selector | Requires a List Master; rendered as dropdown or radio buttons |
| **Multiple Choices** | Multi-value selector | Requires a List Master; rendered as multi-select dropdown or checkboxes; cannot be mandatory |
| **Date** | Date picker | Supports min/max date, past/future restrictions, default to today |
| **Email** | Text input | Automatically validates email format |

---

## System Field Visibility

In addition to custom fields, you can control which **built-in AMS fields** are shown on an entity's form.

**Path:** Custom Forms → select entity → **Standard Fields** card (collapsible)

The card lists every built-in field of the entity as a **checkbox**:

| State | Effect |
|---|---|
| **Checked** | The field is shown on the form |
| **Unchecked** | The field is hidden from the form |
| **Greyed-out and checked** | The field is mandatory in the system; it cannot be hidden |

Your changes are **not applied immediately**: they are held until you click **Save** (success message "Field visibility updated successfully"); **Cancel** discards them. Both buttons are disabled until something has changed. Hidden fields disappear from the entity's create/edit forms for all users, so hide only fields your organisation never uses.

---

## How Custom Fields Appear to End Users

When an end user opens a **create** or **edit** form for a configured entity (e.g. Create Asset), the custom sections and fields are rendered automatically with the standard form.

- Each custom section appears as a labelled group, in the configured order.
- Fields within each section appear in the configured order, with their hint text.
- Required custom fields are marked as mandatory and must be filled before the form can be submitted.
- Choice fields display as the configured render type (dropdown, radio buttons, multi-select, or checkboxes).
- Values are checked against the field's validation rules (length, range, regex, date limits, etc.).
- Values entered in custom fields are saved alongside the entity record and visible when viewing or editing the record later.

> **Note:** Custom field values are stored separately from the core entity fields. They can be shown as columns in grids and reports (see [Grid & Table Customization](19-grid-customization.md#custom-fields-as-columns)).

---

## Permissions

| Permission | What it controls |
|---|---|
| `view_custom_form_scr` | Access to all Custom Forms Management pages (Custom Forms and List Masters) |
| Add / edit custom form (role permission) | Enables **Add Section**, **Add Field**, edit/delete actions and the Standard Fields **Save/Cancel** buttons |
| Custom-form reorder permission | Enables reordering of sections, fields and list-master options |

Users without `view_custom_form_scr` do not see the "Custom Forms Management" sidebar group. The Forms Overview additionally only lists entities the user can view.

End users do not need any special permission to fill in custom fields; the fields appear automatically on the entity's create/edit form based on their existing access to that entity.

---

**Related:** [Master Data Configuration](02-master-data-configuration.md) · [Asset Management](03-asset-management.md) · [User & Role Management](14-user-role-management.md) · [Asset Tag Printing](18-asset-tag-printing.md) · [Workflow Management](11-workflow-management.md)
