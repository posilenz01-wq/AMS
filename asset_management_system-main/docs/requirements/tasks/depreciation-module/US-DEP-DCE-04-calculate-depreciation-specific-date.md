# US-DEP-DCE-04: Calculate Depreciation for a Specific Date

## User Story
**As a** Finance Analyst,  
**I want to** calculate the total depreciation for an asset up to a specific date,  
**So that** I can determine the accumulated depreciation at any point in time.

## Acceptance Criteria
- **Given** an asset with defined depreciation parameters
- **When** I specify a report date for valuation
- **Then** the system should:
  - Calculate the elapsed days between the Depreciation Start Date and the Report Date
  - Ensure elapsed days does not exceed days until Expected End Date
  - Multiply the daily depreciation rate by the elapsed days
  - Add this to any Accumulated Depreciation Opening Balance
  - Return the total depreciation up to the specified date

## Backend Tasks

### API Endpoints

1. **Calculate Depreciation for Specific Date API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/depreciation/as-of-date`
   - **Query Parameters**:
     - `reportDate`: The date for which to calculate depreciation (required, format: YYYY-MM-DD)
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
         "depreciationRate": "number",
         "depreciationStartDate": "date",
         "expectedEndDate": "date",
         "reportDate": "date",
         "elapsedDays": "number",
         "dailyDepreciationRate": "number",
         "periodDepreciation": "number",
         "accumulatedDepreciationOpeningBalance": "number",
         "totalDepreciation": "number",
         "calculationDate": "datetime"
       }
     }
     ```

2. **Batch Calculate Depreciation API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/depreciation/as-of-date/batch`
   - **Request Schema**:
     ```json
     {
       "assetIds": ["string array of asset IDs"],
       "reportDate": "date (YYYY-MM-DD)"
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
             "totalDepreciation": "number",
             "calculationDetails": { /* Same as single asset response */ }
           }
         ]
       }
     }
     ```

### Database Changes

1. **Create Depreciation Snapshots Table**
   - Create a table to store depreciation calculations for specific dates:
     ```sql
     CREATE TABLE depreciation_snapshots (
       id SERIAL PRIMARY KEY,
       asset_id VARCHAR(50) REFERENCES assets(id),
       report_date DATE,
       elapsed_days INT,
       period_depreciation DECIMAL(15,2),
       accumulated_depreciation_opening_balance DECIMAL(15,2),
       total_depreciation DECIMAL(15,2),
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

2. **Add Indexes for Performance**
   - Add indexes to improve query performance:
     ```sql
     CREATE INDEX idx_depreciation_snapshots_asset_id ON depreciation_snapshots(asset_id);
     CREATE INDEX idx_depreciation_snapshots_report_date ON depreciation_snapshots(report_date);
     CREATE UNIQUE INDEX idx_depreciation_snapshots_asset_report_date ON depreciation_snapshots(asset_id, report_date);
     ```

### Business Logic

1. **Elapsed Days Calculation Logic**
   - Implement a function to calculate elapsed days:
     ```
     function calculateElapsedDays(depreciationStartDate, reportDate, expectedEndDate) {
       // Calculate days between depreciation start date and report date
       const startDate = new Date(depreciationStartDate);
       const reportDateObj = new Date(reportDate);
       const endDateObj = new Date(expectedEndDate);
       
       // If report date is before start date, return 0
       if (reportDateObj < startDate) {
         return 0;
       }
       
       // If report date is after end date, use end date instead
       const effectiveReportDate = reportDateObj > endDateObj ? endDateObj : reportDateObj;
       
       // Calculate elapsed days
       const elapsedDays = Math.floor((effectiveReportDate - startDate) / (24 * 60 * 60 * 1000));
       
       return elapsedDays;
     }
     ```

2. **Period Depreciation Calculation Logic**
   - Implement a function to calculate depreciation for the period:
     ```
     function calculatePeriodDepreciation(dailyDepreciationRate, elapsedDays) {
       return dailyDepreciationRate * elapsedDays;
     }
     ```

3. **Total Depreciation Calculation Logic**
   - Implement a function to calculate total depreciation:
     ```
     function calculateTotalDepreciation(periodDepreciation, accumulatedDepreciationOpeningBalance) {
       return periodDepreciation + (accumulatedDepreciationOpeningBalance || 0);
     }
     ```

4. **Caching and Performance Optimization**
   - Implement caching for frequently requested dates (e.g., month-end, quarter-end)
   - Store calculation results in the depreciation_snapshots table for reuse
   - Implement batch processing for calculating depreciation for multiple assets

## Frontend Tasks

### UI Components

1. **Depreciation Calculator Component**
   - Create a form component for calculating depreciation as of a specific date
   - Include a date picker for selecting the report date
   - Add a "Calculate" button to trigger the calculation
   - Display the calculation results in a clear, structured format

2. **Depreciation Results Display Component**
   - Create a component to display the depreciation calculation results
   - Show all relevant values (asset cost, residual value, elapsed days, etc.)
   - Format currency values appropriately
   - Include a "Print" or "Export" button for the results

3. **Batch Calculation Component**
   - Create a component for batch calculating depreciation for multiple assets
   - Allow selection of assets from a list or by criteria (category, department, etc.)
   - Include a date picker for selecting the report date
   - Display batch results in a tabular format with sorting and filtering options

### API Calls

1. **Calculate Depreciation for Specific Date**
   - Call GET `/api/assets/{assetId}/depreciation/as-of-date` with the selected report date
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Batch Calculate Depreciation**
   - Call POST `/api/assets/depreciation/as-of-date/batch` with the selected assets and report date
   - Handle loading states and error scenarios
   - Update the UI with the fetched data
   - Implement pagination for large result sets

### User Flows

1. **Calculate Depreciation for a Single Asset**
   - User navigates to asset details page
   - User selects the depreciation calculator section
   - User selects a report date using the date picker
   - User clicks "Calculate" button
   - System calculates depreciation up to the selected date
   - System displays the calculation results
   - User can print or export the results

2. **Batch Calculate Depreciation for Multiple Assets**
   - User navigates to the batch depreciation calculator
   - User selects multiple assets or asset criteria
   - User selects a report date using the date picker
   - User clicks "Calculate" button
   - System calculates depreciation for all selected assets
   - System displays the results in a tabular format
   - User can sort, filter, and export the results

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DCE-01 (Calculate Depreciable Amount) must be implemented first
- US-DEP-DCE-02 (Calculate Annual Depreciation) must be implemented first
- US-DEP-DCE-03 (Calculate Daily Depreciation Rate) must be implemented first
- Asset depreciation parameters must be configured correctly

### Cross-team Dependencies
- Finance team needs to confirm the calculation methodology for partial periods
- Finance team needs to specify how to handle edge cases (e.g., report date before start date)
- UI/UX team should provide design for the depreciation calculator and results display
- QA team needs to develop test cases for depreciation calculation scenarios