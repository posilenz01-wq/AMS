# US-DEP-RA-05: Generate Depreciation Forecast Report

## User Story
**As a** Finance Director,  
**I want to** generate a depreciation forecast report for budget planning,  
**So that** I can accurately forecast depreciation expenses for future periods.

## Acceptance Criteria
- **Given** I am on the reporting section
- **When** I select the depreciation forecast report
- **Then** I should be able to:
  - Specify the forecast period (up to 5 years)
  - Include existing assets and planned acquisitions
  - Generate a report showing projected depreciation expense by period
  - View subtotals by asset category, department, or other groupings
  - Export the report to Excel, PDF, or CSV format

## Backend Tasks

### API Endpoints

1. **Generate Depreciation Forecast Report API**
   - **Method**: POST
   - **Endpoint**: `/api/reports/depreciation-forecast`
   - **Request Schema**:
     ```json
     {
       "forecastName": "string",
       "forecastDescription": "string (optional)",
       "forecastPeriod": {
         "startDate": "date",
         "endDate": "date"
       },
       "interval": "string (monthly, quarterly, yearly)",
       "existingAssets": {
         "include": "boolean",
         "assetIds": ["string array of asset IDs (optional)"],
         "filters": {
           "categories": ["string array of category IDs (optional)"],
           "departments": ["string array of department IDs (optional)"],
           "locations": ["string array of location IDs (optional)"]
         }
       },
       "plannedAcquisitions": {
         "include": "boolean",
         "acquisitions": [
           {
             "description": "string",
             "category": "string",
             "department": "string",
             "acquisitionDate": "date",
             "assetCost": "number",
             "residualValue": "number",
             "depreciationRate": "number",
             "usefulLife": "number (in months)"
           }
         ]
       },
       "groupBy": ["string array of grouping fields (category, department, location)"],
       "confidenceLevel": "number (0-100, default: 95)"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "forecastId": "string",
         "forecastName": "string",
         "forecastDescription": "string",
         "forecastPeriod": {
           "startDate": "date",
           "endDate": "date"
         },
         "interval": "string",
         "confidenceLevel": "number",
         "generatedAt": "datetime",
         "existingAssets": {
           "included": "boolean",
           "assetCount": "number",
           "totalAssetCost": "number",
           "totalResidualValue": "number",
           "assets": [
             {
               "assetId": "string",
               "assetName": "string",
               "assetCategory": "string",
               "department": "string",
               "assetCost": "number",
               "residualValue": "number",
               "depreciationRate": "number",
               "depreciationStartDate": "date",
               "expectedEndDate": "date"
             }
           ]
         },
         "plannedAcquisitions": {
           "included": "boolean",
           "acquisitionCount": "number",
           "totalAcquisitionCost": "number",
           "totalResidualValue": "number",
           "acquisitions": [
             {
               "description": "string",
               "category": "string",
               "department": "string",
               "acquisitionDate": "date",
               "assetCost": "number",
               "residualValue": "number",
               "depreciationRate": "number",
               "usefulLife": "number"
             }
           ]
         },
         "forecastData": {
           "periods": ["string array of period labels"],
           "existingAssetsDepreciation": ["number array of depreciation values for existing assets"],
           "plannedAcquisitionsDepreciation": ["number array of depreciation values for planned acquisitions"],
           "totalDepreciation": ["number array of total depreciation values"],
           "confidenceIntervals": [
             {
               "period": "string",
               "lowerBound": "number",
               "upperBound": "number"
             }
           ]
         },
         "groupings": [
           {
             "groupName": "string",
             "groupValue": "string",
             "existingAssetsDepreciation": ["number array of depreciation values"],
             "plannedAcquisitionsDepreciation": ["number array of depreciation values"],
             "totalDepreciation": ["number array of depreciation values"]
           }
         ],
         "summary": {
           "totalAssets": "number",
           "totalPlannedAcquisitions": "number",
           "totalAssetCost": "number",
           "totalPlannedAcquisitionCost": "number",
           "totalForecastDepreciation": "number",
           "averageAnnualDepreciation": "number",
           "peakDepreciationPeriod": "string",
           "peakDepreciationAmount": "number"
         }
       }
     }
     ```

2. **Export Depreciation Forecast Report API**
   - **Method**: GET
   - **Endpoint**: `/api/reports/depreciation-forecast/{forecastId}/export`
   - **Query Parameters**:
     - `format`: Export format ('excel', 'pdf', 'csv', default: 'excel')
   - **Response**: File download (Excel, PDF, or CSV)

