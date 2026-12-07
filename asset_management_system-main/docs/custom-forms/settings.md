# Custom Forms Settings Documentation

This document covers the four main settings areas of the Custom Forms module: Custom Forms (sections & fields), Custom Fields, List Master, and System Fields Settings.

---

## 1. Custom Forms (Sections & Fields)

### Overview

Custom Forms are organized into **Sections**, each containing **Custom Fields**. Sections group related fields for a specific entity type (e.g., Asset, Asset Transfer).

### Accessing Custom Forms

Navigate to **Custom Forms → Custom Forms Menu** (`/custom-forms/menu`).

The left panel lists all entity types that have at least one custom section configured. Selecting an entity shows its sections in the right panel.

### Managing Sections

#### Create a Section

1. Select an entity from the left panel.
2. Click **Add Section**.
3. Enter a **Section Name** (required) and **Display Order**.
4. Click **Create Section**.

> Sections are scoped to a single entity type (content type). The `content_type` is set automatically from the selected entity.

#### Edit a Section

Click the **Edit** (pencil) icon on a section row. You can update the name and display order.

#### Delete a Section

Click the **Delete** (trash) icon. Deleting a section **cascades** — all custom fields within it are also deleted.

> Deletion is permanent and cannot be undone.

#### Reorder Sections

Click **Reorder Sections** (available when 2+ sections exist). Use the ↑ / ↓ buttons to rearrange, then click **Save Order**.

### Managing Fields within a Section

Click the **View** (eye) icon on a section row to navigate to `/custom-forms/sections/{sectionId}/fields`.

