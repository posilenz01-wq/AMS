# Backend Tasks for Automatic Workflow Triggering

## 1. Create Workflow Transaction Service

### 1.1 Implement WorkflowTransactionService Class
- Create `services/workflow_transaction_service.py` with the following methods:
  - `create_workflow_transaction(entity, event_type, user, form_data)` - Creates a workflow transaction for an entity
  - `find_matching_template(entity_type, event_type, form_data)` - Finds matching workflow template based on conditions
  - `process_workflow_transaction(transaction_id)` - Processes a workflow transaction
  - `complete_workflow_transaction(transaction_id)` - Completes a workflow transaction
- Implement condition evaluation logic to determine if a workflow should be triggered
- Add support for different entity types (location, asset, user, etc.)
- Implement transaction status tracking and management
- Add comprehensive logging for debugging and auditing

### 1.2 Create WorkflowTransaction Model
- Implement `WorkflowTransaction` model with fields:
  - `workflow_template` - ForeignKey to WorkflowTemplate
  - `entity_type` - Type of entity (location, asset, etc.)
  - `entity_id` - ID of the entity
  - `event_type` - Type of event (create, update, delete)
  - `form_data` - JSONField for form data
  - `status` - Status of the transaction (pending, approved, rejected)
  - `current_approval_level` - Current approval level
  - `initiated_by` - User who initiated the transaction
  - `initiated_date` - Date when the transaction was initiated
  - `completed_date` - Date when the transaction was completed
  - `company` - ForeignKey to Company

### 1.3 Create WorkflowTransactionHistory Model
- Implement `WorkflowTransactionHistory` model with fields:
  - `transaction` - ForeignKey to WorkflowTransaction
  - `action_type` - Type of action (submission, approval, rejection, etc.)
  - `action_date` - Date when the action was performed
  - `user` - User who performed the action
  - `approval_level` - Approval level at which the action was performed
  - `comments` - Comments provided by the user
  - `metadata` - JSONField for additional metadata

### 1.4 Create WorkflowTransactionSerializer
- Implement serializers for WorkflowTransaction and WorkflowTransactionHistory
- Add validation for transaction creation and updates
- Include nested serialization for related entities

## 2. Implement Middleware for Automatic Triggering

### 2.1 Create WorkflowTriggerMiddleware Class
- Implement `middleware/workflow_trigger_middleware.py` with the following functionality:
  - Intercept entity creation/update requests
  - Extract entity data from request
  - Determine entity type and event type
  - Call WorkflowTransactionService to create workflow transaction
  - Handle response appropriately based on workflow status
- Add configuration options for middleware:
  - Enabled/disabled flag
  - Entity types to monitor
  - URL patterns to intercept
- Implement request/response handling logic
- Add error handling and fallback mechanisms

### 2.2 Register Middleware in Settings
- Add WorkflowTriggerMiddleware to MIDDLEWARE setting
- Configure middleware settings in Django settings

### 2.3 Create URL Pattern Mapping
- Implement mapping between URL patterns and entity types/event types
- Create configuration for determining entity type from request path
- Add support for custom URL patterns

## 3. Develop Celery Integration

### 3.1 Create Celery Tasks
- Implement the following tasks in `tasks/workflow_tasks.py`:
  - `create_workflow_transaction_task` - Creates a workflow transaction asynchronously
  - `process_workflow_transaction_task` - Processes workflow transactions asynchronously
  - `notify_approvers_task` - Sends notifications to approvers
  - `check_workflow_status_task` - Periodically checks workflow status
- Implement task scheduling and prioritization
- Add retry logic for failed tasks
- Create monitoring and reporting for task status
- Implement task chaining for multi-step workflow processing

### 3.2 Configure Celery Settings
- Configure Celery settings for workflow tasks
- Set up task queues and routing
- Configure task result backend
- Set up periodic tasks for workflow monitoring

### 3.3 Implement Task Result Handling
- Create handlers for task success and failure
- Implement error reporting for failed tasks
- Add transaction rollback for failed tasks
- Create task status tracking

## 4. Create Entity Status Management

### 4.1 Implement EntityStatusService
- Create `services/entity_status_service.py` with the following methods:
  - `update_entity_status(entity, status)` - Updates entity status
  - `finalize_entity_creation(entity)` - Finalizes entity creation after workflow approval
  - `revert_entity_creation(entity)` - Reverts entity creation if workflow is rejected
- Add status tracking fields to entity models:
  - `workflow_status` - Current workflow status
  - `is_approved` - Flag indicating if entity is approved
- Implement transaction handling for status updates
- Create hooks for entity-specific status logic

### 4.2 Create Entity Status Configuration
- Implement configuration for entity status management
- Add support for custom status values
- Create mapping between workflow status and entity status
- Implement validation for status transitions

### 4.3 Implement Entity Status API
- Create API endpoints for entity status management
- Add permissions for status updates
- Implement filtering by status
- Create status history tracking

## 5. Implement Notification System Integration

### 5.1 Create WorkflowNotificationService
- Implement `services/workflow_notification_service.py` with the following methods:
  - `notify_approvers(transaction_id, level)` - Notifies approvers for a specific level
  - `send_status_notification(transaction_id, status)` - Sends status notifications
- Implement notification templates for different events:
  - New workflow transaction
  - Approval task assignment
  - Workflow completion
  - Workflow rejection
- Add support for multiple notification channels
- Create notification tracking and delivery confirmation

### 5.2 Integrate with Existing Notification System
- Connect to existing notification API
- Implement workflow-specific notification types
- Add support for notification preferences
- Create notification grouping and batching

### 5.3 Implement Real-time Notifications
- Integrate with WebSocket for real-time notifications
- Add support for notification badges and counters
- Implement notification polling fallback
- Create notification read/unread status tracking

## 6. Develop Configuration System

### 6.1 Implement WorkflowTriggerConfig Model
- Create model for workflow triggering configuration:
  - `entity_type` - Type of entity (location, asset, etc.)
  - `event_types` - Types of events to trigger workflows (create, update, delete)
  - `is_active` - Flag to enable/disable triggering
  - `use_celery` - Flag to enable/disable Celery integration
- Implement API endpoints for configuration management:
  - GET/POST/PUT/DELETE `/api/workflow-config/` - Manage workflow configurations
- Add validation for configuration settings
- Create default configurations for common entity types

### 6.2 Implement EntityStatusConfig Model
- Create model for entity status configuration:
  - `entity_type` - Type of entity (location, asset, etc.)
  - `status_field` - Field name for storing workflow status
  - `approval_field` - Field name for storing approval status
  - `pending_status` - Status value for pending approval
  - `approved_status` - Status value for approved entities
  - `rejected_status` - Status value for rejected entities
  - `revert_on_rejection` - Flag to revert entity creation on rejection
- Implement API endpoints for status configuration management
- Add validation for status configuration settings
- Create default configurations for common entity types

### 6.3 Create Configuration API
- Implement API endpoints for configuration management
- Add permissions for configuration updates
- Create configuration validation
- Implement configuration import/export

## 7. Create Database Migrations

### 7.1 Generate Migrations
- Create migrations for WorkflowTransaction model
- Create migrations for WorkflowTransactionHistory model
- Create migrations for entity status fields
- Create migrations for configuration models

### 7.2 Apply Migrations
- Apply migrations to database
- Create indexes for efficient querying
- Implement data migration for existing entities
- Add validation for migration success

### 7.3 Create Database Indexes
- Add indexes for workflow transaction queries
- Create indexes for entity status queries
- Implement indexes for condition evaluation
- Add indexes for notification queries