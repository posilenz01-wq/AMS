# Custom Forms API Reference

## Base URL

All custom forms API endpoints are available under:
```
/api/v1/custom-forms/
```

## Authentication

All endpoints require authentication via JWT token:
```
Authorization: Bearer <jwt_token>
```

## Content Type

All requests should use JSON content type:
```
Content-Type: application/json
```

## Response Format

All responses follow the standard API format:

### Success Response
```json
{
  "count": 10,
  "next": "http://api.example.com/api/v1/custom-forms/sections/?page=2",
  "previous": null,
  "results": [...]
}
```

### Error Response
```json
{
  "field_name": ["Error message"],
  "non_field_errors": ["General error message"]
}
```

## Endpoints

### Custom Sections

#### List Sections
```http
GET /api/v1/custom-forms/sections/
```

**Query Parameters:**
- `content_type` (string): Filter by model type (e.g., `assets.asset`)
- `ordering` (string): Sort by field (`order`, `name`, `created_at`, `-created_at`)
- `page` (integer): Page number for pagination
- `page_size` (integer): Number of results per page

**Example Request:**
```bash
curl -X GET "https://api.example.com/api/v1/custom-forms/sections/?content_type=assets.asset&ordering=order" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json"
```

**Example Response:**
```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "content_type": "assets.asset",
      "name": "Acquisition Details",
      "order": 0,
      "created_at": "2024-01-15T10:30:00Z"
    },
    {
      "id": "123e4567-e89b-12d3-a456-426614174001",
      "content_type": "assets.asset",
      "name": "Maintenance Info",
      "order": 1,
      "created_at": "2024-01-15T11:00:00Z"
    }
  ]
}
```

#### Create Section
```http
POST /api/v1/custom-forms/sections/
```

**Request Body:**
```json
{
  "content_type": "assets.asset",
  "name": "Acquisition Details",
  "order": 0
}
```

**Response:**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "content_type": "assets.asset",
  "name": "Acquisition Details",
  "order": 0,
  "created_at": "2024-01-15T10:30:00Z"
}
```

**Error Responses:**
- `400 Bad Request`: Validation errors
- `409 Conflict`: Section name already exists for this content type

#### Retrieve Section
```http
GET /api/v1/custom-forms/sections/{id}/
```

**Response:**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "content_type": "assets.asset",
  "name": "Acquisition Details",
  "order": 0,
  "created_at": "2024-01-15T10:30:00Z"
}
```

#### Update Section
```http
PATCH /api/v1/custom-forms/sections/{id}/
```

**Request Body:**
```json
{
  "name": "Updated Acquisition Details",
  "order": 1
}
```

#### Delete Section
```http
DELETE /api/v1/custom-forms/sections/{id}/
```

**Response:** `204 No Content`

**Note:** Deleting a section will cascade delete all associated field definitions.

#### Reorder Sections
```http
POST /api/v1/custom-forms/sections/reorder/
```

**Request Body:**
```json
{
  "order": [
    "123e4567-e89b-12d3-a456-426614174001",
    "123e4567-e89b-12d3-a456-426614174000"
  ]
}
```

**Response:**
```json
{
  "detail": "Sections reordered successfully."
}
```

### Custom Field Definitions

#### List Fields in Section
```http
GET /api/v1/custom-forms/sections/{section_id}/fields/
```

**Query Parameters:**
- `ordering` (string): Sort by field (`order`, `label`, `created_at`)

