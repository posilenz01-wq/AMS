# US-DEP-RA-03: View Depreciation Analytics Dashboard

## User Story
**As a** Finance Director,  
**I want to** access a depreciation analytics dashboard,  
**So that** I can visualize key depreciation metrics and trends.

## Acceptance Criteria
- **Given** I am on the analytics section
- **When** I select the depreciation dashboard
- **Then** I should see visualizations for:
  - Monthly/quarterly/yearly depreciation expense trends
  - Depreciation by asset category
  - Depreciation by department/cost center
  - Assets approaching full depreciation
  - NBV as a percentage of original cost
  - Comparison of actual vs. projected depreciation

## Backend Tasks

### API Endpoints

1. **Get Depreciation Dashboard Data API**
   - **Method**: GET
   - **Endpoint**: `/api/analytics/depreciation-dashboard`
   - **Query Parameters**:
     - `period`: Time period for analysis ('last-month', 'last-quarter', 'last-year', 'ytd', 'custom', default: 'ytd')
     - `startDate`: Start date for custom period (required if period is 'custom')
     - `endDate`: End date for custom period (required if period is 'custom')
     - `interval`: Data aggregation interval ('monthly', 'quarterly', 'yearly', default: 'monthly')
     - `categories`: Filter by asset categories (optional)
     - `departments`: Filter by departments (optional)
     - `locations`: Filter by locations (optional)
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "periodInfo": {
           "period": "string",
           "startDate": "date",
           "endDate": "date",
           "interval": "string"
         },
         "depreciationTrends": {
           "intervals": ["string array of interval labels"],
           "values": ["number array of depreciation values"],
           "cumulativeValues": ["number array of cumulative depreciation values"]
         },
         "depreciationByCategory": {
           "categories": ["string array of category names"],
           "values": ["number array of depreciation values"],
           "percentages": ["number array of percentage values"]
         },
         "depreciationByDepartment": {
           "departments": ["string array of department names"],
           "values": ["number array of depreciation values"],
           "percentages": ["number array of percentage values"]
         },
         "assetsApproachingFullDepreciation": {
           "next30Days": "number",
           "next90Days": "number",
           "next180Days": "number",
           "next365Days": "number",
           "assets": [
             {
               "assetId": "string",
               "assetName": "string",
               "assetCategory": "string",
               "department": "string",
               "assetCost": "number",
               "currentNBV": "number",
               "depreciationPercentage": "number",
               "daysUntilFullyDepreciated": "number",
               "projectedFullDepreciationDate": "date"
             }
           ]
         },
         "nbvPercentages": {
           "overallNBVPercentage": "number",
           "categoryPercentages": [
             {
               "category": "string",
               "totalCost": "number",
               "totalNBV": "number",
               "nbvPercentage": "number"
             }
           ],
           "departmentPercentages": [
             {
               "department": "string",
               "totalCost": "number",
               "totalNBV": "number",
               "nbvPercentage": "number"
             }
           ]
         },
         "actualVsProjected": {
           "intervals": ["string array of interval labels"],
           "actualValues": ["number array of actual depreciation values"],
           "projectedValues": ["number array of projected depreciation values"],
           "varianceValues": ["number array of variance values"],
           "variancePercentages": ["number array of variance percentage values"]
         },
         "summary": {
           "totalAssets": "number",
           "totalAssetCost": "number",
           "totalAccumulatedDepreciation": "number",
           "totalNetBookValue": "number",
           "overallDepreciationPercentage": "number",
           "periodDepreciationExpense": "number",
           "projectedAnnualDepreciation": "number"
         }
       }
     }
     ```

2. **Export Dashboard Data API**
   - **Method**: GET
   - **Endpoint**: `/api/analytics/depreciation-dashboard/export`
   - **Query Parameters**:
     - Same as Get Depreciation Dashboard Data API
     - `format`: Export format ('excel', 'pdf', default: 'excel')
   - **Response**: File download (Excel or PDF)

3. **Get Dashboard Filters API**
   - **Method**: GET
   - **Endpoint**: `/api/analytics/depreciation-dashboard/filters`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "categories": [
           {
             "id": "string",
             "name": "string"
           }
         ],
         "departments": [
           {
             "id": "string",
             "name": "string"
           }
         ],
         "locations": [
           {
             "id": "string",
             "name": "string"
           }
         ],
         "periods": [
           {
             "id": "string",
             "name": "string",
             "startDate": "date",
             "endDate": "date"
           }
         ],
         "intervals": [
           {
             "id": "string",
             "name": "string"
           }
         ]
       }
     }
     ```

