# US-DEP-DI-01: Display Accumulated Depreciation in Disposal Screen

## User Story
**As a** Finance Analyst,  
**I want to** see the accumulated depreciation value in the asset disposal screen,  
**So that** I can accurately account for the financial impact of disposing the asset.

## Acceptance Criteria
- **Given** I am on the asset disposal screen
- **When** I select an asset for disposal
- **Then** the system should automatically display the Total Depreciation Till Date in the Accumulated Depreciation field
- **And** this value should be calculated up to the disposal date

## Backend Tasks

### API Endpoints

1. **Get Accumulated Depreciation for Disposal API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/disposal/accumulated-depreciation`
   - **Query Parameters**:
     - `disposalDate`: The date of disposal (required, format: YYYY-MM-DD)
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "assetName": "string",
         "assetCost": "number",
         "disposalDate": "date",
         "accumulatedDepreciation": "number",
         "netBookValue": "number",
         "calculationDate": "datetime"
       }
     }
     ```

2. **Enhance Existing Disposal API**
   - Modify the existing asset disposal API to include accumulated depreciation:
     - GET `/api/assets/{assetId}/disposal` - Add accumulated depreciation to the response
     - POST `/api/assets/{assetId}/disposal` - Accept accumulated depreciation in the request

### Database Changes

1. **Update Disposal Table**
   - If an asset disposal table exists, add a column for accumulated depreciation:
     ```sql
     ALTER TABLE asset_disposals ADD COLUMN accumulated_depreciation DECIMAL(15,2);
     ```

2. **Create Disposal Table (if not exists)**
   - If no asset disposal table exists, create one:
     ```sql
     CREATE TABLE asset_disposals (
       id SERIAL PRIMARY KEY,
       asset_id VARCHAR(50) REFERENCES assets(id),
       disposal_date DATE,
       disposal_type VARCHAR(50),
       disposal_reason TEXT,
       disposal_proceeds DECIMAL(15,2),
       accumulated_depreciation DECIMAL(15,2),
       net_book_value DECIMAL(15,2),
       gain_loss DECIMAL(15,2),
       status VARCHAR(20),
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50),
       updated_at TIMESTAMP,
       updated_by VARCHAR(50)
     );
     ```

### Business Logic

1. **Accumulated Depreciation Calculation Logic**
   - Implement a function to calculate accumulated depreciation up to the disposal date:
     ```
     function calculateAccumulatedDepreciationForDisposal(assetId, disposalDate) {
       // Get asset details
       const asset = getAssetById(assetId);
       
       // Calculate total depreciation up to disposal date
       const totalDepreciation = calculateTotalDepreciationAsOfDate(asset, disposalDate);
       
       // Calculate NBV
       const netBookValue = asset.assetCost - totalDepreciation;
       
       return {
         assetId,
         assetName: asset.assetName,
         assetCost: asset.assetCost,
         disposalDate,
         accumulatedDepreciation: totalDepreciation,
         netBookValue
       };
     }
     ```

2. **Integration with Disposal Process**
   - Ensure accumulated depreciation is calculated automatically when an asset is selected for disposal
   - Update the accumulated depreciation when the disposal date changes
   - Store the accumulated depreciation value with the disposal record

3. **Validation Logic**
   - Validate that the disposal date is not before the depreciation start date
   - Validate that the accumulated depreciation is not greater than the asset cost
   - Handle edge cases (e.g., disposal date before depreciation start date)

## Frontend Tasks

### UI Components

1. **Accumulated Depreciation Display Field**
   - Add a read-only field to the asset disposal form to display accumulated depreciation
   - Format the value as currency
   - Include a tooltip explaining that this is calculated up to the disposal date
   - Add visual styling to distinguish it from editable fields

2. **Disposal Date Picker Enhancement**
   - Update the disposal date picker to trigger recalculation of accumulated depreciation
   - Add a loading indicator while the calculation is in progress
   - Display a notification if the calculation fails

3. **Asset Selection Enhancement**
   - Update the asset selection component to fetch accumulated depreciation when an asset is selected
   - Display a loading indicator while fetching the data
   - Handle errors gracefully

### API Calls

1. **Fetch Accumulated Depreciation**
   - Call GET `/api/assets/{assetId}/disposal/accumulated-depreciation` when an asset is selected or disposal date changes
   - Send the asset ID and disposal date
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Include Accumulated Depreciation in Disposal Submission**
   - Include the accumulated depreciation value when submitting the disposal form
   - Validate that the value is present and valid

### User Flows

1. **Select Asset for Disposal**
   - User navigates to asset disposal screen
   - User selects an asset for disposal
   - System automatically fetches and displays the accumulated depreciation
   - User sees the financial impact of the disposal

2. **Change Disposal Date**
   - User changes the disposal date
   - System automatically recalculates accumulated depreciation
   - System updates the displayed value
   - User sees how the date change affects the financial impact

3. **Submit Disposal with Accumulated Depreciation**
   - User completes the disposal form
   - User reviews the accumulated depreciation value
   - User submits the form
   - System processes the disposal with the accumulated depreciation value

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DCE-04 (Calculate Depreciation for a Specific Date) must be implemented first
- US-DEP-NBV-01 (Calculate Net Book Value) must be implemented first
- Asset disposal functionality must be available
- Asset depreciation parameters must be configured correctly

### Cross-team Dependencies
- Finance team needs to confirm the accumulated depreciation calculation for disposals
- UI/UX team should provide design for displaying accumulated depreciation in the disposal screen
- QA team needs to develop test cases for accumulated depreciation in disposal scenarios