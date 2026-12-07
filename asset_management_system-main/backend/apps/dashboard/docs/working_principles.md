# Custom Dashboard — Working Principles

---

## 1. System Overview

The custom dashboard system lets each user create private, named dashboards and
populate them with chart widgets.  Each widget is a **self-describing query spec**:
it records what data to fetch (`data_source`), what to measure (`metric`), how to
group the results (`group_by`), and how to display them (`chart_type`, `sort_by`,
`top_n`).  No pre-aggregated data is stored — everything is computed at request time
from the live Django ORM.

```
┌──────────────────────────────────────────────────────────────────────────┐
│                            Custom Dashboard System                       │
│                                                                          │
│  ┌─────────────┐    owns    ┌──────────────────┐    has    ┌──────────┐  │
│  │    User     │ ─────────► │  UserDashboard   │ ─────────► │ Widget  │  │
│  └─────────────┘            └──────────────────┘           └──────────┘  │
│                                                                  │        │
│  ┌──────────────────────┐                                        │        │
│  │   CHART_SCHEMA       │ ◄── validates + resolves ─────────────┘        │
│  │  (chart_schema.py)   │                                                 │
│  └──────────────────────┘                                                 │
│                                                                           │
│  ┌──────────────────────┐                                                 │
│  │  ChartDataEngine     │ ◄── compute() called on GET /data/ ────────────┘│
│  │ (chart_data_engine.py│                                                  │
│  └──────────────────────┘                                                  │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Request Lifecycle

### 2.1 Widget Creation

```
Frontend                    API Layer                    Data Layer
   │                            │                            │
   │  POST /dashboards/          │                            │
   │  POST /dashboards/X/widgets/│                            │
   │ ──────────────────────────► │                            │
   │                            │  DashboardWidgetSerializer │
   │                            │  .validate()               │
   │                            │  ┌─────────────────────────┤
   │                            │  │ validate_widget_config()│  chart_schema.py
   │                            │  │ check data_source       │
   │                            │  │ check metric            │
   │                            │  │ check group_by (static) │
   │                            │  │ check date_grouping     │
   │                            │  └─────────────────────────┤
   │                            │  if group_by = "cf_*"      │
   │                            │  ┌─────────────────────────┤
   │                            │  │ ContentType lookup      │  PostgreSQL
   │                            │  │ CustomFieldDefinition   │
   │                            │  │ check field_type        │
   │                            │  └─────────────────────────┤
   │                            │  check filter keys         │
   │                            │  .save(dashboard, company) │
   │                            │  ──────────────────────────►
   │  201 Created               │                            │
   │ ◄────────────────────────── │                            │
```

### 2.2 Chart Data Retrieval

```
Frontend                    API Layer               ChartDataEngine             DB
   │                            │                        │                      │
   │  GET /widgets/X/data/       │                        │                      │
   │ ──────────────────────────► │                        │                      │
   │                            │  ownership check        │                      │
   │                            │  ChartDataEngine()      │                      │
   │                            │  .compute(widget,user)  │                      │
   │                            │ ──────────────────────► │                      │
   │                            │                        │  Base queryset        │
   │                            │                        │ ─────────────────────►│
   │                            │                        │  Role filter          │
   │                            │                        │  Widget filters       │
   │                            │                        │  group_by / metric    │
   │                            │                        │  date_grouping        │
   │                            │                        │  ORDER BY             │
   │                            │                        │ ◄─────────────────────│
   │                            │                        │  format_output()      │
   │                            │                        │  top_n slice          │
   │                            │ ◄────────────────────── │                      │
   │                            │  WidgetDataResponse     │                      │
   │  {labels, datasets, meta}   │  Serializer            │                      │
   │ ◄────────────────────────── │                        │                      │
