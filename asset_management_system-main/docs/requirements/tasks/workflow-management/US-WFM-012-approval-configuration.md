# US-WFM-012: Approval Configuration Tasks

## Backend Tasks

1. Create Approval Level Model
   - Create Django model for `ApprovalLevel` with fields:
     - workflow_template (ForeignKey to WorkflowTemplate)
     - level_number (IntegerField) - Sequential level number
     - approval_mode (CharField) - User Role or Specific User
     - user_role (ForeignKey to Role, nullable) - Required if approval mode is User Role
     - reporting_level (IntegerField, nullable) - Required if approval mode is Specific User (1-8)
     - reminder_sla_value (IntegerField) - Numeric value for reminder SLA
     - reminder_sla_unit (CharField) - Minutes/Hours/Days
     - escalation_sla_value (IntegerField) - Numeric value for escalation SLA
     - escalation_sla_unit (CharField) - Minutes/Hours/Days
     - approval_required (BooleanField) - Yes/No
     - description (TextField) - Description of the approval level
     - created_at (DateTimeField)
     - updated_at (DateTimeField)

2. Implement Sequential Approval Logic
   - Create service for managing sequential approval flow
   - Implement logic to determine next approval level
   - Handle rejection scenarios (terminate workflow)
   - Track current approval level during workflow execution

3. Develop Approval Mode Configuration
   - Create enum/choices for approval modes:
     - User Role
     - Specific User
   - Implement validation rules:
     - User Role mode requires user_role to be set
     - Specific User mode requires reporting_level to be set

4. Implement SLA Configuration
   - Create enum/choices for SLA units:
     - Minutes
     - Hours
     - Days
   - Implement SLA calculation logic
   - Create scheduled tasks for SLA monitoring

5. Develop Approval Level API Endpoints
   - Create API endpoints for:
     - POST /api/workflow-templates/{id}/approval-levels/ - Add approval level
     - GET /api/workflow-templates/{id}/approval-levels/ - List approval levels
     - PUT /api/workflow-templates/{id}/approval-levels/{level_id}/ - Update approval level
     - DELETE /api/workflow-templates/{id}/approval-levels/{level_id}/ - Delete approval level
     - POST /api/workflow-templates/{id}/approval-levels/reorder/ - Reorder approval levels
   - Implement validation for approval level configuration

## Frontend Tasks

1. Approval Level Configuration UI
   - Create approval level configuration form with fields:
     - Approval Mode selection (User Role/Specific User)
     - User Role dropdown (visible when User Role mode selected)
     - Reporting Level dropdown (visible when Specific User mode selected)
     - Reminder SLA input with unit selection
     - Escalation SLA input with unit selection
     - Approval Required toggle (Yes/No)
     - Description text area
   - Implement validation for all fields
   - Add save/cancel buttons

2. Multi-level Approval Management
   - Create interface for adding multiple approval levels
   - Display all approval levels in sequential order
   - Allow reordering of approval levels (drag and drop)
   - Implement level removal
   - Show clear visual indication of approval flow

3. Approval Mode-Specific Components
   - Create User Role selector component
   - Create Reporting Level selector component
   - Implement conditional display based on selected approval mode

4. SLA Configuration Components
   - Create numeric input with unit selection for SLAs
   - Implement validation for SLA values
   - Provide clear explanation of SLA functionality

5. API Integration
   - Implement API calls for:
     - Adding approval levels to workflow templates
     - Fetching existing approval levels
     - Updating approval levels
     - Deleting approval levels
     - Reordering approval levels

## Testing

1. Backend Unit Tests
   - Test approval level model creation
   - Test sequential approval logic
   - Test SLA calculation
   - Test API endpoints for CRUD operations
   - Test validation rules for different approval modes

2. Frontend Unit Tests
   - Test approval configuration UI components
   - Test conditional display logic
   - Test validation rules
   - Test API integration
   - Test approval level reordering

## Documentation
   - Document approval modes and their configuration
   - Create user guide for setting up multi-level approvals
   - Document SLA configuration options

## Dependencies
   - Requires US-WFM-010 (Workflow Definition)
   - Depends on existing user and role models
   - Requires notification system for SLA alerts