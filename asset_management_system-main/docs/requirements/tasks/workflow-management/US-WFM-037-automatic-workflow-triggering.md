US-WFM-037# : Automatic Workflow Triggering Tasks

## Overview
This task involves implementing a middleware-based system for automatically triggering workflow transactions when entities are created, updated, or deleted. The initial implementation will focus on location entities, but the design should be extendable to other entity types and screens. The system will integrate with Celery for asynchronous processing of workflow transactions.

### Current Implementation Status
- Basic workflow infrastructure is in place (templates, transactions, approval levels)
- Manual workflow triggering is implemented via `LocationWorkflowTriggerView`
- `WorkflowTriggerService` exists with methods for triggering workflows
- Configuration models (`WorkflowTriggerConfig` and `EntityStatusConfig`) are defined
- Screen types, entity types, and event types are defined in `screen_config.py` and `enums.py`

### Implementation Gaps
- No middleware implementation for automatic workflow triggering
- No automatic triggering of workflows when entities are created/updated/deleted
- Celery integration for asynchronous processing is incomplete
- Entity status management during workflow processing needs implementation

## Backend Tasks

1. Create Workflow Transaction Service
   - Implement a generic `WorkflowTransactionService` class with methods:
     - `create_workflow_transaction(entity, event_type, user, form_data)` - Creates a workflow transaction for an entity
     - `find_matching_template(entity_type, event_type, form_data)` - Finds matching workflow template based on conditions
     - `process_workflow_transaction(transaction_id)` - Processes a workflow transaction
     - `complete_workflow_transaction(transaction_id)` - Completes a workflow transaction
   - Add support for different entity types (location, asset, user, etc.)
   - Implement condition evaluation logic to determine if a workflow should be triggered
   - Create transaction status tracking and management
   - Add comprehensive logging for debugging and auditing

2. Implement Middleware for Automatic Triggering
   - Create `WorkflowTriggerMiddleware` class that:
     - Intercepts entity creation/update/delete requests
     - Extracts entity data from request
     - Determines entity type and event type
     - Calls WorkflowTransactionService to create workflow transaction
     - Handles response appropriately based on workflow status
   - Add configuration options for middleware:
     - Enabled/disabled flag
     - Entity types to monitor
     - URL patterns to intercept
   - Implement request/response handling logic
   - Add error handling and fallback mechanisms
   - Implement Location Entity Workflow Triggering:
     - When a location is created/updated/deleted, automatically trigger a workflow transaction
     - Example API call for location creation:
       ```
       Endpoint: POST /api/v1/workflows/workflow-transactions/
       
       Request Payload:
       {
         "workflow_template": "6c84a1cd-cd86-4672-8f9f-d8c9119e5f84",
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
       }
       ```
     - Workflow template identification based on:
       - Screen type (from screen_config.py) - Use `ScreenType.ADD_LOCATION` or `ScreenType.LOCATION_CREATION`
       - Entity type (from screen_config.py) - Use 'location' as entity_type
       - Event type (from screen_config.py) - Use `EventType.CREATE`, `EventType.UPDATE`, or `EventType.DELETE`
     - The form_data field contains all attributes needed to create the location
     - Implementation should leverage existing `WorkflowTriggerConfig` model for configuration
     - Middleware should check if triggering is enabled for the entity type and event type

3. Develop Celery Integration
   - Create Celery tasks for workflow processing:
     - `create_workflow_transaction_task` - Creates a workflow transaction asynchronously
     - `process_workflow_transaction_task` - Processes workflow transactions asynchronously
     - `notify_approvers_task` - Sends notifications to approvers
     - `check_workflow_status_task` - Periodically checks workflow status
   - Implement task scheduling and prioritization
   - Add retry logic for failed tasks
   - Create monitoring and reporting for task status
   - Implement task chaining for multi-step workflow processing
   - Integration with `WorkflowTriggerConfig.use_celery` flag to determine if tasks should be processed asynchronously
   - Add configuration for Celery task queues and routing

4. Create Entity Status Management
   - Implement service for managing entity status during workflow:
     - `update_entity_status(entity, status)` - Updates entity status
     - `finalize_entity_creation(entity)` - Finalizes entity creation after workflow approval
     - `revert_entity_creation(entity)` - Reverts entity creation if workflow is rejected
   - Add status tracking fields to entity models:
     - `workflow_status` - Current workflow status
     - `is_approved` - Flag indicating if entity is approved
   - Implement transaction handling for status updates
   - Create hooks for entity-specific status logic
   - Integration with `EntityStatusConfig` model for configuration:
     - Use configured status field names
     - Use configured status values
     - Respect `revert_on_rejection` setting
   - Implement specific handling for location entities:
     - Update location status during workflow processing
     - Handle location creation/update/deletion based on workflow outcome

