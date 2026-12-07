# table_config — Filter Types Reference

Every `ColumnConfig` has a `filter_type` string and an optional `filter_config` dict.
The frontend uses these to render the correct filter widget.

---

## `text`

Simple string search (contains / starts-with).

```python
ColumnConfig(
    filter_type="text",
    filter_config=None,   # no extra config needed
)
```

No `filter_config` keys are defined for `text`.  The filter input is a single text
field.

---

## `number`

Numeric comparison with explicit operators.

```python
ColumnConfig(
    filter_type="number",
    filter_config={
        "operators": ["exact", "gt", "lt", "gte", "lte"]
    },
)
```

### `filter_config` keys

| Key | Type | Description |
|---|---|---|
| `operators` | `list[str]` | Subset of `["exact", "gt", "lt", "gte", "lte"]` to allow |

> **Note:** These values are Django ORM lookup expressions.  They are used
> directly as the `lookup_expr` when `RuntimeDjangoFilterBackend` builds the
> FilterSet (e.g. `?purchase_value__gte=1000`).  The default auto-resolved
> operators are `["exact", "gte", "lte", "gt", "lt"]`.

### Operator meanings

| Operator | Meaning |
|---|---|
| `exact` | Equal to |
| `gt` | Greater than |
| `lt` | Less than |
| `gte` | Greater than or equal |
| `lte` | Less than or equal |

---

## `date`

Date / datetime range picker.

```python
ColumnConfig(
    filter_type="date",
    filter_config={
        "operators": ["exact", "gte", "lte"]
    },
)
```

### `filter_config` keys

| Key | Type | Description |
|---|---|---|
| `operators` | `list[str]` | Subset of `["exact", "gte", "lte"]` to allow |

> **Note:** These are Django ORM `DateFilter` lookup expressions.  The
> backend builds `?{filter_key}__gte=2024-01-01` style query params from
> them.  The default auto-resolved operators are `["exact", "gte", "lte"]`.

### Operator meanings

| Operator | Meaning |
|---|---|
| `exact` | Exact date match |
| `gte` | Date is on or after value |
| `lte` | Date is on or before value |

---

## `boolean`

True / False toggle.

```python
ColumnConfig(
    filter_type="boolean",
    filter_config=None,
)
```

No `filter_config` needed.  Renders as a Yes / No / Any toggle.

---

## `select`

Dropdown or multi-select picker.  Two variants:

### Static options (CharField with choices)

`FilterConfigResolver` generates this automatically for fields with `choices`.

```python
ColumnConfig(
    filter_type="select",
    filter_config={
        "multiple": True,
        "options": [
            {"label": "Active", "value": "active"},
            {"label": "Disposed", "value": "disposed"},
        ]
    },
)
```

| Key | Type | Description |
|---|---|---|
| `multiple` | `bool` | Allow selecting multiple values |
| `options` | `list[{label, value}]` | Static options list |

### Async options (FK field, non-MPTT)

`FilterConfigResolver` generates this automatically for FK fields.

```python
ColumnConfig(
    filter_type="select",
    filter_config={
        "multiple": True,
        "async": True,
        "api_datasource": "/api/v1/master/asset-statuses/",
        "label_key": "name",
        "value_key": "id",
    },
)
```

| Key | Type | Description |
|---|---|---|
| `multiple` | `bool` | Allow selecting multiple values |
| `async` | `bool` | Options loaded from API at runtime |
| `api_datasource` | `str` | API endpoint URL to fetch options from |
| `label_key` | `str` | Key in API response object to display as label |
| `value_key` | `str` | Key in API response object to use as filter value |

---

## `tree`

Hierarchical (MPTT) tree picker.  Generated automatically for FK fields pointing to
models in `_MPTT_MODELS` (e.g. `Location`, `AssetCategory`).

```python
ColumnConfig(
    filter_type="tree",
    filter_config={
        "multiple": True,
        "async": True,
        "api_datasource": "/api/v1/master/locations/",
        "label_key": "name",
        "value_key": "id",
    },
)
```

Same `filter_config` shape as async `select`, but the frontend renders a
collapsible tree instead of a flat dropdown.

---

## How `FilterConfigResolver` chooses `filter_type`

`FilterConfigResolver.resolve(django_field)` inspects the Django model field at
startup and returns `(filter_type, filter_config)`:

| Django field type | `filter_type` | Notes |
|---|---|---|
| `ForeignKey`, `OneToOneField` → MPTT model | `"tree"` | MPTT detected via `_MPTT_MODELS` set or `hasattr(model, "get_ancestors")` |
| `ForeignKey`, `OneToOneField` → other model | `"select"` | Async, URL from `_FK_API_MAP` |
| `BooleanField` | `"boolean"` | |
| `IntegerField`, `DecimalField`, `FloatField`, etc. | `"number"` | All numeric types |
| `DateField`, `DateTimeField` | `"date"` | |
| `CharField` / `TextField` with `.choices` | `"select"` | Static options list |
| `CharField` / `TextField` without choices | `"text"` | |
| All other fields | `"text"` | Fallback |

---

## Declaring `filter_type` manually (bypassing the resolver)

You can skip `FilterConfigResolver` and declare `filter_type` and `filter_config`
directly on the `ColumnConfig`.  This is required for:

- Computed / annotated columns (`RuntimeFieldConfig`).
- Columns where the auto-resolved type or config is wrong.

```python
# Explicit number filter for an FK-resolved column
ColumnConfig(
    key="purchase_value",
    label="Purchase Value",
    order=130,
    filter_type="number",
    filter_config={"operators": ["eq", "gt", "lt", "gte", "lte"]},
    ...
)
```