See [Section 2: Custom Fields](#2-custom-fields) for full field management details.

### API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/custom-forms/sections/` | List sections (filter by `content_type`) |
| `POST` | `/api/v1/custom-forms/sections/` | Create section |
| `PATCH` | `/api/v1/custom-forms/sections/{id}/` | Update section |
| `DELETE` | `/api/v1/custom-forms/sections/{id}/` | Delete section (cascades to fields) |
| `POST` | `/api/v1/custom-forms/sections/reorder/` | Bulk reorder sections |

**Query Parameters for GET:**
- `content_type` — filter by entity type string (e.g., `assets.asset`)
- `page`, `limit` — pagination

**Reorder Request Body:**
```json
{ "order": ["uuid-1", "uuid-2", "uuid-3"] }
```

---

## 2. Custom Fields

### Overview

Custom Fields are individual data inputs attached to a section. Each field has a type, validation rules, and display configuration.

### Accessing Custom Fields

Navigate to **Custom Forms → Custom Forms Menu**, select an entity, then click the **View** icon on a section. This opens `/custom-forms/sections/{sectionId}/fields`.

### Field Properties

| Property | Description | Editable After Creation |
|----------|-------------|------------------------|
| **Label** | Display name shown to users | Yes |
| **Slug** | Machine identifier (e.g., `purchase_order`) | No |
| **Field Type** | Data type (see below) | No |
| **Hint Text** | Helper text shown below the field | Yes |
| **Required** | Whether the field must be filled | Restricted* |
| **Display Order** | Position within the section | Yes |
| **Validation Rules** | Type-specific constraints | No* |
| **Render Type** | How choice fields are displayed | No* |
| **List Master** | Options source for choice fields | No* |

> *Fields marked with asterisks become immutable once the target entity has existing records.

### Supported Field Types

| Field Type | Enum Value | Description |
|------------|------------|-------------|
| Textbox | `textbox` | Single-line text |
| Multiline Text | `multiline_text` | Multi-line text area |
| Numeric | `numeric` | Integer number |
| Decimal | `decimal` | Decimal number |
| Email | `email` | Email address with format validation |
| Date | `date` | Date picker |
| Choices | `choices` | Single selection from a List Master |
| Multi-Choices | `multi_choices` | Multiple selections from a List Master |

### Validation Rules by Field Type

**Text fields** (`textbox`, `multiline_text`, `email`):
```json
{ "max_length": 255 }
```

**Numeric fields** (`numeric`, `decimal`):
```json
{ "min_value": "0", "max_value": "1000", "decimal_places": 2 }
```

**Date fields** (`date`):
```json
{ "allow_future_date": true, "allow_past_date": true, "default_to_today": false }
```
At least one of `allow_future_date` or `allow_past_date` must be `true`.

**Choice fields** (`choices`, `multi_choices`): No validation rules — controlled by the linked List Master options.

### Render Types for Choice Fields

| Render Type | Valid For | UI Component |
|-------------|-----------|--------------|
| `single_select` | `choices` | Dropdown |
| `radio_button` | `choices` | Radio button group |
| `multi_select` | `multi_choices` | Multi-select dropdown |
| `checkboxes` | `multi_choices` | Checkbox group |

### Creating a Custom Field

1. Click **Add Field**.
2. Fill in **Field Label** and **Field Slug** (slug is auto-suggested; cannot be changed later).
3. Select **Field Type**.
4. For choice fields, also select **Render Type** and **List Master**.
5. Optionally add **Hint Text**, set **Display Order**, and toggle **Required Field**.
6. Expand **Validation Rules** to configure type-specific constraints.
7. Click **Create Field**.

### Editing a Custom Field

Click the **Edit** icon. The slug and field type are read-only. Other properties can be updated, subject to immutability rules.

### Reordering Fields

Click **Reorder Fields** (available when 2+ fields exist). Use ↑ / ↓ buttons, then **Save Order**.

### Immutability Rules

Once the target entity has existing records:
- `slug`, `field_type`, `validation_rules` — permanently immutable
- `render_type`, `list_master` (choice fields only) — immutable
- `is_mandatory` — cannot be changed from optional to required

### API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/custom-forms/custom-fields/?section={id}` | List fields in a section |
| `POST` | `/api/v1/custom-forms/custom-fields/` | Create field |
| `PATCH` | `/api/v1/custom-forms/custom-fields/{id}/` | Update field |
| `DELETE` | `/api/v1/custom-forms/custom-fields/{id}/` | Delete field |
| `POST` | `/api/v1/custom-forms/custom-fields/reorder/` | Reorder fields |
| `GET` | `/api/v1/custom-forms/field-types/` | List available field types |
| `GET` | `/api/v1/custom-forms/field-types/{type}/validation-rules/` | Get validation schema for a type |

**Create Field Request Body:**
```json
{
  "section": "section-uuid",
  "content_type": "assets.asset",
  "slug": "purchase_order",
  "field_type": "textbox",
  "label": "Purchase Order Number",
  "hint_text": "Enter the PO reference",
  "is_mandatory": true,
  "order": 0,
  "validation_rules": { "max_length": 50 }
}
```

**Create Choice Field Request Body:**
```json
{
  "section": "section-uuid",
  "content_type": "assets.asset",
  "slug": "condition_rating",
  "field_type": "choices",
  "label": "Condition Rating",
  "render_type": "single_select",
  "list_master": "list-master-uuid",
  "is_mandatory": false,
  "order": 1,
  "validation_rules": {}
}
```

---

## 3. List Master

### Overview

List Masters are reusable named option lists used by `choices` and `multi_choices` field types. They are company-scoped and can be shared across multiple custom fields.

### Accessing List Masters

Navigate to **Custom Forms → List Masters** (`/custom-forms/list-masters`).

### Managing List Masters

#### Create a List Master

1. Click **Add List Master**.
2. Enter a **Name** (must be unique within the company) and optional **Description**.
3. Click **Create List Master**.

#### Edit a List Master

Click the **Edit** icon to update the name or description.

#### Delete a List Master

Click the **Delete** icon. Deletion is **blocked** if the List Master is referenced by any custom field definition.

> Error: `"This List Master is in use by one or more custom field definitions and cannot be deleted."`

#### View Options

Click the **View** icon to navigate to `/custom-forms/list-masters/{id}/options` and manage the options for that list.

### Managing List Master Options

Navigate to a List Master's options page to add, edit, delete, and reorder its options.

#### Create an Option

1. Click **Add Option**.
2. Enter a **Label** (the display text, e.g., "High Priority") and **Order**.
3. Click **Create Option**.

#### Edit an Option

Click the **Edit** icon to update the label or order.

#### Delete an Option

Click the **Delete** icon. Deletion is **blocked** if the option's UUID is referenced in any existing entity record's `custom_fields` data.

> Error: `"This option is in use and cannot be deleted."`

#### Reorder Options

Click **Reorder Options** (available when 2+ options exist). Use ↑ / ↓ buttons, then **Save Order**.

### API Reference

**List Masters:**

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/custom-forms/list-masters/` | List all (supports `search`, `page`, `limit`) |
| `POST` | `/api/v1/custom-forms/list-masters/` | Create |
| `GET` | `/api/v1/custom-forms/list-masters/{id}/` | Get by ID (includes options) |
| `PATCH` | `/api/v1/custom-forms/list-masters/{id}/` | Update |
| `DELETE` | `/api/v1/custom-forms/list-masters/{id}/` | Delete (protected if in use) |

**List Master Options:**

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/custom-forms/list-masters/{id}/options/` | Get all options for a list |
| `POST` | `/api/v1/custom-forms/list-master-options/` | Create option |
| `PATCH` | `/api/v1/custom-forms/list-master-options/{id}/` | Update option |
| `DELETE` | `/api/v1/custom-forms/list-master-options/{id}/` | Delete option (protected if in use) |
| `POST` | `/api/v1/custom-forms/list-master-options/reorder/` | Reorder options |

**Create List Master Request Body:**
```json
{ "name": "Asset Conditions", "description": "Possible physical conditions" }
```

**Create Option Request Body:**
```json
{ "list_master": "list-master-uuid", "label": "Excellent", "order": 1 }
```

**Reorder Options Request Body:**
```json
{ "order": ["option-uuid-1", "option-uuid-2", "option-uuid-3"] }
```

---

## 4. System Fields Settings

### Overview

System Fields are the built-in fields that are part of the core entity structure (e.g., Asset Name, Tag ID on the Asset form). The System Fields Settings page lets administrators control their **visibility** and view their **requirement status** per entity type.

### Accessing System Fields Settings

Navigate to **Custom Forms → System Fields Settings** (`/custom-forms/system-fields`).

### Using System Fields Settings

1. **Select an Entity** from the dropdown (e.g., Asset, Asset Transfer).
2. The table shows all system fields for that entity with their current visibility and requirement status.

### Field Properties

| Column | Description |
|--------|-------------|
| **Field Name** | Human-readable label (derived from slug) |
| **Field Slug** | Machine identifier (e.g., `asset_name`, `tag_id`) |
| **Visibility** | Toggle to show/hide the field in forms |
| **Requirement** | Chip showing Required or Optional (read-only in UI) |

### Toggling Visibility

Use the **Visible/Hidden** toggle switch to control whether a field appears in the entity's form.

> **Constraint:** Mandatory fields cannot be hidden. If a field is marked Required, the toggle is disabled. To hide it, the backend must first change its `is_mandatory` to `false`.

### Requirement Status

The `is_mandatory` flag is enforced by the backend and is displayed as a read-only chip in the UI. It cannot be changed through this settings page.

### API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/custom-forms/system-fields/?content_type={id}` | List system fields for an entity |
| `PATCH` | `/api/v1/custom-forms/system-fields/{slug}/` | Update visibility/mandatory flags |

**Query Parameters for GET:**
- `content_type` — content type ID (integer) of the entity

**Update Request Body:**
```json
{ "is_hidden": true }
```

**Update with content_type query param:**
```
PATCH /api/v1/custom-forms/system-fields/asset_name/?content_type=5
```

**Response:**
```json
{
  "slug": "asset_name",
  "content_type": "assets.asset",
  "is_hidden": true,
  "is_mandatory": true,
  "created_at": "2024-01-15T10:30:00Z"
}
```

### RTK Query Hooks (Frontend)

```typescript
// Get system fields for an entity
const { data: systemFields } = useGetSystemFieldsQuery({ content_type: contentTypeId });

// Update a system field
const [updateSystemField] = useUpdateSystemFieldMutation();
await updateSystemField({
  slug: 'asset_name',
  content_type_id: contentTypeId,
  field: { is_hidden: true },
}).unwrap();
```

---

## Frontend Component Reference

| Component | Route | Purpose |
|-----------|-------|---------|
| `CustomFormBuilder` | `/custom-forms/entity-forms` | Entry point — select entity type to configure |
| `CustomFormMenu` | `/custom-forms/menu` | Manage sections per entity |
| `CustomFieldsManager` | `/custom-forms/sections/:id/fields` | Manage fields within a section |
| `ListMasters` | `/custom-forms/list-masters` | Manage option lists |
| `ListMasterOptions` | `/custom-forms/list-masters/:id/options` | Manage options within a list |
| `SystemFieldsSettings` | `/custom-forms/system-fields` | Configure system field visibility |
