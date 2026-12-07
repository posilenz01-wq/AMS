# Custom Fields & Table User Preferences — Detailed Cookbook

This guide explains **exactly** how Custom Field (CF) columns are injected into a
table schema, how user preference overrides are stored and applied to them, and what
you need to know when adding or debugging CF-related table behaviour.

---

## 1. The Three-Layer Model

Every schema response is built from three layers merged at request time:

```
┌─────────────────────────────────────────────────────────┐
│  Layer 1 — Static Registry (Python, startup)            │
│  configs/asset.py  →  TableConfig  →  [ColumnConfig, …] │
│  Never contains custom fields — they are excluded        │
│  globally in ModelTableConfigGenerator (_GLOBAL_EXCLUDE) │
└──────────────────────────┬──────────────────────────────┘
                           │  merged at request time
┌──────────────────────────▼──────────────────────────────┐
│  Layer 2 — User Delta (DB, per request)                  │
│  UserTablePreference.preferences JSONField               │
│  {col_key: {visible?, order?, width?}, …}                │
│  One row per (user, table_name, platform, view_name)     │
└──────────────────────────┬──────────────────────────────┘
                           │  injected after static merge
┌──────────────────────────▼──────────────────────────────┐
│  Layer 3 — Custom Fields (DB, per request, per tenant)   │
│  CustomFieldDefinition.objects.filter(content_type=ct)   │
│  Scoped to current company via CompanyManager            │
│  User delta overrides applied here too (same dict)       │
└─────────────────────────────────────────────────────────┘
```

**Key rule:** Custom fields are **never** in the static registry. They are always
synthesised at request time from `CustomFieldDefinition` rows and then merged with the
user's preference delta in a single pass.

---

## 2. Column Key Format for Custom Fields

Every CF column is assigned a key of:

```
custom_fields_detail.<slug>
```

For example, a CF with slug `purchase_cost` gets key `custom_fields_detail.purchase_cost`.

This key is also the dictionary key used inside `UserTablePreference.preferences` to
store the user's overrides for that column.

```python
# schema_generator.py — _inject_custom_fields()
key        = f"custom_fields_detail.{slug}"   # used in schema + prefs delta
filter_key = f"custom_fields__{slug}"         # used by RuntimeDjangoFilterBackend
```

---

## 3. Step-by-Step: What Happens on GET /schema/

File: [schema_generator.py](../services/schema_generator.py)

### Step 1 — Load static config

```python
config = registry.get(table_name)       # e.g. "asset"
columns = copy.deepcopy(config.columns) # deep-copy: never mutate the singleton
```

### Step 2 — Load user preference delta

```python
preference = _get_preference(
    user=user, table_name=table_name, platform=platform, view_name=view_name
)
prefs_delta: dict = preference.preferences if preference else {}
```

`_get_preference` runs:

```python
UserTablePreference.objects
    .filter(user=user, table_name=table_name, platform=platform, view_name=view_name)
    .first()
```

`CompanyManager` automatically applies the tenant filter — no explicit company
lookup needed.

### Step 3 — Merge delta onto static columns

```python
for col in columns:
    override = prefs_delta.get(col.key, {})
    if "visible" in override:
        col.visible = override["visible"]
    if "order" in override:
        col.order = override["order"]
    if "width" in override:
        col.width = override["width"]
```

Only the three mutable properties (`visible`, `order`, `width`) are ever overridden.
Everything else (`cell_type`, `filter_key`, `sort_key`, …) is always from the static
config.

### Step 4 — Inject CF columns (Layer 3)

Called only when `config.content_type_label` is set (e.g. `"assets.asset"`):

```python
cf_columns = _inject_custom_fields(
    content_type_label=config.content_type_label,
    existing_columns=columns,
    prefs_delta=prefs_delta,  # ← same delta, CFs read from it by key
)
columns.extend(cf_columns)
```

See §4 below for the detail of this function.

### Step 5 — Sort and return

```python
columns.sort(key=lambda c: c.order)
```

All columns (static + CF) are sorted together by their effective `order` value
(already patched from `prefs_delta` in steps 3 and 4).

---

## 4. Deep Dive: `_inject_custom_fields`

File: [schema_generator.py](../services/schema_generator.py) — `_inject_custom_fields()`

### 4a. Resolve ContentType

```python
app_label, model_name = content_type_label.split(".", 1)
ct = ContentType.objects.get_by_natural_key(app_label, model_name)
```

