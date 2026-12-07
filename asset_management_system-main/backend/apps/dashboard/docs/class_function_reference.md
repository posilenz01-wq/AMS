# Custom Dashboard — Class and Function Reference

---

## File Map

```
backend/apps/dashboard/
├── models.py                       — DB models
├── serializers.py                  — DRF serializers + validation
├── views.py                        — API views
├── urls.py                         — URL patterns
└── services/
    ├── chart_schema.py             — schema + ORM field contract
    └── chart_data_engine.py        — query execution engine
```

---

## models.py

### Enums

#### `WidgetDataSource(TextChoices)`
Defines the entity type a widget draws data from.

| Value      | Label                  |
|------------|------------------------|
| `asset`    | Asset                  |
| `transfer` | Asset Transfer         |
| `disposal` | Asset Disposal         |
| `audit`    | Audit                  |
| `workflow` | Workflow               |
| `activity` | Activity / Schedule    |

---

#### `WidgetChartType(TextChoices)`
Presentation type.

| Value  | Label       |
|--------|-------------|
| `bar`  | Bar Chart   |
| `pie`  | Pie Chart   |
| `line` | Line Chart  |
| `area` | Area Chart  |

---

#### `DateGrouping(TextChoices)`
Time-bucket granularity for date-aware group_by dimensions.

| Value   | Label |
|---------|-------|
| `day`   | Day   |
| `week`  | Week  |
| `month` | Month |
| `year`  | Year  |

Only meaningful when `CHART_SCHEMA[source]["date_grouping_supported"]` is `True`.

---

#### `SortBy(TextChoices)`
Controls result ordering.

| Value        | DB ORDER BY           | Python fallback? |
|--------------|-----------------------|-----------------|
| `value_desc` | `ORDER BY value DESC` | No              |
| `value_asc`  | `ORDER BY value ASC`  | No              |
| `label_asc`  | `ORDER BY label_field ASC` | Yes — CF/choices/date_bucket only |
| `label_desc` | `ORDER BY label_field DESC` | Yes — CF/choices/date_bucket only |

---

### `UserDashboard`

A private, named dashboard owned by a single user within a company.

| Field       | Type              | Notes |
|-------------|-------------------|-------|
| `id`        | UUIDField (PK)    | Auto-generated. |
| `company`   | FK → Company      | Set by view from `get_current_company_id()`. |
| `user`      | FK → User         | Set by view from `request.user`. |
| `name`      | CharField(100)    | Unique per user+company (DB constraint). |
| `description` | TextField       | Optional. |
| `created_at` | DateTimeField    | Auto. |
| `updated_at` | DateTimeField    | Auto. |
| `objects`   | CompanyManager    | Automatically filters by current company. |

**Constraint:** `unique_dashboard_name_per_user_company` on `(user, company, name)`.

**Related names:**
- `company.user_dashboards` → all dashboards for a company
- `user.custom_dashboards` → all dashboards for a user
- `dashboard.widgets` → all `DashboardWidget` instances

---

### `DashboardWidget`

A single chart widget attached to a `UserDashboard`.

| Field         | Type                 | Notes |
|---------------|----------------------|-------|
| `id`          | UUIDField (PK)       | Auto-generated. |
| `dashboard`   | FK → UserDashboard   | `related_name="widgets"`. Cascade delete. |
| `company`     | FK → Company         | Set by view. |
| `title`       | CharField(200, blank) | Display label. Auto-generated from data_source+group_by if blank. |
| `data_source` | CharField(choices=WidgetDataSource) | Required. |
| `chart_type`  | CharField(choices=WidgetChartType) | Default `bar`. |
| `metric`      | CharField(100)       | Y-axis aggregation ID. Must be valid per schema. |
| `group_by`    | CharField(100)       | X-axis dimension ID or `cf_<slug>`. Must be valid per schema. |
| `date_grouping` | CharField(choices=DateGrouping, null) | Time bucket. Only for date-supporting sources. |
| `filters`     | JSONField(default=dict) | `{dimension_id: [ids]}`. Pre-set query narrowing. |
| `sort_by`     | CharField(choices=SortBy) | Default `value_desc`. |
| `top_n`       | PositiveSmallIntegerField(null) | Limit to top N rows. Null = all. |
| `show_legend` | BooleanField         | Default `True`. |
| `color_scheme`| CharField(50, null)  | Stored. Not yet applied by engine (TODO). |
| `position`    | IntegerField         | Default `0`. Ordering within dashboard. |
| `created_at`  | DateTimeField        | Auto. |
| `updated_at`  | DateTimeField        | Auto. |
| `objects`     | CompanyManager       | Auto-filters by company. |

