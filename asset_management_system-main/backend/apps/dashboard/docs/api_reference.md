# Custom Dashboard — API Reference

All endpoints are prefixed with `/api/v1/dashboard/` (mounted in `dashboard/urls.py`).
Authentication is required on every endpoint (`IsAuthenticated`).
Company context is resolved automatically from the request via `get_current_company_id()`.

---

## Chart Schema

### `GET /api/v1/dashboard/chart-schema/`

Returns the full set of data sources, metrics, group-by dimensions, and filterable
dimensions available to the current company.  Custom-field group-by options are
injected dynamically per data source based on the company's active
`CustomFieldDefinition` records.

**Response**

```json
{
  "asset": {
    "label": "Asset",
    "metrics": [
      { "id": "count",              "label": "Total Assets" },
      { "id": "purchase_value_sum", "label": "Total Purchase Value" },
      { "id": "current_value_sum",  "label": "Total Current Value" }
    ],
    "group_by": [
      { "id": "location",       "label": "Location",   "value_field": "location_id",       "label_field": "location__name" },
      { "id": "department",     "label": "Department", "value_field": "department_id",      "label_field": "department__name" },
      { "id": "asset_status",   "label": "Status",     "value_field": "asset_status_id",   "label_field": "asset_status__name" },
      { "id": "asset_category", "label": "Category",   "value_field": "asset_category_id", "label_field": "asset_category__name" },
      { "id": "asset_condition","label": "Condition",  "value_field": "asset_condition_id","label_field": "asset_condition__name" },
      { "id": "cf_warranty_status", "label": "Warranty Status (Custom Field)" }
    ],
    "filterable_dimensions": [
      { "id": "location",       "label": "Location" },
      { "id": "department",     "label": "Department" },
      { "id": "asset_status",   "label": "Status" },
      { "id": "asset_category", "label": "Category" }
    ],
    "date_grouping_supported": false
  },
  "transfer": { "..." },
  "disposal": { "..." },
  "audit":    { "..." },
  "workflow": { "..." },
  "activity": { "..." }
}
```

> `value_field` and `label_field` are ORM paths exposed for informational purposes.
> The frontend only needs `id` and `label` for rendering the selector UI.
> Custom-field entries (`cf_<slug>`) omit `value_field`/`label_field`.

**Data sources and their date_grouping support**

| Source   | date_grouping_supported | date_field   |
|----------|------------------------|--------------|
| asset    | false                  | —            |
| transfer | true                   | created_at   |
| disposal | true                   | created_at   |
| audit    | false                  | —            |
| workflow | false                  | —            |
| activity | true                   | due_date     |

---

## Dashboards

### `GET /api/v1/dashboard/dashboards/`

List all dashboards owned by the current user within the current company.
Returns dashboards ordered by `name`.

**Response**

```json
[
  {
    "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "name": "Operations Overview",
    "description": "Daily ops KPIs",
    "widget_count": 4,
    "created_at": "2026-01-15T09:00:00Z",
    "updated_at": "2026-04-01T14:30:00Z"
  }
]
```

---

### `POST /api/v1/dashboard/dashboards/`

Create a new named dashboard for the current user.

**Request body**

| Field       | Type   | Required | Notes                           |
|-------------|--------|----------|---------------------------------|
| name        | string | yes      | Max 100 chars. Unique per user/company. |
| description | string | no       | Free-text description.          |

**Example**

```json
{ "name": "Asset Health", "description": "Condition and status breakdown" }
```

**Response** — `201 Created` — same shape as the GET list item.

**Errors**

| Code | Condition |
|------|-----------|
| 400  | `name` exceeds 100 chars or is missing. |
| 400  | A dashboard with the same name already exists for this user/company. |

---

### `GET /api/v1/dashboard/dashboards/<dashboard_id>/`

Retrieve a single dashboard. Only the owner can access it.

**Response** — same shape as list item.

---

### `PUT /api/v1/dashboard/dashboards/<dashboard_id>/`

Full update of a dashboard (replaces all writable fields).

**Request body** — same as POST.

---

### `PATCH /api/v1/dashboard/dashboards/<dashboard_id>/`

Partial update — only the provided fields are changed.

---

### `DELETE /api/v1/dashboard/dashboards/<dashboard_id>/`

Delete a dashboard and all its widgets (cascade).
Returns `204 No Content`.

---

## Widgets

### `GET /api/v1/dashboard/dashboards/<dashboard_id>/widgets/`

List all widgets for the given dashboard, ordered by `position`.

**Response**

```json
[
  {
    "id": "abc12345-...",
    "dashboard": "3fa85f64-...",
    "title": "Assets by Location",
    "data_source": "asset",
    "chart_type": "bar",
    "metric": "count",
    "group_by": "location",
    "date_grouping": null,
    "filters": {},
    "sort_by": "value_desc",
    "top_n": 10,
    "show_legend": true,
    "color_scheme": null,
    "position": 0,
    "created_at": "2026-01-15T09:00:00Z",
    "updated_at": "2026-04-01T14:30:00Z"
  }
]
```

