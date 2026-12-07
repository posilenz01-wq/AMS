# Custom Forms — Form Customization Developer Guide

**App**: `apps.custom_forms`  
**Registered at**: `api/v1/custom-forms/`  
**Scope**: Per-tenant custom fields for configurable screens

---

## 1. Overview

The Custom Forms app allows tenants (companies) to extend up to four screens with custom sections and fields, without modifying the target models' schemas. Field values are stored as a JSON dictionary on each target record via `CustomFieldModelMixin`.

**Target screens**:
| Screen | Target Model |
|---|---|
| Add / Edit Asset | `assets.Asset` |
| Asset Transfer | `assets.AssetTransferRequest` |
| Asset Disposal | `assets.AssetDisposalRequest` |
| Asset Audit | `audits.AuditRequest` |

---

## 2. Quick Reference

### Common Tasks

| Task | See Section |
|---|---|
| Apply mixins to a target model | §13 |
| Validate incoming custom_fields payload | §7.1, §10.2 |
| Expand custom_fields for API response | §7.1, §10.1 |
| Get form schema for frontend | §10.3 |
| Understand validation rules | §3.4.2, §7.2 |
| API endpoint reference | §5 |
| Immutability rules | §6.2, enums.py |
| Signal hooks (deletion protection) | §8 |

### Key Files

| File | Purpose |
|---|---|
| `models.py` | Core models (ListMaster, CustomSection, CustomFieldDefinition, SystemFieldVisibility) |
| `mixins.py` | CustomFieldModelMixin (adds custom_fields JSONField), CustomFieldSchemaMixin (form schema) |
| `services/cf_payload.py` | validate_custom_fields_payload(), expand_custom_fields_for_read() |
| `services/validation.py` | Business logic validation (immutability, mandatory checks) |
| `enums.py` | Immutability constants, validation rules schema |
| `signals.py` | post_delete (field deletion), pre_delete (option deletion protection) |
| `serializers.py` | DRF serializers with validation |
| `views.py` | ViewSets and APIViews |
| `urls.py` | URL routing |

### Critical Constants

```python
# From enums.py
IMMUTABLE_ALWAYS = {"field_type", "validation_rules", "slug"}
IMMUTABLE_BY_TYPE = {
    CFFieldType.CHOICES: {"render_type", "list_master"},
    CFFieldType.MULTI_CHOICES: {"render_type", "list_master"},
}
VALIDATION_RULES_ALLOWED_KEYS = {
    CFFieldType.TEXTBOX: {"min_length", "max_length", "regex", "allow_whitespace_only", "trim"},
    CFFieldType.NUMERIC: {"min_value", "max_value", "allow_negative", "allow_zero"},
    # ... see §3.4.2 for full list
}
```

---

## 3. Architecture At a Glance

```
ContentType (Django built-in)
      │
      ├── CustomSection (name, order, company)
      │         └── CustomFieldDefinition (slug, field_type, label, is_mandatory, ...)
      │
      └── SystemFieldVisibility (slug, is_hidden, is_mandatory)

ListMaster (company-scoped named lists)
      └── ListMasterOption (label, order)

CustomFieldModelMixin (abstract Django model)  ← applied to target models
  └── custom_fields = JSONField               ← {"<slug>": <raw_value>}  ⚠ SLUG not UUID

CustomFieldSchemaMixin (plain Python class)    ← applied alongside mixin
  ├── SYSTEM_FIELD_DEFINITIONS = [...]        ← declare native fields per model
  └── get_form_schema()                       ← builds combined add/edit schema

Services
  ├── cf_payload.py
  │     ├── get_definitions_map(content_type) → {slug: CustomFieldDefinition}
  │     ├── validate_custom_fields_payload()  → validates & cleans input
  │     └── expand_custom_fields_for_read()   → enriches for API response
  └── validation.py
        ├── validate_mandatory_change()
        ├── validate_field_immutability()
        └── validate_rules_schema()
```

---

## 4. Models

All models use UUID primary keys, a `company` FK, and `CompanyManager` as the
default manager.

**Deletion strategy by model:**
- `ListMaster` — soft-deleted via `is_deleted` (managed by `CompanyManager`).
- `ListMasterOption` — **hard-deleted**. A `pre_delete` signal blocks deletion if the option UUID is still referenced in any target model's `custom_fields` JSONField.
- `CustomSection` / `CustomFieldDefinition` — **hard-deleted**. Post-delete signals handle side-effect notifications (charts, workflows).

### 4.1 `ListMaster`
Tenant-scoped reusable option lists for `choices`-type fields.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | auto |
| `company` | FK → Company | CASCADE |
| `name` | CharField(255) | unique per company |
| `description` | TextField | optional |
| `is_deleted` | BooleanField | default False; handled by `CompanyManager` |
| `created_by` / `updated_by` | FK → User | SET_NULL, nullable |
| `created_at` / `updated_at` | DateTimeField | auto |

**Constraint**: `unique_list_master_name_per_company` on `(company, name)`.

