# US-WFM-011: Condition Builder Tasks

## Backend Tasks

1. Create Workflow Condition Model
   - Create Django model for `WorkflowCondition` with fields:
     - workflow_template (ForeignKey to WorkflowTemplate)
     - field_name (CharField) - Name of the field
     - field_type (CharField) - Type of field (Dropdown, Free-Text, Numeric, Date)
     - operator (CharField) - Operator (=, >, <)
     - value (TextField) - Value to compare against
     - created_at (DateTimeField)
     - updated_at (DateTimeField)

2. Implement Field Type Configuration
   - Create enum/choices for field types:
     - Dropdown
     - Free-Text (String)
     - Numeric
     - Date
   - Create enum/choices for operators based on field type:
     - Dropdown: = (equals)
     - Free-Text: = (equals)
     - Numeric: >, <, = (greater than, less than, equals)
     - Date: = (equals)

3. Develop Form Field Mapping
   - Create mapping for each supported screen:
     - Add User: Name, Email Address, Phone, Reporting Manager, Role, Department, User Location
     - Add Location: Location Name, Parent Location, Site Name, Address fields, City, Zip Code, State, Country
     - Add Asset: Asset Condition, Asset Category, Parent Asset, Asset Status, Manufacturer, Model, Department, Purchase Value, Current Value, Expense Type, Expense Category, Date of Purchase, Years Old at time of Purchase
   - Map each field to its appropriate type (dropdown, text, numeric, date)

4. Implement Condition API Endpoints
   - Create API endpoints for:
     - POST /api/workflow-templates/{id}/conditions/ - Add condition
     - GET /api/workflow-templates/{id}/conditions/ - List conditions
     - PUT /api/workflow-templates/{id}/conditions/{condition_id}/ - Update condition
     - DELETE /api/workflow-templates/{id}/conditions/{condition_id}/ - Delete condition
   - Implement validation for condition configuration

5. Develop Condition Evaluation Logic
   - Create service for evaluating conditions during workflow execution
   - Implement logic for different field types and operators
   - Support combining multiple conditions with AND operator

## Frontend Tasks

1. Condition Builder UI
   - Create dynamic condition builder interface
   - Implement field selection dropdown based on selected screen
   - Display appropriate operators based on field type
   - Provide appropriate input method based on field type:
     - Dropdown for dropdown fields
     - Text input for free-text fields
     - Numeric input for numeric fields
     - Date picker for date fields

2. Multiple Condition Management
   - Allow adding multiple conditions
   - Display all conditions in a readable format
   - Implement condition removal
   - Show AND operator between conditions

3. Field Type-Specific Components
   - Create dropdown selector component for dropdown fields
   - Create text input component for free-text fields
   - Create numeric input with validation for numeric fields
   - Create date picker component for date fields

4. Condition Validation
   - Implement client-side validation for each field type
   - Display appropriate error messages
   - Prevent submission of invalid conditions

5. API Integration
   - Implement API calls for:
     - Adding conditions to workflow templates
     - Fetching existing conditions
     - Updating conditions
     - Deleting conditions

## Testing

1. Backend Unit Tests
   - Test condition model creation
   - Test condition evaluation logic
   - Test API endpoints for CRUD operations
   - Test validation rules for different field types

2. Frontend Unit Tests
   - Test condition builder UI components
   - Test field type-specific validation
   - Test API integration
   - Test multiple condition handling

## Documentation
   - Document available fields for each screen
   - Create user guide for condition builder usage
   - Document condition evaluation logic

## Dependencies
   - Requires US-WFM-010 (Workflow Definition)
   - Depends on form field definitions for supported screens