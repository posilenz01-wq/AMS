# Auth0 Organization Listing API

This document describes the API endpoint for listing organizations from Auth0 with pagination.

## Endpoint

```
GET /api/organizations/list
```

## Authentication

This endpoint requires authentication. Include a valid JWT token in the Authorization header:

```
Authorization: Bearer <token>
```

## Query Parameters

| Parameter | Type    | Required | Default | Description                                      |
|-----------|---------|----------|---------|--------------------------------------------------|
| page      | integer | No       | 0       | The page number (0-based)                        |
| per_page  | integer | No       | 10      | The number of items per page (max 100)           |

## Response

### Success Response (200 OK)

```json
{
  "start": 0,
  "limit": 10,
  "length": 10,
  "total": 45,
  "organizations": [
    {
      "id": "org_123",
      "name": "acme",
      "display_name": "ACME Corp",
      "branding": { ... },
      "metadata": { ... }
    },
    ...
  ]
}
```

### Response Fields

| Field         | Type    | Description                                      |
|---------------|---------|--------------------------------------------------|
| start         | integer | The starting index of the page (0-based)         |
| limit         | integer | The maximum number of items per page             |
| length        | integer | The actual number of items in the current page   |
| total         | integer | The total number of organizations                |
| organizations | array   | The list of organizations                        |

Each organization object contains:

| Field        | Type   | Description                                      |
|--------------|--------|--------------------------------------------------|
| id           | string | The unique identifier of the organization        |
| name         | string | The unique name of the organization              |
| display_name | string | The display name of the organization             |
| branding     | object | Branding information for the organization        |
| metadata     | object | Additional metadata for the organization         |

### Error Responses

#### 400 Bad Request

Returned when the request parameters are invalid.

```json
{
  "page": ["Ensure this value is greater than or equal to 0."],
  "per_page": ["Ensure this value is less than or equal to 100."]
}
```

#### 401 Unauthorized

Returned when the request lacks valid authentication.

```json
{
  "detail": "Authentication credentials were not provided."
}
```

#### 500 Internal Server Error

Returned when there is an error communicating with Auth0.

```json
{
  "error": "Failed to list organizations from Auth0. Please try again later."
}
```

## Example Usage

### Request

```
GET /api/organizations/list?page=0&per_page=10
```

### Response

```json
{
  "start": 0,
  "limit": 10,
  "length": 2,
  "total": 2,
  "organizations": [
    {
      "id": "org_123",
      "name": "acme",
      "display_name": "ACME Corp",
      "branding": {},
      "metadata": {}
    },
    {
      "id": "org_456",
      "name": "example",
      "display_name": "Example Inc",
      "branding": {},
      "metadata": {}
    }
  ]
}
```

## Notes

- The maximum value for `per_page` is 100, as enforced by Auth0's API.
- The `page` parameter is 0-based, meaning the first page is 0.
- The response includes pagination metadata that can be used to implement pagination controls in the frontend.