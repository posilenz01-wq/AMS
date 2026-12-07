# US-WFM-008: Build Numeric Field Conditions Tasks

## Backend Tasks

1. Create Numeric Field Condition Model
   - Extend or utilize the WorkflowCondition model to support numeric fields
   - Ensure the model can store:
     - Field name (CharField)
     - Operator (CharField) - For numeric fields: >, <, = (greater than, less than, equals)
     - Numeric value (DecimalField or FloatField) - The value to compare against
   - Implement validation specific to numeric fields

2. Implement Numeric Comparison Operators
   - Create service for numeric comparison during condition evaluation
   - Implement operators:
     - Greater than (>)
     - Less than (<)
     - Equals (=)
   - Handle precision and rounding issues appropriately

3. Develop Numeric Condition Evaluation
   - Create logic to evaluate numeric conditions during workflow execution
   - Implement proper numeric comparison based on selected operator
   - Handle edge cases (null values, zero, negative numbers)

4. Create Numeric-Specific Validation
   - Implement validation for numeric input (range limits, decimal places)
   - Add validation for numeric field names
   - Create clear error messages for validation failures
   - Validate operator selection for numeric fields

5. Update API Endpoints
   - Enhance condition API endpoints to handle numeric-specific requirements
   - Add metadata about field types and supported operators to API responses
   - Implement proper serialization/deserialization for numeric conditions

## Frontend Tasks

1. Numeric Condition Builder UI
   - Create numeric field selection component
   - Implement operator selection (>, <, =)
   - Create numeric input component with appropriate validation
   - Provide clear visual indication of numeric input requirements

2. Numeric Input Handling
   - Implement proper numeric input handling
   - Add validation for numeric ranges
   - Provide real-time validation feedback
   - Handle decimal places and formatting appropriately

3. Numeric Condition Visualization
   - Create clear visual representation of numeric conditions
   - Display field name, operator (>, <, =), and numeric value
   - Implement editing functionality for existing conditions
   - Add removal option for conditions

4. Validation and Error Handling
   - Implement client-side validation for numeric input
   - Display appropriate error messages
   - Prevent submission of invalid conditions
   - Provide guidance for resolving validation errors

5. API Integration
   - Implement API calls for:
     - Creating numeric conditions
     - Updating existing conditions
     - Validating numeric input
     - Handling numeric-specific error responses

## Testing

1. Backend Unit Tests
   - Test numeric comparison logic for all operators
   - Test condition evaluation with various numeric inputs
   - Test validation rules
   - Test API endpoints for numeric conditions
   - Test edge cases (zero, negative numbers, decimals)

2. Frontend Unit Tests
   - Test numeric input components
   - Test operator selection
   - Test validation and error display
   - Test condition creation and editing
   - Test handling of decimal places and formatting

## Documentation
   - Document available numeric fields for each screen
   - Create user guide for creating numeric conditions
   - Document numeric comparison behavior and rules
   - Provide examples for each operator

## Dependencies
   - Requires US-WFM-001 (Create Workflow Templates)
   - May depend on numeric processing utilities
   - May require access to existing numeric input components