# US-WFM-023: Track Workflow Status Tasks

## Backend Tasks

1. Create Workflow Transaction Status Tracking
   - Enhance WorkflowTransaction model to track comprehensive status information:
     - current_approval_level (IntegerField)
     - status (CharField) - Pending, Approved, Rejected, In Progress
     - estimated_completion_date (DateTimeField)
   - Implement status update logic during workflow progression
   - Create service for calculating estimated completion times based on SLAs

2. Develop Workflow Status API
   - Create API endpoints for workflow status:
     - GET /api/workflow-transactions/ - List transactions initiated by user
     - GET /api/workflow-transactions/{id}/ - Get transaction details
     - GET /api/workflow-transactions/{id}/status/ - Get detailed status
   - Implement filtering and sorting:
     - By status
     - By date
     - By form type
   - Add pagination for large result sets

3. Implement Active Level Tracking
   - Create service for tracking active approval level
   - Implement logic to determine current approver(s)
   - Calculate progress percentage through workflow
   - Track time spent at each approval level
   - Create API endpoint for active level information:
     - GET /api/workflow-transactions/{id}/active-level/ - Get active level details

4. Develop Status Change Notification Service
   - Implement notifications for status changes:
     - Level progression
     - Final approval
     - Rejection
   - Create notification templates for different status changes
   - Support multiple notification channels
   - Implement notification preferences

5. Create SLA Compliance Tracking
   - Implement service for tracking SLA compliance
   - Calculate estimated completion based on configured SLAs
   - Track actual vs. estimated times
   - Create API endpoint for SLA information:
     - GET /api/workflow-transactions/{id}/sla/ - Get SLA compliance details

## Frontend Tasks

1. Workflow Status Dashboard
   - Create dashboard for users to track their workflow requests
   - Implement status cards with key information:
     - Transaction ID
     - Form type
     - Current status
     - Submission date
     - Estimated completion
   - Add filtering and sorting options
   - Implement search functionality
   - Support pagination

2. Status Detail View
   - Create detailed status view showing:
     - Complete transaction information
     - Current approval level
     - Previous approvals with timestamps
     - Estimated completion time
     - SLA compliance indicators
   - Implement visual progress indicator
   - Add option to cancel workflow (if permitted)

3. Approval Level Visualization
   - Create visual representation of approval levels
   - Highlight current active level
   - Show completed levels with approval information
   - Display pending levels with estimated times
   - Implement timeline or flowchart visualization

4. Estimated Completion Display
   - Create component for showing estimated completion
   - Implement countdown timer for upcoming deadlines
   - Add visual indicators for SLA compliance:
     - On track (green)
     - At risk (yellow)
     - Overdue (red)
   - Display factors affecting estimation

5. Status Notification Preferences
   - Create interface for configuring status notifications
   - Allow selection of notification events:
     - All status changes
     - Final approval/rejection only
     - SLA violations only
   - Support multiple notification channels
   - Implement notification testing

## Testing

1. Backend Unit Tests
   - Test status tracking logic
   - Test estimated completion calculation
   - Test SLA compliance monitoring
   - Test API endpoints for status information
   - Test notification generation

2. Frontend Unit Tests
   - Test status dashboard components
   - Test visualization components
   - Test filtering and sorting
   - Test notification preferences
   - Test responsive design

## Documentation
   - Document workflow status tracking features
   - Create user guide for monitoring workflow requests
   - Document SLA calculation methodology
   - Provide examples of interpreting status information

## Dependencies
   - Requires workflow execution engine
   - Depends on SLA configuration (US-WFM-016, US-WFM-017)
   - Requires notification system