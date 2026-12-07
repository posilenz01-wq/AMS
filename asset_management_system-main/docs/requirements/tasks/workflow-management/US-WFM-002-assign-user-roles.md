# US-WFM-002: Assign User Roles to Workflows Tasks

## Backend Tasks

1. Create Workflow Role Assignment Model
   - Create Django model for `WorkflowRoleAssignment` with fields:
     - workflow_template (ForeignKey to WorkflowTemplate)
     - role (ForeignKey to Role)
     - company_id (ForeignKey to Company) - The company this assignment belongs to
     - created_at (DateTimeField)
     - updated_at (DateTimeField)
   - Add unique constraint for workflow_template and role combination
   - Add validation to ensure role and workflow template belong to the same company

2. Implement Role Assignment API
   - Create API endpoints for:
     - POST /api/companies/{company_id}/workflow-templates/{id}/roles/ - Assign role to workflow
     - GET /api/companies/{company_id}/workflow-templates/{id}/roles/ - List assigned roles
     - DELETE /api/companies/{company_id}/workflow-templates/{id}/roles/{role_id}/ - Remove role assignment
   - Create endpoint to fetch all available roles for a company:
     - GET /api/companies/{company_id}/roles/ - List all roles in the company
   - Add validation to prevent duplicate role assignments
   - Implement permission checks for role assignment operations
   - Ensure all queries filter by company_id

3. Develop Role Enforcement Logic
   - Create service for checking user roles during workflow execution
   - Implement logic to enforce role restrictions within company context
   - Add role validation to workflow trigger mechanism
   - Ensure cross-company access is prevented

4. Create Database Migrations
   - Generate and apply migrations for new role assignment model
   - Include company_id field in migrations

5. Implement Audit Logging
   - Add logging for all role assignment actions
   - Track user, timestamp, company, and changes made

## Frontend Tasks

1. Role Assignment UI
   - Create role assignment interface within workflow template form
   - Implement multi-select dropdown for role selection (filtered by company)
   - Display currently assigned roles with remove option
   - Add validation to prevent duplicate assignments
   - Ensure company context is maintained throughout the UI

2. Available Roles Component
   - Create component to fetch and display all available roles for the current company
   - Implement search/filter functionality for large role lists
   - Add selection mechanism with clear visual feedback
   - Display company context in the component

3. Role Enforcement Indicators
   - Add visual indicators showing which roles can initiate workflows
   - Implement tooltips explaining role restrictions
   - Display warnings when removing roles that are actively using workflows
   - Include company context in all indicators and warnings

4. API Integration
   - Implement API calls for:
     - Fetching available roles for the current company
     - Assigning roles to workflows
     - Removing role assignments
     - Updating role assignments
   - Include company_id in all API requests
   - Handle company-specific validation errors

## Testing

1. Backend Unit Tests
   - Test role assignment model creation with company context
   - Test unique constraint enforcement
   - Test API endpoints for role assignment operations
   - Test role enforcement logic with company filtering
   - Test permission checks
   - Test cross-company access restrictions

2. Frontend Unit Tests
   - Test role selection component with company filtering
   - Test role assignment validation
   - Test API integration with company_id
   - Test UI component rendering
   - Test role removal functionality
   - Test company context maintenance

## Documentation
   - Document role assignment process with company context
   - Create user guide for managing workflow roles
   - Document role enforcement behavior during workflow execution
   - Include company-specific considerations in documentation

## Dependencies
   - Requires US-WFM-001 (Create Workflow Templates)
   - Depends on existing user, company, and role models
   - Requires permission system for role management
   - Requires company context management