**Example Response:**
```json
{
  "count": 3,
  "results": [
    {
      "id": "field-uuid-1",
      "section": "section-uuid",
      "content_type": "assets.asset",
      "slug": "purchase_order",
      "field_type": "textbox",
      "label": "Purchase Order Number",
      "hint_text": "Enter the PO number",
      "is_hidden": false,
      "is_mandatory": true,
      "order": 0,
      "default_value": "",
      "validation_rules": {"max_length": 50},
      "render_type": null,
      "list_master": null,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

#### Create Field
```http
POST /api/v1/custom-forms/sections/{section_id}/fields/
```

**Text Field Example:**
```json
{
  "slug": "purchase_order",
  "field_type": "textbox",
  "label": "Purchase Order Number",
  "hint_text": "Enter the PO number",
  "is_mandatory": true,
  "order": 0,
  "default_value": "",
  "validation_rules": {"max_length": 50}
}
```

**Numeric Field Example:**
```json
{
  "slug": "warranty_years",
  "field_type": "numeric",
  "label": "Warranty Period (Years)",
  "hint_text": "Enter warranty period in years",
  "is_mandatory": false,
  "order": 1,
  "default_value": 1,
  "validation_rules": {"min_value": "1", "max_value": "10"}
}
```

**Date Field Example:**
```json
{
  "slug": "installation_date",
  "field_type": "date",
  "label": "Installation Date",
  "hint_text": "When was this asset installed?",
  "is_mandatory": false,
  "order": 2,
  "default_value": null,
  "validation_rules": {
    "allow_future_date": true,
    "allow_past_date": true,
    "default_to_today": false
  }
}
```

**Choice Field Example:**
```json
{
  "slug": "condition_rating",
  "field_type": "choices",
  "label": "Condition Rating",
  "hint_text": "Select the asset condition",
  "is_mandatory": false,
  "order": 3,
  "render_type": "single_select",
  "list_master": "list-master-uuid",
  "default_value": "option-uuid"
}
```

**Multi-Choice Field Example:**
```json
{
  "slug": "features",
  "field_type": "multi_choices",
  "label": "Asset Features",
  "hint_text": "Select all applicable features",
  "is_mandatory": false,
  "order": 4,
  "render_type": "checkboxes",
  "list_master": "features-list-uuid",
  "default_value": ["option-uuid-1", "option-uuid-2"]
}
```

#### Update Field
```http
PATCH /api/v1/custom-forms/sections/{section_id}/fields/{field_id}/
```

**Request Body:**
```json
{
  "label": "Updated Purchase Order Number",
  "hint_text": "Enter the purchase order reference number",
  "is_mandatory": false
}
```

**Note:** Some fields become immutable once the target model has existing records:
- `field_type` (always immutable)
- `validation_rules` (always immutable)
- `slug` (always immutable)
- `render_type` and `list_master` (immutable for choice fields)

#### Delete Field
```http
DELETE /api/v1/custom-forms/sections/{section_id}/fields/{field_id}/
```

**Response:** `204 No Content`

### System Field Visibility

#### List System Fields
```http
GET /api/v1/custom-forms/system-fields/
```

**Query Parameters:**
- `content_type` (string): Filter by model type
- `is_hidden` (boolean): Filter by visibility state

**Example Response:**
```json
{
  "count": 5,
  "results": [
    {
      "id": "system-field-uuid-1",
      "content_type": "assets.asset",
      "slug": "reason",
      "is_hidden": false,
      "is_mandatory": true,
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

#### Update System Field Visibility
```http
PATCH /api/v1/custom-forms/system-fields/{field_id}/
```

**Request Body:**
```json
{
  "is_hidden": true,
  "is_mandatory": false
}
```

**Note:** Only `is_hidden` and `is_mandatory` fields can be updated. All other fields are read-only.

### List Masters

#### List List Masters
```http
GET /api/v1/custom-forms/list-masters/
```

**Query Parameters:**
- `name` (string): Filter by name (case-insensitive contains)
- `is_active` (boolean): Filter by active status

**Example Response:**
```json
{
  "count": 2,
  "results": [
    {
      "id": "list-master-uuid-1",
      "name": "Asset Conditions",
      "description": "Possible asset conditions",
      "options": [
        {
          "id": "option-uuid-1",
          "label": "Excellent",
          "order": 0,
          "created_at": "2024-01-15T10:30:00Z"
        },
        {
          "id": "option-uuid-2",
          "label": "Good",
          "order": 1,
          "created_at": "2024-01-15T10:31:00Z"
        }
      ],
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

#### Create List Master
```http
POST /api/v1/custom-forms/list-masters/
```

**Request Body:**
```json
{
  "name": "Asset Conditions",
  "description": "Possible asset conditions"
}
```

#### Update List Master
```http
PATCH /api/v1/custom-forms/list-masters/{list_id}/
```

**Request Body:**
```json
{
  "name": "Updated Asset Conditions",
  "description": "Updated description"
}
```

#### Delete List Master
```http
DELETE /api/v1/custom-forms/list-masters/{list_id}/
```

**Response:** `204 No Content`

**Error Response (if in use):**
```json
{
  "error": "This List Master is in use by one or more custom field definitions and cannot be deleted."
}
```

### List Master Options

#### List Options
```http
GET /api/v1/custom-forms/list-masters/{list_id}/options/
```

**Example Response:**
```json
{
  "count": 3,
  "results": [
    {
      "id": "option-uuid-1",
      "label": "Excellent",
      "order": 0,
      "created_at": "2024-01-15T10:30:00Z"
    },
    {
      "id": "option-uuid-2",
      "label": "Good",
      "order": 1,
      "created_at": "2024-01-15T10:31:00Z"
    }
  ]
}
```

#### Create Option
```http
POST /api/v1/custom-forms/list-masters/{list_id}/options/
```

**Request Body:**
```json
{
  "label": "Fair",
  "order": 2
}
```

#### Update Option
```http
PATCH /api/v1/custom-forms/list-masters/{list_id}/options/{option_id}/
```

**Request Body:**
```json
{
  "label": "Updated Fair",
  "order": 3
}
```

#### Delete Option
```http
DELETE /api/v1/custom-forms/list-masters/{list_id}/options/{option_id}/
```

**Response:** `204 No Content`

**Error Response (if in use):**
```json
{
  "error": "ListMasterOption 'Fair' (id=option-uuid) is still referenced by one or more Asset records and cannot be deleted."
}
```

#### Reorder Options
```http
POST /api/v1/custom-forms/list-masters/{list_id}/options/reorder/
```

**Request Body:**
```json
{
  "order": [
    "option-uuid-2",
    "option-uuid-1",
    "option-uuid-3"
  ]
}
```

**Response:**
```json
{
  "detail": "Options reordered successfully."
}
```

### Utility Endpoints

#### Get Available Entity Types
```http
GET /api/v1/custom-forms/entity-options/
```

Returns entity types available for creating new custom forms (excludes types that already have custom forms).

**Example Response:**
```json
[
  {
    "value": "asset",
    "label": "Asset",
    "content_type_id": "12"
  },
  {
    "value": "asset_transfer_request",
    "label": "Asset Transfer Request",
    "content_type_id": "15"
  }
]
```

#### Get Custom Form Menu Items
```http
GET /api/v1/custom-forms/menu/
```

Returns entity types that have active custom forms for navigation menu.

**Example Response:**
```json
[
  {
    "value": "asset",
    "label": "Asset",
    "content_type_id": "12"
  }
]
```

## Field Type Reference

### Validation Rules by Field Type

#### Text Fields (`textbox`, `multiline_text`, `email`)
```json
{
  "validation_rules": {
    "max_length": 255  // Optional positive integer
  }
}
```

#### Numeric Fields (`numeric`, `decimal`)
```json
{
  "validation_rules": {
    "min_value": "0",      // Optional decimal string
    "max_value": "1000",   // Optional decimal string
    "decimal_places": 2    // Required for decimal type, positive integer
  }
}
```

#### Date Fields (`date`)
```json
{
  "validation_rules": {
    "allow_future_date": true,   // Boolean, at least one of future/past must be true
    "allow_past_date": true,     // Boolean
    "default_to_today": false    // Optional boolean
  }
}
```

#### Choice Fields (`choices`, `multi_choices`)
```json
{
  "render_type": "single_select",  // Required: see render types below
  "list_master": "uuid",           // Required: UUID of list master
  "validation_rules": {}           // Empty object
}
```

### Render Types

| Field Type | Valid Render Types |
|------------|-------------------|
| `choices` | `single_select`, `radio_button` |
| `multi_choices` | `multi_select`, `checkboxes` |

### Default Value Types

| Field Type | Default Value Type | Example |
|------------|-------------------|---------|
| `textbox`, `multiline_text`, `email` | `string` | `"Default text"` |
| `numeric`, `decimal` | `number` | `42` or `3.14` |
| `date` | `string` | `"2024-01-15"` (YYYY-MM-DD) |
| `choices` | `string` | `"option-uuid"` |
| `multi_choices` | `array` | `["option-uuid-1", "option-uuid-2"]` |

## Error Codes

### HTTP Status Codes

| Code | Description |
|------|-------------|
| `200` | Success |
| `201` | Created |
| `204` | No Content (successful deletion) |
| `400` | Bad Request (validation errors) |
| `401` | Unauthorized |
| `403` | Forbidden |
| `404` | Not Found |
| `409` | Conflict (duplicate names, etc.) |
| `500` | Internal Server Error |

### Common Validation Errors

#### Field Type Validation
```json
{
  "render_type": ["render_type 'invalid' is not valid for 'choices'. Allowed: ['single_select', 'radio_button']."]
}
```

#### Immutability Violations
```json
{
  "field_type": ["'field_type' cannot be changed after records have been added to this entity type."]
}
```

#### Mandatory Field Violations
```json
{
  "is_mandatory": ["Cannot add a mandatory field: existing records already exist for this entity type within your organisation."]
}
```

#### Validation Rules Errors
```json
{
  "validation_rules": ["min_value must be less than max_value."]
}
```

#### Required Field Errors
```json
{
  "list_master": ["Required for choices field type."],
  "render_type": ["Required for choices field type."]
}
```

## Rate Limiting

API endpoints are subject to rate limiting:
- **Authenticated users**: 1000 requests per hour
- **Anonymous users**: 100 requests per hour

Rate limit headers are included in responses:
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1640995200
```

## Pagination

List endpoints support pagination with the following parameters:

- `page`: Page number (default: 1)
- `page_size`: Results per page (default: 20, max: 100)

Pagination info is included in the response:
```json
{
  "count": 150,
  "next": "https://api.example.com/api/v1/custom-forms/sections/?page=2",
  "previous": null,
  "results": [...]
}
```

## Filtering and Ordering

### Common Query Parameters

- `ordering`: Sort results by field name
  - Prefix with `-` for descending order
  - Example: `?ordering=-created_at`

### Section-Specific Filters

- `content_type`: Filter by model type (e.g., `assets.asset`)

### System Field Filters

- `content_type`: Filter by model type
- `is_hidden`: Filter by visibility (`true`/`false`)

### List Master Filters

- `name`: Case-insensitive contains search
- `is_active`: Filter by active status (`true`/`false`)

## Examples

### Complete Workflow Example

1. **Create a list master for asset conditions:**

```bash
curl -X POST "https://api.example.com/api/v1/custom-forms/list-masters/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Asset Conditions",
    "description": "Physical condition ratings for assets"
  }'
```

2. **Add options to the list master:**

```bash
curl -X POST "https://api.example.com/api/v1/custom-forms/list-masters/{list_id}/options/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "label": "Excellent",
    "order": 0
  }'
```

3. **Create a custom section for assets:**

```bash
curl -X POST "https://api.example.com/api/v1/custom-forms/sections/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "content_type": "assets.asset",
    "name": "Acquisition Details",
    "order": 0
  }'
```

4. **Add custom fields to the section:**

```bash
# Text field
curl -X POST "https://api.example.com/api/v1/custom-forms/sections/{section_id}/fields/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "slug": "purchase_order",
    "field_type": "textbox",
    "label": "Purchase Order Number",
    "hint_text": "Enter the PO number",
    "is_mandatory": true,
    "validation_rules": {"max_length": 50}
  }'

# Choice field
curl -X POST "https://api.example.com/api/v1/custom-forms/sections/{section_id}/fields/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "slug": "condition_rating",
    "field_type": "choices",
    "label": "Condition Rating",
    "render_type": "single_select",
    "list_master": "{list_master_id}",
    "is_mandatory": false
  }'
```

5. **Configure system field visibility:**

```bash
curl -X PATCH "https://api.example.com/api/v1/custom-forms/system-fields/{field_id}/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "is_hidden": false,
    "is_mandatory": true
  }'
```

This completes the setup of a custom form with both custom fields and configured system fields.