# US-DEP-DCE-01: Calculate Depreciable Amount

## User Story
**As a** Finance Analyst,  
**I want to** have the system automatically calculate the depreciable amount for an asset,  
**So that** I can ensure accurate depreciation calculations based on asset cost and residual value.

## Acceptance Criteria
- **Given** an asset with a defined cost and residual value
- **When** the system calculates depreciation
- **Then** it should first determine the depreciable amount as (Asset Cost - Residual Value)
- **And** the depreciable amount should be used as the basis for all depreciation calculations

## Backend Tasks

### API Endpoints

1. **Calculate Depreciable Amount API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/depreciation/depreciable-amount`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "assetCost": "number",
         "residualValue": "number",
         "depreciableAmount": "number",
         "calculationDate": "datetime"
       }
     }
     ```

2. **Update Existing Depreciation Calculation API**
   - Modify existing depreciation calculation endpoints to include depreciable amount in the response

### Database Changes

1. **Add Depreciable Amount to Depreciation Calculations Table**
   - If a depreciation calculations table exists, add a column for depreciable amount:
     ```sql
     ALTER TABLE depreciation_calculations ADD COLUMN depreciable_amount DECIMAL(15,2);
     ```

2. **Create Depreciation Calculations Table (if not exists)**
   - If no depreciation calculations table exists, create one:
     ```sql
     CREATE TABLE depreciation_calculations (
       id SERIAL PRIMARY KEY,
       asset_id VARCHAR(50) REFERENCES assets(id),
       calculation_date DATE,
       asset_cost DECIMAL(15,2),
       residual_value DECIMAL(15,2),
       depreciable_amount DECIMAL(15,2),
       depreciation_rate DECIMAL(5,2),
       annual_depreciation DECIMAL(15,2),
       daily_depreciation DECIMAL(15,2),
       accumulated_depreciation DECIMAL(15,2),
       net_book_value DECIMAL(15,2),
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

### Business Logic

1. **Depreciable Amount Calculation Logic**
   - Implement a function to calculate depreciable amount:
     ```
     function calculateDepreciableAmount(assetCost, residualValue) {
       // Ensure residual value is not greater than asset cost
       if (residualValue >= assetCost) {
         return 0;
       }
       
       return assetCost - residualValue;
     }
     ```

2. **Edge Case Handling**
   - Handle cases where residual value equals or exceeds asset cost
   - Handle cases where asset cost or residual value is null or undefined
   - Handle cases where asset cost or residual value is negative

3. **Integration with Depreciation Calculation Flow**
   - Ensure the depreciable amount calculation is performed first in the depreciation calculation process
   - Use the calculated depreciable amount as the basis for all subsequent calculations

## Frontend Tasks

### UI Components

1. **Depreciable Amount Display Component**
   - Add a field to display the depreciable amount in the asset depreciation section
   - Include a tooltip explaining the calculation (Asset Cost - Residual Value)
   - Format the value as currency

2. **Depreciation Calculation Form Enhancement**
   - Update the depreciation calculation form to show the depreciable amount
   - Make the field read-only as it's calculated automatically
   - Update the display when asset cost or residual value changes

### API Calls

1. **Fetch Depreciable Amount**
   - Call GET `/api/assets/{assetId}/depreciation/depreciable-amount` when loading the depreciation section
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Real-time Calculation**
   - Implement client-side calculation to update the displayed depreciable amount in real-time when the user changes asset cost or residual value
   - Validate the server-calculated value when it's received

### User Flows

1. **View Depreciable Amount**
   - User navigates to asset details page
   - User views the depreciation section
   - System displays the depreciable amount along with asset cost and residual value
   - User can see how the depreciable amount is calculated

2. **Update Parameters Affecting Depreciable Amount**
   - User updates asset cost or residual value
   - System recalculates and displays the new depreciable amount in real-time
   - System shows a visual indication that the value has changed
   - When the user saves the changes, the server confirms the calculation

## Dependencies & Assumptions

### Prerequisites
- Asset management module must be implemented
- US-DEP-APM-01 (Configure Depreciation Parameters) must be implemented first
- Asset cost and residual value must be available for the asset

### Cross-team Dependencies
- Finance team needs to confirm the depreciable amount calculation formula
- UI/UX team should provide design for displaying the depreciable amount
- QA team needs to develop test cases for depreciable amount calculation