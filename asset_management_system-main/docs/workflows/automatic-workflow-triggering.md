# Automatic Workflow Triggering

This document provides detailed information about the automatic workflow triggering system implemented in the Asset Management System.

## Overview

The automatic workflow triggering system allows workflows to be automatically triggered when entities (such as locations, assets, users, etc.) are created, updated, or deleted. This is implemented using a middleware-based approach that intercepts API requests and triggers the appropriate workflow based on configuration.

## Architecture

The system consists of the following components:

1. **WorkflowTriggerMiddleware**: Intercepts API requests for entity creation, update, and deletion, and triggers workflows based on configuration.
2. **WorkflowTransactionService**: Creates and processes workflow transactions for different entity types.
3. **EntityStatusService**: Manages entity status during workflow processing.
4. **Celery Tasks**: Handles asynchronous processing of workflow transactions.
5. **Configuration API**: Provides endpoints for managing workflow trigger configurations.

## Configuration

Workflow triggering can be configured at two levels:

1. **Global Configuration**: Enable or disable workflow triggering globally using the `WORKFLOW_TRIGGERING_ENABLED` setting in `settings.py`.
2. **Entity-specific Configuration**: Configure which entity types and event types should trigger workflows using the `WorkflowTriggerConfig` model.

## API Endpoints

### Workflow Trigger Configuration

#### List Workflow Trigger Configurations

```
GET /api/v1/workflows/workflow-config/trigger-configs/
```

**Response:**

```json
[
  {
    "id": "6c84a1cd-cd86-4672-8f9f-d8c9119e5f84",
    "entity_type": "location",
    "event_types": ["create", "update", "delete"],
    "event_types_display": [
      {
        "value": "create",
        "display": "Create"
      },
      {
        "value": "update",
        "display": "Update"
      },
      {
        "value": "delete",
        "display": "Delete"
      }
    ],
    "is_active": true,
    "use_celery": true,
    "company": "7f8d9e10-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
    "company_name": "Example Company",
    "created_at": "2025-07-10T12:00:00Z",
    "updated_at": "2025-07-10T12:00:00Z",
    "created_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
    "updated_by": null
  }
]
```

#### Create Workflow Trigger Configuration

```
POST /api/v1/workflows/workflow-config/trigger-configs/
```

**Request Body:**

```json
{
  "entity_type": "location",
  "event_types": ["create", "update", "delete"],
  "is_active": true,
  "use_celery": true
}
```

**Response:**

```json
{
  "id": "6c84a1cd-cd86-4672-8f9f-d8c9119e5f84",
  "entity_type": "location",
  "event_types": ["create", "update", "delete"],
  "event_types_display": [
    {
      "value": "create",
      "display": "Create"
    },
    {
      "value": "update",
      "display": "Update"
    },
    {
      "value": "delete",
      "display": "Delete"
    }
  ],
  "is_active": true,
  "use_celery": true,
  "company": "7f8d9e10-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
  "company_name": "Example Company",
  "created_at": "2025-07-10T12:00:00Z",
  "updated_at": "2025-07-10T12:00:00Z",
  "created_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "updated_by": null
}
```

#### Get Workflow Trigger Configuration by ID

```
GET /api/v1/workflows/workflow-config/trigger-configs/{id}/
```

**Response:**

```json
{
  "id": "6c84a1cd-cd86-4672-8f9f-d8c9119e5f84",
  "entity_type": "location",
  "event_types": ["create", "update", "delete"],
  "event_types_display": [
    {
      "value": "create",
      "display": "Create"
    },
    {
      "value": "update",
      "display": "Update"
    },
    {
      "value": "delete",
      "display": "Delete"
    }
  ],
  "is_active": true,
  "use_celery": true,
  "company": "7f8d9e10-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
  "company_name": "Example Company",
  "created_at": "2025-07-10T12:00:00Z",
  "updated_at": "2025-07-10T12:00:00Z",
  "created_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "updated_by": null
}
```

#### Update Workflow Trigger Configuration

```
PUT /api/v1/workflows/workflow-config/trigger-configs/{id}/
```

**Request Body:**

```json
{
  "entity_type": "location",
  "event_types": ["create", "update"],
  "is_active": true,
  "use_celery": false
}
```

**Response:**

