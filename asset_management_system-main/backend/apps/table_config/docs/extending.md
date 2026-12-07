# table_config — Extending to a New Entity

This guide walks through everything needed to add a new table — for example, a
**Supplier** listing table — end-to-end.

There are two approaches:

| Approach | When to use |
|---|---|
| **`ModelTableConfigGenerator`** (recommended) | The table maps closely to a single Django model. The generator introspects fields automatically and you only customize what differs. |
| **Manual `ColumnConfig` list** | You need full control over every column (e.g. a highly denormalised report view with no backing model). |

---

## Approach A — Using `ModelTableConfigGenerator` (recommended)

`ModelTableConfigGenerator.generate_and_register` introspects the model class and
generates columns automatically.  Only exceptions (labels, visibility, patches) need
to be declared explicitly.

Create `backend/apps/table_config/configs/supplier.py`:

```python
"""
Supplier table configuration.
Registered at startup via TableConfigConfig.ready().
"""
from django.apps import apps
from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    Supplier = apps.get_model("suppliers", "Supplier")

    ModelTableConfigGenerator.generate_and_register(
        model_class=Supplier,
        name="supplier",
        label="Supplier Listing",
        # Fields to hide from the auto-generated set (additive to global defaults).
        exclude_fields={"notes", "internal_code"},
        # Columns that are visible on the first page load; all others hidden.
        visible_by_default={"supplier_name", "email", "country", "created_at"},
        # Override labels / widths after generation.
        column_patches={
            "country_detail.name": {"label": "Country", "width": 160},
        },
        page_size=25,
    )


_build()
```

See [api-reference.md](api-reference.md) and the `configs/asset.py` file for a
full list of available parameters.

---

## Approach B — Manual `ColumnConfig` list

Define every column by hand when the table doesn’t map neatly to one model.

```python
"""
Supplier table configuration.
Registered at startup via TableConfigConfig.ready().
"""
from django.apps import apps

from apps.table_config.registry import ColumnConfig, TableConfig, registry
from apps.table_config.resolvers import FilterConfigResolver, RuntimeFieldConfig


def _fk(field_name: str) -> tuple:
    """Resolve filter_type + filter_config for a FK field on the Supplier model."""
    Supplier = apps.get_model("suppliers", "Supplier")  # adjust app label
    return FilterConfigResolver.resolve(Supplier._meta.get_field(field_name))


_fk_country_type, _fk_country_cfg = _fk("country")

_COLUMNS = [
    # -----------------------------------------------------------------------
    # Identity
    # -----------------------------------------------------------------------
    ColumnConfig(
        key="supplier_name",
        label="Supplier Name",
        order=10,
        cell_type="textbox",
        sort_key="supplier_name",
        filter_key="supplier_name",
        filter_type="text",
        width=220,
    ),
    ColumnConfig(
        key="supplier_code",
        label="Code",
        order=20,
        cell_type="textbox",
        sort_key="supplier_code",
        filter_key="supplier_code",
        filter_type="text",
        width=120,
    ),
    ColumnConfig(
        key="email",
        label="Email",
        order=30,
        cell_type="textbox",
        sort_key="email",
        filter_key="email",
        filter_type="text",
        width=200,
    ),

    # -----------------------------------------------------------------------
    # FK — Country
    # -----------------------------------------------------------------------
    ColumnConfig(
        key="country.name",
        label="Country",
        order=40,
        cell_type="textbox",
        sort_key="country_id",
        filter_key="country",
        filter_type=_fk_country_type,
        filter_config=_fk_country_cfg,
        width=160,
    ),

    # -----------------------------------------------------------------------
    # Timestamps
    # -----------------------------------------------------------------------
    ColumnConfig(
        key="created_at",
        label="Created At",
        order=50,
        cell_type="date",
        sort_key="created_at",
        filter_key="created_at",
        filter_type="date",
        filter_config={"operators": ["exact", "gte", "lte"]},
        width=160,
        visible=False,
    ),
]

registry.register(
    TableConfig(
        name="supplier",
        label="Supplier Listing",
        content_type_label="suppliers.supplier",   # "app_label.model_name"
        columns=_COLUMNS,
        pagination=True,
        page_size=25,
        enable_multi_filter=True,
    )
)
```

