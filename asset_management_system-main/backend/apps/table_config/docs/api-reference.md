# table_config — REST API Reference

Base path: `/api/v1/table-config/`  
Authentication: **JWT required** (`IsAuthenticated`) for all endpoints.  
Tenant isolation: automatic via `CompanyManager`.

---

## Platform Detection

All preference endpoints read the `requesting-client` request header to select the correct preference row. Web and mobile layouts are stored independently.

| Header value | Platform used |
|---|---|
| `mobile` | `mobile` |
| anything else / absent | `web` |

---

## Named Views (View Templates)

Every preference endpoint accepts an optional `?view=<view_name>` query parameter. This selects which **named view slot** to read from or write to. Named views are independent copies of the preference delta for the same table, allowing users to maintain multiple saved layouts.

- When `?view=` is **absent** (or empty), the request targets the `"default"` view — the original behaviour, fully backward-compatible.
- Modifying `?view=By+Location` does **not** affect `?view=default` or any other view.
- The `"default"` view name is reserved: it can be a clone source but cannot be deleted or created as a clone target.
- Use [GET views](#9-get-table_nameviews) to list saved views, [POST clone](#10-post-table_nameviewsclone) to create one, and [DELETE view](#11-delete-table_nameviewsview_name) to remove one.

---

## URL Summary

| Method | URL | Description |
|---|---|---|
| `GET` | `/api/v1/table-config/empty-options/` | Empty options stub for unmapped FK dropdowns |
| `GET` | `/api/v1/table-config/{table_name}/schema/` | Full merged table schema (accepts `?view=`) |
| `GET` | `/api/v1/table-config/{table_name}/views/` | List all saved view names for this user/table/platform |
| `POST` | `/api/v1/table-config/{table_name}/views/clone/` | Clone a view into a new named view slot |
| `DELETE` | `/api/v1/table-config/{table_name}/views/{view_name}/` | Delete a named view (cannot delete `"default"`) |
| `GET` | `/api/v1/table-config/{table_name}/preferences/` | Raw user preference delta (accepts `?view=`) |
| `PATCH` | `/api/v1/table-config/{table_name}/preferences/` | Full delta upsert, legacy (accepts `?view=`) |
| `DELETE` | `/api/v1/table-config/{table_name}/preferences/` | Reset a view's preferences to defaults (accepts `?view=`) |
| `GET` | `/api/v1/table-config/{table_name}/preferences/{operation}/` | Merged flat projection for all columns (accepts `?view=`) |
| `PATCH` | `/api/v1/table-config/{table_name}/preferences/{operation}/` | Bulk update operation values (accepts `?view=`) |
| `PATCH` | `/api/v1/table-config/{table_name}/preferences/{operation}/{field}/` | Single-field operation update (accepts `?view=`) |

---

## 1. GET `/empty-options/`

Stub endpoint that returns an empty paginated list. Used as the `api_datasource` fallback when a FK model's real dropdown endpoint is not yet registered in `_FK_API_MAP` in `resolvers.py`. The async-select widget renders without errors — it simply shows no options.

### Query parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `model` | string | No | Django model class name that triggered the fallback. Logged at `WARNING` level to help identify missing `_FK_API_MAP` entries. |

### Response `200 OK`

```json
{
  "count": 0,
  "next": null,
  "previous": null,
  "results": []
}
```

---

## 2. GET `/{table_name}/schema/`

Returns the full merged table configuration for `table_name`. The static defaults are merged with the authenticated user's saved overrides (visible / order / width) for the requested view. Tenant-scoped custom field columns from `CustomFieldDefinition` are also injected and sorted in.

### Path parameters

| Parameter | Type | Description |
|---|---|---|
| `table_name` | string | Registered table slug, e.g. `asset` |

### Query parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `view` | string | `"default"` | Named view slot whose preference delta to merge in. Omit to load the default layout. |

### Headers

| Header | Required | Description |
|---|---|---|
| `requesting-client` | No | `web` (default) or `mobile` |

### Response `200 OK`

```jsonc
{
  "name": "asset",
  "label": "Asset Listing",
  "pagination": true,
  "page_size": 20,
  "enable_multi_filter": true,
  "content_type": 12,          // Django ContentType pk, null if resolution fails
  "updated_at": "2026-03-01T10:00:00Z",  // null if user has no saved preferences
  "columns": [
    {
      "key": "asset_name",
      "label": "Asset Name",
      "visible": true,
      "order": 10,
      "width": 220,
      "cell_type": "textbox",
      "sort_key": "asset_name",
      "filter_key": "asset_name",
      "filter_type": "text"
      // filter_config is omitted when null
    },
    {
      "key": "asset_status_detail.name",
      "label": "Status",
      "visible": true,
      "order": 40,
      "width": 140,
      "cell_type": "badge",
      "sort_key": "asset_status__name",
      "filter_key": "asset_status",
      "filter_type": "select",
      "filter_config": {
        "multiple": true,
        "async": true,
        "api_datasource": "/api/v1/master/asset-statuses/dropdown/",
        "label_key": "name",
        "value_key": "id"
      }
    },
    {
      // Custom field column — key prefixed with cf_
      "key": "cf_serial_no",
      "label": "Serial No (Custom)",
      "visible": true,
      "order": 50,
      "width": 150,
      "cell_type": "textbox",
      "filter_type": "json_text",
      "filter_config": {
        "operators": ["icontains"]
      }
    }
    // … remaining columns sorted by `order`
  ]
}
```

### Error responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | Missing or invalid JWT |
| `404 Not Found` | `table_name` not registered in the registry |

---

## 3. GET `/{table_name}/preferences/`

Returns the raw user preference **delta** for the requested view — only the user's overrides, not the full schema. Returns `{}` if no preferences have been saved yet for that view.

### Query parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `view` | string | `"default"` | Named view slot to read. |

### Headers

| Header | Required | Description |
|---|---|---|
| `requesting-client` | No | `web` (default) or `mobile` |

### Response `200 OK`

```jsonc
// User has saved preferences:
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "table_name": "asset",
  "platform": "web",
  "view_name": "default",
  "preferences": {
    "asset_name": { "width": 300 },
    "asset_condition.name": { "visible": false },
    "manufacturer.name": { "visible": true, "order": 45 }
  },
  "created_at": "2026-01-15T08:00:00Z",
  "updated_at": "2026-03-01T10:00:00Z"
}

// User has no saved preferences yet:
{}
```

---

## 4. PATCH `/{table_name}/preferences/`

Upserts the user's preference delta for the requested view. Incoming overrides are **merged** onto existing preferences — existing keys not in the payload are left unchanged.

### Query parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `view` | string | `"default"` | Named view slot to write to. |

### Headers

| Header | Required | Description |
|---|---|---|
| `requesting-client` | No | `web` (default) or `mobile` |
| `Content-Type` | Yes | `application/json` |

### Request body

Send overrides either at the top level or nested under `"preferences"` (both accepted for backward compatibility):

```jsonc
// Option A — top-level (preferred)
{
  "asset_name": { "width": 300 },
  "manufacturer.name": { "visible": true, "order": 45 }
}

// Option B — nested under "preferences"
{
  "preferences": {
    "asset_name": { "width": 300 }
  }
}
```

Each column entry may contain any combination of:

| Key | Type | Description |
|---|---|---|
| `visible` | `boolean` | Show/hide the column |
| `order` | `integer` | Override display position |
| `width` | `integer` | Override column width (px) |

No other keys are accepted — the serializer rejects unknown keys with `400`.

### Response `200 OK`

Same shape as GET preferences — the full updated preference record.

### Error responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Invalid types, unknown override keys, or `preferences` is not a JSON object |
| `401 Unauthorized` | Missing or invalid JWT |

---

## 5. DELETE `/{table_name}/preferences/`

Removes the user's preference record for the requested view of `table_name`, resetting its columns to their static defaults. The view slot itself is also removed (the row is deleted).

### Query parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `view` | string | `"default"` | Named view slot to reset. Use the [DELETE view](#11-delete-table_nameviewsview_name) endpoint instead to fully remove a named view. |

### Headers

| Header | Required | Description |
|---|---|---|
| `requesting-client` | No | `web` (default) or `mobile` |

### Response `204 No Content`

Empty body.

### Error responses

| Status | Condition |
|---|---|
| `404 Not Found` | No saved preferences exist for this user / table / platform |

---

## 6. GET `/{table_name}/preferences/{operation}/`

Returns a flat `{col_key: effective_value}` projection for every static column, merging registry defaults with the user's saved delta for the requested view.

Useful for column-toggle menus (visibility) and bulk width / order displays.

> **Note:** Custom field columns (keys starting with `cf_`) are excluded. Use [GET schema](#2-get-table_nameschema) to include them.

### Path parameters

| Parameter | Type | Allowed values | Description |
|---|---|---|---|
| `table_name` | string | | Registered table slug |
| `operation` | string | `visibility`, `width`, `order` | The property to project |

### Query parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `view` | string | `"default"` | Named view slot to read from. |

### Headers

| Header | Required | Description |
|---|---|---|
| `requesting-client` | No | `web` (default) or `mobile` |

### Response `200 OK`

**`operation=visibility`**
```json
{
  "asset_name": true,
  "asset_tag": true,
  "serial_number": false,
  "location.name": true,
  "department.name": false
}
```

**`operation=order`**
```json
{
  "asset_name": 1,
  "asset_tag": 2,
  "serial_number": 3,
  "location.name": 4
}
```

**`operation=width`**
```json
{
  "asset_name": 200,
  "asset_tag": 150,
  "serial_number": 180
}
```

### Error responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `operation` is not one of `visibility`, `width`, `order` |
| `404 Not Found` | `table_name` is not registered |

---

## 7. PATCH `/{table_name}/preferences/{operation}/`

Bulk-updates overrides for multiple columns in a single request for the requested view. For `order`, all sibling column positions are atomically renumbered.

### Path parameters

| Parameter | Type | Allowed values | Description |
|---|---|---|---|
| `table_name` | string | | Registered table slug |
| `operation` | string | `visibility`, `width`, `order` | The property to update |

### Query parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `view` | string | `"default"` | Named view slot to write to. |

### Headers

| Header | Required | Description |
|---|---|---|
| `requesting-client` | No | `web` (default) or `mobile` |
| `Content-Type` | Yes | `application/json` |

### Request body

A flat `{col_key: value}` object. Value type depends on `operation`:

| Operation | Value type |
|---|---|
| `visibility` | `boolean` |
| `width` | `integer` |
| `order` | `integer` |

```json
{
  "asset_name": true,
  "serial_number": false,
  "department.name": true
}
```

### Response `200 OK`

Full `UserTablePreference` object (same shape as [GET preferences](#3-get-table_namepreferences)).

### Error responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `operation` is invalid or a value has the wrong type |
| `404 Not Found` | `table_name` is not registered |

---

## 8. PATCH `/{table_name}/preferences/{operation}/{field}/`

Updates a single column's override for the specified operation and view. For `order`, all sibling column positions are atomically renumbered.

### Path parameters

| Parameter | Type | Allowed values | Description |
|---|---|---|---|
| `table_name` | string | | Registered table slug |
| `operation` | string | `visibility`, `width`, `order` | The property to update |
| `field` | string | | Column key, e.g. `asset_name`, `location.name` |

### Query parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `view` | string | `"default"` | Named view slot to write to. |

### Headers

### Headers

| Header | Required | Description |
|---|---|---|
| `requesting-client` | No | `web` (default) or `mobile` |
| `Content-Type` | Yes | `application/json` |

### Request body

```json
{ "value": <typed_value> }
```

| Operation | `value` type | Example body |
|---|---|---|
| `visibility` | `boolean` | `{"value": false}` |
| `width` | `integer` | `{"value": 320}` |
| `order` | `integer` | `{"value": 2}` |

### Response `200 OK`

Full `UserTablePreference` object (same shape as [GET preferences](#3-get-table_namepreferences)).

### Error responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `operation` is invalid, `value` is missing, or `value` has the wrong type |
| `404 Not Found` | `table_name` is not registered |

---

## 9. GET `/{table_name}/views/`

Returns all named view slots saved by the authenticated user for this table and platform. The implicit `"default"` view always exists conceptually even if no row has been persisted; it will appear in this list only once the user has saved at least one preference to it.

### Path parameters

| Parameter | Type | Description |
|---|---|---|
| `table_name` | string | Registered table slug |

### Headers

| Header | Required | Description |
|---|---|---|
| `requesting-client` | No | `web` (default) or `mobile` |

### Response `200 OK`

```json
[
  { "view_name": "default" },
  { "view_name": "By Location" },
  { "view_name": "By Category" }
]
```

Returns `[]` if the user has no saved preferences for this table and platform.

### Error responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | Missing or invalid JWT |

---

## 10. POST `/{table_name}/views/clone/`

Creates a new named view by copying the preference delta from an existing source view. The new view can then be modified independently without affecting the source.

If `source_view` has no saved row, the clone starts with an empty delta (all column defaults).

### Path parameters

| Parameter | Type | Description |
|---|---|---|
| `table_name` | string | Registered table slug |

### Headers

| Header | Required | Description |
|---|---|---|
| `requesting-client` | No | `web` (default) or `mobile` |
| `Content-Type` | Yes | `application/json` |

### Request body

```json
{
  "source_view": "default",
  "target_view": "By Location"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `source_view` | string | No | View to copy from. Defaults to `"default"` if omitted. |
| `target_view` | string | Yes | Name for the new view. Must be non-empty and not `"default"`. |

### Response `201 Created`

The newly created `UserTablePreference` row:

```jsonc
{
  "id": "7f3a1200-...",
  "table_name": "asset",
  "platform": "web",
  "view_name": "By Location",
  "preferences": {
    // copied from source_view (may be {})
    "asset_name": { "width": 300 }
  },
  "created_at": "2026-04-21T09:00:00Z",
  "updated_at": "2026-04-21T09:00:00Z"
}
```

### Error responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `target_view` is empty, equals `"default"`, or already exists for this user/table/platform |
| `401 Unauthorized` | Missing or invalid JWT |

---

## 11. DELETE `/{table_name}/views/{view_name}/`

Deletes the named view preference row for the authenticated user. This permanently removes the saved layout for that view name.

### Path parameters

| Parameter | Type | Description |
|---|---|---|
| `table_name` | string | Registered table slug |
| `view_name` | string | Name of the view to delete. Must not be `"default"`. |

### Headers

| Header | Required | Description |
|---|---|---|
| `requesting-client` | No | `web` (default) or `mobile` |

### Response `204 No Content`

Empty body.

### Error responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `view_name` is `"default"` (the default view cannot be deleted) |
| `401 Unauthorized` | Missing or invalid JWT |
| `404 Not Found` | No saved view with that name exists for this user/table/platform |

---

## Preference Validation Rules

The `preferences` field is validated by `UserTablePreferenceSerializer`. The following rules apply when writing via PATCH:

- Must be a JSON object (not a list or scalar)
- Each column entry must itself be a JSON object
- Only `visible`, `order`, and `width` keys are permitted per column entry
- `visible` must be a **boolean**
- `order` and `width` must be **integers**

Violations return `400 Bad Request` with a descriptive error message.

---

## Example: Full Frontend Initialisation Flow

```
1. App loads asset list page
2. GET /api/v1/table-config/asset/schema/
   → render table with merged columns (default view, user overrides already applied)

3. User opens column-toggle menu
4. GET /api/v1/table-config/asset/preferences/visibility/
   → flat {col_key: bool} map to populate the toggle list

5. User hides "Condition" column
6. PATCH /api/v1/table-config/asset/preferences/visibility/asset_condition.name/
   Body: {"value": false}

7. User drags "Location" column to position 3
8. PATCH /api/v1/table-config/asset/preferences/order/location.name/
   Body: {"value": 3}
   → siblings are renumbered atomically

9. User resizes "Asset Name" column
10. PATCH /api/v1/table-config/asset/preferences/width/asset_name/
    Body: {"value": 320}

11. User clicks "Reset columns"
12. DELETE /api/v1/table-config/asset/preferences/
13. GET /api/v1/table-config/asset/schema/
    → full default column set restored
```

## Example: Named View (Template) Flow

```
1. User wants to save a "By Location" view from the current default layout
2. POST /api/v1/table-config/asset/views/clone/
   Body: {"source_view": "default", "target_view": "By Location"}
   → returns the new view row (preferences cloned from default)

3. User switches to the "By Location" view in the UI
4. GET /api/v1/table-config/asset/schema/?view=By+Location
   → schema merged with "By Location" preferences

5. User hides the "Cost" column in the "By Location" view
6. PATCH /api/v1/table-config/asset/preferences/visibility/financial_info_detail.purchase_value/?view=By+Location
   Body: {"value": false}
   → only the "By Location" row is updated; default is unaffected

7. User lists all saved views
8. GET /api/v1/table-config/asset/views/
   → [{"view_name": "default"}, {"view_name": "By Location"}]

9. User deletes the "By Location" view
10. DELETE /api/v1/table-config/asset/views/By%20Location/
    → 204 No Content
```

---

## Registered Table Names

| `table_name` | Description |
|---|---|
| `asset` | Asset listing table |

Additional tables are registered by calling `ModelTableConfigGenerator.generate_and_register()` in the relevant app's `AppConfig.ready()`.