---

## chart_schema.py

Single source of truth for widget configuration contracts.
Consumed by the serializer (validation), the engine (ORM path resolution),
and the schema view (frontend discovery).

### `CHART_SCHEMA: dict`

Top-level dict keyed by data source ID.  Each entry:

```python
{
    "label": str,                    # Human-readable name
    "metrics": [                     # Valid Y-axis options
        {"id": str, "label": str}
    ],
    "group_by": [                    # Valid X-axis / dimension options
        {
            "id": str,               # Dimension identifier used in widgets
            "label": str,            # Human-readable label for UI
            "value_field": str,      # ORM field path for .values() GROUP BY
            "label_field": str|None  # ORM path for human-readable name; None for
                                     # choices fields (value_field IS the label)
        }
    ],
    "filterable_dimensions": [       # Keys allowed in widget.filters
        {"id": str, "label": str}
    ],
    "date_grouping_supported": bool, # Whether DateGrouping is meaningful
    "date_field": str|None,          # ORM field path for Trunc* functions
    "content_type_spec": dict|None,  # {"app_label": str, "model": str}
                                     # for CustomFieldDefinition lookup;
                                     # None = CF group_by not supported
}
```

---

### Helper functions

#### `get_schema() → dict`
Returns the full `CHART_SCHEMA` dict.
Used by `ChartSchemaView` to build the API response.

---

#### `get_valid_metrics(data_source: str) → list[str]`
Returns list of valid metric IDs for a source.

```python
get_valid_metrics("asset")
# ["count", "purchase_value_sum", "current_value_sum"]
```

---

#### `get_valid_group_by(data_source: str) → list[str]`
Returns list of valid static group_by dimension IDs. Does **not** include
`cf_<slug>` values — those are resolved dynamically.

```python
get_valid_group_by("asset")
# ["location", "department", "asset_status", "asset_category", "asset_condition"]
```

---

#### `get_group_by_fields(data_source: str, dimension_id: str) → tuple[str, str|None]`
Returns `(value_field, label_field)` ORM paths for a dimension.

```python
get_group_by_fields("asset", "location")
# ("location_id", "location__name")

get_group_by_fields("transfer", "status")
# ("status", None)
```

Raises `KeyError` when `dimension_id` is not found.
Used exclusively by `ChartDataEngine._resolve_group_by()`.

---

#### `get_valid_filter_keys(data_source: str) → list[str]`
Returns list of valid filter dimension IDs for a source.

```python
get_valid_filter_keys("asset")
# ["location", "department", "asset_status", "asset_category"]
```

---

#### `is_date_grouping_supported(data_source: str) → bool`
Returns `True` when the source supports `DateGrouping` bucketing.

---

#### `get_metric_label(data_source: str, metric_id: str) → str`
Returns the human-readable label for a metric. Falls back to `"Value"`.

```python
get_metric_label("asset", "purchase_value_sum")
# "Total Purchase Value"
```

---

#### `validate_widget_config(data_source, metric, group_by, date_grouping=None) → None`
Validates the combination is legal. Raises `rest_framework.exceptions.ValidationError`
on any invalid input.

- Validates `data_source` exists in schema.
- Validates `metric` is in `get_valid_metrics(data_source)`.
- Validates `group_by` is in `get_valid_group_by(data_source)` **or** starts with `cf_`.
- Validates `date_grouping` is only set when `is_date_grouping_supported(data_source)`.

Called by `DashboardWidgetSerializer.validate()`.

---

