# Transaction Type API Documentation

This document provides information about the Transaction Type API endpoints, request/response formats, and usage examples.

## Base URL

```
/api/v1/transactions/transaction-types/
```

## Available Endpoints

### List Transaction Types

Retrieves a paginated list of transaction types.

- **URL**: `/api/v1/transactions/transaction-types/`
- **Method**: `GET`
- **Authentication**: Required
- **Permissions**: Any authenticated user can view transaction types

#### Query Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `name` | string | Filter by name (case-insensitive, partial match) |
| `is_active` | boolean | Filter by active status (`true` or `false`) |
| `created_by` | string | Filter by creator's username |
| `search` | string | Search in name and description fields |
| `ordering` | string | Order results by specified fields (e.g., `name`, `-created_at`) |
| `page` | integer | Page number for pagination |
| `page_size` | integer | Number of results per page |

#### Response Format

```json
{
  "count": 10,
  "next": "http://example.com/api/v1/transactions/transaction-types/?page=2",
  "previous": null,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Asset Transfer",
      "description": "Transfer of asset between departments",
      "is_active": true,
      "created_at": "2025-01-15T12:00:00Z",
      "updated_at": "2025-01-15T12:00:00Z",
      "created_by": "550e8400-e29b-41d4-a716-446655440000",
      "created_by_username": "admin",
      "updated_by": "550e8400-e29b-41d4-a716-446655440000",
      "updated_by_username": "admin"
    },
    // More transaction types...
  ]
}
```

### Retrieve Transaction Type

Retrieves details of a specific transaction type.

- **URL**: `/api/v1/transactions/transaction-types/{id}/`
- **Method**: `GET`
- **Authentication**: Required
- **Permissions**: Any authenticated user can view transaction type details

#### Response Format

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Asset Transfer",
  "description": "Transfer of asset between departments",
  "is_active": true,
  "created_at": "2025-01-15T12:00:00Z",
  "updated_at": "2025-01-15T12:00:00Z",
  "created_by": "550e8400-e29b-41d4-a716-446655440000",
  "created_by_username": "admin",
  "updated_by": "550e8400-e29b-41d4-a716-446655440000",
  "updated_by_username": "admin"
}
```

### Create Transaction Type

Creates a new transaction type.

- **URL**: `/api/v1/transactions/transaction-types/`
- **Method**: `POST`
- **Authentication**: Required
- **Permissions**: Only staff users can create transaction types

#### Request Format

```json
{
  "name": "Maintenance",
  "description": "Asset maintenance transaction",
  "is_active": true
}
```

#### Response Format

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Maintenance",
  "description": "Asset maintenance transaction",
  "is_active": true,
  "created_at": "2025-01-15T12:00:00Z",
  "updated_at": "2025-01-15T12:00:00Z",
  "created_by": "550e8400-e29b-41d4-a716-446655440000",
  "created_by_username": "admin",
  "updated_by": "550e8400-e29b-41d4-a716-446655440000",
  "updated_by_username": "admin"
}
```

### Update Transaction Type

Updates an existing transaction type.

- **URL**: `/api/v1/transactions/transaction-types/{id}/`
- **Method**: `PUT`
- **Authentication**: Required
- **Permissions**: Only staff users can update transaction types

#### Request Format

```json
{
  "name": "Maintenance Updated",
  "description": "Updated description for maintenance transaction",
  "is_active": true
}
```

#### Response Format

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Maintenance Updated",
  "description": "Updated description for maintenance transaction",
  "is_active": true,
  "created_at": "2025-01-15T12:00:00Z",
  "updated_at": "2025-01-15T12:30:00Z",
  "created_by": "550e8400-e29b-41d4-a716-446655440000",
  "created_by_username": "admin",
  "updated_by": "550e8400-e29b-41d4-a716-446655440000",
  "updated_by_username": "admin"
}
```

### Partial Update Transaction Type

Updates specific fields of an existing transaction type.

- **URL**: `/api/v1/transactions/transaction-types/{id}/`
- **Method**: `PATCH`
- **Authentication**: Required
- **Permissions**: Only staff users can update transaction types

#### Request Format

```json
{
  "description": "Updated description only"
}
```

#### Response Format

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Maintenance",
  "description": "Updated description only",
  "is_active": true,
  "created_at": "2025-01-15T12:00:00Z",
  "updated_at": "2025-01-15T12:45:00Z",
  "created_by": "550e8400-e29b-41d4-a716-446655440000",
  "created_by_username": "admin",
  "updated_by": "550e8400-e29b-41d4-a716-446655440000",
  "updated_by_username": "admin"
}
```

### Delete Transaction Type

Deletes a transaction type.

- **URL**: `/api/v1/transactions/transaction-types/{id}/`
- **Method**: `DELETE`
- **Authentication**: Required
- **Permissions**: Only staff users can delete transaction types

#### Response

- Status code: `204 No Content`

### Toggle Active Status

Toggles the active status of a transaction type.

- **URL**: `/api/v1/transactions/transaction-types/{id}/toggle_active/`
- **Method**: `PATCH`
- **Authentication**: Required
- **Permissions**: Only staff users can toggle transaction type status

#### Response Format

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Maintenance",
  "description": "Asset maintenance transaction",
  "is_active": false,
  "created_at": "2025-01-15T12:00:00Z",
  "updated_at": "2025-01-15T13:00:00Z",
  "created_by": "550e8400-e29b-41d4-a716-446655440000",
  "created_by_username": "admin",
  "updated_by": "550e8400-e29b-41d4-a716-446655440000",
  "updated_by_username": "admin"
}
```

## Error Responses

### Validation Errors

- Status code: `400 Bad Request`

```json
{
  "name": ["A transaction type with this name already exists."]
}
```

### Authentication Errors

- Status code: `401 Unauthorized`

```json
{
  "detail": "Authentication credentials were not provided."
}
```

### Permission Errors

- Status code: `403 Forbidden`

```json
{
  "detail": "You do not have permission to perform this action."
}
```

### Not Found Errors

- Status code: `404 Not Found`

```json
{
  "detail": "Not found."
}
```

## Transaction Type Constraints

1. Transaction type names must be unique
2. Transaction type names cannot be empty
3. Only staff users can create, update, or delete transaction types
4. Any authenticated user can view transaction types