### 4.2 `ListMasterOption`
Individual selectable options within a `ListMaster`. **Hard-deleted** — no soft delete.
Deletion is blocked by the `pre_delete` signal while the option UUID remains in any
target model's `custom_field_data` JSON.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | auto |
| `company` | FK → Company | CASCADE |
| `list_master` | FK → ListMaster | CASCADE; `related_name="options"` |
| `label` | CharField(255) | |
| `order` | PositiveIntegerField | default 0 |
| `created_at` / `updated_at` | DateTimeField | auto |

### 4.3 `CustomSection`
Named container grouping custom fields for a specific model type. **Hard-deleted.**

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | auto |
| `company` | FK → Company | CASCADE |
| `content_type` | FK → ContentType | CASCADE; identifies target model |
| `name` | CharField(128) | unique per company+content_type |
| `order` | PositiveIntegerField | default 0 |
| `created_by` / `updated_by` | FK → User | SET_NULL, nullable |
| `created_at` / `updated_at` | DateTimeField | auto |

**Constraint**: `unique_section_name_per_company_content_type` on `(company, content_type, name)`.

### 4.4 `CustomFieldDefinition`
A single configurable field attached to a section. **Hard-deleted.**

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | auto |
| `company` | FK → Company | CASCADE |
| `section` | FK → CustomSection | CASCADE; `related_name="fields"` |
| `content_type` | FK → ContentType | CASCADE; denormalised replica of `section.content_type`; set automatically by `clean()` |
| `slug` | SlugField(100) | unique machine name per `(company, content_type)`; immutable once set |
| `field_type` | CharField | `CFFieldType` choices; immutable once records exist |
| `label` | CharField(255) | |
| `hint_text` | CharField(500) | optional |
| `is_hidden` | BooleanField | default False |
| `is_mandatory` | BooleanField | default False |
| `order` | PositiveIntegerField | default 0 |
| `default_value` | **JSONField** | nullable; type-aware default (see §3.4.1) |
| `validation_rules` | **JSONField** | immutable once records exist; schema per field_type (see §3.4.2) |
| `render_type` | CharField | `RenderType` choices; required when `field_type=choices` or `multi_choices`; immutable once records exist |
| `list_master` | FK → ListMaster | PROTECT; required when `field_type=choices` or `multi_choices`; immutable once records exist |
| `created_at` / `updated_at` | DateTimeField | auto |

**Constraint**: `unique_field_slug_per_company_content_type` on `(company, content_type, slug)`.

**`clean()` behaviour**: Automatically populates `content_type` from `section.content_type` and
rejects any mismatch. `save()` calls `full_clean()` so this check always runs.

#### 4.4.1 `default_value` encoding
`default_value` is a JSON field so that the native type is preserved:

| `field_type` | Example value |
|---|---|
| `textbox` / `multiline_text` / `email` | `"some text"` |
| `numeric` | `42` or `3.14` |
| `date` | `"2026-01-15"` |
| `choices` (single_select / radio_button) | `"<ListMasterOption UUID>"` |
| `choices` (multi_select / checkboxes) | `["<UUID>", "<UUID>"]` |
| `multi_choices` (multi_select / checkboxes) | `["<UUID>", "<UUID>"]` |

#### 4.4.2 `validation_rules` schema
The allowed keys depend on `field_type`. Keys outside the allowed set are rejected at save time.

**Defined in**: `apps.custom_forms.enums.VALIDATION_RULES_ALLOWED_KEYS`

| `field_type` | Allowed keys | Type | Notes |
|---|---|---|---|
| `textbox` / `multiline_text` / `email` | `min_length`, `max_length`, `regex`, `allow_whitespace_only`, `trim` | int, int, string, bool, bool | Positive integers for lengths |
| `numeric` | `min_value`, `max_value`, `allow_negative`, `allow_zero` | string, string, bool, bool | Values as decimal strings; `min < max` if both set |
| `decimal` | `min_value`, `max_value`, `max_digits`, `decimal_places` | string, string, int, int | Values as decimal strings; `min < max` if both set |
| `date` | `allow_future_date`, `allow_past_date`, `default_to_today`, `min_date`, `max_date`, `max_days_from_today` | bool, bool, bool, string, string, int | At least one of future/past must be `true` |
| `choices` | `allow_custom_value` | bool | Allow user-entered values beyond list options |
| `multi_choices` | `min_selections`, `max_selections`, `allow_custom_value` | int, int, bool | Constraints on selection count |

Example payloads:
```jsonc
// textbox with regex
{ "min_length": 3, "max_length": 255, "regex": "^[A-Z]", "trim": true }

// numeric (integer)
{ "min_value": "0", "max_value": "1000", "allow_negative": false, "allow_zero": true }

// decimal
{ "min_value": "0", "max_value": "9999.99", "max_digits": 6, "decimal_places": 2 }

// date
{ "allow_future_date": true, "allow_past_date": true, "default_to_today": false, "max_days_from_today": 365 }

// multi_choices
{ "min_selections": 1, "max_selections": 5, "allow_custom_value": false }
```

