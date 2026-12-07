# US-DEP-RA-01: Generate Depreciation Schedule Report

## User Story
**As a** Finance Manager,  
**I want to** generate a depreciation schedule report for an asset or group of assets,  
**So that** I can review the projected depreciation over the assets' useful life.

## Acceptance Criteria
- **Given** I am on the reporting section
- **When** I select the depreciation schedule report
- **Then** I should be able to:
  - Select individual assets or filter assets by various criteria
  - Specify the time period for the report
  - Choose the reporting interval (monthly, quarterly, yearly)
  - Generate a report showing projected depreciation for each period
  - View the report in tabular and graphical formats
  - Export the report to Excel, PDF, or CSV format

## Backend Tasks

### API Endpoints

1. **Generate Depreciation Schedule Report API**
   - **Method**: POST
   - **Endpoint**: `/api/reports/depreciation-schedule`
   - **Request Schema**:
     ```json
     {
       "assetIds": ["string array of asset IDs (optional)"],
       "filters": {
         "categories": ["string array of category IDs (optional)"],
         "departments": ["string array of department IDs (optional)"],
         "locations": ["string array of location IDs (optional)"],
         "acquisitionDateFrom": "date (optional)",
         "acquisitionDateTo": "date (optional)"
       },
       "reportPeriod": {
         "startDate": "date",
         "endDate": "date"
       },
       "interval": "string (monthly, quarterly, yearly)",
       "includeFullyDepreciated": "boolean (default: false)"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "reportId": "string",
         "reportName": "string",
         "reportPeriod": {
           "startDate": "date",
           "endDate": "date"
         },
         "interval": "string",
         "generatedAt": "datetime",
         "assets": [
           {
             "assetId": "string",
             "assetName": "string",
             "assetCategory": "string",
             "assetCost": "number",
             "residualValue": "number",
             "depreciationRate": "number",
             "depreciationStartDate": "date",
             "expectedEndDate": "date",
             "accumulatedDepreciationToDate": "number",
             "netBookValueToDate": "number",
             "schedulePoints": [
               {
                 "periodEndDate": "date",
                 "periodDepreciation": "number",
                 "accumulatedDepreciation": "number",
                 "netBookValue": "number",
                 "residualValueReached": "boolean"
               }
             ]
           }
         ],
         "summary": {
           "totalAssets": "number",
           "totalAssetCost": "number",
           "totalResidualValue": "number",
           "totalAccumulatedDepreciationToDate": "number",
           "totalNetBookValueToDate": "number",
           "periodTotals": [
             {
               "periodEndDate": "date",
               "totalPeriodDepreciation": "number",
               "totalAccumulatedDepreciation": "number",
               "totalNetBookValue": "number"
             }
           ]
         }
       }
     }
     ```

2. **Export Depreciation Schedule Report API**
   - **Method**: GET
   - **Endpoint**: `/api/reports/depreciation-schedule/{reportId}/export`
   - **Query Parameters**:
     - `format`: Export format ('excel', 'pdf', 'csv', default: 'excel')
   - **Response**: File download (Excel, PDF, or CSV)

