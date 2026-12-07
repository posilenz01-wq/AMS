# table_config — ColumnConfig & TableConfig Field Reference

---

## `ColumnConfig`

Defined in `registry.py`.  Describes a single column in a listing table.

| Field | Type | Default | Description |
|---|---|---|---|
| `key` | `str` | **required** | Dotted path the frontend uses to read the value from a row object. `"asset_name"` for a direct field, `"location.name"` for a nested FK field. |
| `label` | `str` | **required** | Human-readable column header shown in the UI. |
| `order` | `int` | **required** | Default display position (0-based, ascending). Space values by 10 (`10, 20, 30 …`) to leave room for future insertions without renumbering. |
| `cell_type` | `str` | `"textbox"` | Frontend rendering hint. See [Cell Types](#cell-types) below. |
| `sort_key` | `str` | `""` | Query parameter sent to the list API for `ORDER BY`. Empty string = column is not sortable. Typically the DB field name or `{fk_field}_id` for FK columns. |
| `filter_key` | `str` | `""` | Query parameter sent to the list API for filtering. Empty string = column is not filterable. |
| `filter_type` | `str` | `"text"` | Frontend filter widget type. See [filter-types.md](filter-types.md). |
| `filter_config` | `dict \| None` | `None` | Extra metadata for the filter widget (operators, async datasource, options list). Omitted from JSON response when `None`. |
| `visible` | `bool` | `True` | Default visibility. Can be overridden per user via `UserTablePreference`. |
| `width` | `int` | `180` | Default column width in pixels. Can be overridden per user. |
| `relation_type` | `str` | `"direct"` | Relationship of this column's data to the root model. `"direct"` — plain field on root model; `"fk"` — FK on root model (runtime filter uses `<filter_key>__id` with IN); `"o2o"` — field on a OneToOne related model; `"o2m"` — reverse FK, `.distinct()` applied automatically when filtered; `"annotation"` — queryset annotation, view must call `.annotate()` first. |

### Cell Types

| Value | Frontend rendering |
|---|---|
| `"textbox"` | Plain text string |
| `"number"` | Numeric value, right-aligned |
| `"date"` | Formatted date / datetime |
| `"boolean"` | Checkbox or Yes/No chip |
| `"badge"` | Coloured status badge |
| `"link"` | Clickable hyperlink |

---

## `TableConfig`

Defined in `registry.py`.  Describes the full static structure of a table.

| Field | Type | Default | Description |
|---|---|---|---|
| `name` | `str` | **required** | Slug identifier. Used in API URLs (`/table-config/<name>/schema/`) and in `UserTablePreference.table_name`. Must be unique across the registry. |
| `label` | `str` | **required** | Human-readable table title returned in the schema JSON. |
| `content_type_label` | `str` | **required** | `"app_label.model_name"` string used to resolve the Django `ContentType` pk. E.g. `"assets.asset"`. |
| `columns` | `list[ColumnConfig]` | `[]` | Ordered list of column definitions. `ColumnConfig` and `RuntimeFieldConfig` can be mixed freely. |
| `pagination` | `bool` | `True` | Whether the table is paginated. |
| `page_size` | `int` | `20` | Default number of rows per page. |
| `enable_multi_filter` | `bool` | `True` | Enables AND/OR compound filter construction in the frontend. |

---

## `RuntimeFieldConfig`

Defined in `resolvers.py`.  Drop-in replacement for `ColumnConfig` for annotated /
computed fields that have no backing DB column.

Has **identical fields to `ColumnConfig`**.  Use it when:

- The column value comes from a `queryset.annotate(...)` in the view.
- There is no corresponding `Model._meta.get_field()` entry.
- You cannot use `FilterConfigResolver.resolve()` (no real field to inspect).

### Example

```python
# In configs/asset.py
from apps.table_config.resolvers import RuntimeFieldConfig

RuntimeFieldConfig(
    key="depreciation_rate",
    label="Depreciation Rate (%)",
    order=220,
    cell_type="number",
    sort_key="depreciation_rate",
    filter_key="depreciation_rate",
    filter_type="number",
    filter_config={"operators": ["eq", "gt", "lt", "gte", "lte"]},
    width=160,
    visible=False,
)
```

---

## `TableConfigRegistry`

Singleton at `apps.table_config.registry.registry`.

| Method | Signature | Description |
|---|---|---|
| `register` | `(config: TableConfig) → None` | Registers a config by `config.name`. Calling this twice with the same name silently overwrites the previous entry. |
| `get` | `(name: str) → TableConfig \| None` | Returns the config or `None`. |
| `all` | `() → dict[str, TableConfig]` | Returns a snapshot dict of all registered configs keyed by table name. |

---

## `UserTablePreference` model

Defined in `models.py`.

| Field | Type | Description |
|---|---|---|
| `id` | UUID PK | Auto-generated. |
| `company` | FK → Company | Tenant isolation. Managed by `CompanyManager`. |
| `user` | FK → User | The preference owner. |
| `table_name` | `CharField(100)` | Matches `TableConfig.name`. |
| `preferences` | `JSONField` | Delta dict: `{col_key: {visible?, order?, width?}}`. |
| `created_at` | `DateTimeField` | Auto-set on creation. |
| `updated_at` | `DateTimeField` | Auto-updated on every save. |

Unique constraint: `(company, user, table_name)` — one preference record per user per table.