#### `CFFieldType` enum
| Value | Label |
|---|---|
| `textbox` | Textbox |
| `multiline_text` | Multiline Text |
| `numeric` | Numeric (Integer) |
| `decimal` | Decimal |
| `choices` | Choices (single-value) |
| `multi_choices` | Multiple Choices (multi-value) |
| `date` | Date |
| `email` | Email |

#### `RenderType` enum
Render type must be compatible with the field type:

| Value | Label | Valid for |
|---|---|---|
| `single_select` | Single Select Dropdown | `choices` |
| `radio_button` | Radio Button | `choices` |
| `multi_select` | Multi Select Dropdown | `multi_choices` |
| `checkboxes` | Checkboxes | `multi_choices` |

Passing a render type incompatible with the field type returns HTTP 400.

### 4.5 `SystemFieldVisibility`
Controls visibility and mandatory state of built-in (non-custom) fields on a target screen.
This table is the **canonical single source of truth** consumed by the backend serializer,
frontend form renderer, and any tooling that needs to know field behaviour per tenant.

**API access**: read (`GET`) and partial-update (`PATCH`) only. Create, PUT, and DELETE are
not permitted via the API — records are seeded programmatically.

Only `is_hidden` and `is_mandatory` are writable; all other fields are read-only.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | auto |
| `company` | FK → Company | CASCADE |
| `content_type` | FK → ContentType | CASCADE |
| `slug` | CharField(100) | machine name of the system field, e.g. `"reason"` |
| `is_hidden` | BooleanField | default False; hides the field from the form — **writable** |
| `is_mandatory` | BooleanField | default False; marks the field as required on the form — **writable** |
| `created_at` | DateTimeField | auto |

**Constraint**: `unique_system_field_visibility` on `(company, content_type, slug)`.

---

## 5. Abstract Mixins

Two mixins live in `apps.custom_forms.mixins`. Apply both to target models:

```python
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin

class Asset(CustomFieldSchemaMixin, CustomFieldModelMixin, models.Model):
    SYSTEM_FIELD_DEFINITIONS = [
        {"slug": "asset_name", "label": "Asset Name",
         "hint_text": "Asset Name used in AMS", "section": "default", "section_order": 0},
    ]
    ...
```

### 5.1 `CustomFieldModelMixin`

An abstract Django model mixin. Adds:

| Member | Type | Notes |
|---|---|---|
| `custom_fields` | JSONField | stores custom field values keyed by `CustomFieldDefinition` UUID |
| `CUSTOM_FIELD_ENABLED` | class bool | default `True`; set `False` on models that should not accept custom fields |
| `get_system_field_visibility()` | classmethod | returns system field config from DB |
| `get_cf_wf_field_mappings()` | classmethod | workflow field mappings (delegates to `ModelFieldMapper`) |
| `get_cf_wf_nested_field_mappings()` | classmethod | override in concrete model for nested workflow mappings |
| `get_cf_wf_field_exclusions()` | classmethod | returns slugs of hidden custom fields (excluded from workflow evaluation) |
| `get_cf_bu_field_mappings()` | classmethod | bulk-upload field mappings (delegates to `BUModelFieldMapper`) |
| `get_cf_bu_nested_field_mappings()` | classmethod | override in concrete model for nested bulk-upload mappings |
| `get_cf_bu_field_exclusions()` | classmethod | returns slugs of hidden custom fields (excluded from bulk-upload) |

#### `custom_fields` JSON structure
```json
{
  "<field_slug>": <raw_value>
}
```

**IMPORTANT**: Keys are the human-readable `slug` of each `CustomFieldDefinition` (e.g. `"purchase_year"`), **NOT** the UUID primary key. Slugs are:
- Stable and unique per company+content_type
- Used directly as JSONField key paths in ORM filters (`custom_fields__purchase_year`)
- Immutable once set

| `field_type` | Raw value type | Example |
|---|---|---|
| `textbox` / `multiline_text` / `email` | `"string"` | `"purchase_year": "2024"` |
| `numeric` | `int` | `"quantity": 123` |
| `decimal` | `float` | `"price": 123.45` |
| `date` | `"YYYY-MM-DD"` | `"purchase_date": "2024-01-15"` |
| `choices` (single_select / radio_button) | `"<ListMasterOption UUID>"` | `"category": "<uuid>"` |
| `multi_choices` (multi_select / checkboxes) | `["<UUID>", "<UUID>"]` | `"tags": ["<uuid1>", "<uuid2>"]` |

Choice option references remain UUID strings so renamed options do not corrupt stored data.

Keys absent from the dict are treated as "not provided" — **not** as null.

#### `get_system_field_visibility()` classmethod

Returns a dict of system field overrides for the calling model class. Company context
is injected automatically via `CompanyManager`; no `company_id` parameter is needed.

```python
visibility = Asset.get_system_field_visibility()
# → {
#     "reason":    {"is_hidden": False, "is_mandatory": True,  "system_defined": True},
#     "condition": {"is_hidden": True,  "is_mandatory": False, "system_defined": True},
#   }
```

Fields **absent** from the result have no explicit tenant override — default behaviour applies
(visible, not mandatory).

