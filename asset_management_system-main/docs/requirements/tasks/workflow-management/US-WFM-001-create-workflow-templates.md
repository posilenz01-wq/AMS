# US-WFM-001: Create Workflow Templates Tasks

## Backend Tasks

1. Create Workflow Template Model
   - Create Django model for `WorkflowTemplate` with fields:
     - name (CharField) - Name of the workflow
     - description (TextField) - Description of the workflow
     - is_active (BooleanField) - Whether the workflow is active
     - company_id (ForeignKey to Company) - The company this template belongs to
     - created_by (ForeignKey to User)
     - created_at (DateTimeField)
     - updated_at (DateTimeField)
   - Add validation for unique template names within a company
   - Add company-specific filtering for all queries

2. Implement Template Status Management
   - Add functionality to activate/deactivate templates
   - Create API endpoints for status management:
     - PATCH /api/companies/{company_id}/workflow-templates/{id}/activate/ - Activate template
     - PATCH /api/companies/{company_id}/workflow-templates/{id}/deactivate/ - Deactivate template
   - Add validation to ensure user has permission for the specific company

3. Develop Workflow Template API Endpoints
   - Create API endpoints for:
     - POST /api/companies/{company_id}/workflow-templates/ - Create new workflow template
     - GET /api/companies/{company_id}/workflow-templates/ - List all workflow templates
     - GET /api/companies/{company_id}/workflow-templates/{id}/ - Get specific workflow template
     - PUT /api/companies/{company_id}/workflow-templates/{id}/ - Update workflow template
     - DELETE /api/companies/{company_id}/workflow-templates/{id}/ - Delete workflow template
   - Implement validation for workflow template configuration
   - Add permission checks for users with "Workflow Definition" access within the specific company
   - Ensure all queries filter by company_id

4. Create Database Migrations
   - Generate and apply migrations for new workflow models
   - Include company_id field in migrations

5. Implement Audit Logging
   - Add logging for all template creation and modification actions
   - Track user, timestamp, company, and changes made

## Frontend Tasks

1. Workflow Template Creation Form
   - Create workflow template creation form with fields:
     - Name input field
     - Description text area
     - Active/Inactive toggle
     - Company selection (auto-populated based on user's context)
   - Implement validation for all fields
   - Add save/cancel buttons
   - Ensure company context is maintained throughout the form

2. Template Status Management UI
   - Create UI for activating/deactivating templates
   - Implement status indicators (active/inactive)
   - Add confirmation dialogs for status changes
   - Display company context in the UI

3. Workflow Template List View
   - Create view to list existing workflow templates
   - Display columns: Name, Description, Status, Company, Created Date
   - Add edit and delete functionality
   - Implement sorting and filtering
   - Filter templates by user's company context

4. API Integration
   - Implement API calls for:
     - Creating new workflow templates
     - Fetching existing templates
     - Updating template configurations
     - Deleting templates
     - Activating/deactivating templates
   - Include company_id in all API requests
   - Handle company-specific validation errors

## Testing

1. Backend Unit Tests
   - Test workflow template model creation with company context
   - Test name uniqueness validation within company
   - Test API endpoints for CRUD operations with company filtering
   - Test permission checks with company context
   - Test activation/deactivation functionality
   - Test cross-company access restrictions

2. Frontend Unit Tests
   - Test form validation with company context
   - Test API integration with company_id
   - Test UI component rendering
   - Test status management functionality
   - Test company-specific filtering

## Documentation
   - Update system documentation with workflow template creation guidelines
   - Create user guide for workflow template management
   - Document company-specific aspects of workflow templates

## Dependencies
   - Requires user authentication system
   - Depends on existing user, company, and role models
   - Requires permission system for "Workflow Definition" access
   - Requires company context management