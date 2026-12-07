# table_config — Overriding Columns, Table Settings, and FK Maps

---

## 1. Overriding a Single Column's Default Settings

Column defaults live in `configs/<table>.py`.  Change them there and restart the server.
No migration needed — static config is code, not DB data.

### Change default visibility

```python
# configs/asset.py
ColumnConfig(
    key="manufacturer.name",
    label="Manufacturer",
    order=110,
    # Before: visible=False
    visible=True,   # ← now visible by default for all users
    ...
)
```

> **User delta wins over static default.**  If a user previously hid the column,
> their `UserTablePreference` delta (`"visible": false`) will override your new
> default until they reset their preferences.

### Change default width

```python
ColumnConfig(
    key="asset_name",
    label="Asset Name",
    order=10,
    width=300,   # ← was 220
    ...
)
```

### Change default order

```python
# Moving "Status" to appear first
ColumnConfig(
    key="asset_status.name",
    label="Status",
    order=5,     # ← was 40; now before "Asset Name" (order=10)
    ...
)
```

> Re-ordering existing columns does not affect users who already have a saved
> `order` override in their `UserTablePreference`.

---

## 2. Hiding a Column by Default (but still filterable)

Set `visible=False` and keep `filter_key` populated.  The frontend can still use the
column for filtering even when it is hidden from the grid.

```python
ColumnConfig(
    key="serial_number",
    label="Serial Number",
    order=170,
    cell_type="textbox",
    sort_key="serial_number",
    filter_key="serial_number",   # ← still filterable
    filter_type="text",
    width=140,
    visible=False,                # ← hidden in grid, shown in column picker
)
```

---

## 3. Making a Column Non-Sortable or Non-Filterable

Set `sort_key=""` or `filter_key=""`:

```python
ColumnConfig(
    key="thumbnail_url",
    label="Image",
    order=15,
    cell_type="link",
    sort_key="",         # ← not sortable
    filter_key="",       # ← not filterable
    filter_type="text",
    width=80,
)
```

---

## 4. Overriding Table-Level Settings

All table-level settings are on `TableConfig` in `configs/<table>.py`.

### Change page size

```python
registry.register(
    TableConfig(
        name="asset",
        label="Asset Listing",
        content_type_label="assets.asset",
        columns=_COLUMNS,
        pagination=True,
        page_size=50,          # ← was 20
        enable_multi_filter=True,
    )
)
```

### Disable multi-filter (compound AND/OR filters)

```python
TableConfig(
    ...
    enable_multi_filter=False,   # ← disables the AND/OR filter builder
)
```

### Disable pagination entirely

```python
TableConfig(
    ...
    pagination=False,
)
```

---

## 5. Overriding the FK API Datasource URL

The `FilterConfigResolver` uses `_FK_API_MAP` in `resolvers.py` to generate
`filter_config.api_datasource`.  Override it there:

```python
# resolvers.py
_FK_API_MAP: dict[str, str] = {
    ...
    "Location": "/api/v1/master/locations/",   # change URL if endpoint moved
    "User":     "/api/v1/users/search/",       # use a dedicated search endpoint
}
```

---

## 6. Overriding `filter_config` for a Specific Column

When `FilterConfigResolver` produces a generic config but you need custom options
(e.g. a different `label_key`), assign the overridden config directly in the column
definition:

```python
# configs/asset.py — assigned_to column
ColumnConfig(
    key="assigned_to.email",
    label="Assigned To",
    order=100,
    cell_type="textbox",
    sort_key="assigned_to_id",
    filter_key="assigned_to",
    filter_type=_fk_assigned_type,
    filter_config={
        **(_fk_assigned_cfg or {}),   # spread the auto-resolved config
        "label_key": "email",         # override: show email instead of name
    },
    width=200,
    visible=False,
)
```

The `**spread` pattern keeps auto-resolved values (like `api_datasource`, `value_key`,
`multiple`, `async`) intact while selectively overriding only what you need.

---

## 7. Overriding the `content_type_label`

If the Django app label or model name changes (rare), update `content_type_label` in
the `TableConfig`:

```python
TableConfig(
    name="asset",
    content_type_label="assets.asset",   # "app_label.model_name"
    ...
)
```

If resolution fails (app not installed, typo), `content_type` is returned as `null`
in the schema JSON and a warning is logged.  The schema is still served.

---

## 8. Adding a New MPTT (Tree) Model

`FilterConfigResolver` renders FK fields to MPTT models as `"tree"` filter pickers.
It detects MPTT models by:

1. Checking `_MPTT_MODELS` frozenset in `resolvers.py`.
2. Checking `hasattr(related_model, "get_ancestors")` (duck-typing for django-mptt).

To register a new mptt model explicitly:

```python
# resolvers.py
_MPTT_MODELS: frozenset[str] = frozenset({
    "Location",
    "AssetCategory",
    "CostCenter",    # ← add your model class name
})
```

---

## 9. User-Level Overrides via the API

Individual users can override `visible`, `order`, and `width` via
`PATCH /api/v1/table-config/<table_name>/preferences/`.

These are the **only** three keys accepted.  The serializer (`UserTablePreferenceSerializer`)
rejects any other key with `400 Bad Request`.

To reset a user's preferences to code defaults:

```
DELETE /api/v1/table-config/<table_name>/preferences/
```

To inspect what a user has saved (admin/debug):

```python
from apps.table_config.models import UserTablePreference

prefs = UserTablePreference.objects.filter(
    user=some_user,
    table_name="asset",
).first()

print(prefs.preferences)
# {"asset_name": {"width": 300}, "manufacturer.name": {"visible": true}}
```

---

## 10. Renaming a Column Key

Column keys (`ColumnConfig.key`) are the contract between backend and frontend.
Renaming a key is a **breaking change** — the frontend must be updated simultaneously.

Steps:
1. Update `key` in `configs/<table>.py`.
2. Update all frontend references to the old key string.
3. Migrate existing `UserTablePreference` records that reference the old key.

```python
# One-off data migration example
from apps.table_config.models import UserTablePreference

for pref in UserTablePreference.objects.filter(table_name="asset"):
    if "old_key" in pref.preferences:
        pref.preferences["new_key"] = pref.preferences.pop("old_key")
        pref.save(update_fields=["preferences"])
```