### 5.2 `CustomFieldSchemaMixin`

A plain Python mixin (not a Django model). Adds `SYSTEM_FIELD_DEFINITIONS` and `get_form_schema()`.

#### `SYSTEM_FIELD_DEFINITIONS`

Declare native (system) fields on the concrete model so `get_form_schema()` can include them.
Each entry is a dict:

| Key | Required | Notes |
|---|---|---|
| `slug` | yes | machine name; used to look up `SystemFieldVisibility` DB overrides |
| `label` | yes | human-readable label |
| `hint_text` | no | helper text shown below the UI control |
| `section` | no | section name to group the field under (default: `"default"`) |
| `section_order` | no | ordering of that section (default: `0`) |

```python
SYSTEM_FIELD_DEFINITIONS = [
    {"slug": "asset_name",  "label": "Asset Name",
     "hint_text": "Asset Name used in AMS", "section": "default",       "section_order": 0},
    {"slug": "tag_id",      "label": "Tag ID",
     "hint_text": "",                       "section": "default",       "section_order": 0},
    {"slug": "reason",      "label": "Transfer Reason",
     "hint_text": "",                       "section": "extra_details", "section_order": 1},
]
```

#### `get_form_schema()` classmethod

Builds the complete add/edit form schema in **2 DB queries**. Returns:

```jsonc
{
  "system_sections": [
    {
      "name": "default",
      "order": 0,
      "fields": [
        {
          "slug": "asset_name",
          "label": "Asset Name",
          "hint_text": "Asset Name used in AMS",
          "is_hidden": false,        // merged from SystemFieldVisibility (default: false)
          "is_mandatory": true,      // merged from SystemFieldVisibility (default: false)
          "system_defined": true
        }
      ]
    }
  ],
  "custom_sections": [
    {
      "id": "<uuid>",
      "name": "Acquisition Info",
      "order": 0,
      "fields": [
        {
          "id": "<uuid>",
          "slug": "purchase_ref",
          "label": "Purchase Reference",
          "hint_text": "Purchase Info",
          "field_type": "textbox",
          "is_mandatory": false,
          "system_defined": false,
          "order": 0,
          "default_value": null,
          "validation_rules": {"max_length": 100},
          "render_type": null,
          "list_master_id": null,
          "list_options": []          // populated for choices fields: [{id, label}]
        }
      ]
    }
  ]
}
```

**How `system_sections` is built:**
- Static metadata (`slug`, `label`, `hint_text`, grouping) comes from `SYSTEM_FIELD_DEFINITIONS`.
- `is_hidden` / `is_mandatory` are fetched from `SystemFieldVisibility` and merged in.
- Fields with no DB override default to `is_hidden: false`, `is_mandatory: false`.

**How `custom_sections` is built:**
- Sourced from `CustomSection` + `CustomFieldDefinition`. Soft-deleted records are excluded automatically by `CompanyManager`.
- A single prefetch tree (`sections → fields → list_master → options`) avoids N+1 queries.
- `list_options` is populated (as `[{id, label}]`) only for fields that have a `list_master`.

---

## 6. API Endpoints

Base path: `api/v1/custom-forms/`

### 6.1 Custom Sections

**ViewSet**: `CustomSectionViewSet`

| Method | Path | Action |
|---|---|---|
| GET | `sections/` | List sections (filter: `?content_type=app_label.model`) |
| POST | `sections/` | Create section |
| GET | `sections/{id}/` | Retrieve section |
| PATCH | `sections/{id}/` | Partial update |
| DELETE | `sections/{id}/` | Delete section (blocked if has related fields) |
| POST | `sections/reorder/` | Bulk reorder — body: `{"order": ["uuid",...]}` |

**Note**: DELETE returns HTTP 400 if the section has related `CustomFieldDefinition` records. Delete or move fields first.

### 6.2 Custom Field Definitions

**ViewSet**: `CustomFieldDefinitionViewSet`  
**Note**: Fields are NOT nested under sections in the URL (unlike options under list-masters). Filter by `?section=<uuid>` or pass `section` in create payload.

| Method | Path | Action |
|---|---|---|
| GET | `sections/{section_id}/fields/` | List fields (filtered by section) |
| POST | `sections/{section_id}/fields/` | Add field to section |
| GET | `sections/{section_id}/fields/{id}/` | Retrieve field |
| PATCH | `sections/{section_id}/fields/{id}/` | Partial update (PUT not supported) |
| DELETE | `sections/{section_id}/fields/{id}/` | Delete field |

No `PUT` method. All structural updates must use `PATCH`.

### 6.3 System Field Visibility

**ViewSet**: `SystemFieldVisibilityViewSet`  
**Lookup**: By `slug` + `content_type_id` query param (slug alone is not unique)

| Method | Path | Action |
|---|---|---|
| GET | `system-fields/?content_type=<id>` | List all system fields for content type (auto-creates missing records) |
| GET | `system-fields/{slug}/?content_type_id=<id>` | Retrieve by slug |
| PATCH | `system-fields/{slug}/?content_type_id=<id>` | Update `is_hidden` / `is_mandatory` only |

