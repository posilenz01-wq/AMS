# US-DEP-DCE-05: Recalculate Depreciation After Parameter Changes

## User Story
**As a** Finance Manager,  
**I want to** have the system automatically recalculate depreciation when parameters change,  
**So that** depreciation values remain accurate after updates to asset information.

## Acceptance Criteria
- **Given** an asset with existing depreciation calculations
- **When** I update any depreciation parameter (rate, start date, expected end date, residual value)
- **Then** the system should automatically recalculate all depreciation values
- **And** provide a comparison of before and after values
- **And** allow me to confirm or cancel the changes

## Backend Tasks

### API Endpoints

1. **Preview Depreciation Recalculation API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/{assetId}/depreciation/recalculate/preview`
   - **Request Schema**:
     ```json
     {
       "depreciationRate": "number (optional)",
       "depreciationStartDate": "date (optional)",
       "expectedEndDate": "date (optional)",
       "residualValue": "number (optional)",
       "accumulatedDepreciationOpeningBalance": "number (optional)"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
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
         "currentCalculations": {
           "depreciableAmount": "number",
           "annualDepreciation": "number",
           "dailyDepreciationRate": "number",
           "totalDepreciationAsOfToday": "number"
         },
         "newCalculations": {
           "depreciableAmount": "number",
           "annualDepreciation": "number",
           "dailyDepreciationRate": "number",
           "totalDepreciationAsOfToday": "number"
         },
         "calculationDate": "datetime"
       }
     }
     ```

2. **Confirm Depreciation Recalculation API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/{assetId}/depreciation/recalculate/confirm`
   - **Request Schema**: Same as preview request
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "updatedParameters": {
           "depreciationRate": "number",
           "depreciationStartDate": "date",
           "expectedEndDate": "date",
           "residualValue": "number",
           "accumulatedDepreciationOpeningBalance": "number"
         },
         "updatedCalculations": {
           "depreciableAmount": "number",
           "annualDepreciation": "number",
           "dailyDepreciationRate": "number",
           "totalDepreciationAsOfToday": "number"
         },
         "calculationDate": "datetime"
       }
     }
     ```

### Database Changes

1. **Use Existing Tables**
   - Utilize the existing tables created for previous user stories:
     - `assets` table for depreciation parameters
     - `depreciation_parameters_history` table for tracking changes
     - `depreciation_calculations` table for storing calculation results
     - `depreciation_snapshots` table for storing point-in-time calculations

### Business Logic

1. **Parameter Change Detection Logic**
   - Implement logic to detect which parameters have changed
   - Compare current parameters with new parameters
   - Determine which calculations need to be updated based on changed parameters

2. **Recalculation Logic**
   - Implement a comprehensive recalculation function that:
     - Recalculates depreciable amount if asset cost or residual value changes
     - Recalculates annual depreciation if depreciable amount or depreciation rate changes
     - Recalculates daily depreciation rate if annual depreciation changes
     - Recalculates total depreciation if any parameter changes

3. **Comparison Logic**
   - Implement logic to compare current and new calculation results
   - Calculate differences and percentage changes
   - Identify significant changes that may require special attention

4. **History Tracking Logic**
   - Record parameter changes in the history table
   - Include before and after values for each changed parameter
   - Include reason for change if provided by the user

## Frontend Tasks

### UI Components

1. **Parameter Change Preview Component**
   - Create a modal component to display the preview of recalculation
   - Show current and new parameter values side by side
   - Show current and new calculation results side by side
   - Highlight changes with visual indicators (colors, icons)
   - Include "Confirm", "Cancel", and "Edit" buttons

2. **Depreciation Parameters Form Enhancement**
   - Update the existing form to trigger recalculation preview when parameters change
   - Add a "Preview Changes" button to show the recalculation preview
   - Add a field for entering the reason for changes

3. **Change History Component Enhancement**
   - Update the history component to show parameter changes and their impact on calculations
   - Include before and after values for both parameters and calculations
   - Add filtering options to focus on specific types of changes

### API Calls

1. **Preview Depreciation Recalculation**
   - Call POST `/api/assets/{assetId}/depreciation/recalculate/preview` when parameters are changed
   - Send the new parameter values in the request
   - Handle loading states and error scenarios
   - Display the preview results in the Parameter Change Preview Component

2. **Confirm Depreciation Recalculation**
   - Call POST `/api/assets/{assetId}/depreciation/recalculate/confirm` when the user confirms the changes
   - Send the new parameter values in the request
   - Handle loading states and error scenarios
   - Update the UI with the new values after confirmation

### User Flows

1. **Update Depreciation Parameters**
   - User navigates to asset details page
   - User selects the depreciation parameters section
   - User modifies one or more parameters
   - System validates input in real-time
   - User clicks "Preview Changes" button
   - System calls the preview API and displays the recalculation preview
   - User reviews the changes

2. **Confirm or Cancel Parameter Changes**
   - User reviews the parameter changes and their impact on calculations
   - User can:
     - Click "Confirm" to apply the changes
     - Click "Edit" to modify the parameters further
     - Click "Cancel" to discard the changes
   - If confirmed, system calls the confirm API and updates the asset
   - System displays a success message and refreshes the depreciation section
   - System adds the change to the history log

3. **View Parameter Change History**
   - User navigates to the depreciation parameters history section
   - User views the list of parameter changes
   - User can filter by date, parameter type, or significance of change
   - User can select a change to view detailed before and after values
   - User can export the history for audit purposes

## Dependencies & Assumptions

### Prerequisites
- US-DEP-APM-01 (Configure Depreciation Parameters) must be implemented first
- US-DEP-APM-03 (View Depreciation Parameters History) must be implemented first
- US-DEP-DCE-01 through US-DEP-DCE-04 must be implemented first
- Asset depreciation parameters must be configurable

### Cross-team Dependencies
- Finance team needs to specify which parameter changes require approval
- Finance team needs to define thresholds for significant changes
- UI/UX team should provide design for the parameter change preview
- QA team needs to develop test cases for various parameter change scenarios