```json
{
  "id": "6c84a1cd-cd86-4672-8f9f-d8c9119e5f84",
  "entity_type": "location",
  "event_types": ["create", "update"],
  "event_types_display": [
    {
      "value": "create",
      "display": "Create"
    },
    {
      "value": "update",
      "display": "Update"
    }
  ],
  "is_active": true,
  "use_celery": false,
  "company": "7f8d9e10-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
  "company_name": "Example Company",
  "created_at": "2025-07-10T12:00:00Z",
  "updated_at": "2025-07-10T12:30:00Z",
  "created_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "updated_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d"
}
```

#### Delete Workflow Trigger Configuration

```
DELETE /api/v1/workflows/workflow-config/trigger-configs/{id}/
```

**Response:**

```
204 No Content
```

#### Get Workflow Trigger Configurations by Entity Type

```
GET /api/v1/workflows/workflow-config/trigger-configs/by_entity_type/?entity_type=location
```

**Response:**

```json
[
  {
    "id": "6c84a1cd-cd86-4672-8f9f-d8c9119e5f84",
    "entity_type": "location",
    "event_types": ["create", "update", "delete"],
    "event_types_display": [
      {
        "value": "create",
        "display": "Create"
      },
      {
        "value": "update",
        "display": "Update"
      },
      {
        "value": "delete",
        "display": "Delete"
      }
    ],
    "is_active": true,
    "use_celery": true,
    "company": "7f8d9e10-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
    "company_name": "Example Company",
    "created_at": "2025-07-10T12:00:00Z",
    "updated_at": "2025-07-10T12:00:00Z",
    "created_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
    "updated_by": null
  }
]
```

### Entity Status Configuration

#### List Entity Status Configurations

```
GET /api/v1/workflows/workflow-config/entity-status-configs/
```

**Response:**

```json
[
  {
    "id": "7d95b2de-de97-5783-9g0a-e9d0a20f6g95",
    "entity_type": "location",
    "status_field": "workflow_status",
    "approval_field": "is_approved",
    "pending_status": "pending",
    "approved_status": "approved",
    "rejected_status": "rejected",
    "revert_on_rejection": true,
    "company": "7f8d9e10-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
    "company_name": "Example Company",
    "created_at": "2025-07-10T12:00:00Z",
    "updated_at": "2025-07-10T12:00:00Z",
    "created_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
    "updated_by": null
  }
]
```

#### Create Entity Status Configuration

```
POST /api/v1/workflows/workflow-config/entity-status-configs/
```

**Request Body:**

```json
{
  "entity_type": "location",
  "status_field": "workflow_status",
  "approval_field": "is_approved",
  "pending_status": "pending",
  "approved_status": "approved",
  "rejected_status": "rejected",
  "revert_on_rejection": true
}
```

**Response:**

```json
{
  "id": "7d95b2de-de97-5783-9g0a-e9d0a20f6g95",
  "entity_type": "location",
  "status_field": "workflow_status",
  "approval_field": "is_approved",
  "pending_status": "pending",
  "approved_status": "approved",
  "rejected_status": "rejected",
  "revert_on_rejection": true,
  "company": "7f8d9e10-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
  "company_name": "Example Company",
  "created_at": "2025-07-10T12:00:00Z",
  "updated_at": "2025-07-10T12:00:00Z",
  "created_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "updated_by": null
}
```

#### Get Entity Status Configuration by ID

```
GET /api/v1/workflows/workflow-config/entity-status-configs/{id}/
```

**Response:**

```json
{
  "id": "7d95b2de-de97-5783-9g0a-e9d0a20f6g95",
  "entity_type": "location",
  "status_field": "workflow_status",
  "approval_field": "is_approved",
  "pending_status": "pending",
  "approved_status": "approved",
  "rejected_status": "rejected",
  "revert_on_rejection": true,
  "company": "7f8d9e10-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
  "company_name": "Example Company",
  "created_at": "2025-07-10T12:00:00Z",
  "updated_at": "2025-07-10T12:00:00Z",
  "created_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "updated_by": null
}
```

#### Update Entity Status Configuration

```
PUT /api/v1/workflows/workflow-config/entity-status-configs/{id}/
```

**Request Body:**

```json
{
  "entity_type": "location",
  "status_field": "workflow_status",
  "approval_field": "is_approved",
  "pending_status": "awaiting_approval",
  "approved_status": "active",
  "rejected_status": "rejected",
  "revert_on_rejection": false
}
```

**Response:**

```json
{
  "id": "7d95b2de-de97-5783-9g0a-e9d0a20f6g95",
  "entity_type": "location",
  "status_field": "workflow_status",
  "approval_field": "is_approved",
  "pending_status": "awaiting_approval",
  "approved_status": "active",
  "rejected_status": "rejected",
  "revert_on_rejection": false,
  "company": "7f8d9e10-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
  "company_name": "Example Company",
  "created_at": "2025-07-10T12:00:00Z",
  "updated_at": "2025-07-10T12:30:00Z",
  "created_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "updated_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d"
}
```