Create (`POST`), full replace (`PUT`), and delete (`DELETE`) are not permitted. Records are seeded automatically.

### 6.4 List Masters

**ViewSet**: `ListMasterViewSet`

| Method | Path | Action |
|---|---|---|
| GET | `list-masters/` | List (filter: `?name=...`) |
| POST | `list-masters/` | Create |
| GET | `list-masters/{id}/` | Retrieve (includes nested options) |
| PATCH | `list-masters/{id}/` | Update |
| DELETE | `list-masters/{id}/` | Delete (blocked if used by a field — HTTP 400) |

### 6.5 List Master Options (nested under list-master)

**ViewSet**: `ListMasterOptionViewSet`

| Method | Path | Action |
|---|---|---|
| GET | `list-masters/{list_master_id}/options/` | List options |
| POST | `list-masters/{list_master_id}/options/` | Add option |
| GET | `list-masters/{list_master_id}/options/{id}/` | Retrieve |
| PATCH | `list-masters/{list_master_id}/options/{id}/` | Update |
| DELETE | `list-masters/{list_master_id}/options/{id}/` | Delete (blocked by pre_delete signal if referenced) |
| POST | `list-masters/{list_master_id}/options/reorder/` | Bulk reorder — body: `{"order": ["uuid",...]}` |

### 6.6 Field Type Utilities

**Views**: `FieldTypesView`, `FieldTypeValidationRulesView`

| Method | Path | Action |
|---|---|---|
| GET | `field-types/` | List available field types as `[{value, label}]` |
| GET | `field-types/{field_type}/validation-rules/` | Get validation rule schema for a field type |

### 6.7 Entity & Menu Views

**Views**: `CustomFormEntityOptionsView`, `CustomFormMenuView`

| Method | Path | Action |
|---|---|---|
| GET | `entity-options/` | List available entities for creating new custom forms (excludes entities that already have forms) |
| GET | `menu/` | List entities with active custom forms (for navigation menu) |

---

## 6. Validation & Business Rules

**Defined in**: `apps.custom_forms.services.validation`, `apps.custom_forms.enums`

### 6.1 Mandatory fields and existing records

**Function**: `validate_mandatory_change(instance, is_mandatory, records_exist)`

- A field may not be added as `is_mandatory=True` if the target model already has records for this tenant.
- A field may not be changed from `is_mandatory=False` to `True` if records exist.
- Returns HTTP 400 with detailed error message.

### 6.2 Immutable properties once records exist

**Function**: `validate_field_immutability(instance, attrs, records_exist)`  
**Defined in**: `apps.custom_forms.enums`

| Always immutable (`IMMUTABLE_ALWAYS`) | Immutable-by-type once records exist (`IMMUTABLE_BY_TYPE`) |
|---|---|
| `field_type` | `choices` → `render_type`, `list_master` |
| `validation_rules` *(entire JSON blob)* | `multi_choices` → `render_type`, `list_master` |
| `slug` | |

**Rationale**:
- `slug` is immutable because it's used as the JSONField key path in ORM filters.
- `validation_rules` is treated as an atomic immutable unit once the target model has records to prevent loosening constraints that existing data may already violate.
- `field_type`, `render_type`, and `list_master` are immutable to preserve data type integrity.

Attempts to change these return HTTP 400.

### 6.3 Field-type required properties
| `field_type` | Required |
|---|---|
| `choices` | `render_type` (`single_select` or `radio_button`) + `list_master` |
| `multi_choices` | `render_type` (`multi_select` or `checkboxes`) + `list_master` |
| `date` | `validation_rules.allow_future_date` or `validation_rules.allow_past_date` must be `true` |
| `numeric` | If both `validation_rules.min_value` and `validation_rules.max_value` are set, `min < max` (integer range) |
| `decimal` | If both `validation_rules.min_value` and `validation_rules.max_value` are set, `min < max`; `validation_rules.decimal_places` must be a positive int when provided |
| `textbox` / `multiline_text` / `email` | `validation_rules.max_length` is optional positive int |

### 6.6 `validation_rules` key guard
Unknown keys inside `validation_rules` for a given `field_type` are rejected at the serializer
level with HTTP 400, keeping the JSON blob schema-safe even though it is stored in a JSONField.

### 6.4 List master deletion protection
`CustomFieldDefinition.list_master` uses `on_delete=PROTECT`. Deleting a `ListMaster` while fields reference it returns HTTP 400.

`ListMasterOption` hard-deletion is blocked by a `pre_delete` signal while the option UUID is referenced in any target model's `custom_field_data` JSONField. Returns HTTP 400.

### 6.5 Reorder action
`POST .../reorder/` accepts `{"ordered_ids": ["uuid1","uuid2",...]}` and assigns each UUID the
`order` value matching its index position (0-based). Executed in a single atomic transaction.

---

## 7. Service Functions

**Location**: `apps.custom_forms.services/`

### 7.1 Payload Validation & Expansion (`cf_payload.py`)

