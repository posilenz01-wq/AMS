# US-DEP-NBV-03: Calculate Point-in-Time NBV

## User Story
**As a** Finance Analyst,  
**I want to** calculate the Net Book Value of an asset at any specific date,  
**So that** I can perform historical analysis and generate accurate financial reports.

## Acceptance Criteria
- **Given** an asset with defined depreciation parameters
- **When** I specify a date for NBV calculation
- **Then** the system should:
  - Calculate the total depreciation up to the specified date
  - Subtract this from the asset cost to determine NBV
  - Apply residual value protection if necessary
  - Return the NBV as of the specified date

## Backend Tasks

### API Endpoints

1. **Calculate Point-in-Time NBV API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/nbv/point-in-time`
   - **Query Parameters**:
     - `asOfDate`: The date for which to calculate NBV (required, format: YYYY-MM-DD)
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "assetCost": "number",
         "residualValue": "number",
         "depreciationStartDate": "date",
         "expectedEndDate": "date",
         "asOfDate": "date",
         "totalDepreciation": "number",
         "calculatedNBV": "number",
         "netBookValue": "number",
         "residualValueProtectionApplied": "boolean",
         "calculationDate": "datetime"
       }
     }
     ```

2. **Batch Calculate Point-in-Time NBV API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/nbv/point-in-time/batch`
   - **Request Schema**:
     ```json
     {
       "assetIds": ["string array of asset IDs"],
       "asOfDate": "date (YYYY-MM-DD)"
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
             "netBookValue": "number",
             "residualValueProtectionApplied": "boolean"
           }
         ],
         "asOfDate": "date",
         "calculationDate": "datetime"
       }
     }
     ```

3. **NBV Timeline API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/nbv/timeline`
   - **Query Parameters**:
     - `startDate`: Start date for the timeline (required, format: YYYY-MM-DD)
     - `endDate`: End date for the timeline (required, format: YYYY-MM-DD)
     - `interval`: Interval between points ('monthly', 'quarterly', 'yearly', default: 'monthly')
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "timeline": [
           {
             "date": "date",
             "assetCost": "number",
             "totalDepreciation": "number",
             "netBookValue": "number",
             "residualValueProtectionApplied": "boolean"
           }
         ],
         "calculationDate": "datetime"
       }
     }
     ```

### Database Changes

1. **Enhance Depreciation Snapshots Table**
   - Ensure the depreciation_snapshots table has all necessary columns:
     ```sql
     ALTER TABLE depreciation_snapshots 
     ADD COLUMN asset_cost DECIMAL(15,2),
     ADD COLUMN residual_value DECIMAL(15,2),
     ADD COLUMN calculated_nbv DECIMAL(15,2),
     ADD COLUMN residual_value_protection_applied BOOLEAN DEFAULT FALSE;
     ```

2. **Create NBV Timeline Cache Table**
   - Create a table to cache NBV timeline calculations:
     ```sql
     CREATE TABLE nbv_timeline_cache (
       id SERIAL PRIMARY KEY,
       asset_id VARCHAR(50) REFERENCES assets(id),
       as_of_date DATE,
       asset_cost DECIMAL(15,2),
       residual_value DECIMAL(15,2),
       total_depreciation DECIMAL(15,2),
       calculated_nbv DECIMAL(15,2),
       net_book_value DECIMAL(15,2),
       residual_value_protection_applied BOOLEAN,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       expires_at TIMESTAMP
     );
     ```

3. **Add Indexes for Performance**
   - Add indexes to improve query performance:
     ```sql
     CREATE INDEX idx_nbv_timeline_cache_asset_id ON nbv_timeline_cache(asset_id);
     CREATE INDEX idx_nbv_timeline_cache_as_of_date ON nbv_timeline_cache(as_of_date);
     CREATE UNIQUE INDEX idx_nbv_timeline_cache_asset_date ON nbv_timeline_cache(asset_id, as_of_date);
     ```

### Business Logic

1. **Point-in-Time NBV Calculation Logic**
   - Implement a function to calculate NBV for a specific date:
     ```
     function calculatePointInTimeNBV(asset, asOfDate) {
       // Calculate total depreciation up to the specified date
       const totalDepreciation = calculateTotalDepreciationAsOfDate(asset, asOfDate);
       
       // Calculate NBV
       const calculatedNBV = asset.assetCost - totalDepreciation;
       
       // Apply residual value protection
       const { netBookValue, residualValueProtectionApplied } = 
         applyResidualValueProtection(calculatedNBV, asset.residualValue);
       
       return {
         assetCost: asset.assetCost,
         residualValue: asset.residualValue,
         totalDepreciation,
         calculatedNBV,
         netBookValue,
         residualValueProtectionApplied
       };
     }
     ```

2. **NBV Timeline Generation Logic**
   - Implement logic to generate NBV values at regular intervals
   - Support different interval options (monthly, quarterly, yearly)
   - Cache results for performance optimization

3. **Caching Strategy**
   - Implement a caching mechanism for frequently requested dates
   - Set appropriate expiration for cached values
   - Invalidate cache when asset parameters change

## Frontend Tasks

### UI Components

1. **Point-in-Time NBV Calculator Component**
   - Create a form component for calculating NBV as of a specific date
   - Include a date picker for selecting the as-of date
   - Add a "Calculate" button to trigger the calculation
   - Display the calculation results in a clear, structured format

2. **NBV Timeline Component**
   - Create a component to display NBV values over time
   - Include both tabular and graphical (chart) representations
   - Allow selection of different time intervals
   - Highlight points where residual value protection is applied

3. **Historical NBV Comparison Component**
   - Create a component to compare NBV at different points in time
   - Allow selection of multiple dates for comparison
   - Display differences in absolute and percentage terms
   - Include export functionality for reports

### API Calls

1. **Calculate Point-in-Time NBV**
   - Call GET `/api/assets/{assetId}/nbv/point-in-time` with the selected as-of date
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Fetch NBV Timeline**
   - Call GET `/api/assets/{assetId}/nbv/timeline` with the selected date range and interval
   - Handle loading states and error scenarios
   - Update the timeline component with the fetched data

### User Flows

1. **Calculate NBV for a Specific Date**
   - User navigates to asset details page
   - User selects the point-in-time NBV calculator
   - User selects a date using the date picker
   - User clicks "Calculate" button
   - System calculates NBV as of the selected date
   - System displays the calculation results
   - User can print or export the results

2. **View NBV Timeline**
   - User navigates to asset details page
   - User selects the NBV timeline section
   - User selects a date range and interval
   - System generates and displays the NBV timeline
   - User can toggle between tabular and chart views
   - User can export the timeline data

3. **Compare NBV at Different Points in Time**
   - User navigates to asset details page
   - User selects the historical NBV comparison tool
   - User selects multiple dates for comparison
   - System calculates and displays NBV for each selected date
   - System highlights differences between the values
   - User can export the comparison data

## Dependencies & Assumptions

### Prerequisites
- US-DEP-NBV-01 (Calculate Net Book Value) must be implemented first
- US-DEP-NBV-02 (Implement Residual Value Protection) must be implemented first
- US-DEP-DCE-04 (Calculate Depreciation for a Specific Date) must be implemented first
- Asset depreciation parameters must be configured correctly

### Cross-team Dependencies
- Finance team needs to confirm the calculation methodology for historical NBV
- Finance team needs to specify reporting requirements for point-in-time NBV
- UI/UX team should provide design for the NBV calculator and timeline components
- QA team needs to develop test cases for point-in-time NBV calculation scenarios