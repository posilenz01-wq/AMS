# US-DEP-NBV-04: Generate NBV Projection

## User Story
**As a** Finance Manager,  
**I want to** generate a projection of an asset's NBV over its useful life,  
**So that** I can plan for future asset replacements and financial reporting.

## Acceptance Criteria
- **Given** an asset with defined depreciation parameters
- **When** I request an NBV projection
- **Then** the system should:
  - Calculate the NBV at regular intervals (monthly/quarterly/yearly) over the asset's useful life
  - Present the results in both tabular and graphical formats
  - Clearly indicate when residual value is reached

## Backend Tasks

### API Endpoints

1. **Generate NBV Projection API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/nbv/projection`
   - **Query Parameters**:
     - `startDate`: Start date for the projection (optional, default: current date)
     - `endDate`: End date for the projection (optional, default: expected end date)
     - `interval`: Interval between points ('monthly', 'quarterly', 'yearly', default: 'monthly')
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "assetName": "string",
         "assetCost": "number",
         "residualValue": "number",
         "depreciationRate": "number",
         "depreciationStartDate": "date",
         "expectedEndDate": "date",
         "projectionStartDate": "date",
         "projectionEndDate": "date",
         "interval": "string",
         "projectedResidualValueDate": "date",
         "projectionPoints": [
           {
             "date": "date",
             "totalDepreciation": "number",
             "netBookValue": "number",
             "residualValueReached": "boolean"
           }
         ],
         "calculationDate": "datetime"
       }
     }
     ```

2. **Batch Generate NBV Projection API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/nbv/projection/batch`
   - **Request Schema**:
     ```json
     {
       "assetIds": ["string array of asset IDs"],
       "startDate": "date (optional)",
       "endDate": "date (optional)",
       "interval": "string (optional, 'monthly', 'quarterly', 'yearly')"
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
             "assetName": "string",
             "projectedResidualValueDate": "date",
             "projectionSummary": [
               {
                 "date": "date",
                 "netBookValue": "number"
               }
             ]
           }
         ],
         "calculationDate": "datetime"
       }
     }
     ```

3. **Export NBV Projection API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/nbv/projection/export`
   - **Query Parameters**:
     - Same as Generate NBV Projection API
     - `format`: Export format ('excel', 'pdf', default: 'excel')
   - **Response**: File download (Excel or PDF)

### Database Changes

1. **Create NBV Projection Cache Table**
   - Create a table to cache NBV projection calculations:
     ```sql
     CREATE TABLE nbv_projection_cache (
       id SERIAL PRIMARY KEY,
       asset_id VARCHAR(50) REFERENCES assets(id),
       projection_start_date DATE,
       projection_end_date DATE,
       interval VARCHAR(20),
       projection_data JSONB,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       expires_at TIMESTAMP
     );
     ```

2. **Add Indexes for Performance**
   - Add indexes to improve query performance:
     ```sql
     CREATE INDEX idx_nbv_projection_cache_asset_id ON nbv_projection_cache(asset_id);
     CREATE UNIQUE INDEX idx_nbv_projection_cache_asset_params ON nbv_projection_cache(asset_id, projection_start_date, projection_end_date, interval);
     ```

### Business Logic

1. **NBV Projection Calculation Logic**
   - Implement a function to generate NBV projection points:
     ```
     function generateNBVProjection(asset, startDate, endDate, interval) {
       const projectionPoints = [];
       let currentDate = new Date(startDate);
       const endDateObj = new Date(endDate);
       let residualValueReached = false;
       let projectedResidualValueDate = null;
       
       // Generate projection points
       while (currentDate <= endDateObj) {
         // Calculate NBV for current date
         const { totalDepreciation, netBookValue, residualValueProtectionApplied } = 
           calculatePointInTimeNBV(asset, currentDate);
         
         // Check if residual value is reached
         if (residualValueProtectionApplied && !residualValueReached) {
           residualValueReached = true;
           projectedResidualValueDate = new Date(currentDate);
         }
         
         // Add projection point
         projectionPoints.push({
           date: new Date(currentDate),
           totalDepreciation,
           netBookValue,
           residualValueReached: residualValueProtectionApplied
         });
         
         // Advance to next interval
         currentDate = advanceDate(currentDate, interval);
       }
       
       return {
         projectionPoints,
         projectedResidualValueDate
       };
     }
     ```

2. **Interval Handling Logic**
   - Implement a function to advance date by interval:
     ```
     function advanceDate(date, interval) {
       const newDate = new Date(date);
       
       switch (interval) {
         case 'monthly':
           newDate.setMonth(newDate.getMonth() + 1);
           break;
         case 'quarterly':
           newDate.setMonth(newDate.getMonth() + 3);
           break;
         case 'yearly':
           newDate.setFullYear(newDate.getFullYear() + 1);
           break;
         default:
           newDate.setMonth(newDate.getMonth() + 1); // Default to monthly
       }
       
       return newDate;
     }
     ```

3. **Caching Strategy**
   - Implement a caching mechanism for projections
   - Set appropriate expiration for cached projections
   - Invalidate cache when asset parameters change

4. **Export Formatting Logic**
   - Implement Excel export with proper formatting and styling
   - Implement PDF export with proper formatting and styling
   - Include charts and graphs in the exports

## Frontend Tasks

### UI Components

1. **NBV Projection Form Component**
   - Create a form component for generating NBV projections
   - Include date pickers for start and end dates
   - Add dropdown for interval selection
   - Add a "Generate" button to trigger the projection

2. **NBV Projection Table Component**
   - Create a table component to display projection points
   - Include columns for date, total depreciation, and NBV
   - Highlight rows where residual value is reached
   - Include sorting and filtering options
   - Add pagination for large projections

3. **NBV Projection Chart Component**
   - Create a chart component to visualize the NBV projection
   - Plot NBV values over time
   - Include a horizontal line for residual value
   - Highlight the point where residual value is reached
   - Support zooming and panning for detailed analysis

4. **Export Controls Component**
   - Create controls for exporting the projection
   - Include options for Excel and PDF formats
   - Add customization options for the export

### API Calls

1. **Generate NBV Projection**
   - Call GET `/api/assets/{assetId}/nbv/projection` with the selected parameters
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Export NBV Projection**
   - Call GET `/api/assets/{assetId}/nbv/projection/export` with the selected parameters
   - Handle the file download
   - Show appropriate notifications for success or failure

### User Flows

1. **Generate NBV Projection**
   - User navigates to asset details page
   - User selects the NBV projection section
   - User configures projection parameters (dates, interval)
   - User clicks "Generate" button
   - System calculates and displays the projection
   - User can toggle between tabular and chart views

2. **Analyze NBV Projection**
   - User views the generated projection
   - User can sort and filter the tabular data
   - User can zoom and pan in the chart view
   - User can identify when residual value will be reached
   - User can analyze NBV trends over time

3. **Export NBV Projection**
   - User views the generated projection
   - User clicks "Export" button
   - User selects export format (Excel or PDF)
   - System generates and downloads the export file
   - User can open the file to view the exported projection

## Dependencies & Assumptions

### Prerequisites
- US-DEP-NBV-01 (Calculate Net Book Value) must be implemented first
- US-DEP-NBV-02 (Implement Residual Value Protection) must be implemented first
- US-DEP-NBV-03 (Calculate Point-in-Time NBV) must be implemented first
- Asset depreciation parameters must be configured correctly

### Cross-team Dependencies
- Finance team needs to specify projection requirements and intervals
- Finance team needs to confirm export format requirements
- UI/UX team should provide design for the projection components
- QA team needs to develop test cases for NBV projection scenarios