### 4b. Query tenant-scoped definitions

```python
defs = (
    CustomFieldDefinition.objects
    .filter(content_type=ct, is_hidden=False)
    .select_related("list_master")
    .order_by("order")
)
```

`CompanyManager` on `CustomFieldDefinition` scopes this to the active tenant
automatically.

### 4c. Map field_type to column properties

```python
_CF_FIELD_TYPE_MAP = {
    "textbox":        ("textbox", "json_text",        ["icontains"]),
    "multiline_text": ("textbox", "json_text",        ["icontains"]),
    "email":          ("textbox", "json_text",        ["icontains"]),
    "numeric":        ("number",  "json_number",      ["exact", "gte", "lte"]),
    "decimal":        ("number",  "json_number",      ["exact", "gte", "lte"]),
    "date":           ("date",    "json_date",        ["exact", "gte", "lte"]),
    "choices":        ("textbox", "json_select",      []),
    "multi_choices":  ("textbox", "json_multiselect", []),
}
```

`mapping = _CF_FIELD_TYPE_MAP.get(field_type)` gives `(cell_type, filter_type, default_ops)`.

### 4d. Build filter_config for choice types

For `choices` and `multi_choices`, the filter widget uses an async datasource pointing
to the ListMaster options endpoint:

```python
if field_type in ("choices", "multi_choices") and definition.list_master:
    filter_config = {
        "multiple": field_type == "multi_choices",
        "async": True,
        "api_datasource": f"/api/v1/custom-forms/list-masters/{definition.list_master.id}/options/",
        "label_key": "label",
        "value_key": "id",
    }
```

This renders the same async-select widget as FK filter columns — no special frontend
code path for CF dropdowns.

### 4e. Apply user preference overrides

```python
key = f"custom_fields_detail.{slug}"

visible = True   # CFs visible by default (unlike many static columns)
width   = 180
order   = next_order  # after last static column

override = prefs_delta.get(key, {})
if "visible" in override:
    visible = override["visible"]
if "order" in override:
    order = override["order"]
if "width" in override:
    width = override["width"]
```

The same `prefs_delta` dict used in Step 3 is reused here — CF overrides live
alongside static column overrides in the same JSON blob.

### 4f. Construct `_CustomFieldColumn`

```python
col = _CustomFieldColumn(
    key=key,
    label=definition.label,
    order=order,
    cell_type=cell_type,
    sort_key=sort_key,       # "" for multi_choices (sorting disabled)
    filter_key=filter_key,   # "custom_fields__<slug>"
    filter_type=filter_type,
    filter_config=filter_config,
    visible=visible,
    width=width,
    relation_type="annotation",   # prevents .distinct() in filter backend
    is_mandatory=definition.is_mandatory,
    hint_text=definition.hint_text or "",
)
```

`relation_type="annotation"` is critical — it tells `RuntimeDjangoFilterBackend` not
to call `.distinct()` on the queryset when filtering by this column, which would
cause incorrect results for JSON key path filters.

---

## 5. Storing CF Preferences

### Model: `UserTablePreference`

File: [models.py](../models.py)

```python
class UserTablePreference(models.Model):
    user       = models.ForeignKey(User, ...)
    company    = models.ForeignKey("company.Company", ...)   # tenant isolation
    table_name = models.CharField(max_length=100)            # e.g. "asset"
    platform   = models.CharField(choices=Platform.choices)  # "web" | "mobile"
    view_name  = models.CharField(default="default")         # named view slot
    preferences = models.JSONField(default=dict)             # delta-only storage
```

### Delta format

All columns — static and CF — share the same `preferences` dict:

```json
{
  "asset_name": { "visible": false, "width": 300 },
  "custom_fields_detail.purchase_cost": { "width": 220 },
  "custom_fields_detail.warranty_date": { "visible": true, "order": 15 },
  "custom_fields_detail.condition":     { "visible": false }
}
```

Only overridden properties are stored. A column absent from the dict uses its
registered/synthesised default entirely.

### Saving a CF preference override

Use `PATCH /api/v1/table-config/<table_name>/preferences/`:

```json
{
  "custom_fields_detail.purchase_cost": { "width": 220, "visible": true }
}
```

The view merges incoming data onto the existing delta and saves:

```python
# views.py — TablePreferenceView.patch()
incoming = request.data.get("preferences", request.data)
merged   = {**pref.preferences, **incoming}
```

