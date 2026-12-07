# US-WFM-007: Build Free-Text Field Conditions Tasks

## Backend Tasks

1. Create Free-Text Field Condition Model
   - Extend or utilize the WorkflowCondition model to support free-text fields
   - Ensure the model can store:
     - Field name (CharField)
     - Operator (CharField) - For free-text fields, this will be "=" (equals)
     - Text value (TextField) - The text to compare against
   - Implement validation specific to free-text fields

2. Implement Text Matching Logic
   - Create service for text comparison during condition evaluation
   - Implement equals (=) operator for text fields
   - Define text matching rules (case sensitivity, whitespace handling, etc.)
   - Create configuration options for text matching behavior

3. Develop Free-Text Condition Evaluation
   - Create logic to evaluate free-text conditions during workflow execution
   - Implement proper string comparison based on defined rules
   - Handle edge cases (null values, empty strings, special characters)

4. Create Free-Text-Specific Validation
   - Implement validation for text input (length limits, character restrictions)
   - Add validation for free-text field names
   - Create clear error messages for validation failures

5. Update API Endpoints
   - Enhance condition API endpoints to handle free-text-specific requirements
   - Add metadata about field types to API responses
   - Implement proper serialization/deserialization for free-text conditions

## Frontend Tasks

1. Free-Text Condition Builder UI
   - Create free-text field selection component
   - Implement text input component for condition values
   - Provide clear visual indication of text input requirements
   - Add validation feedback for text input

2. Text Input Handling
   - Implement proper text input handling
   - Add character counters for length limits
   - Provide real-time validation feedback
   - Handle special characters appropriately

3. Free-Text Condition Visualization
   - Create clear visual representation of free-text conditions
   - Display field name, operator (=), and text value
   - Implement editing functionality for existing conditions
   - Add removal option for conditions

4. Validation and Error Handling
   - Implement client-side validation for text input
   - Display appropriate error messages
   - Prevent submission of invalid conditions
   - Provide guidance for resolving validation errors

5. API Integration
   - Implement API calls for:
     - Creating free-text conditions
     - Updating existing conditions
     - Validating text input
     - Handling text-specific error responses

## Testing

1. Backend Unit Tests
   - Test text matching logic
   - Test condition evaluation with various text inputs
   - Test validation rules
   - Test API endpoints for free-text conditions

2. Frontend Unit Tests
   - Test text input components
   - Test validation and error display
   - Test condition creation and editing
   - Test handling of special characters and edge cases

## Documentation
   - Document available free-text fields for each screen
   - Create user guide for creating free-text conditions
   - Document text matching behavior and rules

## Dependencies
   - Requires US-WFM-001 (Create Workflow Templates)
   - May depend on text processing utilities
   - May require access to existing text input components