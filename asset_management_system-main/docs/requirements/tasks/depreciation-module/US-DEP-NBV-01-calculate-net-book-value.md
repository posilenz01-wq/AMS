# US-DEP-NBV-01: Calculate Net Book Value

## User Story
**As a** Finance Analyst,  
**I want to** have the system automatically calculate the Net Book Value for an asset,  
**So that** I can determine the current accounting value of the asset at any point in time.

## Acceptance Criteria
- **Given** an asset with a defined cost and calculated total depreciation
- **When** the system calculates Net Book Value
- **Then** it should subtract the total depreciation from the asset cost (NBV = Asset Cost - Total Depreciation Till Date)
- **And** display the NBV along with the calculation date

## Backend Tasks

### API Endpoints

1. **Calculate Net Book Value API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/nbv`
   - **Query Parameters**:
     - `asOfDate`: The date for which to calculate NBV (optional, default: current date)
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "assetCost": "number",
         "totalDepreciation": "number",
         "netBookValue": "number",
         "calculationDate": "datetime",
         "asOfDate": "date"
       }
     }
     ```

2. **Batch Calculate Net Book Value API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/nbv/batch`
   - **Request Schema**:
     ```json
     {
       "assetIds": ["string array of asset IDs"],
       "asOfDate": "date (optional, default: current date)"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assets": [
           {
             "assetId": "string",
             "assetCost": "number",
             "totalDepreciation": "number",
             "netBookValue": "number"
           }
         ],
         "calculationDate": "datetime",
         "asOfDate": "date"
       }
     }
     ```

### Database Changes

1. **Add Net Book Value to Depreciation Calculations Table**
   - If a depreciation calculations table exists, ensure it has a column for net book value:
     ```sql
     ALTER TABLE depreciation_calculations ADD COLUMN net_book_value DECIMAL(15,2);
     ```

2. **Add Net Book Value to Depreciation Snapshots Table**
   - If a depreciation snapshots table exists, ensure it has a column for net book value:
     ```sql
     ALTER TABLE depreciation_snapshots ADD COLUMN net_book_value DECIMAL(15,2);
     ```

3. **Create NBV History Table**
   - Create a table to track NBV history for audit purposes:
     ```sql
     CREATE TABLE nbv_history (
       id SERIAL PRIMARY KEY,
       asset_id VARCHAR(50) REFERENCES assets(id),
       calculation_date TIMESTAMP,
       as_of_date DATE,
       asset_cost DECIMAL(15,2),
       total_depreciation DECIMAL(15,2),
       net_book_value DECIMAL(15,2),
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

### Business Logic

1. **Net Book Value Calculation Logic**
   - Implement a function to calculate net book value:
     ```
     function calculateNetBookValue(assetCost, totalDepreciation) {
       // Ensure totalDepreciation is not greater than assetCost
       const effectiveTotalDepreciation = Math.min(assetCost, totalDepreciation);
       
       // Calculate NBV
       return assetCost - effectiveTotalDepreciation;
     }
     ```

2. **NBV History Tracking Logic**
   - Record NBV calculations in the history table for audit purposes
   - Include asset cost, total depreciation, and calculation date
   - Store the as-of date for point-in-time calculations

3. **Integration with Depreciation Calculation Flow**
   - Ensure the NBV calculation follows the total depreciation calculation
   - Update NBV whenever depreciation is recalculated
   - Apply residual value protection (to be implemented in US-DEP-NBV-02)

## Frontend Tasks

### UI Components

1. **Net Book Value Display Component**
   - Add a field to display the NBV in the asset details page
   - Include a tooltip explaining the calculation (Asset Cost - Total Depreciation)
   - Format the value as currency
   - Show the calculation date and as-of date

2. **NBV History Component**
   - Create a component to display the history of NBV calculations
   - Show a table with columns for date, asset cost, total depreciation, and NBV
   - Include filtering and sorting options
   - Add export functionality (CSV, PDF)

3. **Asset List Enhancement**
   - Add an NBV column to the asset list view
   - Allow sorting and filtering by NBV
   - Include a total NBV for selected assets or filtered results

### API Calls

1. **Fetch Net Book Value**
   - Call GET `/api/assets/{assetId}/nbv` when loading the asset details page
   - Optionally include an as-of date parameter
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Batch Fetch Net Book Values**
   - Call POST `/api/assets/nbv/batch` when loading the asset list page
   - Send the list of visible asset IDs
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

### User Flows

1. **View Current Net Book Value**
   - User navigates to asset details page
   - System automatically calculates and displays the current NBV
   - User can see how the NBV is calculated (asset cost and total depreciation)

2. **View Historical Net Book Value**
   - User navigates to asset details page
   - User selects the NBV history section
   - System displays a list of historical NBV calculations
   - User can filter by date range or sort by different columns
   - User can export the history for reporting purposes

3. **View Net Book Values in Asset List**
   - User navigates to asset list page
   - System displays NBV for each asset in the list
   - User can sort the list by NBV (ascending or descending)
   - User can filter assets by NBV range
   - User can see the total NBV for the filtered assets

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DCE-01 through US-DEP-DCE-04 must be implemented first
- Total depreciation calculation must be implemented and working correctly
- Asset cost must be available in the system

### Cross-team Dependencies
- Finance team needs to confirm the NBV calculation formula
- Finance team needs to specify requirements for NBV history tracking
- UI/UX team should provide design for displaying NBV in asset details and list views
- QA team needs to develop test cases for NBV calculation scenarios