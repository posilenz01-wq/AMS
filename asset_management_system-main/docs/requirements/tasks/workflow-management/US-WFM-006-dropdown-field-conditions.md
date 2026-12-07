# US-WFM-006: Build Dropdown Field Conditions Tasks

## Backend Tasks

1. Create Dropdown Field Condition Model
   - Extend or utilize the WorkflowCondition model to support dropdown fields
   - Ensure the model can store:
     - Field name (CharField)
     - Operator (CharField) - For dropdown fields, this will be "=" (equals)
     - Selected value (CharField) - The selected dropdown option
   - Implement validation specific to dropdown fields

2. Implement Dropdown Value Retrieval
   - Create service to fetch all possible values for dropdown fields
   - Map each dropdown field to its source of values (e.g., database tables, static lists)
   - Implement API endpoints to retrieve dropdown values:
     - GET /api/workflow-fields/{field_name}/values/ - Get all possible values for a dropdown field

3. Develop Dropdown Condition Evaluation
   - Create logic to evaluate dropdown conditions during workflow execution
   - Implement equals (=) operator for dropdown fields
   - Ensure proper handling of dropdown value comparisons

4. Create Dropdown-Specific Validation
   - Implement validation to ensure selected values are valid options
   - Add validation for dropdown field names
   - Create clear error messages for validation failures

5. Update API Endpoints
   - Enhance condition API endpoints to handle dropdown-specific requirements
   - Add metadata about field types to API responses
   - Implement proper serialization/deserialization for dropdown conditions

## Frontend Tasks

1. Dropdown Condition Builder UI
   - Create dropdown field selection component
   - Implement dropdown value selection component
   - Display all possible values from the dropdown field
   - Ensure only single selection is allowed
   - Provide clear visual indication of selected values

2. Dropdown Value Fetching
   - Implement API calls to fetch dropdown values
   - Add loading indicators during value retrieval
   - Handle error cases gracefully
   - Implement caching for frequently used dropdown values

3. Dropdown Condition Visualization
   - Create clear visual representation of dropdown conditions
   - Display field name, operator (=), and selected value
   - Implement editing functionality for existing conditions
   - Add removal option for conditions

4. Validation and Error Handling
   - Implement client-side validation for dropdown selections
   - Display appropriate error messages
   - Prevent submission of invalid conditions
   - Provide guidance for resolving validation errors

5. API Integration
   - Implement API calls for:
     - Creating dropdown conditions
     - Updating existing conditions
     - Fetching dropdown values
     - Validating dropdown selections

## Testing

1. Backend Unit Tests
   - Test dropdown value retrieval
   - Test condition evaluation logic
   - Test validation rules
   - Test API endpoints for dropdown conditions

2. Frontend Unit Tests
   - Test dropdown selection components
   - Test value fetching and display
   - Test condition creation and editing
   - Test validation and error handling

## Documentation
   - Document available dropdown fields for each screen
   - Create user guide for creating dropdown conditions
   - Document dropdown value sources and update procedures

## Dependencies
   - Requires US-WFM-001 (Create Workflow Templates)
   - Depends on data sources for dropdown values
   - May require access to existing dropdown components