# US-DEP-RA-02: Generate Accumulated Depreciation Report

## User Story
**As a** Finance Analyst,  
**I want to** generate an accumulated depreciation report as of a specific date,  
**So that** I can prepare financial statements and analyze the total depreciation expense.

## Acceptance Criteria
- **Given** I am on the reporting section
- **When** I select the accumulated depreciation report
- **Then** I should be able to:
  - Specify the report date
  - Filter assets by various criteria (department, category, location, etc.)
  - Generate a report showing the accumulated depreciation for each asset
  - View subtotals by asset category, department, or other groupings
  - Export the report to Excel, PDF, or CSV format

## Backend Tasks

### API Endpoints

1. **Generate Accumulated Depreciation Report API**
   - **Method**: POST
   - **Endpoint**: `/api/reports/accumulated-depreciation`
   - **Request Schema**:
     ```json
     {
       "reportDate": "date",
       "assetIds": ["string array of asset IDs (optional)"],
       "filters": {
         "categories": ["string array of category IDs (optional)"],
         "departments": ["string array of department IDs (optional)"],
         "locations": ["string array of location IDs (optional)"],
         "acquisitionDateFrom": "date (optional)",
         "acquisitionDateTo": "date (optional)"
       },
       "groupBy": ["string array of grouping fields (category, department, location)"],
       "includeFullyDepreciated": "boolean (default: true)",
       "includeZeroDepreciation": "boolean (default: false)"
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
         "reportDate": "date",
         "generatedAt": "datetime",
         "assets": [
           {
             "assetId": "string",
             "assetName": "string",
             "assetCategory": "string",
             "department": "string",
             "location": "string",
             "acquisitionDate": "date",
             "assetCost": "number",
             "residualValue": "number",
             "depreciationStartDate": "date",
             "expectedEndDate": "date",
             "accumulatedDepreciation": "number",
             "netBookValue": "number",
             "depreciationPercentage": "number",
             "fullyDepreciated": "boolean"
           }
         ],
         "groupings": [
           {
             "groupName": "string",
             "groupValue": "string",
             "assetCount": "number",
             "totalAssetCost": "number",
             "totalResidualValue": "number",
             "totalAccumulatedDepreciation": "number",
             "totalNetBookValue": "number",
             "averageDepreciationPercentage": "number"
           }
         ],
         "summary": {
           "totalAssets": "number",
           "totalAssetCost": "number",
           "totalResidualValue": "number",
           "totalAccumulatedDepreciation": "number",
           "totalNetBookValue": "number",
           "overallDepreciationPercentage": "number"
         }
       }
     }
     ```

2. **Export Accumulated Depreciation Report API**
   - **Method**: GET
   - **Endpoint**: `/api/reports/accumulated-depreciation/{reportId}/export`
   - **Query Parameters**:
     - `format`: Export format ('excel', 'pdf', 'csv', default: 'excel')
   - **Response**: File download (Excel, PDF, or CSV)