#### Delete Entity Status Configuration

```
DELETE /api/v1/workflows/workflow-config/entity-status-configs/{id}/
```

**Response:**

```
204 No Content
```

#### Get Entity Status Configurations by Entity Type

```
GET /api/v1/workflows/workflow-config/entity-status-configs/by_entity_type/?entity_type=location
```

**Response:**

```json
[
  {
    "id": "7d95b2de-de97-5783-9g0a-e9d0a20f6g95",
    "entity_type": "location",
    "status_field": "workflow_status",
    "approval_field": "is_approved",
    "pending_status": "pending",
    "approved_status": "approved",
    "rejected_status": "rejected",
    "revert_on_rejection": true,
    "company": "7f8d9e10-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
    "company_name": "Example Company",
    "created_at": "2025-07-10T12:00:00Z",
    "updated_at": "2025-07-10T12:00:00Z",
    "created_by": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
    "updated_by": null
  }
]
```

### Manual Workflow Triggering (Location Example)

While the system supports automatic workflow triggering, manual triggering is also available:

```
POST /api/v1/workflows/location-workflows/trigger/
```

**Request Body:**

```json
{
  "event_type": "create",
  "form_data": {
    "name": "New York Office",
    "code": "NYC-001",
    "address": "123 Broadway",
    "city": "New York",
    "state": "NY",
    "country": "USA",
    "postal_code": "10001",
    "parent_location": null,
    "is_active": true,
    "notes": "New headquarters location",
    "location_type": "office"
  },
  "reference_object_id": null
}
```

**Response:**

```json
{
  "success": true,
  "transaction": {
    "id": "8e06c3ef-ef07-6894-0h1b-f0e1b31g7h06",
    "transaction_id": "WF2025000001",
    "workflow_template": {
      "id": "6c84a1cd-cd86-4672-8f9f-d8c9119e5f84",
      "name": "Location Creation Workflow"
    },
    "status": "pending",
    "current_approval_level": 1,
    "submission_date": "2025-07-10T12:00:00Z",
    "estimated_completion_date": null
  }
}
```

## Workflow Transaction Process

1. **Triggering**: When an entity is created, updated, or deleted, the middleware intercepts the request and triggers a workflow transaction.
2. **Template Matching**: The system finds a matching workflow template based on entity type, event type, and form data.
3. **Transaction Creation**: A workflow transaction is created with the form data and reference to the entity.
4. **Approval Tasks**: Approval tasks are created for the first level of approvers.
5. **Notification**: Approvers are notified of pending approval tasks.
6. **Processing**: The workflow transaction is processed through the approval levels.
7. **Completion**: When all approval levels are completed, the workflow transaction is marked as completed.
8. **Entity Status Update**: The entity status is updated based on the workflow outcome.

## Entity Status Management

The system manages entity status during workflow processing:

1. **Pending**: When a workflow is triggered, the entity status is set to "pending".
2. **Approved**: When a workflow is approved, the entity status is set to "approved".
3. **Rejected**: When a workflow is rejected, the entity status is set to "rejected".
4. **Reversion**: If configured, entity creation can be reverted (deleted) when a workflow is rejected.

## Celery Integration

The system integrates with Celery for asynchronous processing:

1. **Task Creation**: Workflow transactions can be created and processed asynchronously.
2. **Notification**: Approvers are notified asynchronously.
3. **Status Checking**: Workflow status is checked periodically to handle stalled workflows.
4. **Configuration**: Celery usage can be configured per entity type.

## Extending to Other Entity Types

The system is designed to be easily extended to other entity types:

1. **Configuration**: Create workflow trigger configurations for the new entity type.
2. **Status Management**: Create entity status configurations for the new entity type.
3. **URL Patterns**: Add URL patterns for the new entity type in the middleware.
4. **Entity Mapping**: Add entity type mapping in the entity status service.

## Best Practices

1. **Configuration**: Configure workflow triggering based on your organization's needs.
2. **Templates**: Create workflow templates with appropriate conditions and approval levels.
3. **Testing**: Test workflow triggering with different entity types and event types.
4. **Monitoring**: Monitor workflow transactions and approval tasks for bottlenecks.
5. **Notifications**: Ensure approvers are properly notified of pending approval tasks.