## chart_data_engine.py

### Module-level constants

#### `_DATE_TRUNC_FUNCS: dict`
Maps `DateGrouping` string values to Django ORM truncation functions.

```python
{"day": TruncDay, "week": TruncWeek, "month": TruncMonth, "year": TruncYear}
```

---

#### `_ASSET_METRICS`, `_TRANSFER_METRICS`, `_DISPOSAL_METRICS`, `_AUDIT_METRICS`, `_WORKFLOW_METRICS`, `_ACTIVITY_METRICS`
Per-source dicts mapping metric IDs to **zero-argument lambda factories** that return
a Django annotation expression.

```python
_ASSET_METRICS = {
    "count":              lambda: Count("id"),
    "purchase_value_sum": lambda: Coalesce(Sum("purchase_value"), Decimal("0")),
    "current_value_sum":  lambda: Coalesce(Sum("current_value"), Decimal("0")),
}
```

Using lambdas (not direct expressions) ensures each call produces a fresh
annotation object, avoiding Django's expression reuse issues.

---

#### `_SOURCE_METRICS: dict`
Aggregates all per-source metric dicts, keyed by source ID.

---

#### `_ASSET_FILTER_MAP`, `_TRANSFER_FILTER_MAP`, `_DISPOSAL_FILTER_MAP`, `_AUDIT_FILTER_MAP`, `_WORKFLOW_FILTER_MAP`, `_ACTIVITY_FILTER_MAP`
Per-source dicts mapping filterable dimension IDs to Django ORM `__in` filter kwargs.

```python
_ASSET_FILTER_MAP = {
    "location":       "location_id__in",
    "department":     "department_id__in",
    "asset_status":   "asset_status_id__in",
    "asset_category": "asset_category_id__in",
}
```

---

#### `_SOURCE_FILTER_MAP: dict`
Aggregates all per-source filter maps.

---

### `ChartDataEngine`

The central computation class.  Stateless — create a new instance per request.

#### `compute(widget, user, company_id: str) → dict`

Entry point.  Dispatches to the per-source handler based on `widget.data_source`.

**Parameters:**
- `widget` — `DashboardWidget` instance
- `user` — authenticated `User` instance
- `company_id` — UUID string of the current company

**Returns:**
```python
{
    "labels":   list[str],
    "datasets": [{"label": str, "data": list[float|int]}],
    "meta":     {"total": int, "truncated": bool},
}
```

**Raises:** `ValidationError` when `widget.data_source` is not in the dispatch table.

---

#### `_get_role_ids(user) → tuple[set, set, set]`

Returns `(location_ids, category_ids, status_ids)` sets derived from the user's
`role_assignments`. Used to restrict the base queryset for non-admin users.

---

#### `_apply_filters(qs, widget, filter_map: dict) → QuerySet`

Applies `widget.filters` (`{dimension_id: [ids]}`) as `__in` lookups using the
source's `filter_map`.  Unknown dimension keys are **logged and skipped** (not
raised) so that schema changes do not break existing saved widgets.

---

#### `_apply_date_grouping(qs, widget, date_field: str) → tuple[QuerySet, str|None]`

When `widget.date_grouping` is set and `date_field` is not None, annotates the
queryset with `date_bucket=TruncXxx(date_field)`.

Returns `(qs, "date_bucket")` when applied, `(qs, None)` otherwise.
The caller is responsible for replacing `value_field` with `"date_bucket"` when
the second element is not `None`.

---

#### `_resolve_group_by(widget) → tuple[str, str|None, str|None]`

Maps `widget.group_by` to `(value_field, label_field, cf_slug)`.

| Condition | value_field | label_field | cf_slug |
|-----------|-------------|-------------|---------|
| System field with FK | e.g. `"location_id"` | e.g. `"location__name"` | `None` |
| System field (choices) | e.g. `"status"` | `None` | `None` |
| `cf_<slug>` | `"cf_group_value"` | `None` | `"<slug>"` |

Reads ORM paths from `CHART_SCHEMA` via `get_group_by_fields()`.
Raises `ValidationError` for unrecognised static dimensions.