```

---

## 3. ChartDataEngine Execution Pipeline

Every data source runs through the same 9-step pipeline.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                     ChartDataEngine.compute()                           │
│                                                                         │
│  widget.data_source ──► dispatch to per-source handler                  │
│                                                                         │
│  Step 1: Base queryset                                                  │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │  Model.objects.filter(company=..., is_active=True, ...)          │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                  │                                                      │
│  Step 2: Role filter  (skipped for admin users)                         │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │  .filter(location__in=..., asset_category__in=..., status__in=..)│   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                  │                                                      │
│  Step 3: Widget filters                                                 │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │  for dim, ids in widget.filters:                                 │   │
│  │      qs = qs.filter(**{filter_map[dim]: ids})                    │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                  │                                                      │
│  Step 4: Resolve group_by                                               │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │  system field  → get_group_by_fields(source, dim)                │   │
│  │                  → (value_field, label_field)                     │   │
│  │  cf_<slug>     → annotate(cf_group_value=KeyTextTransform(slug)) │   │
│  │                  → ("cf_group_value", None)                       │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                  │                                                      │
│  Step 5: Date grouping  (only if source supports it)                    │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │  annotate(date_bucket=TruncMonth/Week/Day/Year(date_field))      │   │
│  │  → value_field = "date_bucket", label_field = None               │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                  │                                                      │
│  Step 6: Metric annotation + GROUP BY                                   │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │  .values(value_field, label_field*)                              │   │
│  │  .annotate(value=Count("id") | Sum("purchase_value") | ...)      │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                  │                                                      │
│  Step 7: Sort                                                           │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │  value_desc / value_asc  → .order_by("-value") or .order_by("value")│ │
│  │  label_asc  / label_desc  → .order_by(label_field)  [DB, if set] │   │
│  │  label on CF / choices    → deferred to Python in _format_output  │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                  │                                                      │
│  Step 8: Evaluate queryset  →  list(qs)                                 │
│                  │                                                      │
│  Step 9: Format output                                                  │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │  Python label sort (CF / choices only)                           │   │
│  │  top_n slice  →  truncated=True when applied                     │   │
│  │  return {labels, datasets:[{label, data}], meta:{total,truncated}}│  │
│  └──────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 4. group_by Resolution Logic

```
widget.group_by
      │
      ├─ starts with "cf_"?
      │       │  YES
      │       └──► strip prefix → cf_slug
      │            annotate(cf_group_value = KeyTextTransform(cf_slug, "custom_field_data"))
      │            value_field = "cf_group_value"
      │            label_field = None
      │            (Python sort only — JSON strings have no ORM path)
      │
      └─ NO (system field)
              │
              └──► get_group_by_fields(data_source, dimension_id)
                       │
                       └──► scans CHART_SCHEMA[source]["group_by"]
                            returns (value_field, label_field)
                            e.g. ("location_id", "location__name")
                                 ("status", None)   ← choices field
```

**label_field = None** means the `value_field` is already the display string
(Django `choices` fields) or an annotation whose value is a string
(CF annotation, date_bucket). In both cases label sort cannot go to the DB.

---

## 5. Sort Strategy Decision Tree

```
widget.sort_by
      │
      ├─ "value_desc"  →  .order_by("-value")    [SQL]
      ├─ "value_asc"   →  .order_by("value")     [SQL]
      │
      ├─ "label_asc" or "label_desc"
      │       │
      │       ├─ label_field is NOT None  →  .order_by("±label_field")   [SQL]
      │       │     e.g. "location__name" → ORDER BY location.name ASC
      │       │
      │       └─ label_field IS None      →  sorted(zip(labels, values), ...)  [Python]
      │             e.g. choices field, cf_group_value, date_bucket
      │
      └─ (no sort)  →  DB natural order
```

---

## 6. Multi-Tenancy and Permission Flow

```
GET /widgets/<id>/data/
        │
        ├── get_current_company_id()       ← thread-local, set by CompanyMiddleware
        │       │
        │       └── all Model.objects queries automatically
        │           filter by current company (CompanyManager)
        │
        ├── ownership check
        │       UserDashboard.objects.get(id=..., user=request.user)
        │       → raises 404 for other users' dashboards
        │
        └── ChartDataEngine
                │
                ├── has_admin_role_access(user)?
                │       YES → no location/category/status restriction
                │       NO  → apply role_assignments filter to queryset
                │
                └── widget.filters → additional user-configured narrow
