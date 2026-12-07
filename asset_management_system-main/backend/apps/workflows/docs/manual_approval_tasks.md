# Manual Approval Tasks API

This document describes the API for manually creating approval tasks for workflow transactions.

## Create Manual Approval Task

Creates a new approval task for an existing workflow transaction.

**URL**: `/api/v1/workflows/manual-approval-tasks/`

**Method**: `POST`

**Authentication Required**: Yes

**Permissions Required**: Authenticated User

### Request Body

| Field                   | Type   | Required | Description                                                  |
|-------------------------|--------|----------|--------------------------------------------------------------|
| workflow_transaction_id | UUID   | Yes      | ID of the workflow transaction to create the task for        |
| approval_level_id       | UUID   | No       | ID of the approval level (defaults to current level if not provided) |
| assigned_to_user        | UUID   | No       | ID of the user to assign the task to                         |
| assigned_to_role        | String | No       | Role to assign the task to                                   |

If neither `assigned_to_user` nor `assigned_to_role` is provided, the task will be assigned to the default 'admin' role.

### Example Request

```json
{
  "workflow_transaction_id": "123e4567-e89b-12d3-a456-426614174000",
  "assigned_to_role": "approver"
}
```

### Success Response

**Code**: `201 CREATED`

**Content Example**:

```json
{
  "id": "123e4567-e89b-12d3-a456-426614174001",
  "workflow_transaction": {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "transaction_id": "WF2025000001",
    "status": "in_progress",
    "status_display": "In Progress"
  },
  "approval_level": {
    "id": "123e4567-e89b-12d3-a456-426614174002",
    "level": 1,
    "description": "First level approval"
  },
  "assigned_to_role": "approver",
  "status": "pending",
  "status_display": "Pending",
  "assigned_date": "2025-07-10T06:23:45Z",
  "is_current": true
}
```

### Error Responses

**Condition**: Workflow transaction ID is not provided.

**Code**: `400 BAD REQUEST`

**Content**:

```json
{
  "detail": "Workflow transaction ID is required."
}
```

**Condition**: Workflow transaction not found.

**Code**: `404 NOT FOUND`

**Content**:

```json
{
  "detail": "Workflow transaction not found."
}
```

**Condition**: Approval level not found.

**Code**: `404 NOT FOUND`

**Content**:

```json
{
  "detail": "Approval level not found."
}
```

**Condition**: Assigned user not found.

**Code**: `404 NOT FOUND`

**Content**:

```json
{
  "detail": "Assigned user not found."
}
```


## Use Cases

### 1. Creating a Task for a Specific Role

When you need to create an approval task for a specific role:

```json
{
  "workflow_transaction_id": "123e4567-e89b-12d3-a456-426614174000",
  "assigned_to_role": "finance_approver"
}
```

### 2. Creating a Task for a Specific User

When you need to create an approval task for a specific user:

```json
{
  "workflow_transaction_id": "123e4567-e89b-12d3-a456-426614174000",
  "assigned_to_user": "123e4567-e89b-12d3-a456-426614174003"
}
```

### 3. Creating a Task for a Different Approval Level

When you need to create an approval task for a different approval level than the current one:

```json
{
  "workflow_transaction_id": "123e4567-e89b-12d3-a456-426614174000",
  "approval_level_id": "123e4567-e89b-12d3-a456-426614174004",
  "assigned_to_role": "manager_approver"
}
```

### 4. Creating a Task with Default Assignment

When you need to create an approval task without specifying a user or role (will use the default 'admin' role):

```json
{
  "workflow_transaction_id": "123e4567-e89b-12d3-a456-426614174000"
}