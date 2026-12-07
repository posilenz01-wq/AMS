# US-WFM-011: Access Form-Specific Fields Tasks

## Backend Tasks

1. Create Form Field Mapping System
   - Implement comprehensive mapping of fields for each supported form:
     - Add User: Name, Email Address, Phone, Reporting Manager, Role, Department, User Location
     - Add Location: Location Name, Parent Location, Site Name, Address fields, City, Zip Code, State, Country
     - Add Asset: Asset Condition, Asset Category, Parent Asset, Asset Status, Manufacturer, Model, Department, Purchase Value, Current Value, Expense Type, Expense Category, Date of Purchase, Years Old at time of Purchase
   - Map each field to its appropriate type (dropdown, text, numeric, date)
   - Create configuration for field metadata (labels, descriptions, validation rules)

2. Develop Field Metadata API
   - Create API endpoint to fetch field information:
     - GET /api/workflow-fields/ - List all available fields
     - GET /api/workflow-fields/{form_name}/ - List fields for specific form
   - Include field metadata in responses:
     - Field name
     - Field type
     - Field label
     - Available operators
     - Validation rules
     - Additional metadata (e.g., dropdown values source)

3. Implement Field Type Mapping
   - Create service to determine field types
   - Map fields to appropriate condition types:
     - Dropdown fields to dropdown conditions
     - Text fields to free-text conditions
     - Numeric fields to numeric conditions
     - Date fields to date conditions
   - Ensure proper operator availability based on field type

4. Create Field Validation Rules
   - Define validation rules for each field
   - Implement field-specific validation logic
   - Create clear error messages for validation failures
   - Support custom validation rules for complex fields

5. Develop Form-Field Relationship Management
   - Create service to manage relationships between forms and fields
   - Implement versioning for field definitions to handle form changes
   - Add support for field deprecation and addition

## Frontend Tasks

1. Form-Specific Field Selection UI
   - Create dynamic field selection interface based on selected form
   - Group fields by logical categories
   - Provide search/filter functionality for forms with many fields
   - Display field metadata (type, description) on selection

2. Field Type Indicators
   - Implement clear visual indicators for field types
   - Use appropriate icons for different field types
   - Add tooltips with field descriptions
   - Show available operators for each field

3. Form Field Documentation
   - Create inline documentation for each field
   - Provide examples of typical condition values
   - Add tooltips explaining field usage
   - Include links to related documentation

4. Field Selection Guidance
   - Implement guided selection for complex forms
   - Add recommended fields for common scenarios
   - Provide contextual help for field selection
   - Implement search functionality for finding fields

5. API Integration
   - Implement API calls for:
     - Fetching available fields for selected form
     - Retrieving field metadata
     - Validating field-specific conditions
     - Handling field-specific error responses

## Testing

1. Backend Unit Tests
   - Test field mapping for all supported forms
   - Test field type determination
   - Test validation rules
   - Test API endpoints for field metadata
   - Test handling of complex fields

2. Frontend Unit Tests
   - Test field selection components
   - Test field type indicators
   - Test field documentation display
   - Test search/filter functionality
   - Test field-specific condition creation

## Documentation
   - Create comprehensive documentation of all available fields
   - Document field types and available operators
   - Create field reference guide for each form
   - Document validation rules and requirements

## Dependencies
   - Requires US-WFM-003 (Select Screens for Workflow Application)
   - Depends on form definitions for supported screens
   - May require access to database schema information