### Database Changes

1. **Create Dashboard Cache Table**
   - Create a table to cache dashboard data for performance:
     ```sql
     CREATE TABLE depreciation_dashboard_cache (
       id SERIAL PRIMARY KEY,
       cache_key VARCHAR(100),
       period VARCHAR(20),
       start_date DATE,
       end_date DATE,
       interval VARCHAR(20),
       filters JSONB,
       dashboard_data JSONB,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       expires_at TIMESTAMP
     );
     ```

2. **Create Dashboard User Preferences Table**
   - Create a table to store user preferences for the dashboard:
     ```sql
     CREATE TABLE depreciation_dashboard_preferences (
       id SERIAL PRIMARY KEY,
       user_id VARCHAR(50),
       default_period VARCHAR(20),
       default_interval VARCHAR(20),
       default_filters JSONB,
       visible_widgets JSONB,
       widget_layout JSONB,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       updated_at TIMESTAMP
     );
     ```

### Business Logic

1. **Depreciation Trends Calculation Logic**
   - Implement logic to calculate depreciation trends over time:
     ```
     function calculateDepreciationTrends(assets, startDate, endDate, interval) {
       const intervals = generateIntervals(startDate, endDate, interval);
       const values = [];
       const cumulativeValues = [];
       let cumulativeTotal = 0;
       
       // For each interval
       for (const interval of intervals) {
         // Calculate depreciation for the interval
         const intervalDepreciation = calculateDepreciationForInterval(assets, interval.startDate, interval.endDate);
         
         // Add to results
         values.push(intervalDepreciation);
         cumulativeTotal += intervalDepreciation;
         cumulativeValues.push(cumulativeTotal);
       }
       
       return {
         intervals: intervals.map(i => formatIntervalLabel(i, interval)),
         values,
         cumulativeValues
       };
     }
     ```

2. **Depreciation by Category/Department Logic**
   - Implement logic to calculate depreciation by category and department:
     ```
     function calculateDepreciationByGroup(assets, startDate, endDate, groupField) {
       const groups = new Map();
       let totalDepreciation = 0;
       
       // Group assets and calculate depreciation
       for (const asset of assets) {
         const groupValue = asset[groupField];
         const assetDepreciation = calculateDepreciationForPeriod(asset, startDate, endDate);
         
         if (!groups.has(groupValue)) {
           groups.set(groupValue, 0);
         }
         
         groups.set(groupValue, groups.get(groupValue) + assetDepreciation);
         totalDepreciation += assetDepreciation;
       }
       
       // Convert to arrays and calculate percentages
       const groupNames = Array.from(groups.keys());
       const values = groupNames.map(name => groups.get(name));
       const percentages = values.map(value => (totalDepreciation > 0) ? (value / totalDepreciation) * 100 : 0);
       
       return {
         [groupField + 's']: groupNames,
         values,
         percentages
       };
     }
     ```

3. **Assets Approaching Full Depreciation Logic**
   - Implement logic to identify assets approaching full depreciation:
     ```
     function identifyAssetsApproachingFullDepreciation(assets) {
       const today = new Date();
       const result = {
         next30Days: 0,
         next90Days: 0,
         next180Days: 0,
         next365Days: 0,
         assets: []
       };
       
       for (const asset of assets) {
         // Skip fully depreciated assets
         if (asset.fullyDepreciated) {
           continue;
         }
         
         // Calculate days until fully depreciated
         const daysUntilFullyDepreciated = calculateDaysUntilFullyDepreciated(asset);
         
         // Update counters
         if (daysUntilFullyDepreciated <= 30) {
           result.next30Days++;
         }
         if (daysUntilFullyDepreciated <= 90) {
           result.next90Days++;
         }
         if (daysUntilFullyDepreciated <= 180) {
           result.next180Days++;
         }
         if (daysUntilFullyDepreciated <= 365) {
           result.next365Days++;
         }
         
         // Add to assets list if within 365 days
         if (daysUntilFullyDepreciated <= 365) {
           result.assets.push({
             assetId: asset.id,
             assetName: asset.name,
             assetCategory: asset.category,
             department: asset.department,
             assetCost: asset.assetCost,
             currentNBV: asset.netBookValue,
             depreciationPercentage: calculateDepreciationPercentage(asset),
             daysUntilFullyDepreciated,
             projectedFullDepreciationDate: calculateFullDepreciationDate(asset)
           });
         }
       }
       
       // Sort by days until fully depreciated
       result.assets.sort((a, b) => a.daysUntilFullyDepreciated - b.daysUntilFullyDepreciated);
       
       return result;
     }
     ```