Service functions for validating and expanding custom-field payload data in the `custom_fields` JSONField.

#### `get_definitions_map(content_type)` → `dict[str, CustomFieldDefinition]`

Returns a dict mapping `slug` → `CustomFieldDefinition` for all definitions attached to the given ContentType.

- Uses `CompanyManager` (tenant-scoped automatically)
- Includes `select_related("list_master")` and `prefetch_related("list_master__options")`
- Used by validation and expansion functions

**Example**:
```python
from django.contrib.contenttypes.models import ContentType
from apps.custom_forms.services.cf_payload import get_definitions_map

ct = ContentType.objects.get_for_model(Asset)
defs = get_definitions_map(ct)
# → {"purchase_year": <CustomFieldDefinition>, "category": <CustomFieldDefinition>}
```

#### `validate_custom_fields_payload(model_cls, data, *, enforce_mandatory=False, reject_hidden=True)` → `dict`

Validates a raw `custom_fields` dict from the request against tenant-scoped `CustomFieldDefinition` records.

**Parameters**:
- `model_cls`: Concrete model class (must use `CustomFieldModelMixin`)
- `data`: Raw `custom_fields` dict `{slug: value}`
- `enforce_mandatory`: If `True`, raises when mandatory fields are missing
- `reject_hidden`: If `True`, rejects submissions targeting hidden fields

**Validation steps**:
1. Resolves definitions map for the model's ContentType
2. Rejects unknown slugs (keys not in definitions)
3. If `reject_hidden=True`, rejects hidden field submissions
4. Coerces and validates each value by `field_type` and `validation_rules`
5. If `enforce_mandatory=True`, raises when mandatory fields are absent

**Returns**: Cleaned dict  
**Raises**: `rest_framework.serializers.ValidationError` on violations

**Example**:
```python
from apps.custom_forms.services.cf_payload import validate_custom_fields_payload
from apps.assets.models import Asset

cleaned = validate_custom_fields_payload(
    Asset,
    {"purchase_year": 2024, "category": "<uuid>"},
    enforce_mandatory=True,
    reject_hidden=True
)
```

#### `expand_custom_fields_for_read(model_cls, custom_fields_data)` → `dict`

Enriches a raw `custom_fields` dict for API output. Each key is replaced with a rich dict containing metadata and resolved choice labels.

**Expansion structure**:
```json
{
  "purchase_year": {
    "slug": "purchase_year",
    "label": "Purchase Year",
    "field_type": "numeric",
    "hint_text": "Year of purchase",
    "is_mandatory": false,
    "value": 2024
  },
  "category": {
    "slug": "category",
    "label": "Asset Category",
    "field_type": "choices",
    "value": {"id": "<uuid>", "label": "Electronics"}
  },
  "tags": {
    "slug": "tags",
    "label": "Tags",
    "field_type": "multi_choices",
    "value": [
      {"id": "<uuid1>", "label": "IT"},
      {"id": "<uuid2>", "label": "Mobile"}
    ]
  }
}
```

**Note**: Keys absent from the definitions map are kept as-is under their original slug key.

### 7.2 Field Definition Validation (`validation.py`)

Business-logic validation service for `CustomFieldDefinition`. All functions raise `rest_framework.serializers.ValidationError`.

#### `target_has_records(section)` → `bool`

Returns `True` if the section's target model already has records for the current company. Used to gate immutability and mandatory-field checks.

#### `validate_rules_schema(rules, field_type)` → `dict`

Validates that all keys in `rules` are allowed for `field_type`.

**Returns**: `rules` unchanged when valid  
**Raises**: `ValidationError` when unknown keys are present

#### `validate_mandatory_change(instance, is_mandatory, records_exist)` → `None`

Raises `ValidationError` when:
- A **new** field is being created as mandatory and records already exist
- An **existing** optional field is being flipped to mandatory while records exist

#### `validate_field_immutability(instance, attrs, records_exist)` → `None`

Raises `ValidationError` when an immutable field is being changed after the target model has records.

Only meaningful on UPDATE (`instance is not None`).

#### `get_validation_rules_schema(field_type)` → `dict`

Returns the validation-rule schema for a given field type. Used by the `field-types/{field_type}/validation-rules/` API endpoint.

**Example response** for `field_type="numeric"`:
```json
{
  "min_value": {"type": "string", "description": "Minimum allowed value (decimal string)"},
  "max_value": {"type": "string", "description": "Maximum allowed value (decimal string)"},
  "allow_negative": {"type": "boolean", "description": "Allow negative values"},
  "allow_zero": {"type": "boolean", "description": "Allow zero value"}
}
```

---

## 8. Signals

**Location**: `apps.custom_forms.signals.py`

### 8.1 `custom_field_definition_post_delete`

**Signal**: `post_delete` on `CustomFieldDefinition`

**Purpose**: Side effects when a custom field is deleted:

1. **Dashboard charts**: Charts referencing this field should display "Underlying Data may have been deleted." The chart layer resolves this by checking whether the stored `field_id` still exists.

