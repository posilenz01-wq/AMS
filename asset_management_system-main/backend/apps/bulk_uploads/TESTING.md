# Bulk Upload — Test Suite Reference

> **Location:** `backend/apps/bulk_uploads/`  
> **Tasks:** `tasks.py` — `process_bulk_upload_task` (create) · `process_bulk_update_task` (update)  
> **Last reviewed:** 2026-06-03

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Supported Entity Types](#2-supported-entity-types)
3. [Create Upload — Test Cases](#3-create-upload--test-cases)
4. [Update Upload — Test Cases](#4-update-upload--test-cases)
5. [RBAC / Permission Test Cases](#5-rbac--permission-test-cases)
6. [FK Resolution & Null-Safety Test Cases](#6-fk-resolution--null-safety-test-cases)
7. [Duplicate & Constraint Test Cases](#7-duplicate--constraint-test-cases)
8. [File Parsing Test Cases](#8-file-parsing-test-cases)
9. [Asset-Specific (Nested Models) Test Cases](#9-asset-specific-nested-models-test-cases)
10. [Status & History Test Cases](#10-status--history-test-cases)
11. [Linked Items — Impact Map](#11-linked-items--impact-map)

---

## 1. Architecture Overview

```
Frontend (BulkUploadFilePage)
  │  action = 'add' → POST /bulk-uploads/bulk-upload-parse/
  │  action = 'edit' → POST /bulk-uploads/bulk-update-parse/
  ▼
View (GenericBulkUploadParseAPIView)
  │  Permission check (HasXxxBUPermission / HasXxxBUUpdatePermission)
  │  Creates Document + BulkUpload record (status=PENDING)
  │  Dispatches Celery task
  ▼
Celery Task
  │  CREATE → process_bulk_upload_task
  │  UPDATE → process_bulk_update_task
  ▼
Task Pipeline
  1. Parse file (_parse_file)
  2. Build dropdown_cache (name→UUID, all entities, no RBAC filter)
  3. Build entity_lookup_cache (display name→UUID)
  4. Extract user RBAC sets (allowed_status/location/category_ids)
  5. Pre-scan records → collect FK UUIDs → build bulk_fk_cache (RBAC-filtered)
  6. Inject serializer_context (bulk_mode, bulk_fk_cache, bulk_constraint_cache)
  7. Validate each record (serializer + nested serializers)
  8. All-or-nothing: if ANY error → FAILED, no saves
  9. Batch save (bulk_create / bulk_update grouped by field set)
 10. Post-save side effects (location/category tree recalculation)
 11. Write run history to BulkUpload.data
```

### All-or-Nothing Rule

Every test that introduces a bad row must verify **zero records were saved** — not just that the bad row errored. The task aborts the entire upload on the first validation failure.

---

## 2. Supported Entity Types

| Entity Type | Upload Type Value | Nested Models | Tree Recalc |
|------------|-------------------|---------------|-------------|
| Asset | `asset` | purchase_info, financial_info, warranties | — |
| Location | `location` | — | `LocationService.calculate_location_tree()` |
| Asset Category | `asset_category` | — | `AssetCategoryService.calculate_category_tree()` |
| Department | `department` | — | — |
| Asset Status | `asset_status` | — | — |
| Asset Condition | `asset_condition` | — | — |
| Manufacturer | `manufacturer` | — | — |
| Model | `model` | — | — |
| Supplier | `supplier` | — | — |
| Site | `site` | — | — |
| User | `user` | — | — |

---

## 3. Create Upload — Test Cases

### 3.1 Happy Path

| # | Scenario | File Content | Expected Result |
|---|----------|-------------|----------------|
| C-01 | Single valid row | 1 row, all mandatory fields filled | `status=success`, `success_count=1`, record saved in DB |
| C-02 | Multiple valid rows | 10 rows, all valid | `status=success`, `success_count=10`, all saved |
| C-03 | Partial fields (optional columns blank) | Required fields only | Record saved with defaults for optional fields |
| C-04 | Asset with purchase_info | Asset row + nested purchase_info values | Asset + PurchaseInfo created in same transaction |
| C-05 | Asset with warranties | Asset row + warranty columns | Asset + Warranty created |
| C-06 | Asset with all nested models | purchase_info + financial_info + warranties | All three nested objects created |

### 3.2 Validation Errors — Single Row

| # | Scenario | Expected Result |
|---|----------|----------------|
| C-07 | Missing mandatory field (e.g., `name` blank) | `status=failed`, row error on that field, **zero records saved** |
| C-08 | Unknown dropdown value (e.g., `asset_status = "Nonexistent Status"`) | Row error: `"Must be a valid UUID"` / validation failure, zero saved |
| C-09 | FK UUID not in RBAC-filtered cache | Row error: `"Invalid asset_status ID: <uuid>"`, zero saved |
| C-10 | Invalid date format | Row error on date field |
| C-11 | Numeric field receives text | Row error on that field |
| C-12 | Boolean field receives invalid value | Row error |

### 3.3 Validation Errors — Mixed Rows

| # | Scenario | Expected Result |
|---|----------|----------------|
| C-13 | 9 valid rows + 1 invalid row | `status=failed`, **all 10 rows rejected**, zero saves |
| C-14 | 2 bad rows, 8 good rows | Both bad rows listed in error data, zero saves |
| C-15 | First row bad, rest good | First row error listed, nothing saved |
| C-16 | Last row bad | Last row error listed, nothing saved |

### 3.4 Duplicate Detection

| # | Scenario | Expected Result |
|---|----------|----------------|
| C-17 | Two rows with the same unique-constraint field (e.g., same `name`) | Both rows flagged as errors, zero saved |
| C-18 | Two identical rows (all fields same) | Constraint error raised |
| C-19 | Duplicate value that already exists in DB | `already_exists` constraint error, zero saved |

### 3.5 File Edge Cases

| # | Scenario | Expected Result |
|---|----------|----------------|
| C-20 | Empty file (header only, no data rows) | `status=failed`, error: "File contains no valid records." |
| C-21 | File with blank rows interspersed | Blank rows skipped, valid rows processed |
| C-22 | `.csv` file | Parsed correctly |
| C-23 | `.xlsx` file | Parsed correctly |
| C-24 | Wrong file format (e.g., `.pdf`) | Rejected at upload stage, task never dispatched |
| C-25 | File with extra unknown columns | Unknown columns silently ignored |
| C-26 | File with columns in different order | Parsed by header name, not position |

### 3.6 Batch Write Verification

| # | Scenario | Expected Result |
|---|----------|----------------|
| C-27 | 500+ rows, all valid | Saved via `bulk_create` in batches of 1000, single transaction |
| C-28 | All rows with same FK fields | Single `bulk_create` call (not N inserts) |

---

## 4. Update Upload — Test Cases

### 4.1 Happy Path

| # | Scenario | File Content | Expected Result |
|---|----------|-------------|----------------|
| U-01 | Single row, update one field | Lookup column + 1 changed field | Record updated, other fields unchanged |
| U-02 | Multiple rows, each updating different fields | 5 rows, different columns filled per row | Each record updated with only its provided fields |
| U-03 | Asset — update `purchase_info` | Asset lookup + purchase_info columns | PurchaseInfo updated in place |
| U-04 | Asset — create new `financial_info` (none existed) | Asset lookup + financial_info columns | FinancialInfo created and linked |
| U-05 | Asset — add a warranty | Asset lookup + warranty columns | Warranty created via `bulk_create` |
| U-06 | Update FK field (e.g., `asset_status`) | Asset lookup + `asset_status = "Active"` | FK resolved, asset status changed |

### 4.2 Partial-Patch Semantics (critical)

| # | Scenario | Expected Result |
|---|----------|----------------|
| U-07 | Cell left blank in update file | **Field is NOT changed** — existing value preserved |
| U-08 | All optional fields blank except lookup | Record untouched except fields explicitly provided |
| U-09 | File has `location` column but cell is empty for some rows | Those rows' `location` is preserved |

> **Why critical:** `_strip_blank_fields()` removes blank cells before validation. A blank cell must never overwrite an existing value with `null`. See [Section 6](#6-fk-resolution--null-safety-test-cases).

### 4.3 Lookup Column Errors

| # | Scenario | Expected Result |
|---|----------|----------------|
| U-10 | Lookup column value does not match any existing record | Row error: `"No matching record found for 'X'."`, zero saved |
| U-11 | Lookup column cell is blank | Row error: `"'<lookup column>' column is required."` |
| U-12 | Record existed at upload time but deleted before task runs | Row error: `"Record 'X' no longer exists."` |

### 4.4 Duplicate Lookup Detection

| # | Scenario | Expected Result |
|---|----------|----------------|
| U-13 | Same entity appears twice in the file | **Both rows** flagged as duplicates, zero saved |
| U-14 | 3 rows where 2 are duplicates | The 2 duplicates flagged, the unique one NOT saved either (all-or-nothing) |

### 4.5 Batch Write Verification (group-by-fields)

| # | Scenario | What to verify |
|---|----------|---------------|
| U-15 | All rows update the same set of fields | Single `bulk_update()` call for that field set |
| U-16 | Rows update different field sets | One `bulk_update()` per unique field-set group |
| U-17 | 500+ rows, all valid | Saved via `bulk_update` in batches, single transaction |
| U-18 | Nested updates exist alongside creates | Nested `bulk_update` + `bulk_create` both execute, main asset save also runs |
| U-19 | `updated_at` field after bulk update | `updated_at` is stamped with `timezone.now()` (auto_now does not fire via `bulk_update`) |

### 4.6 Non-Removable Fields

| # | Scenario | Expected Result |
|---|----------|----------------|
| U-20 | System field (e.g., `id`, `created_at`) present in file | Excluded from update (editable=False in field config) |
| U-21 | `company` field in file | Overridden by server-side `company_id` from authenticated user context |

---

## 5. RBAC / Permission Test Cases

### 5.1 API-Level Permission (before task dispatch)

| # | Role Setup | Action | Expected Result |
|---|-----------|--------|----------------|
| R-01 | User has `ADD BULK_UPLOAD` + `ADD ASSET` | Upload asset create | 200 OK, task dispatched |
| R-02 | User has `ADD BULK_UPLOAD` + `EDIT ASSET` | Upload asset update | 200 OK, task dispatched |
| R-03 | User has `ADD BULK_UPLOAD` only (no entity permission) | Any upload | 403 Forbidden |
| R-04 | User has `VIEW ASSET` only | Create upload | 403 Forbidden |
| R-05 | Unauthenticated request | Any upload | 401 Unauthorized |

### 5.2 Status Visibility RBAC (task level)

| # | Setup | File Content | Expected Result |
|---|-------|-------------|----------------|
| R-06 | User's role has `status_visibility = [StatusA, StatusB]` | Row references StatusA | Row valid, record saved with StatusA |
| R-07 | Same role | Row references StatusC (not in visibility) | Row error: `"Invalid asset_status ID: <uuid>"`, zero saved |
| R-08 | Admin user (`has_admin_role_access=True`) | Row references any status | `allowed_status_ids = None` → no filter → all statuses allowed |
| R-09 | Non-admin with empty `status_visibility` set | Row with any status | All status UUIDs excluded from cache → row error |

### 5.3 Location Access RBAC

| # | Setup | File Content | Expected Result |
|---|-------|-------------|----------------|
| R-10 | Role has `location_access = [LocationA]` | Row with LocationA | Valid |
| R-11 | Same role | Row with LocationB | Row error: `"Invalid location ID: <uuid>"` |
| R-12 | Admin user | Any location | Allowed (no filter) |

### 5.4 Category Access RBAC

| # | Setup | File Content | Expected Result |
|---|-------|-------------|----------------|
| R-13 | Role has `category_access = [CatA]` | Row with CatA | Valid |
| R-14 | Same role | Row with CatB | Row error: `"Invalid asset_category ID: <uuid>"` |
| R-15 | Admin user | Any category | Allowed |

### 5.5 RBAC Consistency: Create vs Update

| # | Scenario | Expected Result |
|---|----------|----------------|
| R-16 | Same RBAC restrictions apply in both create and update tasks | Restricted values rejected in both paths |
| R-17 | Update task: user tries to change `asset_status` to a restricted status | Row error same as create |
| R-18 | Update task: user tries to change `location` to a restricted location | Row error |

---

## 6. FK Resolution & Null-Safety Test Cases

These tests verify the bug fix in `_convert_dropdown_values_to_ids` — an unresolvable display name must never silently set a field to `null` and overwrite the existing DB value.

| # | Scenario | What Happens | Expected Result |
|---|----------|-------------|----------------|
| N-01 | Display name exists in `dropdown_cache` AND in `bulk_fk_cache` | Normal resolution | UUID → model instance, field updated correctly |
| N-02 | Display name exists in `dropdown_cache` BUT not in `bulk_fk_cache` (RBAC filtered) | `converted` = UUID string; mixin can't find it → raises validation error | Row error: `"Invalid <field> ID: <uuid>"` |
| N-03 | Display name does NOT exist in `dropdown_cache` (typo / unknown value) | `dict.get()` returns `None`; **guard: field left as original string**; `UUIDField` rejects non-UUID string | Row error: `"Must be a valid UUID"` |
| N-04 | Display name is blank → stripped by `_strip_blank_fields` | Field not present in `attrs` → mixin skips it | Existing DB value preserved (no overwrite) |
| N-05 | Same as N-03 but field is nullable (`allow_null=True` FK) | Without the guard: `None` would pass `UUIDField(allow_null=True)` and overwrite existing value. **With the guard:** string is preserved, rejected explicitly | Row error, not silent null |
| N-06 | Intentional `null` sent for nullable FK (explicit clear) | `_strip_blank_fields` removes blank; in practice this path is never reached via file upload | Not applicable via bulk upload; no change needed |

> **Root cause reference:** `tasks.py` `_convert_dropdown_values_to_ids()` — `dict.get()` returns `None` for missing keys. The guard `if converted is not None: record[field] = converted` was added to prevent silent null injection after `_strip_blank_fields` ran.

---

## 7. Duplicate & Constraint Test Cases

### 7.1 In-File Duplicates (pre-save detection)

| # | Scenario | Expected Result |
|---|----------|----------------|
| D-01 | Two rows with the same lookup value (update) | Both rows flagged, zero saved |
| D-02 | Same asset_tag in two create rows | Constraint error on both rows |
| D-03 | Three rows, two are duplicates | Two duplicates flagged, third not saved (all-or-nothing) |

### 7.2 DB Constraint Violations (`bulk_constraint_cache`)

| # | Scenario | Expected Result |
|---|----------|----------------|
| D-04 | Row value matches a `UniqueConstraint` already in DB | Row error: `"already_exists"`, zero saved |
| D-05 | Row value is unique in file but conflicts with existing DB record | Same as D-04 |
| D-06 | Row value has composite unique constraint (field1, field2) | Both fields checked together; partial match allowed if full combination is unique |

---

## 8. File Parsing Test Cases

| # | Scenario | Expected Result |
|---|----------|----------------|
| P-01 | Column header typo (e.g., `Staus` instead of `Status`) | Column treated as unknown, ignored |
| P-02 | Date cell in Excel date format (not string) | Parsed correctly via `datetime.strftime("%Y-%m-%d")` |
| P-03 | Number stored as text in Excel | Parsed and coerced to number by serializer |
| P-04 | Boolean cell with `Yes`/`No` | Parsed according to field config |
| P-05 | Custom field CHOICES column | Label resolved to `ListMasterOption` UUID via `cf_dropdown_cache` |
| P-06 | Custom field column absent from file | Custom field not updated / not required |
| P-07 | `asset_images` upload type | Accepts `.zip` only; all other types → upload-stage error |
| P-08 | File with BOM (Byte Order Mark) in CSV | Parsed correctly without header corruption |
| P-09 | File with 1001+ rows (batch boundary) | Processed in batches of 1000; all saved |

---

## 9. Asset-Specific (Nested Models) Test Cases

### 9.1 Create

| # | Scenario | Expected Result |
|---|----------|----------------|
| A-01 | Asset row with `purchase_info.*` columns filled | Asset + PurchaseInfo created in single transaction |
| A-02 | Asset row with `financial_info.*` columns filled | Asset + FinancialInfo created |
| A-03 | Asset row with `warranties[*].*` columns filled | Asset + Warranty created |
| A-04 | Asset row with no nested data | Asset created, no nested objects |
| A-05 | Nested data invalid (e.g., bad date in purchase_info) | Nested serializer error, row flagged, zero assets saved |

### 9.2 Update

| # | Scenario | Expected Result |
|---|----------|----------------|
| A-06 | Asset exists, `purchase_info` exists — update a field | Existing PurchaseInfo updated via `bulk_update` |
| A-07 | Asset exists, `purchase_info` does NOT exist — provide values | New PurchaseInfo created via `bulk_create` |
| A-08 | Asset exists, `financial_info` exists — partial update | Only provided fields updated; other fields preserved |
| A-09 | Asset exists — add a new warranty | Warranty created via `bulk_create` |
| A-10 | Asset exists — provide `warranties[*]` columns blank | No warranty action (blank = skip) |
| A-11 | Nested field invalid in update | Nested serializer error, row flagged, zero assets saved |
| A-12 | Asset update — `document_ids` in nested payload | `document_ids` stripped before nested `bulk_create` (not a model field) |

---

## 10. Status & History Test Cases

| # | Scenario | Expected Result |
|---|----------|----------------|
| S-01 | Task dispatched | `BulkUpload.status = PENDING` immediately |
| S-02 | Task starts | `BulkUpload.status = PROCESSING` |
| S-03 | All rows valid, all saved | `BulkUpload.status = SUCCESS` |
| S-04 | Any row fails | `BulkUpload.status = FAILED` |
| S-05 | Success run | `data.runs[-1].success_count` matches DB saves |
| S-06 | Failed run | `data.runs[-1].errors` contains per-row error detail with `row`, `data`, `errors` |
| S-07 | Multiple runs on same `BulkUpload` record | Each run appended to `data.runs` array, history preserved |
| S-08 | Location bulk update succeeds | `LocationService.calculate_location_tree()` called after save |
| S-09 | AssetCategory bulk update succeeds | `AssetCategoryService.calculate_category_tree()` called after save |
| S-10 | `ClientOrganization` not found | Task returns early with error, no `BulkUpload` status update |
| S-11 | `BulkUpload` record not found | Task returns early with error |
| S-12 | `Document` not found | Task returns early with error |

---

## 11. Linked Items — Impact Map

> **⚠ Changing any of the items below will affect bulk upload behaviour. Run bulk upload tests whenever these are modified.**

### 11.1 `BulkCreateModeMixin` — `backend/apps/core/utils/mixins.py`

| What it does | Impact on bulk upload |
|-------------|----------------------|
| `setup_bulk_mode()` — replaces `PrimaryKeyRelatedField` with `UUIDField` | Every FK field in every serializer changes validation mode. Adding/removing FK fields on a serializer → test C-08, C-09, R-06–R-18 |
| `validate()` — converts UUIDs → instances via `bulk_fk_cache` | The `if field_value is None: continue` guard. Changing this affects N-01–N-06 |
| `validate_unique_constraints_bulk()` — checks `bulk_constraint_cache` | Changing constraint check logic affects D-04–D-06 |

### 11.2 `DropdownService.get_dropdown_values()` — `backend/apps/workflows/services/dropdown_service.py`

| Kwarg | Used by bulk upload | Impact |
|-------|-------------------|--------|
| `allowed_status_ids` | Create + Update bulk_fk_cache | Changing status filter logic breaks R-06–R-09 |
| `allowed_location_ids` | Create + Update bulk_fk_cache | Changing location filter logic breaks R-10–R-12 |
| `allowed_category_ids` | Create + Update bulk_fk_cache | Changing category filter logic breaks R-13–R-15 |
| `ids=list(id_set)` | Pre-fetches only referenced UUIDs | Removing `ids` filter → performance regression (fetches all) |
| `full_object=True` | Returns model instances, not dicts | Changing this return type breaks bulk_fk_cache population |

### 11.3 `_convert_dropdown_values_to_ids()` — `tasks.py` line 76

Changing this function affects **every test case** — it is the first transformation applied to every field in every row. In particular:

- The **null-guard** (`if converted is not None`) prevents silent FK clearing (N-03, N-05)
- Removing the guard re-introduces the silent-null bug even if `BulkCreateModeMixin` is unchanged

### 11.4 Entity Serializers — e.g. `AssetSerializer`, `AssetStatusSerializer`

| Change | Affected tests |
|--------|---------------|
| Add/remove a `PrimaryKeyRelatedField` | `setup_bulk_mode()` will swap it to UUIDField; test N-01, N-02 |
| Mark a field `read_only=True` | Field excluded from `validated_data`; `bulk_update()` won't include it in field set |
| Change `allow_null` on a FK field | Affects N-05 (null-guard behaviour) |
| Add a `UniqueValidator` | It is removed in bulk mode by `setup_bulk_mode()`; add test in D-series |
| Add a `UniqueConstraint` on `Meta` | `build_constraint_cache()` and `validate_unique_constraints_bulk()` must handle it; test D-04–D-06 |

### 11.5 Model `get_bu_field_mappings()` / `get_bu_update_field_exclusions()`

Any model that defines bulk upload field mappings. Changes here directly affect:
- Which columns appear in the template (P-01, P-06)
- Which fields are editable in update (U-20)
- Nested model mapping (`get_bu_nested_mappings()`) — affects A-01–A-12

### 11.6 `has_admin_role_access()` — `backend/apps/core/permissions/role_access.py`

Used in both tasks to determine whether to bypass RBAC filtering (`allowed_*_ids = None`). Changing admin detection logic affects R-08, R-12, R-15.

### 11.7 `LocationService.calculate_location_tree()` / `AssetCategoryService.calculate_category_tree()`

Called after successful Location / AssetCategory bulk saves. If these services throw, the entire transaction rolls back. Affects S-08, S-09.

### 11.8 `build_constraint_cache()` — `tasks.py` line 121

Pre-fetches existing DB values for `UniqueConstraint` fields. Only used in the serializer_context for validation. If this function changes its output schema, `validate_unique_constraints_bulk()` in the mixin breaks. Affects D-04–D-06.

### 11.9 `_bulk_update_generic()` / `_bulk_update_assets()` — `tasks.py`

The batch-write helpers for update. Changing the group-by-fields logic or the `frozenset` key affects:
- U-15–U-18 (grouping correctness)
- U-19 (`updated_at` stamping — auto_now does not fire via `bulk_update`)
- A-06–A-12 (nested model update/create dispatch)

### 11.10 `get_detailed_user_qs_for_request()` — `backend/apps/users/services/user_service.py`

The prefetch list controls whether `role_assignments__role__status_visibility` etc. are loaded in one query or N queries. Currently these three relations are **commented out** from the prefetch (performance trade-off). If they are re-enabled or re-disabled:
- Re-enable: RBAC extraction becomes a single query instead of N — test R-06–R-18 still pass, performance improves
- Re-disable: Existing behaviour unchanged
- Changing the prefetch for `role_assignments__role` itself breaks the entire RBAC extraction loop

---

*This document should be updated whenever a new entity type is added to bulk upload, a new edge case is discovered in production, or any of the linked items above are modified.*