```

---

## 7. Custom Field group_by — Validation vs Runtime

```
Widget SAVE (serializer validation)          Widget DATA (engine runtime)
─────────────────────────────────────        ─────────────────────────────
"cf_warranty_status"                         "cf_warranty_status"
        │                                            │
        ▼                                            ▼
ContentType.get_by_natural_key(...)          annotate(cf_group_value=
        │                                      KeyTextTransform(
        ▼                                        "warranty_status",
CustomFieldDefinition.get(                       "custom_field_data"))
  slug="warranty_status",                          │
  content_type=ct)                                 ▼
        │                                    .values("cf_group_value")
        ▼                                    .annotate(value=Count("id"))
check field_type not in                             │
  {TEXTBOX, MULTILINE_TEXT, EMAIL}                  ▼
        │                                    rows with null cf_group_value
        ▼                                    are labelled "Unknown"
PASS → widget saved
```

> Note: The CF slug is only validated at save time, not at render time.
> If a `CustomFieldDefinition` is deleted or made non-chartable after a widget
> was saved, the engine will return rows grouped as `"Unknown"` for assets that
> have no value in `custom_field_data` for that slug.

---

## 8. Schema — Single Source of Truth

`chart_schema.py` is the single authoritative source for:

- Which data sources exist
- Which metrics are valid per source
- Which group_by dimensions are valid per source — **and the ORM field paths** for each
- Which filter keys are valid per source
- Whether date_grouping is supported and which `date_field` to truncate

The engine (`chart_data_engine.py`) reads ORM paths from the schema via
`get_group_by_fields()`, eliminating the need for parallel dictionaries.

```
chart_schema.py
  CHART_SCHEMA["asset"]["group_by"]
    [{"id": "location", "value_field": "location_id", "label_field": "location__name"}, ...]
             │
             │  get_group_by_fields("asset", "location")
             │         returns ("location_id", "location__name")
             ▼
chart_data_engine.py
  _resolve_group_by(widget)
    → value_field = "location_id"
    → label_field = "location__name"
    → cf_slug     = None
```

---

## 9. Adding a New Data Source (Checklist)

```
1. chart_schema.py
   └── Add entry to CHART_SCHEMA with:
       - label, metrics, group_by (with value_field + label_field),
         filterable_dimensions, date_grouping_supported, date_field,
         content_type_spec (or None)

2. models.py
   └── Add value to WidgetDataSource TextChoices

3. chart_data_engine.py
   └── Add _<source>_metrics dict
   └── Add _<source>_filter_map dict
   └── Add _<source>_data() handler method
   └── Register in _SOURCE_METRICS and in compute() dispatch dict

4. Run migrations (if WidgetDataSource choices changed in DB — Django
   stores TextChoices in CharField, no migration needed for choices-only
   changes, but confirm with makemigrations --check)
```

---

## 10. Deferred Features

| Feature         | Status  | Entry point when implementing |
|-----------------|---------|-------------------------------|
| `series_by`     | TODO    | See TODO comments in models.py, chart_schema.py, chart_data_engine.py, serializers.py |
| `advanced_filters` | TODO | See TODO in models.py (`filters` help_text), chart_data_engine.py `_apply_filters()`, serializers.py `_validate_filter_keys()` |
| `color_scheme`  | TODO    | See TODO in models.py (`color_scheme` help_text), chart_data_engine.py `_format_output()` |
| date_grouping (ASSET) | TODO | See TODO in chart_schema.py `CHART_SCHEMA["asset"]`, chart_data_engine.py `_asset_data()` |
| date_grouping (AUDIT/WORKFLOW) | TODO | See TODO in chart_schema.py |
| Data caching    | TODO    | See TODO in views.py `DashboardWidgetDataView` |