2. **Workflow conditions**: Conditions referencing this field remain in DB and are skipped gracefully by the workflow engine at evaluation time. No cascade delete is performed.

**Current implementation**: Logs the deletion for observability.

**Future hooks** (TODO):
- Call dashboard chart service to flag stale charts
- Call workflow engine to deactivate conditions referencing the field

### 8.2 `list_master_option_pre_delete`

**Signal**: `pre_delete` on `ListMasterOption`

**Purpose**: Guard deletion of a `ListMasterOption` while its UUID is still referenced in any target model's `custom_fields` JSONField.

**Enforcement**: Options are hard-deleted (no soft-delete). This signal is the single enforcement point — deletion must only proceed once all references are resolved.

**Implementation strategy** (currently placeholder):
```python
from django.db.models.deletion import ProtectedError
from apps.assets.models import Asset

option_id = str(instance.id)

# Check for references in Asset.custom_fields
if Asset.objects.filter(
    company_id=instance.company_id,
    custom_fields__has_key=option_id,  # or containment check
).exists():
    raise ProtectedError(
        f"ListMasterOption '{instance.label}' is still referenced by Asset records.",
        {instance}
    )
```

**TODO**: Uncomment and extend the scan for each target model that uses the mixin (Asset, AssetTransferRequest, AssetDisposalRequest, AuditRequest).

---

## 9. Fixed Fields (Cannot be Customized)

The following fields on target screens are **always visible** and cannot be toggled or removed:

| Screen | Fixed Fields |
|---|---|
| Add/Edit Asset | `name`, `tag_id`, `category`, `location`, `condition` |
| Asset Transfer | `from_location`, `to_location`, `asset` |
| Asset Disposal | `asset`, `disposal_date` |
| Asset Audit | `asset`, `audit_date` |

These are enforced at the frontend layer. `SystemFieldVisibility` records for these fields are ignored.

---

## 10. Integration Points

### 10.1 Target model serializers (Read)

When a target model serializer returns a record, use `expand_custom_fields_for_read()` to enrich the data:

```python
from apps.custom_forms.services.cf_payload import expand_custom_fields_for_read

class AssetSerializer(serializers.ModelSerializer):
    custom_fields = serializers.SerializerMethodField()
    
    def get_custom_fields(self, obj):
        return expand_custom_fields_for_read(
            Asset,
            obj.custom_fields or {}
        )
```

Return structure under `custom_fields` key:
```json
"custom_fields": {
  "purchase_year": {
    "slug": "purchase_year",
    "label": "Purchase Year",
    "field_type": "numeric",
    "value": 2024
  },
  "category": {
    "slug": "category",
    "label": "Asset Category",
    "field_type": "choices",
    "value": {"id": "<uuid>", "label": "Electronics"}
  }
}
```

### 10.2 Target model serializer writes

Use `validate_custom_fields_payload()` to validate incoming `custom_fields` data:

```python
from apps.custom_forms.services.cf_payload import validate_custom_fields_payload

class AssetSerializer(serializers.ModelSerializer):
    custom_fields = serializers.JSONField(required=False)
    
    def validate_custom_fields(self, value):
        if not value:
            return {}
        
        # Validate against field definitions
        return validate_custom_fields_payload(
            Asset,
            value,
            enforce_mandatory=True,    # Enforce mandatory fields
            reject_hidden=True         # Reject hidden field submissions
        )
    
    def create(self, validated_data):
        # custom_fields is already validated
        return super().create(validated_data)
```

**Validation performed**:
- Rejects unknown slugs (keys not in field definitions)
- Validates value types against `field_type`
- Enforces mandatory fields (value must not be absent or empty)
- Rejects submissions targeting hidden fields
- Validates against `validation_rules` (min/max, regex, etc.)

### 10.3 Form Schema Generation

Expose `get_form_schema()` for the frontend form builder:

```python
from rest_framework.decorators import action
from rest_framework.response import Response

class AssetViewSet(viewsets.ModelViewSet):
    
    @action(detail=False, methods=['get'], url_path='form-schema')
    def form_schema(self, request):
        schema = Asset.get_form_schema()
        return Response(schema)
```

This returns the complete form structure with system fields + custom fields in 2 DB queries.

### 10.4 Dashboard charts

If a `CustomFieldDefinition` is deleted, charts configured to display that field will receive a signal (see §8.1). The chart layer should gracefully display "Underlying data may have been deleted" rather than raising.

**TODO**: Wire chart service integration once the interface is exposed.

### 10.5 Workflows

Workflow conditions may reference `CustomFieldDefinition` slugs. Deletion does not cascade to conditions — the workflow engine skips evaluation gracefully if the referenced field no longer exists.

**TODO**: Wire workflow engine integration once the interface is exposed.

---

## 11. Permissions

**Current**: `IsAuthenticated` permission on all viewsets.

**Planned**: Wire entity-based permissions once `custom_form` is added to `PermissionEntityType` enum in `apps/core/enums.py`.

Intended entitlement rules:

| Action | Required permissions |
|---|---|
| View fields/sections | `VIEW custom_form` + `VIEW <target feature>` |
| Add field/section | `ADD custom_form` + `ADD <target feature>` |
| Edit field/section | `EDIT custom_form` + `ADD <target feature>` |
| Delete field/section | `DELETE custom_form` + `ADD <target feature>` |

---

## 12. Multi-Tenancy Notes

- All models use `CompanyManager` — company context is auto-injected via thread-local storage (see `apps.core.company_context`).
- ContentType relations scope sections/visibility records to a model **type** (not a model instance).
- `custom_fields` on target model instances is not scoped by the mixin; scoping is inherited from the parent model's `company` field.
- All queries automatically filter by the current company via `CompanyManager`.
- `ListMaster` uses soft-delete (`is_deleted` field) managed by `CompanyManager`.
- `CustomSection`, `CustomFieldDefinition`, `ListMasterOption`, and `SystemFieldVisibility` use hard-delete.

---

## 13. How to Apply the Mixins to a Target Model

1. Import and add both mixins **before** `models.Model` in MRO:
   ```python
   from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin

   class Asset(CustomFieldSchemaMixin, CustomFieldModelMixin, models.Model):
       SYSTEM_FIELD_DEFINITIONS = [
           {"slug": "asset_name", "label": "Asset Name",
            "hint_text": "Asset Name used in AMS", "section": "default", "section_order": 0},
           # ... all other native fields that should appear in the form schema
       ]
       ...
   ```
2. Create and run migration:
   ```bash
   python manage.py makemigrations assets
   python manage.py migrate
   ```
3. Add `custom_fields` write support to the target model's serializer.
4. Add `custom_fields` read resolution to the target model's serializer.
5. Expose `get_form_schema()` through a dedicated view or inline it into the existing retrieve/metadata endpoint.

---

## 14. Filters

**Location**: `apps.custom_forms.filters`

### `CustomSectionFilter`
Filters for `CustomSectionViewSet`:
- `content_type`: Filter by ContentType (app_label.model format)

### `SystemFieldVisibilityFilter`
Filters for `SystemFieldVisibilityViewSet`:
- `content_type`: Filter by ContentType ID
- `is_hidden`: Filter by visibility state
- `is_mandatory`: Filter by mandatory state

### `ListMasterFilter`
Filters for `ListMasterViewSet`:
- `name`: Filter by list master name (exact or partial match)

---

## 15. Running Migrations

```bash
python manage.py makemigrations custom_forms
python manage.py migrate custom_forms
```

Required Django apps must be installed:
- `django.contrib.contenttypes`
- `apps.custom_forms`  (in `TENANT_SPECIFIC_APPS`)

---

## 16. App Structure

```
apps/custom_forms/
├── __init__.py
├── admin.py                 # Django admin registration
├── apps.py                  # App configuration
├── docs/                    # Documentation
│   ├── Customizable_Form_Requirements_v0_4_1.md
│   └── form_customization.md
├── enums.py                 # Immutability and validation constants
├── filters.py               # DjangoFilterBackend filter classes
├── migrations/              # Database migrations
├── mixins.py                # CustomFieldModelMixin, CustomFieldSchemaMixin
├── models.py                # Core models (ListMaster, CustomSection, etc.)
├── permissions.py           # Permission classes (future)
├── serializers.py           # DRF serializers
├── services/                # Business logic
│   ├── __init__.py
│   ├── cf_payload.py        # Validation and expansion functions
│   └── validation.py        # Field definition validation
├── signals.py               # Model signals (post_delete, pre_delete)
├── tasks.py                 # Celery tasks (future)
├── tests/                   # Test suite
├── urls.py                  # URL routing
└── views.py                 # ViewSets and APIViews
```

---

## 17. Testing

Run tests for the custom_forms app:

```bash
cd backend
.venv\Scripts\Activate.ps1  # Activate virtual environment
pytest apps/custom_forms/tests/ -v --tb=short
```

Key test areas:
- Model validation and constraints
- Serializer validation (immutability, mandatory fields)
- Service function validation and expansion
- Signal behavior (deletion protection)
- API endpoint CRUD operations
- Multi-tenant isolation

---

## 18. Future Enhancements

**Planned features** (referenced as TODOs in code):

1. **Dashboard Integration** (§8.1, §10.4)
   - Wire `custom_field_definition_post_delete` signal to chart service
   - Flag stale charts when referenced fields are deleted

2. **Workflow Integration** (§8.1, §10.5)
   - Wire `custom_field_definition_post_delete` signal to workflow engine
   - Deactivate conditions referencing deleted fields

3. **Option Deletion Protection** (§8.2)
   - Implement `list_master_option_pre_delete` signal scans for all target models
   - Block deletion when option UUID exists in `custom_fields` JSONField

4. **Permission System** (§11)
   - Add `custom_form` to `PermissionEntityType` enum
   - Wire entity-based permissions in viewsets

5. **Bulk Operations**
   - Bulk update/delete for sections and fields
   - Import/export custom form configurations

6. **Advanced Validation**
   - Conditional field visibility (show field X only if field Y = value)
   - Cross-field validation rules
   - Custom validation expressions