5. Implement Notification System Integration
   - Create service for notifying approvers:
     - `notify_approvers(transaction_id, level)` - Notifies approvers for a specific level
     - `send_status_notification(transaction_id, status)` - Sends status notifications
   - Implement notification templates for different events:
     - New workflow transaction
     - Approval task assignment
     - Workflow completion
     - Workflow rejection
   - Add support for multiple notification channels
   - Create notification tracking and delivery confirmation

6. Develop Configuration System
   - Leverage existing configuration models:
     - `WorkflowTriggerConfig` - For workflow triggering configuration
     - `EntityStatusConfig` - For entity status management
   - Implement API endpoints for configuration management:
     - GET/POST/PUT/DELETE `/api/workflow-config/` - Manage workflow configurations
   - Add validation for configuration settings
   - Create default configurations for common entity types
   - Implement UI for managing configurations
   - Add support for company-specific configurations

7. Create Database Migrations
   - Add workflow status fields to entity models (if not already present)
   - Create indexes for efficient querying
   - Implement data migration for existing entities
   - Update existing migrations as needed

## Frontend Tasks

1. Workflow Status Indicators
   - Add visual indicators for workflow status in entity list views:
     - Pending approval
     - Approved
     - Rejected
   - Implement status filtering in list views
   - Create tooltips explaining workflow status
   - Add links to view workflow details

2. Workflow Configuration Interface
   - Create interface for managing workflow triggering configuration:
     - Entity type selection
     - Event type selection (create, update, delete)
     - Celery integration toggle
     - Active/inactive toggle
   - Implement validation for configuration settings
   - Add help text explaining configuration options
   - Create configuration templates for common scenarios

3. Entity Creation/Update Flow Enhancement
   - Update entity creation/update forms to show workflow information:
     - Indication that workflow approval will be required
     - Estimated approval time
     - Preview of approval levels
   - Add confirmation dialog for workflow-triggering actions
   - Implement status feedback after submission
   - Create pending status view for submitted entities

4. Workflow Status Dashboard
   - Create dashboard for monitoring workflow status:
     - Pending workflows
     - Completed workflows
     - Rejected workflows
   - Implement filtering by entity type and status
   - Add sorting options
   - Create visualizations for workflow metrics
   - Implement refresh functionality for real-time updates

5. Entity Status Management Interface
   - Create interface for managing entity status:
     - Manual override options (for administrators)
     - Status history view
     - Comments and justification for status changes
   - Implement confirmation dialogs for status changes
   - Add audit logging for status changes
   - Create user role restrictions for status management

## Testing

1. Backend Unit Tests
   - Test workflow transaction service
   - Test middleware functionality
   - Test Celery task integration
   - Test entity status management
   - Test notification system integration
   - Test configuration system
   - Test error handling and edge cases
   - Test specific location workflow triggering scenarios:
     - Test location creation triggering
     - Test location update triggering
     - Test location deletion triggering
     - Test workflow template matching
     - Test form data extraction

2. Integration Tests
   - Test end-to-end workflow triggering
   - Test Celery task execution
   - Test notification delivery
   - Test entity status updates
   - Test transaction completion
   - Test middleware performance
   - Test concurrent workflow processing
   - Test integration with existing location APIs:
     - Test POST to create location
     - Test PUT to update location
     - Test DELETE to remove location
     - Verify workflow transactions are created correctly

3. Frontend Unit Tests
   - Test status indicators
   - Test configuration interface
   - Test entity creation/update flow
   - Test workflow status dashboard
   - Test entity status management interface
   - Test responsive design
   - Test accessibility compliance

4. Performance Testing
   - Test system under load with multiple concurrent workflows
   - Measure Celery task processing time
   - Test database query performance
   - Measure middleware overhead
   - Test notification system throughput
   - Identify and resolve bottlenecks

## Documentation

1. System Documentation
   - Document workflow triggering architecture
   - Create middleware configuration guide
   - Document Celery integration
   - Create entity status management guide
   - Document notification system integration
   - Create troubleshooting guide
   - Document workflow template identification process:
     - How screen type, entity type, and event type are used
     - How templates are matched to specific events
     - Configuration options and their effects

2. User Documentation
   - Create user guide for workflow status indicators
   - Document configuration interface usage
   - Create guide for entity creation with workflow approval
   - Document workflow status dashboard
   - Create entity status management guide
   - Document notification preferences

3. Developer Documentation
   - Create API documentation for workflow transaction service
   - Document middleware implementation details
   - Create Celery task documentation
   - Document entity status management hooks
   - Create guide for extending to new entity types
   - Document notification template customization
   - Create examples for common workflow scenarios:
     - Location creation workflow
     - Asset creation workflow
     - User creation workflow
   - Document integration points for custom entity types

## Dependencies
   - Requires workflow template system (US-WFM-001)
   - Depends on condition builder (US-WFM-006 through US-WFM-011)
   - Requires approval level configuration (US-WFM-012)
   - Depends on notification system (US-WFM-026)
   - Requires Celery integration for asynchronous processing
   - Depends on entity models (Location, Asset, User, etc.)