4. **Caching Strategy**
   - Implement a caching mechanism for dashboard data
   - Set appropriate expiration for cached data
   - Invalidate cache when asset data changes

## Frontend Tasks

### UI Components

1. **Dashboard Container Component**
   - Create a main container component for the dashboard
   - Implement responsive layout with grid system
   - Support for different screen sizes and orientations
   - Include loading states and error handling

2. **Dashboard Filters Component**
   - Create a component for dashboard filters:
     - Period selection (last month, last quarter, last year, YTD, custom)
     - Date range picker for custom period
     - Interval selection (monthly, quarterly, yearly)
     - Category, department, and location filters
   - Include "Apply" and "Reset" buttons
   - Support for saving filter preferences

3. **Depreciation Trends Chart Component**
   - Create a line/bar chart component for depreciation trends
   - Support for displaying both period and cumulative values
   - Include tooltips with detailed information
   - Support for zooming and panning
   - Add export functionality

4. **Depreciation Distribution Chart Component**
   - Create pie/donut chart components for category and department distribution
   - Include percentage and absolute value display
   - Support for drilling down into categories
   - Include tooltips with detailed information
   - Add export functionality

5. **Assets Approaching Full Depreciation Component**
   - Create a component to display assets approaching full depreciation
   - Include summary metrics (next 30/90/180/365 days)
   - Display asset list with progress bars
   - Support for sorting and filtering
   - Add export functionality

6. **NBV Percentage Component**
   - Create a component to display NBV as percentage of original cost
   - Include gauge charts for overall percentage
   - Display breakdown by category and department
   - Include tooltips with detailed information
   - Add export functionality

7. **Actual vs. Projected Comparison Component**
   - Create a component to compare actual vs. projected depreciation
   - Include line chart with actual and projected lines
   - Display variance values and percentages
   - Include tooltips with detailed information
   - Add export functionality

8. **Dashboard Summary Component**
   - Create a component to display summary metrics
   - Include key figures with appropriate formatting
   - Add visual indicators for trends
   - Support for drilling down into details

### API Calls

1. **Fetch Dashboard Data**
   - Call GET `/api/analytics/depreciation-dashboard` with the selected filters
   - Handle loading states and error scenarios
   - Update the UI with the fetched data
   - Implement debouncing for filter changes

2. **Fetch Dashboard Filters**
   - Call GET `/api/analytics/depreciation-dashboard/filters` when initializing the dashboard
   - Handle loading states and error scenarios
   - Populate filter components with the fetched data

3. **Export Dashboard Data**
   - Call GET `/api/analytics/depreciation-dashboard/export` with the selected format
   - Handle the file download
   - Show appropriate notifications for success or failure

### User Flows

1. **Access Dashboard**
   - User navigates to analytics section
   - User selects "Depreciation Dashboard"
   - System loads dashboard with default filters
   - User sees visualizations for key depreciation metrics

2. **Apply Dashboard Filters**
   - User selects desired filters (period, interval, categories, etc.)
   - User clicks "Apply" button
   - System updates dashboard data based on selected filters
   - User sees updated visualizations

3. **Interact with Visualizations**
   - User hovers over chart elements to see tooltips
   - User clicks on chart elements to drill down into details
   - User can zoom and pan in charts
   - User can toggle between different chart types

4. **Export Dashboard Data**
   - User clicks "Export" button on a specific visualization
   - User selects export format (Excel, PDF)
   - System generates and downloads the export file
   - User can open the file to view the exported data

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DCE-04 (Calculate Depreciation for a Specific Date) must be implemented first
- US-DEP-NBV-01 (Calculate Net Book Value) must be implemented first
- US-DEP-NBV-04 (Generate NBV Projection) must be implemented first
- Charting library must be available for frontend

### Cross-team Dependencies
- Finance team needs to specify the required dashboard metrics and visualizations
- Finance team needs to confirm calculation methodologies
- UI/UX team should provide design for the dashboard interface
- QA team needs to develop test cases for dashboard functionality