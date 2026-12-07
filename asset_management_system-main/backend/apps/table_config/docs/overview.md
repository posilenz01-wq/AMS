# table_config — Architecture Overview

## 1. Purpose

`table_config` is the single source of truth for every data-grid in the application.  
It answers two questions per table:

1. **What columns exist, how are they ordered, and how can they be filtered / sorted?**  
   → answered by the *static* `TableConfig` registered at startup.
2. **What has *this* user changed about those columns?**  
   → answered by the *delta* stored in `UserTablePreference`.

These two layers are merged on every `GET /schema/` request and returned as a single
unified JSON blob the frontend consumes directly.

---

## 2. Two-Layer Architecture

```
┌──────────────────────────────────┐
│  Static layer (Python code)      │
│                                  │
│  configs/asset.py                │
│    └─► TableConfig (singleton)   │
│          └─► [ColumnConfig, …]   │
│                                  │
│  Lives in: registry.py           │
│  Loaded at: Django startup       │
└──────────────┬───────────────────┘
               │  deep-copied per request
               ▼
┌──────────────────────────────────┐
│  User delta layer (database)     │
│                                  │
│  UserTablePreference             │
│    preferences = {               │
│      "asset_name": {             │
│        "visible": false,         │
│        "width": 300              │
│      },                          │
│      "location.name": {          │
│        "order": 5                │
│      }                           │
│    }                             │
│                                  │
│  Lives in: models.py             │
│  One row per (company, user,     │
               table_name,        
               platform,          
               view_name)         
└──────────────┬───────────────────┘
               │  merged by schema_generator
               ▼
┌──────────────────────────────────┐
│  Unified schema JSON             │
│  returned by TableSchemaView     │
└──────────────────────────────────┘
```

**Key design decisions:**

- The static config is a Python singleton — never stored in the database.  
  Schema changes (add/rename/remove column) are code changes, reviewed via PRs.
- The delta stores **only overrides**, not the full column list.  
  Adding a new column to code automatically appears for all users without any migration.
- `CompanyManager` on `UserTablePreference` provides multi-tenant isolation for free.

---

## 3. Request / Response Lifecycle

```
Frontend                           Backend
─────────                          ───────
GET /api/v1/table-config/asset/schema/
                      │
                      ▼
            TableSchemaView.get()
                      │
                      ▼
            generate_table_schema(table_name, user, platform, view_name)
                      │
              ┌───────┴───────┐
              │               │
       registry.get()   UserTablePreference
       (static config)  .filter(user, table_name,
              │          platform, view_name)
              │               │
              └───────┬───────┘
                      │ deep-copy columns
                      │ apply visible/order/width overrides
                      │ sort by order
                      │ resolve ContentType pk
                      ▼
            {name, label, pagination,
             page_size, enable_multi_filter,
             content_type, updated_at,
             columns: [...]}
                      │
◄─────────────────────┘
```

---

## 4. Startup Registration Flow

```
Django runserver / gunicorn
        │
        ▼
apps.py → TableConfigConfig.ready()
        │
        ├── import apps.table_config.configs.asset   # side-effect import
        │       └── registry.register(TableConfig(...))
        │
        └── (future) import apps.table_config.configs.location
                    import apps.table_config.configs.supplier
                    ...
```

`AppConfig.ready()` is the **only** place table configs should be registered.  
Never call `registry.register()` at request time.

---

## 5. Multi-Tenancy

`UserTablePreference.objects` is a `CompanyManager`.  
All ORM operations automatically scope to the current tenant set in thread-local
storage by `apps.core.company_context`.  No explicit `company_id` filter is
required anywhere in `table_config` views or services.

---

## 6. Named Views

Each `UserTablePreference` row carries a `view_name` field (default: `"default"`).
Users can create multiple named view slots (e.g. `"By Location"`, `"By Category"`) for the same table, each holding an independent preference delta.

- **Creating a named view**: `POST /{table_name}/views/clone/` — copies the source view's delta into a new row with `view_name=target_view`.
- **Using a named view**: pass `?view=<view_name>` on any schema or preferences endpoint.
- **Deleting a named view**: `DELETE /{table_name}/views/<view_name>/` — removes the row permanently.
- **`"default"` is protected**: it cannot be deleted and cannot be a clone target (only a source).
- **Backward-compatible**: omitting `?view=` resolves to `"default"` on every endpoint.

---

## 7. Module Responsibilities

| Module | Responsibility |
|---|---|
| `registry.py` | Defines `ColumnConfig`, `TableConfig` dataclasses; holds the singleton `registry` |
| `resolvers.py` | `FilterConfigResolver` — maps Django field types to `filter_type`/`filter_config`; `RuntimeFieldConfig` for computed fields |
| `configs/asset.py` | Declares every column for the Asset table using `ModelTableConfigGenerator`; registers via `registry.register()` |
| `models.py` | `UserTablePreference` DB model — per-user, per-view delta storage (one row per company/user/table/platform/view_name) |
| `serializers.py` | Validates PATCH payloads (only `visible`, `order`, `width` keys allowed); exposes `view_name` as read-only field |
| `views.py` | `TableSchemaView` (GET schema), `TablePreferenceView` / `TablePreferenceOperationView` / `TablePreferenceFieldOperationView` (preference CRUD), `TableViewListView` / `TableViewCloneView` / `TableViewDeleteView` (named view management), `EmptyOptionsView` (FK fallback stub) |
| `urls.py` | URL patterns under `/api/v1/table-config/` |
| `services/schema_generator.py` | Merges static config + user delta (for the requested view_name) + custom fields → final JSON |
| `services/preference_service.py` | All preference mutation and read logic; `list_views`, `clone_view`, `delete_view` for named view management |
| `services/model_generator.py` | `ModelTableConfigGenerator` — derives a full `TableConfig` by introspecting a Django model class |
| `services/runtime_filter.py` | Builds and caches `FilterSet` classes from registry config; `build_custom_field_filterset` for JSONField custom fields |
| `services/runtime_backends.py` | `RuntimeDjangoFilterBackend`, `RuntimeOrderingBackend`, `CustomFieldFilterBackend` — DRF filter backends for the `?cf=true` path |
| `apps.py` | Triggers all `configs/*.py` imports on startup via `AppConfig.ready()` |
