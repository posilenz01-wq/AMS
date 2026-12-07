# US-DEP-APM-01: Configure Depreciation Parameters

## User Story
**As a** Finance Manager,  
**I want to** configure depreciation parameters for an asset,  
**So that** the system can accurately calculate depreciation over the asset's useful life.

## Acceptance Criteria
- **Given** I am on the asset details page
- **When** I navigate to the depreciation parameters section
- **Then** I should be able to set the following parameters:
  - Depreciation Rate (% per year for straight-line method)
  - Depreciation Start Date
  - Expected End Date (end of useful life)
  - Residual Value (salvage value at the end of useful life)
  - Accumulated Depreciation Opening Balance (for migrated assets)

## Backend Tasks

### API Endpoints

1. **Update Asset Depreciation Parameters API**
   - **Method**: PUT
   - **Endpoint**: `/api/assets/{assetId}/depreciation-parameters`
   - **Request Schema**:
     ```json
     {
       "depreciationRate": "number (0-100)",
       "depreciationStartDate": "date",
       "expectedEndDate": "date",
       "residualValue": "number",
       "accumulatedDepreciationOpeningBalance": "number"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "depreciationRate": "number",
         "depreciationStartDate": "date",
         "expectedEndDate": "date",
         "residualValue": "number",
         "accumulatedDepreciationOpeningBalance": "number",
         "updatedAt": "datetime",
         "updatedBy": "string"
       }
     }
     ```

2. **Get Asset Depreciation Parameters API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/depreciation-parameters`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "depreciationRate": "number",
         "depreciationStartDate": "date",
         "expectedEndDate": "date",
         "residualValue": "number",
         "accumulatedDepreciationOpeningBalance": "number",
         "updatedAt": "datetime",
         "updatedBy": "string"
       }
     }
     ```

### Database Changes

1. **Add Depreciation Parameters to Asset Table**
   - Add the following columns to the `assets` table:
     ```sql
     ALTER TABLE assets ADD COLUMN depreciation_rate DECIMAL(5,2);
     ALTER TABLE assets ADD COLUMN depreciation_start_date DATE;
     ALTER TABLE assets ADD COLUMN expected_end_date DATE;
     ALTER TABLE assets ADD COLUMN residual_value DECIMAL(15,2);
     ALTER TABLE assets ADD COLUMN accumulated_depreciation_opening_balance DECIMAL(15,2);
     ```

2. **Create Depreciation Parameters History Table**
   - Create a new table to track changes to depreciation parameters:
     ```sql
     CREATE TABLE depreciation_parameters_history (
       id SERIAL PRIMARY KEY,
       asset_id VARCHAR(50) REFERENCES assets(id),
       depreciation_rate DECIMAL(5,2),
       depreciation_start_date DATE,
       expected_end_date DATE,
       residual_value DECIMAL(15,2),
       accumulated_depreciation_opening_balance DECIMAL(15,2),
       change_reason TEXT,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

### Business Logic

1. **Validation Logic**
   - Validate that depreciation rate is between 0% and 100%
   - Validate that Expected End Date is after Depreciation Start Date
   - Validate that Residual Value is less than the Asset Cost
   - Handle edge cases (e.g., zero depreciation rate, equal start/end dates)

2. **Audit Trail Logic**
   - Record all changes to depreciation parameters in the history table
   - Include user information and timestamp for each change

## Frontend Tasks

### UI Components

1. **Depreciation Parameters Form**
   - Create a new form component for depreciation parameters
   - Include the following form fields:
     - Depreciation Rate (number input with % symbol, 0-100)
     - Depreciation Start Date (date picker)
     - Expected End Date (date picker)
     - Residual Value (currency input)
     - Accumulated Depreciation Opening Balance (currency input)
   - Add validation messages for each field
   - Include a "Save" button to submit changes

2. **Depreciation Parameters Section**
   - Add a new section to the asset details page for depreciation parameters
   - Display current depreciation parameters in a readable format
   - Include an "Edit" button to open the form component

### API Calls

1. **Fetch Depreciation Parameters**
   - Call GET `/api/assets/{assetId}/depreciation-parameters` when loading the asset details page
   - Handle loading states and error scenarios
   - Populate the form with existing values when editing

2. **Update Depreciation Parameters**
   - Call PUT `/api/assets/{assetId}/depreciation-parameters` when submitting the form
   - Send all form values in the request body
   - Handle success and error responses
   - Show appropriate notifications to the user

### User Flows

1. **View Depreciation Parameters**
   - User navigates to asset details page
   - System loads and displays current depreciation parameters
   - User can view all parameters in a readable format

2. **Edit Depreciation Parameters**
   - User clicks "Edit" button in the depreciation parameters section
   - System displays the form with current values
   - User modifies the parameters
   - System validates input in real-time
   - User clicks "Save" button
   - System sends update request to the API
   - System shows success notification and refreshes the display
   - System handles validation errors and displays appropriate messages

## Dependencies & Assumptions

### Prerequisites
- Asset management module must be implemented
- User authentication and authorization system must be in place
- User must have appropriate permissions to edit asset information

### Cross-team Dependencies
- Finance team needs to provide business rules for depreciation parameter validation
- UI/UX team should provide design mockups for the depreciation parameters form
- QA team needs to develop test cases for depreciation parameter validation