3. **Get Saved Reports API**
   - **Method**: GET
   - **Endpoint**: `/api/reports/accumulated-depreciation/saved`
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
             "reportDate": "date",
             "assetCount": "number",
             "generatedAt": "datetime",
             "generatedBy": "string"
           }
         ]
       }
     }
     ```

### Database Changes

1. **Create Accumulated Depreciation Reports Table**
   - Create a table to store generated reports:
     ```sql
     CREATE TABLE accumulated_depreciation_reports (
       id SERIAL PRIMARY KEY,
       report_id VARCHAR(50),
       report_name VARCHAR(100),
       report_date DATE,
       filters JSONB,
       group_by JSONB,
       report_data JSONB,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

2. **Create Report Assets Junction Table**
   - Create a table to track which assets are included in each report:
     ```sql
     CREATE TABLE accumulated_depreciation_report_assets (
       id SERIAL PRIMARY KEY,
       report_id VARCHAR(50),
       asset_id VARCHAR(50) REFERENCES assets(id),
       UNIQUE(report_id, asset_id)
     );
     ```

### Business Logic

1. **Accumulated Depreciation Calculation Logic**
   - Implement a function to calculate accumulated depreciation for assets:
     ```
     function calculateAccumulatedDepreciation(assets, reportDate) {
       const result = [];
       
       // For each asset
       for (const asset of assets) {
         // Calculate accumulated depreciation as of report date
         const accumulatedDepreciation = calculateTotalDepreciationAsOfDate(asset, reportDate);
         
         // Calculate NBV
         const netBookValue = asset.assetCost - accumulatedDepreciation;
         
         // Calculate depreciation percentage
         const depreciableAmount = asset.assetCost - asset.residualValue;
         const depreciationPercentage = depreciableAmount > 0 
           ? (accumulatedDepreciation / depreciableAmount) * 100 
           : 0;
         
         // Check if fully depreciated
         const fullyDepreciated = netBookValue <= asset.residualValue;
         
         // Add asset data to result
         result.push({
           assetId: asset.id,
           assetName: asset.name,
           assetCategory: asset.category,
           department: asset.department,
           location: asset.location,
           acquisitionDate: asset.acquisitionDate,
           assetCost: asset.assetCost,
           residualValue: asset.residualValue,
           depreciationStartDate: asset.depreciationStartDate,
           expectedEndDate: asset.expectedEndDate,
           accumulatedDepreciation,
           netBookValue,
           depreciationPercentage,
           fullyDepreciated
         });
       }
       
       return result;
     }
     ```

2. **Grouping and Summary Logic**
   - Implement logic to group assets and calculate subtotals:
     ```
     function createGroupingsAndSummary(assetData, groupByFields) {
       const groupings = [];
       const groupMap = new Map();
       
       // Create groupings
       for (const field of groupByFields) {
         // Group assets by the specified field
         const fieldGroups = new Map();
         
         for (const asset of assetData) {
           const groupValue = asset[field];
           if (!fieldGroups.has(groupValue)) {
             fieldGroups.set(groupValue, {
               assets: [],
               totalAssetCost: 0,
               totalResidualValue: 0,
               totalAccumulatedDepreciation: 0,
               totalNetBookValue: 0
             });
           }
           
           const group = fieldGroups.get(groupValue);
           group.assets.push(asset);
           group.totalAssetCost += asset.assetCost;
           group.totalResidualValue += asset.residualValue;
           group.totalAccumulatedDepreciation += asset.accumulatedDepreciation;
           group.totalNetBookValue += asset.netBookValue;
         }
         
         // Create grouping objects
         for (const [groupValue, group] of fieldGroups.entries()) {
           groupings.push({
             groupName: field,
             groupValue,
             assetCount: group.assets.length,
             totalAssetCost: group.totalAssetCost,
             totalResidualValue: group.totalResidualValue,
             totalAccumulatedDepreciation: group.totalAccumulatedDepreciation,
             totalNetBookValue: group.totalNetBookValue,
             averageDepreciationPercentage: calculateAverageDepreciationPercentage(group.assets)
           });
         }
       }
       
       // Create summary
       const summary = {
         totalAssets: assetData.length,
         totalAssetCost: assetData.reduce((sum, asset) => sum + asset.assetCost, 0),
         totalResidualValue: assetData.reduce((sum, asset) => sum + asset.residualValue, 0),
         totalAccumulatedDepreciation: assetData.reduce((sum, asset) => sum + asset.accumulatedDepreciation, 0),
         totalNetBookValue: assetData.reduce((sum, asset) => sum + asset.netBookValue, 0)
       };
       
       summary.overallDepreciationPercentage = calculateOverallDepreciationPercentage(summary);
       
       return { groupings, summary };
     }
     ```

3. **Export Formatting Logic**
   - Implement Excel export with proper formatting and styling
   - Implement PDF export with proper formatting and styling
   - Implement CSV export with proper formatting

## Frontend Tasks

### UI Components

1. **Accumulated Depreciation Report Form Component**
   - Create a form component for configuring the report parameters:
     - Report date selection
     - Asset selection (multi-select or filters)
     - Grouping options (category, department, location)
     - Include fully depreciated assets option
     - Include zero depreciation assets option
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

3. **Accumulated Depreciation Table Component**
   - Create a table component to display the report:
     - Columns for asset details and depreciation values
     - Grouping headers for selected groupings
     - Subtotal rows for each group
     - Grand total row at the bottom
     - Highlighting for fully depreciated assets
   - Include sorting and filtering options
   - Support for collapsing/expanding groups
   - Include pagination for large reports

4. **Report Summary Component**
   - Create a component to display report summary:
     - Total asset count
     - Total asset cost
     - Total accumulated depreciation
     - Total net book value
     - Overall depreciation percentage
   - Include visual indicators for depreciation progress
   - Add charts to visualize the summary data

5. **Report Export Component**
   - Create controls for exporting the report:
     - Format selection (Excel, PDF, CSV)
     - Options for what to include (details, summary, charts)
     - Export button

### API Calls

1. **Generate Accumulated Depreciation Report**
   - Call POST `/api/reports/accumulated-depreciation` with the configured parameters
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Export Accumulated Depreciation Report**
   - Call GET `/api/reports/accumulated-depreciation/{reportId}/export` with the selected format
   - Handle the file download
   - Show appropriate notifications for success or failure

3. **Fetch Saved Reports**
   - Call GET `/api/reports/accumulated-depreciation/saved` to load saved reports
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

### User Flows

1. **Configure and Generate Report**
   - User navigates to reporting section
   - User selects "Accumulated Depreciation Report"
   - User configures report parameters (date, assets, groupings)
   - User clicks "Generate" button
   - System processes the request and displays the report
   - User can view the report with groupings and subtotals

2. **Analyze Report Data**
   - User views the generated report
   - User can sort and filter the data
   - User can collapse/expand groups
   - User can identify assets with high/low depreciation
   - User can analyze depreciation patterns by category, department, or location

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
- Asset filtering functionality must be available

### Cross-team Dependencies
- Finance team needs to specify the required report format and content
- Finance team needs to confirm calculation methodology for accumulated depreciation
- UI/UX team should provide design for the report interface
- QA team needs to develop test cases for report generation scenarios