3. **Get Saved Reports API**
   - **Method**: GET
   - **Endpoint**: `/api/reports/depreciation-schedule/saved`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "reports": [
           {
             "reportId": "string",
             "reportName": "string",
             "reportPeriod": {
               "startDate": "date",
               "endDate": "date"
             },
             "interval": "string",
             "assetCount": "number",
             "generatedAt": "datetime",
             "generatedBy": "string"
           }
         ]
       }
     }
     ```

### Database Changes

1. **Create Depreciation Schedule Reports Table**
   - Create a table to store generated reports:
     ```sql
     CREATE TABLE depreciation_schedule_reports (
       id SERIAL PRIMARY KEY,
       report_id VARCHAR(50),
       report_name VARCHAR(100),
       start_date DATE,
       end_date DATE,
       interval VARCHAR(20),
       filters JSONB,
       report_data JSONB,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

2. **Create Report Assets Junction Table**
   - Create a table to track which assets are included in each report:
     ```sql
     CREATE TABLE depreciation_schedule_report_assets (
       id SERIAL PRIMARY KEY,
       report_id VARCHAR(50),
       asset_id VARCHAR(50) REFERENCES assets(id),
       UNIQUE(report_id, asset_id)
     );
     ```

### Business Logic

1. **Depreciation Schedule Generation Logic**
   - Implement a function to generate depreciation schedule for assets:
     ```
     function generateDepreciationSchedule(assets, startDate, endDate, interval) {
       const scheduleData = [];
       
       // For each asset
       for (const asset of assets) {
         const schedulePoints = [];
         let currentDate = new Date(startDate);
         let accumulatedDepreciation = getAccumulatedDepreciationAsOfDate(asset, startDate);
         let residualValueReached = false;
         
         // Generate schedule points for each period
         while (currentDate <= new Date(endDate)) {
           const periodEndDate = getIntervalEndDate(currentDate, interval);
           
           // Calculate depreciation for the period
           const periodDepreciation = calculateDepreciationForPeriod(
             asset, 
             currentDate, 
             periodEndDate,
             residualValueReached
           );
           
           // Update accumulated depreciation
           accumulatedDepreciation += periodDepreciation;
           
           // Calculate NBV
           const netBookValue = asset.assetCost - accumulatedDepreciation;
           
           // Check if residual value is reached
           residualValueReached = netBookValue <= asset.residualValue;
           
           // Add schedule point
           schedulePoints.push({
             periodEndDate,
             periodDepreciation,
             accumulatedDepreciation,
             netBookValue: residualValueReached ? asset.residualValue : netBookValue,
             residualValueReached
           });
           
           // Move to next period
           currentDate = advanceDate(periodEndDate, interval);
         }
         
         // Add asset schedule to result
         scheduleData.push({
           assetId: asset.id,
           assetName: asset.name,
           assetCategory: asset.category,
           assetCost: asset.assetCost,
           residualValue: asset.residualValue,
           depreciationRate: asset.depreciationRate,
           depreciationStartDate: asset.depreciationStartDate,
           expectedEndDate: asset.expectedEndDate,
           accumulatedDepreciationToDate: getAccumulatedDepreciationAsOfDate(asset, new Date()),
           netBookValueToDate: asset.assetCost - getAccumulatedDepreciationAsOfDate(asset, new Date()),
           schedulePoints
         });
       }
       
       return scheduleData;
     }
     ```

2. **Report Summary Calculation Logic**
   - Implement logic to calculate summary totals for the report
   - Calculate totals for each period across all assets
   - Calculate overall totals for asset cost, residual value, etc.

3. **Export Formatting Logic**
   - Implement Excel export with proper formatting and styling
   - Implement PDF export with proper formatting and styling
   - Implement CSV export with proper formatting

## Frontend Tasks

### UI Components

1. **Depreciation Schedule Report Form Component**
   - Create a form component for configuring the report parameters:
     - Asset selection (multi-select or filters)
     - Date range selection
     - Interval selection (monthly, quarterly, yearly)
     - Include fully depreciated assets option
     - Report name input
   - Add validation for required fields
   - Include "Generate" and "Cancel" buttons

2. **Asset Selection Component**
   - Create a component for selecting assets:
     - Individual asset selection (multi-select)
     - Filter-based selection (category, department, location, acquisition date)
     - Preview of selected assets count
   - Include search functionality
   - Support for selecting all assets matching criteria

3. **Depreciation Schedule Table Component**
   - Create a table component to display the schedule:
     - Fixed left column for asset details
     - Dynamic columns for each period
     - Totals row at the bottom
     - Highlighting for periods where residual value is reached
   - Include sorting and filtering options
   - Support for collapsing/expanding asset details
   - Include pagination for large reports

4. **Depreciation Schedule Chart Component**
   - Create a chart component to visualize the schedule:
     - Line chart showing NBV over time
     - Bar chart showing period depreciation
     - Stacked area chart showing accumulated depreciation
   - Include legend and tooltips
   - Support for zooming and panning
   - Option to toggle between different chart types

5. **Report Export Component**
   - Create controls for exporting the report:
     - Format selection (Excel, PDF, CSV)
     - Options for what to include (details, summary, charts)
     - Export button

### API Calls

1. **Generate Depreciation Schedule Report**
   - Call POST `/api/reports/depreciation-schedule` with the configured parameters
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Export Depreciation Schedule Report**
   - Call GET `/api/reports/depreciation-schedule/{reportId}/export` with the selected format
   - Handle the file download
   - Show appropriate notifications for success or failure

3. **Fetch Saved Reports**
   - Call GET `/api/reports/depreciation-schedule/saved` to load saved reports
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

### User Flows

1. **Configure and Generate Report**
   - User navigates to reporting section
   - User selects "Depreciation Schedule Report"
   - User configures report parameters (assets, date range, interval)
   - User clicks "Generate" button
   - System processes the request and displays the report
   - User can toggle between tabular and graphical views

2. **Analyze Report Data**
   - User views the generated report
   - User can sort and filter the data
   - User can collapse/expand asset details
   - User can switch between different chart types
   - User can identify trends and patterns in the data

3. **Export Report**
   - User views the generated report
   - User selects export format (Excel, PDF, CSV)
   - User clicks "Export" button
   - System generates and downloads the export file
   - User can open the file to view the exported report

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DCE-04 (Calculate Depreciation for a Specific Date) must be implemented first
- US-DEP-NBV-01 (Calculate Net Book Value) must be implemented first
- US-DEP-NBV-04 (Generate NBV Projection) must be implemented first
- Asset filtering functionality must be available

### Cross-team Dependencies
- Finance team needs to specify the required report format and content
- Finance team needs to confirm calculation methodology for projections
- UI/UX team should provide design for the report interface
- QA team needs to develop test cases for report generation scenarios