---

#### `_annotate_cf_group_by(qs, cf_slug: str) → QuerySet`

Annotates the queryset with:
```python
qs.annotate(cf_group_value=KeyTextTransform(cf_slug, "custom_field_data"))
```

Assumes the queryset model has a `custom_field_data` JSONField
(from `CustomFieldModelMixin`).

---

#### `_apply_metric_annotation(qs, widget, metric_map: dict, value_field: str, label_field: str|None = None) → QuerySet`

Groups by `value_field` (and `label_field` when set) and annotates with the
chosen metric.

```python
qs.values(value_field, label_field).annotate(value=metric_factory())
```

Both `value_field` and `label_field` are included in the `GROUP BY` so that
the human-readable name travels with each row — no follow-up query needed.

Raises `ValidationError` for unrecognised metric IDs.

---

#### `_apply_sort(qs, widget, label_field: str|None = None) → QuerySet`

Applies `ORDER BY` in SQL when possible.

| `sort_by`    | `label_field` | Action |
|--------------|---------------|--------|
| `value_desc` | any           | `.order_by("-value")` |
| `value_asc`  | any           | `.order_by("value")` |
| `label_asc`  | not None      | `.order_by(label_field)` |
| `label_desc` | not None      | `.order_by(f"-{label_field}")` |
| `label_asc`  | None          | No-op — deferred to Python |
| `label_desc` | None          | No-op — deferred to Python |

---

#### `_format_output(rows, value_field, label_field, widget, metric_label) → dict`

Converts annotated queryset rows into the standard chart payload.

1. Iterates rows, builds `labels` and `values` lists.
   - Uses `label_field` for display string when not None; falls back to `value_field`.
   - `None` row values become `"Unknown"`.
2. **Python label sort** — only when `sort_by` is `label_*` AND `label_field is None`
   (i.e., DB could not sort). For system fields with a named `label_field`, the DB
   already sorted, so this step is a no-op.
3. `top_n` slice — sets `truncated=True` when applied.

---

#### Per-source handlers

Each handler follows the same structure.  All model imports are **inline** to
avoid circular imports.

| Method | Model imported | Soft-delete filter |
|--------|---------------|--------------------|
| `_asset_data` | `apps.assets.models.Asset` | `is_active=True, is_disposed=False` |
| `_transfer_data` | `apps.assets.transfers.models.AssetTransferRequest` | None |
| `_disposal_data` | `apps.assets.disposals.models.AssetDisposalRequest` | None |
| `_audit_data` | `apps.audits.models.AuditRequest` | None |
| `_workflow_data` | `apps.workflows.models_transaction.WorkflowTransaction` | None |
| `_activity_data` | `apps.schedule.models.Activity` | None |

> Role filtering (`_get_role_ids`) is currently only applied in `_asset_data`.
> Add equivalent logic to other handlers when role-based visibility is required
> for those sources.

---

## serializers.py

### `UserDashboardSerializer(ModelSerializer)`

Handles `UserDashboard` create / update / list.

| Field          | Writable | Notes |
|----------------|----------|-------|
| `id`           | No       | UUID. |
| `name`         | Yes      | Validated by DB unique constraint. |
| `description`  | Yes      | Optional. |
| `widget_count` | No       | `SerializerMethodField` → `obj.widgets.count()`. |
| `created_at`   | No       | Auto. |
| `updated_at`   | No       | Auto. |

`user` and `company` are set by the view via `serializer.save(user=..., company_id=...)`.

---

### `DashboardWidgetSerializer(ModelSerializer)`

Handles `DashboardWidget` create / update / list with full cross-field validation.

#### `validate(attrs) → attrs`
Orchestrates cross-field validation for create and partial update.

On partial update, falls back to `self.instance.<field>` for any field not in the
incoming payload before running validation.

Calls in order:
1. `validate_widget_config()` — schema-level source/metric/group_by/date_grouping check
2. `_validate_custom_field_group_by()` — when `group_by.startswith("cf_")`
3. `_validate_filter_keys()` — when `filters` is non-empty

---

