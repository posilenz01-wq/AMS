# Transactions API

This document provides information about the Transactions API endpoints, request/response formats, and business logic.

## Overview

The Transactions API allows for managing asset-related transactions such as asset transfers, maintenance, and depreciation. It provides full CRUD operations with advanced filtering capabilities.

## Transaction Types

Transactions can be of various types, including but not limited to:

- Asset Transfer
- Maintenance
- Depreciation
- Acquisition
- Disposal

Transaction types are managed through the TransactionType model in the assets app.

## Transaction Statuses

Transactions can have the following statuses:

- `pending`: The transaction has been created but not yet completed
- `completed`: The transaction has been successfully completed
- `cancelled`: The transaction has been cancelled

## API Endpoints

### List Transactions

```
GET /api/v1/transactions/transactions/
```

#### Query Parameters

- `transaction_type`: Filter by transaction type ID
- `status`: Filter by transaction status (`pending`, `completed`, `cancelled`)
- `related_asset`: Filter by related asset ID
- `start_date`: Filter by transactions on or after this date (format: YYYY-MM-DD)
- `end_date`: Filter by transactions on or before this date (format: YYYY-MM-DD)
- `created_by`: Filter by the username of the creator
- `search`: Search in description, asset name, or asset tag
- `ordering`: Order by a field (e.g., `date`, `-date`, `amount`, `-amount`)

#### Response Format

```json
{
  "count": 123,
  "next": "http://example.com/api/v1/transactions/transactions/?page=2",
  "previous": null,
  "results": [
    {
      "id": "uuid",
      "transaction_type": "uuid",
      "transaction_type_details": {
        "id": "uuid",
        "name": "Asset Transfer",
        "description": "Transfer of asset from one location to another"
      },
      "amount": "100.00",
      "date": "2025-05-30T10:00:00Z",
      "description": "Transfer of laptop to new department",
      "related_asset": "uuid",
      "related_asset_details": {
        "id": "uuid",
        "asset_tag": "ASSET001",
        "asset_name": "Dell Laptop"
      },
      "status": "pending",
      "created_at": "2025-05-30T09:00:00Z",
      "updated_at": "2025-05-30T09:00:00Z",
      "created_by": "uuid",
      "created_by_username": "john.doe",
      "updated_by": "uuid",
      "updated_by_username": "john.doe"
    }
  ]
}
```

### Retrieve Transaction

```
GET /api/v1/transactions/transactions/{id}/
```

#### Response Format

Same as a single transaction object from the list endpoint.

### Create Transaction

```
POST /api/v1/transactions/transactions/
```

#### Request Format

```json
{
  "transaction_type": "uuid",
  "amount": "100.00",
  "date": "2025-05-30T10:00:00Z",
  "description": "Transfer of laptop to new department",
  "related_asset": "uuid",
  "status": "pending"
}
```

#### Response Format

Same as a single transaction object from the list endpoint.

### Update Transaction

```
PUT /api/v1/transactions/transactions/{id}/
```

#### Request Format

Same as the create endpoint.

#### Response Format

Same as a single transaction object from the list endpoint.

### Partial Update Transaction

```
PATCH /api/v1/transactions/transactions/{id}/
```

#### Request Format

Any subset of fields from the create endpoint.

#### Response Format

Same as a single transaction object from the list endpoint.

### Delete Transaction

```
DELETE /api/v1/transactions/transactions/{id}/
```

#### Response

204 No Content

### Complete Transaction

```
POST /api/v1/transactions/transactions/{id}/complete/
```

#### Response Format

Same as a single transaction object from the list endpoint, with status updated to "completed".

### Cancel Transaction

```
POST /api/v1/transactions/transactions/{id}/cancel/
```

#### Response Format

Same as a single transaction object from the list endpoint, with status updated to "cancelled".

## Business Logic and Constraints

### Validation Rules

- Transaction amount must be non-negative
- Transaction type must be active
- Related asset must exist and be active
- Date constraints may apply depending on the transaction type

### State Transitions

- A transaction can transition from `pending` to either `completed` or `cancelled`
- Once a transaction is `completed` or `cancelled`, its state cannot be changed

### Audit Trail

All transactions maintain an audit trail with the following information:
- Created by (user who created the transaction)
- Created at (timestamp when the transaction was created)
- Updated by (user who last updated the transaction)
- Updated at (timestamp when the transaction was last updated)

## Error Responses

The API returns appropriate HTTP status codes and error messages:

- 400 Bad Request: Invalid input data
- 401 Unauthorized: Authentication required
- 403 Forbidden: Insufficient permissions
- 404 Not Found: Resource not found
- 500 Internal Server Error: Server-side error

Error responses include a detail message explaining the error.

## Permissions

- List/Retrieve: Authenticated users
- Create/Update/Delete: Staff users only
- Complete/Cancel: Staff users only