---

## 6. Known Limitation — Per-Operation Endpoint Validation

`preference_service._validate_field()` has a bypass for CF keys, but uses the
outdated `cf_` prefix rather than the actual `custom_fields_detail.` prefix:

```python
# preference_service.py — _validate_field()
def _validate_field(table_name: str, field_key: str) -> None:
    if field_key.startswith("cf_"):   # ← stale prefix, never matches CF keys
        return
    # ... registry lookup follows, which will reject CF keys
```

**Consequence:** saving CF preferences through the per-operation endpoints
(`PATCH /preferences/visibility/`, `/preferences/order/`, `/preferences/width/`)
will raise `ValidationError: Unknown field '...'` for CF column keys.

**Workaround:** always use the full-delta `PATCH /preferences/` endpoint for CF
column overrides. The per-operation endpoints work correctly for static columns only.

**Fix:** change the guard to:

```python
if field_key.startswith("custom_fields_detail."):
    return
```

---

## 7. End-to-End Example: Asset Table with a "Purchase Cost" CF

### Setup
- Table name: `asset`
- CF slug: `purchase_cost`, field_type: `decimal`
- `content_type_label` on `TableConfig`: `"assets.asset"`

### GET /api/v1/table-config/asset/schema/ response (excerpt)

```json
{
  "name": "asset",
  "columns": [
    { "key": "asset_name",   "visible": true,  "order": 10, ... },
    { "key": "asset_tag",    "visible": true,  "order": 20, ... },
    {
      "key":         "custom_fields_detail.purchase_cost",
      "label":       "Purchase Cost",
      "visible":     true,
      "order":       1010,
      "width":       180,
      "cell_type":   "number",
      "sort_key":    "custom_fields__purchase_cost",
      "filter_key":  "custom_fields__purchase_cost",
      "filter_type": "json_number",
      "filter_config": { "operators": ["exact", "gte", "lte"] },
      "relation_type": "annotation",
      "is_mandatory": false,
      "hint_text": ""
    }
  ]
}
```

### User hides the column

`PATCH /api/v1/table-config/asset/preferences/`

```json
{ "custom_fields_detail.purchase_cost": { "visible": false } }
```

Stored in DB:

```json
{ "custom_fields_detail.purchase_cost": { "visible": false } }
```

### Next GET /schema/ — column hidden

`_inject_custom_fields` reads `prefs_delta["custom_fields_detail.purchase_cost"]`,
finds `"visible": false`, sets `visible = False` on the synthesised column.
The returned schema column has `"visible": false`.

### User resets preferences

`DELETE /api/v1/table-config/asset/preferences/`

The `UserTablePreference` row is deleted. Next `GET /schema/` finds no delta;
all CF columns are synthesised with `visible=True` (the CF default).

---

## 8. Adding CF Support to a New Table

To make a new table inject CF columns into its schema:

1. **Set `content_type_label`** when registering the config:

   ```python
   # configs/supplier.py
   ModelTableConfigGenerator.generate_and_register(
       model_class=Supplier,
       name="supplier",
       label="Supplier Listing",
       content_type_label="suppliers.supplier",   # ← enables Layer 3 injection
       ...
   )
   ```

2. **Ensure the `Supplier` model has a `custom_fields` JSONField.**
   The `_inject_custom_fields` function queries `CustomFieldDefinition` by
   `content_type`; the model itself just needs the `custom_fields` storage field.

3. That's it. All CF columns defined for that `content_type` will appear
   automatically in the schema, user-preference overrides included.

---

## 9. Quick Reference — Key Files

| File | Responsibility |
|---|---|
| `services/schema_generator.py` | `generate_table_schema()`, `_inject_custom_fields()`, `_CustomFieldColumn` |
| `services/preference_service.py` | `get_merged_operation()`, `apply_single_field()`, `apply_bulk()`, `_validate_field()` |
| `models.py` | `UserTablePreference` — delta storage model |
| `views.py` | `TableSchemaView`, `TablePreferenceView`, `TablePreferenceOperationView` |
| `registry.py` | `TableConfigRegistry` — singleton holding static `TableConfig` objects |
| `configs/asset.py` | Asset table static config with `content_type_label="assets.asset"` |
| `apps/custom_forms/models.py` | `CustomFieldDefinition` — source of truth for CF metadata |