#### `_validate_custom_field_group_by(data_source, group_by) → None`

Resolves `cf_<slug>` against `CustomFieldDefinition`.

1. Extracts slug (strips `"cf_"` prefix).
2. Reads `content_type_spec` from `CHART_SCHEMA[data_source]`; raises if `None`.
3. `ContentType.objects.get_by_natural_key(app_label, model)` — raises on failure.
4. `CustomFieldDefinition.objects.get(slug=slug, content_type=ct)` — raises 400 if not found.
5. Rejects if `cf.field_type` in `{TEXTBOX, MULTILINE_TEXT, EMAIL}`.

---

#### `_validate_filter_keys(data_source, filters) → None`

Checks that all keys in `filters` exist in `get_valid_filter_keys(data_source)`.
Raises `ValidationError` listing all invalid keys.

---

### `WidgetDataResponseSerializer(Serializer)`

Read-only serializer for the chart data payload.

| Field      | Type                          |
|------------|-------------------------------|
| `labels`   | `ListField(child=CharField)`  |
| `datasets` | `ListField(child=DictField)`  |
| `meta`     | `DictField`                   |

Used only to validate and serialize the dict returned by `ChartDataEngine.compute()`.

---

## views.py

### Module-level helpers

#### `_get_dashboard_for_user(dashboard_id, user) → UserDashboard`
Fetches a `UserDashboard` filtered by both `id` and `user`.  
Raises `NotFound` if not found — prevents leaking existence of other users' dashboards.

#### `_get_widget_for_dashboard(widget_id, dashboard) → DashboardWidget`
Fetches a `DashboardWidget` filtered by both `id` and `dashboard`.  
Raises `NotFound` if not found.

---

### `UserDashboardListCreateView(ListCreateAPIView)`

| Method | Action |
|--------|--------|
| `GET`  | Returns `UserDashboard.objects.filter(user=request.user).order_by("name")` |
| `POST` | Creates dashboard; sets `user=request.user, company_id=get_current_company_id()` |

---

### `UserDashboardDetailView(RetrieveUpdateDestroyAPIView)`

| Method   | Action |
|----------|--------|
| `GET`    | Retrieve via `_get_dashboard_for_user()` |
| `PUT`    | Full update |
| `PATCH`  | Partial update |
| `DELETE` | Delete (cascades to widgets) |

`get_object()` delegates to `_get_dashboard_for_user()`.

---

### `DashboardWidgetListCreateView(APIView)`

| Method | Action |
|--------|--------|
| `GET`  | Returns `dashboard.widgets.order_by("position")` |
| `POST` | Validates, then saves with `dashboard=dashboard, company_id=...` |

---

### `DashboardWidgetDetailView(APIView)`

| Method   | Action |
|----------|--------|
| `GET`    | Retrieve via `_get_widget()` |
| `PUT`    | Full update, re-validates all fields |
| `PATCH`  | Partial update |
| `DELETE` | Delete widget |

---

### `DashboardWidgetDataView(APIView)`

| Method | Action |
|--------|--------|
| `GET`  | Calls `ChartDataEngine().compute(widget, request.user, company_id)`, validates with `WidgetDataResponseSerializer`, returns result. |

---

### `ChartSchemaView(APIView)`

| Method | Action |
|--------|--------|
| `GET`  | Builds schema dict from `CHART_SCHEMA`, appends live CF group_by options per source, returns JSON. |

#### `_build_schema(company_id) → dict`
Iterates `CHART_SCHEMA`, copies static fields, appends CF options from
`_get_custom_field_group_by_options()` to `group_by` when `content_type_spec` is set.

#### `_get_custom_field_group_by_options(content_type_spec, company_id) → list`
Queries `CustomFieldDefinition` filtered by:
- `company_id`
- `content_type` (resolved from spec)
- `field_type__in` chartable types (`numeric, decimal, choices, multi_choices, date`)
- `is_hidden=False`

Returns list of `{"id": "cf_<slug>", "label": "<label> (Custom Field)"}` dicts.
Returns `[]` silently on `ContentType` resolution failure (logs a warning).
