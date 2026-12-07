# US-WFM-013: Select Approval Modes Tasks

## Backend Tasks

1. Enhance Approval Level Model
   - Add fields to the ApprovalLevel model:
     - approval_mode (CharField) - User Role or Specific User
     - user_role (ForeignKey to Role, nullable) - Required if approval mode is User Role
     - reporting_level (IntegerField, nullable) - Required if approval mode is Specific User (1-8)
   - Implement validation rules:
     - User Role mode requires user_role to be set
     - Specific User mode requires reporting_level to be set

2. Implement Approval Mode Configuration
   - Create enum/choices for approval modes:
     - User Role
     - Specific User
   - Implement validation logic for each mode
   - Create service for determining approvers based on mode

3. Develop Role-Based Approval Logic
   - Create service for identifying users with specific roles
   - Implement logic to assign approval tasks to role members
   - Handle scenarios with multiple users in the same role

4. Implement Reporting Hierarchy Approval Logic
   - Create service for traversing reporting hierarchy
   - Implement logic to find managers at specified levels
   - Handle edge cases (insufficient hierarchy depth)

5. Update Approval Level API
   - Enhance API endpoints to support approval modes:
     - Update approval level creation/update endpoints
     - Add validation for mode-specific fields
   - Create endpoints for approval mode configuration:
     - GET /api/approval-modes/ - List available approval modes

## Frontend Tasks

1. Approval Mode Selection UI
   - Create radio button or dropdown for approval mode selection
   - Implement conditional display of mode-specific fields:
     - Show role selection when User Role mode is selected
     - Show reporting level selection when Specific User mode is selected
   - Add validation for mode-specific fields

2. User Role Selection Component
   - Create role selection dropdown
   - Fetch available roles from API
   - Implement search/filter for large role lists
   - Add validation for role selection

3. Reporting Level Selection Component
   - Create numeric input or dropdown for reporting levels (1-8)
   - Add help text explaining reporting levels
   - Implement validation for reporting level input
   - Provide examples of reporting hierarchy

4. Mode-Specific Documentation
   - Add inline help text explaining each approval mode
   - Provide tooltips for mode-specific considerations
   - Include examples of typical use cases for each mode

5. API Integration
   - Implement API calls for:
     - Fetching available approval modes
     - Configuring mode-specific settings
     - Validating mode configuration
     - Handling mode-specific error responses

## Testing

1. Backend Unit Tests
   - Test approval mode validation
   - Test role-based approver determination
   - Test reporting hierarchy traversal
   - Test API endpoints for mode configuration
   - Test edge cases for each mode

2. Frontend Unit Tests
   - Test approval mode selection component
   - Test conditional display logic
   - Test mode-specific validation
   - Test API integration
   - Test error handling

## Documentation
   - Document approval modes and their use cases
   - Create user guide for configuring each mode
   - Document role-based approval behavior
   - Document reporting hierarchy approval behavior

## Dependencies
   - Requires US-WFM-012 (Configure Sequential Approval Levels)
   - Depends on existing user and role models
   - Requires reporting hierarchy implementation