3. **Get Saved Forecasts API**
   - **Method**: GET
   - **Endpoint**: `/api/reports/depreciation-forecast/saved`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "forecasts": [
           {
             "forecastId": "string",
             "forecastName": "string",
             "forecastDescription": "string",
             "forecastPeriod": {
               "startDate": "date",
               "endDate": "date"
             },
             "existingAssetCount": "number",
             "plannedAcquisitionCount": "number",
             "generatedAt": "datetime",
             "generatedBy": "string"
           }
         ]
       }
     }
     ```

### Database Changes

1. **Create Depreciation Forecast Reports Table**
   - Create a table to store generated forecasts:
     ```sql
     CREATE TABLE depreciation_forecast_reports (
       id SERIAL PRIMARY KEY,
       forecast_id VARCHAR(50),
       forecast_name VARCHAR(100),
       forecast_description TEXT,
       start_date DATE,
       end_date DATE,
       interval VARCHAR(20),
       confidence_level DECIMAL(5,2),
       existing_assets_included BOOLEAN,
       planned_acquisitions_included BOOLEAN,
       filters JSONB,
       group_by JSONB,
       forecast_data JSONB,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

2. **Create Forecast Assets Junction Table**
   - Create a table to track which assets are included in each forecast:
     ```sql
     CREATE TABLE depreciation_forecast_assets (
       id SERIAL PRIMARY KEY,
       forecast_id VARCHAR(50),
       asset_id VARCHAR(50) REFERENCES assets(id),
       UNIQUE(forecast_id, asset_id)
     );
     ```

3. **Create Planned Acquisitions Table**
   - Create a table to store planned acquisitions:
     ```sql
     CREATE TABLE planned_acquisitions (
       id SERIAL PRIMARY KEY,
       forecast_id VARCHAR(50),
       description VARCHAR(255),
       category VARCHAR(50),
       department VARCHAR(50),
       acquisition_date DATE,
       asset_cost DECIMAL(15,2),
       residual_value DECIMAL(15,2),
       depreciation_rate DECIMAL(5,2),
       useful_life INTEGER,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

### Business Logic

1. **Existing Assets Forecast Logic**
   - Implement a function to forecast depreciation for existing assets:
     ```
     function forecastExistingAssetsDepreciation(assets, startDate, endDate, interval) {
       const periods = generatePeriods(startDate, endDate, interval);
       const periodDepreciation = new Array(periods.length).fill(0);
       
       // For each asset
       for (const asset of assets) {
         // For each period
         for (let i = 0; i < periods.length; i++) {
           const period = periods[i];
           
           // Calculate depreciation for the period
           const assetPeriodDepreciation = calculateDepreciationForPeriod(
             asset, 
             period.startDate, 
             period.endDate
           );
           
           // Add to total
           periodDepreciation[i] += assetPeriodDepreciation;
         }
       }
       
       return {
         periods: periods.map(p => formatPeriodLabel(p, interval)),
         depreciation: periodDepreciation
       };
     }
     ```

2. **Planned Acquisitions Forecast Logic**
   - Implement a function to forecast depreciation for planned acquisitions:
     ```
     function forecastPlannedAcquisitionsDepreciation(acquisitions, startDate, endDate, interval) {
       const periods = generatePeriods(startDate, endDate, interval);
       const periodDepreciation = new Array(periods.length).fill(0);
       
       // For each planned acquisition
       for (const acquisition of acquisitions) {
         // For each period
         for (let i = 0; i < periods.length; i++) {
           const period = periods[i];
           
           // Skip if acquisition date is after period end
           if (new Date(acquisition.acquisitionDate) > new Date(period.endDate)) {
             continue;
           }
           
           // Create a temporary asset object for the acquisition
           const tempAsset = {
             assetCost: acquisition.assetCost,
             residualValue: acquisition.residualValue,
             depreciationRate: acquisition.depreciationRate,
             depreciationStartDate: acquisition.acquisitionDate,
             expectedEndDate: calculateExpectedEndDate(
               acquisition.acquisitionDate, 
               acquisition.usefulLife
             )
           };
           
           // Calculate depreciation for the period
           const acquisitionPeriodDepreciation = calculateDepreciationForPeriod(
             tempAsset, 
             period.startDate, 
             period.endDate
           );
           
           // Add to total
           periodDepreciation[i] += acquisitionPeriodDepreciation;
         }
       }
       
       return {
         periods: periods.map(p => formatPeriodLabel(p, interval)),
         depreciation: periodDepreciation
       };
     }
     ```

3. **Confidence Interval Calculation Logic**
   - Implement logic to calculate confidence intervals for the forecast:
     ```
     function calculateConfidenceIntervals(totalDepreciation, confidenceLevel) {
       const intervals = [];
       const zScore = getZScoreForConfidenceLevel(confidenceLevel);
       
       // For each period
       for (let i = 0; i < totalDepreciation.length; i++) {
         const value = totalDepreciation[i];
         
         // Calculate standard error (simplified approach)
         // In a real implementation, this would be based on historical variance
         const standardError = value * 0.05; // Assuming 5% standard error
         
         // Calculate margin of error
         const marginOfError = zScore * standardError;
         
         // Calculate bounds
         const lowerBound = Math.max(0, value - marginOfError);
         const upperBound = value + marginOfError;
         
         intervals.push({
           period: i,
           lowerBound,
           upperBound
         });
       }
       
       return intervals;
     }
     ```

4. **Grouping and Summary Logic**
   - Implement logic to group forecast data and calculate summaries
   - Calculate totals and averages for different groupings
   - Identify peak depreciation periods

## Frontend Tasks

### UI Components

1. **Depreciation Forecast Form Component**
   - Create a form component for configuring the forecast:
     - Forecast name and description
     - Forecast period selection
     - Interval selection (monthly, quarterly, yearly)
     - Existing assets selection (include/exclude, filters)
     - Planned acquisitions management
     - Grouping options
     - Confidence level selection
   - Add validation for required fields
   - Include "Generate" and "Cancel" buttons

2. **Existing Assets Selection Component**
   - Create a component for selecting existing assets:
     - Include/exclude toggle
     - Asset filters (category, department, location)
     - Preview of selected assets count
   - Include search functionality
   - Support for selecting all assets matching criteria

3. **Planned Acquisitions Management Component**
   - Create a component for managing planned acquisitions:
     - Include/exclude toggle
     - Table of planned acquisitions
     - Add/edit/remove acquisition controls
     - Bulk import option
   - Include validation for acquisition data
   - Support for duplicating acquisitions

4. **Forecast Results Component**
   - Create a component to display forecast results:
     - Tabs for different views (charts, tables, summary)
     - Period navigation controls
     - Grouping selection controls
     - Export functionality
   - Include loading states and error handling

5. **Depreciation Forecast Chart Component**
   - Create a chart component to visualize the forecast:
     - Stacked bar chart for existing vs. planned depreciation
     - Line chart for total depreciation with confidence intervals
     - Area chart for cumulative depreciation
   - Include legend and tooltips
   - Support for zooming and panning
   - Add export functionality

6. **Forecast Table Component**
   - Create a table component to display detailed forecast data:
     - Rows for periods
     - Columns for existing assets, planned acquisitions, and total
     - Grouping headers for selected groupings
     - Subtotal rows for each group
     - Grand total row at the bottom
   - Include sorting and filtering options
   - Support for collapsing/expanding groups
   - Include pagination for large forecasts

7. **Forecast Summary Component**
   - Create a component to display forecast summary:
     - Key metrics with appropriate formatting
     - Visual indicators for trends
     - Charts for summary visualization
   - Support for drilling down into details

### API Calls

1. **Generate Depreciation Forecast**
   - Call POST `/api/reports/depreciation-forecast` with the configured parameters
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Export Depreciation Forecast**
   - Call GET `/api/reports/depreciation-forecast/{forecastId}/export` with the selected format
   - Handle the file download
   - Show appropriate notifications for success or failure

3. **Fetch Saved Forecasts**
   - Call GET `/api/reports/depreciation-forecast/saved` to load saved forecasts
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

### User Flows

1. **Configure and Generate Forecast**
   - User navigates to reporting section
   - User selects "Depreciation Forecast Report"
   - User configures forecast parameters (period, interval, assets, acquisitions)
   - User clicks "Generate" button
   - System processes the request and displays the forecast results

2. **Manage Planned Acquisitions**
   - User toggles "Include Planned Acquisitions" to ON
   - User adds planned acquisitions with details
   - User can edit or remove acquisitions
   - User can import acquisitions from a template
   - System validates acquisition data

3. **Analyze Forecast Results**
   - User views the generated forecast
   - User can toggle between different views (charts, tables)
   - User can change grouping options
   - User can identify trends and patterns in the data
   - User can see confidence intervals for the forecast

4. **Export Forecast**
   - User views the generated forecast
   - User selects export format (Excel, PDF, CSV)
   - User clicks "Export" button
   - System generates and downloads the export file
   - User can open the file to view the exported forecast

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DCE-04 (Calculate Depreciation for a Specific Date) must be implemented first
- US-DEP-NBV-01 (Calculate Net Book Value) must be implemented first
- US-DEP-NBV-04 (Generate NBV Projection) must be implemented first
- Asset filtering functionality must be available

### Cross-team Dependencies
- Finance team needs to specify the required forecast parameters and format
- Finance team needs to confirm calculation methodologies for planned acquisitions
- Finance team needs to provide guidance on confidence interval calculations
- UI/UX team should provide design for the forecast interface
- QA team needs to develop test cases for forecast scenarios