# US-DEP-NBV-05: Compare Actual vs. Projected NBV

## User Story
**As a** Finance Analyst,  
**I want to** compare actual NBV against projected NBV for an asset,  
**So that** I can identify any discrepancies and adjust future projections.

## Acceptance Criteria
- **Given** an asset with historical NBV data and a previous projection
- **When** I request an NBV comparison
- **Then** the system should:
  - Display actual NBV values alongside projected values
  - Calculate and highlight variances
  - Provide options to adjust future projections based on actual data

## Backend Tasks

### API Endpoints

1. **Compare Actual vs. Projected NBV API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/nbv/comparison`
   - **Query Parameters**:
     - `startDate`: Start date for the comparison (required, format: YYYY-MM-DD)
     - `endDate`: End date for the comparison (required, format: YYYY-MM-DD)
     - `interval`: Interval between points ('monthly', 'quarterly', 'yearly', default: 'monthly')
     - `projectionId`: ID of a specific projection to compare against (optional)
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "assetName": "string",
         "startDate": "date",
         "endDate": "date",
         "interval": "string",
         "comparisonPoints": [
           {
             "date": "date",
             "actualNBV": "number",
             "projectedNBV": "number",
             "variance": "number",
             "variancePercentage": "number"
           }
         ],
         "summary": {
           "averageVariance": "number",
           "maxVariance": "number",
           "maxVarianceDate": "date",
           "varianceTrend": "string"
         },
         "calculationDate": "datetime"
       }
     }
     ```

2. **Generate Adjusted Projection API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/{assetId}/nbv/projection/adjust`
   - **Request Schema**:
     ```json
     {
       "startDate": "date",
       "endDate": "date",
       "interval": "string",
       "adjustmentMethod": "string (linear, average, weighted)",
       "adjustmentFactor": "number (optional)"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "projectionId": "string",
         "adjustmentMethod": "string",
         "adjustmentFactor": "number",
         "originalProjection": [
           {
             "date": "date",
             "netBookValue": "number"
           }
         ],
         "adjustedProjection": [
           {
             "date": "date",
             "netBookValue": "number"
           }
         ],
         "calculationDate": "datetime"
       }
     }
     ```

3. **Export NBV Comparison API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/nbv/comparison/export`
   - **Query Parameters**:
     - Same as Compare Actual vs. Projected NBV API
     - `format`: Export format ('excel', 'pdf', default: 'excel')
   - **Response**: File download (Excel or PDF)

### Database Changes

1. **Create NBV Comparison Cache Table**
   - Create a table to cache NBV comparison calculations:
     ```sql
     CREATE TABLE nbv_comparison_cache (
       id SERIAL PRIMARY KEY,
       asset_id VARCHAR(50) REFERENCES assets(id),
       start_date DATE,
       end_date DATE,
       interval VARCHAR(20),
       projection_id VARCHAR(50),
       comparison_data JSONB,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       expires_at TIMESTAMP
     );
     ```

