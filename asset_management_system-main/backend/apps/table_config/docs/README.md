# table_config — Documentation Index

This folder contains all documentation for the `apps.table_config` Django application.

| Document | What it covers |
|---|---|
| [overview.md](overview.md) | Architecture, data-flow, and design decisions |
| [api-reference.md](api-reference.md) | REST API endpoints — request / response shapes |
| [column-config-reference.md](column-config-reference.md) | Every field on `ColumnConfig` / `TableConfig` |
| [extending.md](extending.md) | Step-by-step guide — add a new entity table |
| [overrides.md](overrides.md) | Overriding column settings, table settings, and FK maps |
| [filter-types.md](filter-types.md) | All `filter_type` values and their `filter_config` shape |

---

### Quick orientation

```
apps/table_config/
├── registry.py          # ColumnConfig, TableConfig dataclasses + singleton registry
├── resolvers.py         # FilterConfigResolver + RuntimeFieldConfig
├── models.py            # UserTablePreference (persists per-user, per-view delta)
├── serializers.py       # Validates preference patches; exposes view_name field
├── views.py             # TableSchemaView, TablePreferenceView, TablePreferenceOperationView,
│                        #   TablePreferenceFieldOperationView, TableViewListView,
│                        #   TableViewCloneView, TableViewDeleteView, EmptyOptionsView
├── urls.py              # URL wiring
├── apps.py              # registers configs at startup via ready()
├── configs/
│   └── asset.py         # "asset" table definition (the reference implementation)
├── services/
│   ├── schema_generator.py  # Core merge logic (static config + user delta + custom fields)
│   ├── preference_service.py # Preference CRUD + named view management (list/clone/delete)
│   ├── model_generator.py   # Derives TableConfig by introspecting a Django model class
│   ├── runtime_filter.py    # Builds & caches FilterSet classes from registry config
│   └── runtime_backends.py  # DRF filter backends for the ?cf=true path
```
└── docs/                # ← you are here
```
