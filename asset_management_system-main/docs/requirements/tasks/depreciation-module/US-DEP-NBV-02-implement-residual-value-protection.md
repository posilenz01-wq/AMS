# US-DEP-NBV-02: Implement Residual Value Protection

## User Story
**As a** Finance Manager,  
**I want to** ensure that an asset's Net Book Value never falls below its residual value,  
**So that** we maintain accurate financial records in accordance with accounting principles.

## Acceptance Criteria
- **Given** an asset with a defined residual value
- **When** the system calculates Net Book Value
- **Then** it should compare the calculated NBV with the residual value
- **And** if the calculated NBV is less than the residual value, the system should set NBV equal to the residual value

## Backend Tasks

### API Endpoints

1. **Enhance Net Book Value API**
   - Modify the existing NBV API endpoints to implement residual value protection:
     - GET `/api/assets/{assetId}/nbv`
     - POST `/api/assets/nbv/batch`
   - Update the response schema to include residual value information:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "assetCost": "number",
         "residualValue": "number",
         "totalDepreciation": "number",
         "calculatedNBV": "number",  // NBV before residual value protection
         "netBookValue": "number",   // NBV after residual value protection
         "residualValueProtectionApplied": "boolean",
         "calculationDate": "datetime",
         "asOfDate": "date"
       }
     }
     ```

2. **Add Residual Value Protection Status API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/residual-value-status`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "residualValue": "number",
         "currentNBV": "number",
         "residualValueReached": "boolean",
         "projectedResidualValueDate": "date",
         "daysUntilResidualValue": "number"
       }
     }
     ```

### Database Changes

1. **Add Residual Value Protection Flags to Tables**
   - Add columns to track residual value protection status:
     ```sql
     ALTER TABLE depreciation_calculations ADD COLUMN residual_value_protection_applied BOOLEAN DEFAULT FALSE;
     ALTER TABLE depreciation_snapshots ADD COLUMN residual_value_protection_applied BOOLEAN DEFAULT FALSE;
     ALTER TABLE nbv_history ADD COLUMN residual_value_protection_applied BOOLEAN DEFAULT FALSE;
     ALTER TABLE nbv_history ADD COLUMN calculated_nbv DECIMAL(15,2);
     ```

2. **Create Residual Value Reached Events Table**
   - Create a table to track when assets reach their residual value:
     ```sql
     CREATE TABLE residual_value_reached_events (
       id SERIAL PRIMARY KEY,
       asset_id VARCHAR(50) REFERENCES assets(id),
       event_date DATE,
       residual_value DECIMAL(15,2),
       calculated_nbv DECIMAL(15,2),
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

### Business Logic

1. **Residual Value Protection Logic**
   - Implement a function to apply residual value protection:
     ```
     function applyResidualValueProtection(calculatedNBV, residualValue) {
       // If calculated NBV is less than residual value, return residual value
       if (calculatedNBV < residualValue) {
         return {
           netBookValue: residualValue,
           residualValueProtectionApplied: true
         };
       }
       
       // Otherwise, return calculated NBV
       return {
         netBookValue: calculatedNBV,
         residualValueProtectionApplied: false
       };
     }
     ```

2. **Residual Value Reached Detection Logic**
   - Implement logic to detect when an asset reaches its residual value
   - Record the event in the residual_value_reached_events table
   - Generate notifications for finance team

3. **Depreciation Calculation Integration**
   - Modify the depreciation calculation logic to stop calculating further depreciation once residual value is reached
   - Update all NBV calculations to apply residual value protection
   - Ensure consistency across all depreciation and NBV calculations

4. **Residual Value Projection Logic**
   - Implement logic to project when an asset will reach its residual value
   - Calculate days until residual value is reached based on current depreciation rate

## Frontend Tasks

### UI Components

1. **Enhanced NBV Display Component**
   - Update the NBV display to show when residual value protection is applied
   - Add visual indicators (icon, color) to highlight when NBV equals residual value
   - Include a tooltip explaining residual value protection

2. **Residual Value Status Component**
   - Create a component to display residual value status information
   - Show current NBV vs. residual value
   - Display projected date when residual value will be reached
   - Include a progress bar or similar visual to show proximity to residual value

3. **Asset List Enhancement**
   - Add indicators in the asset list for assets that have reached residual value
   - Add a filter option to show only assets at residual value
   - Include a count of assets at residual value in summary statistics

### API Calls

1. **Fetch Enhanced NBV Data**
   - Update existing NBV API calls to handle the enhanced response format
   - Process the residual value protection information
   - Update the UI to reflect residual value protection status

2. **Fetch Residual Value Status**
   - Call GET `/api/assets/{assetId}/residual-value-status` when loading the asset details page
   - Handle loading states and error scenarios
   - Update the Residual Value Status Component with the fetched data

### User Flows

1. **View Asset with Residual Value Protection Applied**
   - User navigates to asset details page
   - System calculates NBV with residual value protection
   - System displays NBV with an indicator that residual value protection is applied
   - User can see both the calculated NBV and the protected NBV (equal to residual value)

2. **View Residual Value Status**
   - User navigates to asset details page
   - User views the residual value status section
   - System displays current status and projection information
   - User can see when the asset is expected to reach its residual value

3. **Filter Assets by Residual Value Status**
   - User navigates to asset list page
   - User selects filter option to show assets at residual value
   - System displays only assets where NBV equals residual value
   - User can see a count of how many assets have reached residual value

## Dependencies & Assumptions

### Prerequisites
- US-DEP-NBV-01 (Calculate Net Book Value) must be implemented first
- Residual value must be defined for assets
- NBV calculation must be implemented and working correctly

### Cross-team Dependencies
- Finance team needs to confirm the residual value protection rules
- Finance team needs to specify notification requirements when assets reach residual value
- UI/UX team should provide design for displaying residual value protection status
- QA team needs to develop test cases for residual value protection scenarios