2. **Create Adjusted Projections Table**
   - Create a table to store adjusted projections:
     ```sql
     CREATE TABLE nbv_adjusted_projections (
       id SERIAL PRIMARY KEY,
       asset_id VARCHAR(50) REFERENCES assets(id),
       projection_id VARCHAR(50),
       start_date DATE,
       end_date DATE,
       interval VARCHAR(20),
       adjustment_method VARCHAR(50),
       adjustment_factor DECIMAL(10,6),
       projection_data JSONB,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

3. **Add Indexes for Performance**
   - Add indexes to improve query performance:
     ```sql
     CREATE INDEX idx_nbv_comparison_cache_asset_id ON nbv_comparison_cache(asset_id);
     CREATE INDEX idx_nbv_adjusted_projections_asset_id ON nbv_adjusted_projections(asset_id);
     ```

### Business Logic

1. **NBV Comparison Logic**
   - Implement a function to compare actual vs. projected NBV:
     ```
     function compareActualVsProjectedNBV(asset, startDate, endDate, interval, projectionId) {
       const comparisonPoints = [];
       let currentDate = new Date(startDate);
       const endDateObj = new Date(endDate);
       
       // Get projection data
       const projectionData = projectionId 
         ? getProjectionById(projectionId) 
         : generateNBVProjection(asset, startDate, endDate, interval);
       
       // Generate comparison points
       while (currentDate <= endDateObj) {
         // Get actual NBV for current date
         const actualNBV = getActualNBV(asset.id, currentDate);
         
         // Get projected NBV for current date
         const projectedNBV = getProjectedNBV(projectionData, currentDate);
         
         // Calculate variance
         const variance = actualNBV - projectedNBV;
         const variancePercentage = (variance / projectedNBV) * 100;
         
         // Add comparison point
         comparisonPoints.push({
           date: new Date(currentDate),
           actualNBV,
           projectedNBV,
           variance,
           variancePercentage
         });
         
         // Advance to next interval
         currentDate = advanceDate(currentDate, interval);
       }
       
       // Calculate summary statistics
       const summary = calculateComparisonSummary(comparisonPoints);
       
       return {
         comparisonPoints,
         summary
       };
     }
     ```

2. **Projection Adjustment Logic**
   - Implement different adjustment methods:
     - Linear adjustment: Apply a constant factor to all future projections
     - Average adjustment: Use the average variance to adjust future projections
     - Weighted adjustment: Give more weight to recent variances

3. **Variance Analysis Logic**
   - Implement logic to analyze variance patterns
   - Identify trends (increasing, decreasing, stable)
   - Calculate statistical measures (average, standard deviation)
   - Suggest possible reasons for significant variances

## Frontend Tasks

### UI Components

1. **NBV Comparison Form Component**
   - Create a form component for configuring NBV comparisons
   - Include date pickers for start and end dates
   - Add dropdown for interval selection
   - Add option to select a specific projection
   - Add a "Compare" button to trigger the comparison

2. **NBV Comparison Table Component**
   - Create a table component to display comparison points
   - Include columns for date, actual NBV, projected NBV, variance, and variance percentage
   - Highlight significant variances
   - Include sorting and filtering options
   - Add pagination for large comparisons

3. **NBV Comparison Chart Component**
   - Create a chart component to visualize the comparison
   - Plot actual and projected NBV values on the same chart
   - Highlight variance areas
   - Include a trend line for variances
   - Support zooming and panning for detailed analysis

4. **Projection Adjustment Component**
   - Create a component for adjusting future projections
   - Include options for different adjustment methods
   - Allow customization of adjustment factors
   - Show preview of adjusted projection
   - Include "Apply" and "Cancel" buttons

### API Calls

1. **Fetch NBV Comparison**
   - Call GET `/api/assets/{assetId}/nbv/comparison` with the selected parameters
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Generate Adjusted Projection**
   - Call POST `/api/assets/{assetId}/nbv/projection/adjust` with the selected parameters
   - Handle loading states and error scenarios
   - Update the UI with the adjusted projection

3. **Export NBV Comparison**
   - Call GET `/api/assets/{assetId}/nbv/comparison/export` with the selected parameters
   - Handle the file download
   - Show appropriate notifications for success or failure

### User Flows

1. **Compare Actual vs. Projected NBV**
   - User navigates to asset details page
   - User selects the NBV comparison section
   - User configures comparison parameters (dates, interval)
   - User clicks "Compare" button
   - System calculates and displays the comparison
   - User can toggle between tabular and chart views

2. **Analyze NBV Variances**
   - User views the generated comparison
   - User can sort and filter the tabular data
   - User can zoom and pan in the chart view
   - User can identify significant variances
   - System provides summary statistics and trend analysis

3. **Adjust Future Projections**
   - User views the comparison and identifies variances
   - User clicks "Adjust Projection" button
   - User selects adjustment method and parameters
   - System generates and displays the adjusted projection
   - User can compare original and adjusted projections
   - User clicks "Apply" to save the adjusted projection

## Dependencies & Assumptions

### Prerequisites
- US-DEP-NBV-01 (Calculate Net Book Value) must be implemented first
- US-DEP-NBV-03 (Calculate Point-in-Time NBV) must be implemented first
- US-DEP-NBV-04 (Generate NBV Projection) must be implemented first
- Historical NBV data must be available for comparison

### Cross-team Dependencies
- Finance team needs to specify variance thresholds for highlighting
- Finance team needs to confirm adjustment methods and formulas
- UI/UX team should provide design for the comparison components
- QA team needs to develop test cases for comparison and adjustment scenarios