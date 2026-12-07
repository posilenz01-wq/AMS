# US-DEP-RA-04: Generate Financial Impact Analysis

## User Story
**As a** Finance Manager,  
**I want to** analyze the financial impact of changes to depreciation parameters,  
**So that** I can understand how parameter changes affect financial statements.

## Acceptance Criteria
- **Given** I am on the reporting section
- **When** I select the depreciation impact analysis
- **Then** I should be able to:
  - Select assets for analysis
  - Specify alternative depreciation parameters
  - Generate a comparison report showing current vs. alternative scenarios
  - View the impact on depreciation expense and NBV over time
  - Export the analysis to Excel, PDF, or CSV format

## Backend Tasks

### API Endpoints

1. **Generate Financial Impact Analysis API**
   - **Method**: POST
   - **Endpoint**: `/api/reports/depreciation-impact-analysis`
   - **Request Schema**:
     ```json
     {
       "assetIds": ["string array of asset IDs"],
       "analysisName": "string",
       "analysisDescription": "string (optional)",
       "reportPeriod": {
         "startDate": "date",
         "endDate": "date"
       },
       "interval": "string (monthly, quarterly, yearly)",
       "scenarios": [
         {
           "scenarioName": "string",
           "isBaseline": "boolean",
           "parameters": {
             "depreciationRate": "number (optional)",
             "residualValue": "number (optional)",
             "depreciationStartDate": "date (optional)",
             "expectedEndDate": "date (optional)"
           }
         }
       ]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "analysisId": "string",
         "analysisName": "string",
         "analysisDescription": "string",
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
             "currentParameters": {
               "depreciationRate": "number",
               "residualValue": "number",
               "depreciationStartDate": "date",
               "expectedEndDate": "date"
             }
           }
         ],
         "scenarios": [
           {
             "scenarioName": "string",
             "isBaseline": "boolean",
             "parameters": {
               "depreciationRate": "number",
               "residualValue": "number",
               "depreciationStartDate": "date",
               "expectedEndDate": "date"
             }
           }
         ],
         "impactAnalysis": {
           "periods": ["string array of period labels"],
           "scenarioResults": [
             {
               "scenarioName": "string",
               "isBaseline": "boolean",
               "periodDepreciation": ["number array of depreciation values per period"],
               "cumulativeDepreciation": ["number array of cumulative depreciation values per period"],
               "netBookValue": ["number array of NBV values per period"]
             }
           ],
           "comparisons": [
             {
               "baselineScenario": "string",
               "comparisonScenario": "string",
               "periodDepreciationDiff": ["number array of differences in period depreciation"],
               "periodDepreciationDiffPercentage": ["number array of percentage differences in period depreciation"],
               "cumulativeDepreciationDiff": ["number array of differences in cumulative depreciation"],
               "cumulativeDepreciationDiffPercentage": ["number array of percentage differences in cumulative depreciation"],
               "netBookValueDiff": ["number array of differences in NBV"],
               "netBookValueDiffPercentage": ["number array of percentage differences in NBV"]
             }
           ],
           "summary": {
             "totalAssets": "number",
             "totalAssetCost": "number",
             "scenarioSummaries": [
               {
                 "scenarioName": "string",
                 "isBaseline": "boolean",
                 "totalDepreciationExpense": "number",
                 "averageAnnualDepreciation": "number",
                 "endingNetBookValue": "number"
               }
             ],
             "comparisonSummaries": [
               {
                 "baselineScenario": "string",
                 "comparisonScenario": "string",
                 "totalDepreciationExpenseDiff": "number",
                 "totalDepreciationExpenseDiffPercentage": "number",
                 "averageAnnualDepreciationDiff": "number",
                 "averageAnnualDepreciationDiffPercentage": "number",
                 "endingNetBookValueDiff": "number",
                 "endingNetBookValueDiffPercentage": "number"
               }
             ]
           }
         }
       }
     }
     ```

2. **Export Financial Impact Analysis API**
   - **Method**: GET
   - **Endpoint**: `/api/reports/depreciation-impact-analysis/{analysisId}/export`
   - **Query Parameters**:
     - `format`: Export format ('excel', 'pdf', 'csv', default: 'excel')
   - **Response**: File download (Excel, PDF, or CSV)

