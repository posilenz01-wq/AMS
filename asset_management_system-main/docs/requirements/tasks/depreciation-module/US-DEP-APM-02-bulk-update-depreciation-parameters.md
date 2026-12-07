# US-DEP-APM-02: Bulk Update Depreciation Parameters

## User Story
**As a** Finance Manager,  
**I want to** update depreciation parameters for multiple assets of the same type at once,  
**So that** I can efficiently manage depreciation settings for similar assets.

## Acceptance Criteria
- **Given** I am on the asset list page
- **When** I select multiple assets of the same type
- **And** I choose to update depreciation parameters
- **Then** I should be able to set common depreciation parameters for all selected assets
- **And** I should be able to review the changes before confirming

## Backend Tasks

### API Endpoints

1. **Bulk Update Depreciation Parameters API**
   - **Method**: PUT
   - **Endpoint**: `/api/assets/bulk/depreciation-parameters`
   - **Request Schema**:
     ```json
     {
       "assetIds": ["string array of asset IDs"],
       "parameters": {
         "depreciationRate": "number (0-100) (optional)",
         "depreciationStartDate": "date (optional)",
         "expectedEndDate": "date (optional)",
         "residualValue": "number (optional)",
         "accumulatedDepreciationOpeningBalance": "number (optional)"
       }
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "updatedCount": "number",
         "failedCount": "number",
         "failedAssets": [
           {
             "assetId": "string",
             "reason": "string"
           }
         ]
       }
     }
     ```

2. **Preview Bulk Update API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/bulk/depreciation-parameters/preview`
   - **Request Schema**: Same as bulk update request
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assets": [
           {
             "assetId": "string",
             "assetName": "string",
             "assetType": "string",
             "currentParameters": {
               "depreciationRate": "number",
               "depreciationStartDate": "date",
               "expectedEndDate": "date",
               "residualValue": "number",
               "accumulatedDepreciationOpeningBalance": "number"
             },
             "newParameters": {
               "depreciationRate": "number",
               "depreciationStartDate": "date",
               "expectedEndDate": "date",
               "residualValue": "number",
               "accumulatedDepreciationOpeningBalance": "number"
             },
             "validationIssues": ["string array of validation issues"]
           }
         ]
       }
     }
     ```

### Database Changes

1. **Utilize Existing Tables**
   - Use the existing `assets` table and `depreciation_parameters_history` table (created for US-DEP-APM-01)
   - No additional database changes required

### Business Logic

1. **Bulk Update Logic**
   - Implement transaction handling to ensure all updates succeed or fail together
   - Apply updates only to the parameters specified in the request (partial updates)
   - Validate each asset individually before applying changes
   - Record changes in the history table for each asset

2. **Preview Logic**
   - Calculate new parameter values for each asset based on the request
   - Validate the new values for each asset
   - Return current and new values for comparison
   - Identify any validation issues for each asset

3. **Validation Logic**
   - Validate that all selected assets are of the same type
   - Apply the same validation rules as in US-DEP-APM-01 for each asset
   - Handle edge cases (e.g., different asset costs affecting residual value validation)

## Frontend Tasks

### UI Components

1. **Bulk Update Selection Component**
   - Add multi-select functionality to the asset list page
   - Add a "Bulk Update Depreciation" button that appears when multiple assets are selected
   - Disable the button if assets of different types are selected

2. **Bulk Update Form Component**
   - Create a modal form for bulk updating depreciation parameters
   - Include the following form fields (all optional):
     - Depreciation Rate (number input with % symbol, 0-100)
     - Depreciation Start Date (date picker)
     - Expected End Date (date picker)
     - Residual Value (currency input)
     - Accumulated Depreciation Opening Balance (currency input)
   - Add checkboxes next to each field to indicate which parameters to update
   - Include "Preview" and "Cancel" buttons

3. **Preview Changes Component**
   - Create a modal to display the preview of changes
   - Show a table with columns for:
     - Asset ID/Name
     - Current Values
     - New Values
     - Validation Issues
   - Include options to exclude specific assets from the update
   - Add "Confirm", "Back", and "Cancel" buttons

### API Calls

1. **Preview Bulk Update**
   - Call POST `/api/assets/bulk/depreciation-parameters/preview` when the user clicks "Preview"
   - Send selected asset IDs and parameters to update
   - Handle loading states and error scenarios
   - Display the preview results in the Preview Changes Component

2. **Execute Bulk Update**
   - Call PUT `/api/assets/bulk/depreciation-parameters` when the user confirms the changes
   - Send selected asset IDs and parameters to update
   - Handle success and error responses
   - Show appropriate notifications to the user

### User Flows

1. **Select Assets for Bulk Update**
   - User navigates to asset list page
   - User selects multiple assets using checkboxes
   - System enables/disables the "Bulk Update Depreciation" button based on selection
   - User clicks "Bulk Update Depreciation" button
   - System displays the Bulk Update Form

2. **Configure Bulk Update Parameters**
   - User selects which parameters to update using checkboxes
   - User enters values for the selected parameters
   - User clicks "Preview" button
   - System sends preview request to the API
   - System displays the Preview Changes Component with the results

3. **Review and Confirm Changes**
   - User reviews the current and new values for each asset
   - User can exclude specific assets from the update
   - User clicks "Confirm" button to proceed or "Back" to modify parameters
   - If confirmed, system sends bulk update request to the API
   - System shows success notification with update summary
   - System handles validation errors and displays appropriate messages

## Dependencies & Assumptions

### Prerequisites
- US-DEP-APM-01 (Configure Depreciation Parameters) must be implemented first
- Asset list page with multi-select functionality must be available
- User authentication and authorization system must be in place
- User must have appropriate permissions to edit multiple assets

### Cross-team Dependencies
- Finance team needs to provide business rules for bulk updates
- UI/UX team should provide design mockups for the bulk update workflow
- QA team needs to develop test cases for bulk update scenarios