---

### `POST /api/v1/dashboard/dashboards/<dashboard_id>/widgets/`

Create a new widget. The widget is validated against `chart_schema.py` before saving.

**Request body**

| Field        | Type    | Required | Choices / Notes |
|--------------|---------|----------|-----------------|
| title        | string  | no       | Auto-generated if blank. Max 200 chars. |
| data_source  | string  | yes      | `asset` `transfer` `disposal` `audit` `workflow` `activity` |
| chart_type   | string  | yes      | `bar` `pie` `line` `area` |
| metric       | string  | yes      | Must be valid for `data_source` — see schema. |
| group_by     | string  | yes      | Valid dimension ID or `cf_<slug>` for custom fields. |
| date_grouping| string  | no       | `day` `week` `month` `year`. Only when source supports it. |
| filters      | object  | no       | `{ "dimension_id": ["id1", "id2"] }`. Keys must be valid filterable dimensions. |
| sort_by      | string  | no       | `value_desc` (default) `value_asc` `label_asc` `label_desc` |
| top_n        | integer | no       | Positive integer — limit chart to top N slices. Null = all. |
| show_legend  | boolean | no       | Default `true`. |
| color_scheme | string  | no       | Stored but not yet applied by the engine. |
| position     | integer | no       | Order within the dashboard. Default `0`. |

**Example — system field group_by**

```json
{
  "data_source": "asset",
  "chart_type": "bar",
  "metric": "count",
  "group_by": "location",
  "sort_by": "value_desc",
  "top_n": 10
}
```

**Example — custom field group_by**

```json
{
  "data_source": "asset",
  "chart_type": "pie",
  "metric": "count",
  "group_by": "cf_warranty_status"
}
```

**Example — with date grouping (transfer source)**

```json
{
  "data_source": "transfer",
  "chart_type": "line",
  "metric": "count",
  "group_by": "status",
  "date_grouping": "month"
}
```

**Validation errors**

| Error field   | Condition |
|---------------|-----------|
| `data_source` | Not a recognised source value. |
| `metric`      | Not valid for the given `data_source`. |
| `group_by`    | Not a valid static dimension AND not a `cf_<slug>`. |
| `group_by`    | `cf_<slug>` slug does not exist for the data source's content type. |
| `group_by`    | `cf_<slug>` resolves to a non-chartable field type (TEXTBOX, MULTILINE_TEXT, EMAIL). |
| `filters`     | Contains dimension keys not in `filterable_dimensions` for the source. |
| `date_grouping` | Set on a source that does not support it. |

---

### `GET /api/v1/dashboard/dashboards/<dashboard_id>/widgets/<widget_id>/`

Retrieve a single widget.

---

### `PUT /api/v1/dashboard/dashboards/<dashboard_id>/widgets/<widget_id>/`

Full update of a widget. All cross-field validation rules apply.

---

### `PATCH /api/v1/dashboard/dashboards/<dashboard_id>/widgets/<widget_id>/`

Partial update. Validation uses existing instance values for any fields not in the payload.

---

### `DELETE /api/v1/dashboard/dashboards/<dashboard_id>/widgets/<widget_id>/`

Delete a widget. Returns `204 No Content`.

---

## Widget Chart Data

### `GET /api/v1/dashboard/dashboards/<dashboard_id>/widgets/<widget_id>/data/`

Compute and return the chart payload for a single widget.
Triggers `ChartDataEngine.compute()` synchronously.

**Response**

```json
{
  "labels":   ["Location A", "Location B", "Location C"],
  "datasets": [
    {
      "label": "Total Assets",
      "data": [42, 31, 18]
    }
  ],
  "meta": {
    "total": 3,
    "truncated": false
  }
}
```

| Field              | Description |
|--------------------|-------------|
| `labels`           | X-axis category strings, one per data row. |
| `datasets`         | Array with one item (future: multiple items when `series_by` is implemented). |
| `datasets[].label` | Human-readable metric name (from chart_schema `metrics[].label`). |
| `datasets[].data`  | Numeric values aligned to `labels`. |
| `meta.total`       | Total rows available before `top_n` truncation. |
| `meta.truncated`   | `true` when `top_n` was applied and rows were dropped. |

**Errors**

| Code | Condition |
|------|-----------|
| 404  | Dashboard or widget not found, or not owned by current user. |
| 400  | `data_source` on the widget is no longer in the engine (schema drift). |

---

## Error Response Format

All validation errors follow the DRF standard:

```json
{ "field_name": ["Error message."] }
```

Non-field errors:

```json
{ "detail": "Not found." }
```