---

## Step 1 — Create the config file (Approach A or B)

Using `ModelTableConfigGenerator` (Approach A above) is recommended.  If you
need full manual control, create `backend/apps/table_config/configs/supplier.py`
with the manual `ColumnConfig` list shown in Approach B, **then continue with
the steps below which apply to both approaches**.

> **Order spacing:** Use multiples of 10 (`10, 20, 30, …`).  
> This leaves space to insert columns between existing ones without renumbering.

---

## Step 2 — Register at startup

Open `backend/apps/table_config/apps.py` and add the import:

```python
def ready(self):
    import apps.table_config.configs.asset     # noqa: F401
    import apps.table_config.configs.supplier  # noqa: F401  ← add this line
```

The import is a **side-effect import** — `registry.register()` is called at module
level inside the config file, so importing it is enough.

---

## Step 3 — Add the new model to `_FK_API_MAP` (if it's used as a FK target)

If `Supplier` will appear as a FK column on *other* tables (e.g. the Asset table has
a `supplier` FK), open `resolvers.py` and add an entry:

```python
_FK_API_MAP: dict[str, str] = {
    ...
    "Supplier": "/api/v1/suppliers/",   # ← add this
}
```

`FilterConfigResolver` uses this map to generate the `api_datasource` URL inside
`filter_config` for `select` / `tree` filter widgets.

---

## Step 4 — Verify the endpoint works

```bash
curl -H "Authorization: Bearer <token>" \
     http://localhost:8000/api/v1/table-config/supplier/schema/
```

Expected: a 200 response with the supplier column list.  
`404` means the slug in the URL doesn't match `TableConfig.name`.

---

## Step 5 — (Optional) Add to the frontend API slice

In the frontend, add a `useGetTableSchemaQuery` call with `"supplier"` as the
argument, following the same pattern used for `"asset"`.

---

## Checklist

- [ ] `configs/supplier.py` created (via `ModelTableConfigGenerator` or manual `ColumnConfig` list).
- [ ] `apps.py` `ready()` imports the new config file.
- [ ] FK targets mapped in `_FK_API_MAP` in `resolvers.py`.
- [ ] `content_type_label` matches the actual Django app label and model name.
- [ ] Order values are multiples of 10.
- [ ] Any computed/annotated columns use `RuntimeFieldConfig` instead of `ColumnConfig`.
- [ ] Frontend consumes `/table-config/supplier/schema/` for initial column setup.

---

## Handling Computed / Annotated Columns

If your view annotates the queryset (e.g. `queryset.annotate(total_assets=Count("asset"))`),
there is no real model field to inspect.  Use `RuntimeFieldConfig`:

```python
from apps.table_config.resolvers import RuntimeFieldConfig

RuntimeFieldConfig(
    key="total_assets",
    label="Total Assets",
    order=60,
    cell_type="number",
    sort_key="total_assets",         # must match the annotation name
    filter_key="total_assets",       # must match the filter backend param
    filter_type="number",
    filter_config={"operators": ["exact", "gt", "lt", "gte", "lte"]},
    width=140,
)
```

`RuntimeFieldConfig` is drop-in compatible with `ColumnConfig` — you can mix both
in the same `_COLUMNS` list.

---

## Adding a New FK Model to the Resolver Map

The resolver auto-detects FK fields and generates async-select or tree-picker
filter configs.  For the `api_datasource` URL to be correct, the related model class
name must exist in `_FK_API_MAP` inside `resolvers.py`.

```python
# resolvers.py  —  extend as needed
_FK_API_MAP: dict[str, str] = {
    "Location":       "/api/v1/master/locations/",
    "AssetCategory":  "/api/v1/assets/categories/",
    # ...
    "Supplier":       "/api/v1/suppliers/",    # ← new entry
    "Country":        "/api/v1/master/countries/",
}
```

If a model is **not** in the map, the resolver falls back to `/api/v1/<modelname_lower>s/`
which may or may not be correct.  Always add an explicit entry for accuracy.