3. **Get Saved Analyses API**
   - **Method**: GET
   - **Endpoint**: `/api/reports/depreciation-impact-analysis/saved`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "analyses": [
           {
             "analysisId": "string",
             "analysisName": "string",
             "analysisDescription": "string",
             "assetCount": "number",
             "scenarioCount": "number",
             "generatedAt": "datetime",
             "generatedBy": "string"
           }
         ]
       }
     }
     ```

### Database Changes

1. **Create Financial Impact Analysis Table**
   - Create a table to store impact analyses:
     ```sql
     CREATE TABLE depreciation_impact_analyses (
       id SERIAL PRIMARY KEY,
       analysis_id VARCHAR(50),
       analysis_name VARCHAR(100),
       analysis_description TEXT,
       start_date DATE,
       end_date DATE,
       interval VARCHAR(20),
       analysis_data JSONB,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

2. **Create Analysis Assets Junction Table**
   - Create a table to track which assets are included in each analysis:
     ```sql
     CREATE TABLE depreciation_impact_analysis_assets (
       id SERIAL PRIMARY KEY,
       analysis_id VARCHAR(50),
       asset_id VARCHAR(50) REFERENCES assets(id),
       UNIQUE(analysis_id, asset_id)
     );
     ```

3. **Create Analysis Scenarios Table**
   - Create a table to store scenarios for each analysis:
     ```sql
     CREATE TABLE depreciation_impact_analysis_scenarios (
       id SERIAL PRIMARY KEY,
       analysis_id VARCHAR(50),
       scenario_name VARCHAR(100),
       is_baseline BOOLEAN,
       parameters JSONB,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
     );
     ```

### Business Logic

1. **Scenario Generation Logic**
   - Implement a function to generate depreciation scenarios:
     ```
     function generateDepreciationScenarios(assets, scenarios, startDate, endDate, interval) {
       const periods = generatePeriods(startDate, endDate, interval);
       const scenarioResults = [];
       
       // For each scenario
       for (const scenario of scenarios) {
         const periodDepreciation = [];
         const cumulativeDepreciation = [];
         const netBookValue = [];
         let cumulativeDepreciationValue = 0;
         
         // For each period
         for (const period of periods) {
           let periodDepreciationValue = 0;
           let periodNetBookValue = 0;
           
           // For each asset
           for (const asset of assets) {
             // Apply scenario parameters to asset
             const modifiedAsset = applyScenarioParameters(asset, scenario.parameters);
             
             // Calculate depreciation for the period
             const assetPeriodDepreciation = calculateDepreciationForPeriod(
               modifiedAsset, 
               period.startDate, 
               period.endDate
             );
             
             // Add to total
             periodDepreciationValue += assetPeriodDepreciation;
             
             // Calculate NBV for the asset at the end of the period
             const assetCumulativeDepreciation = getAccumulatedDepreciationAsOfDate(modifiedAsset, period.endDate);
             const assetNBV = modifiedAsset.assetCost - assetCumulativeDepreciation;
             
             // Add to total
             periodNetBookValue += assetNBV;
           }
           
           // Update cumulative depreciation
           cumulativeDepreciationValue += periodDepreciationValue;
           
           // Add to results
           periodDepreciation.push(periodDepreciationValue);
           cumulativeDepreciation.push(cumulativeDepreciationValue);
           netBookValue.push(periodNetBookValue);
         }
         
         // Add scenario results
         scenarioResults.push({
           scenarioName: scenario.scenarioName,
           isBaseline: scenario.isBaseline,
           periodDepreciation,
           cumulativeDepreciation,
           netBookValue
         });
       }
       
       return {
         periods: periods.map(p => formatPeriodLabel(p, interval)),
         scenarioResults
       };
     }
     ```

2. **Comparison Calculation Logic**
   - Implement logic to compare scenarios:
     ```
     function calculateScenarioComparisons(scenarioResults) {
       const comparisons = [];
       const baselineScenario = scenarioResults.find(s => s.isBaseline);
       
       if (!baselineScenario) {
         return comparisons;
       }
       
       // Compare each non-baseline scenario to the baseline
       for (const scenario of scenarioResults) {
         if (scenario.isBaseline) {
           continue;
         }
         
         const periodDepreciationDiff = [];
         const periodDepreciationDiffPercentage = [];
         const cumulativeDepreciationDiff = [];
         const cumulativeDepreciationDiffPercentage = [];
         const netBookValueDiff = [];
         const netBookValueDiffPercentage = [];
         
         // Calculate differences for each period
         for (let i = 0; i < baselineScenario.periodDepreciation.length; i++) {
           // Period depreciation difference
           const pdDiff = scenario.periodDepreciation[i] - baselineScenario.periodDepreciation[i];
           periodDepreciationDiff.push(pdDiff);
           
           // Period depreciation difference percentage
           const pdDiffPct = baselineScenario.periodDepreciation[i] !== 0 
             ? (pdDiff / baselineScenario.periodDepreciation[i]) * 100 
             : 0;
           periodDepreciationDiffPercentage.push(pdDiffPct);
           
           // Cumulative depreciation difference
           const cdDiff = scenario.cumulativeDepreciation[i] - baselineScenario.cumulativeDepreciation[i];
           cumulativeDepreciationDiff.push(cdDiff);
           
           // Cumulative depreciation difference percentage
           const cdDiffPct = baselineScenario.cumulativeDepreciation[i] !== 0 
             ? (cdDiff / baselineScenario.cumulativeDepreciation[i]) * 100 
             : 0;
           cumulativeDepreciationDiffPercentage.push(cdDiffPct);
           
           // Net book value difference
           const nbvDiff = scenario.netBookValue[i] - baselineScenario.netBookValue[i];
           netBookValueDiff.push(nbvDiff);
           
           // Net book value difference percentage
           const nbvDiffPct = baselineScenario.netBookValue[i] !== 0 
             ? (nbvDiff / baselineScenario.netBookValue[i]) * 100 
             : 0;
           netBookValueDiffPercentage.push(nbvDiffPct);
         }
         
         // Add comparison
         comparisons.push({
           baselineScenario: baselineScenario.scenarioName,
           comparisonScenario: scenario.scenarioName,
           periodDepreciationDiff,
           periodDepreciationDiffPercentage,
           cumulativeDepreciationDiff,
           cumulativeDepreciationDiffPercentage,
           netBookValueDiff,
           netBookValueDiffPercentage
         });
       }
       
       return comparisons;
     }
     ```

3. **Summary Calculation Logic**
   - Implement logic to calculate summary statistics for the analysis
   - Calculate totals and averages for each scenario
   - Calculate differences between scenarios

## Frontend Tasks

### UI Components

1. **Financial Impact Analysis Form Component**
   - Create a form component for configuring the analysis:
     - Analysis name and description
     - Asset selection (multi-select)
     - Date range selection
     - Interval selection (monthly, quarterly, yearly)
     - Scenario configuration
   - Add validation for required fields
   - Include "Generate" and "Cancel" buttons

2. **Scenario Configuration Component**
   - Create a component for configuring scenarios:
     - Scenario name input
     - Baseline scenario toggle
     - Parameter inputs (depreciation rate, residual value, dates)
     - Add/remove scenario buttons
   - Include validation for scenario parameters
   - Support for copying parameters from existing scenarios

3. **Impact Analysis Results Component**
   - Create a component to display analysis results:
     - Tabs for different views (charts, tables, summary)
     - Scenario selection controls
     - Comparison selection controls
     - Period navigation controls
   - Include export functionality

4. **Depreciation Comparison Chart Component**
   - Create a chart component to visualize scenario comparisons:
     - Line charts for period depreciation
     - Area charts for cumulative depreciation
     - Line charts for NBV
     - Bar charts for differences
   - Include legend and tooltips
   - Support for toggling between absolute and percentage differences
   - Support for zooming and panning

5. **Scenario Comparison Table Component**
   - Create a table component to display detailed comparison data:
     - Rows for periods
     - Columns for scenarios and differences
     - Highlighting for significant differences
     - Sorting and filtering options
   - Include summary rows for totals and averages

6. **Analysis Summary Component**
   - Create a component to display summary statistics:
     - Key metrics for each scenario
     - Differences between scenarios
     - Visual indicators for significant impacts
   - Include charts for summary visualization

### API Calls

1. **Generate Financial Impact Analysis**
   - Call POST `/api/reports/depreciation-impact-analysis` with the configured parameters
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Export Financial Impact Analysis**
   - Call GET `/api/reports/depreciation-impact-analysis/{analysisId}/export` with the selected format
   - Handle the file download
   - Show appropriate notifications for success or failure

3. **Fetch Saved Analyses**
   - Call GET `/api/reports/depreciation-impact-analysis/saved` to load saved analyses
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

### User Flows

1. **Configure and Generate Analysis**
   - User navigates to reporting section
   - User selects "Depreciation Impact Analysis"
   - User configures analysis parameters (assets, date range, interval)
   - User configures scenarios (baseline and alternatives)
   - User clicks "Generate" button
   - System processes the request and displays the analysis results

2. **Analyze Impact Results**
   - User views the generated analysis
   - User can toggle between different scenarios
   - User can switch between chart and table views
   - User can identify significant differences between scenarios
   - User can drill down into specific periods or assets

3. **Export Analysis**
   - User views the generated analysis
   - User selects export format (Excel, PDF, CSV)
   - User clicks "Export" button
   - System generates and downloads the export file
   - User can open the file to view the exported analysis

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DCE-04 (Calculate Depreciation for a Specific Date) must be implemented first
- US-DEP-NBV-01 (Calculate Net Book Value) must be implemented first
- US-DEP-NBV-04 (Generate NBV Projection) must be implemented first
- Asset selection functionality must be available

### Cross-team Dependencies
- Finance team needs to specify the required analysis parameters and scenarios
- Finance team needs to confirm calculation methodologies for impact analysis
- UI/UX team should provide design for the analysis interface
- QA team needs to develop test cases for impact analysis scenarios