# US-DEP-DI-04: Handle Partial Asset Disposal

## User Story
**As a** Finance Analyst,  
**I want to** process partial disposals of assets,  
**So that** I can accurately account for situations where only a portion of an asset is disposed.

## Acceptance Criteria
- **Given** I am on the asset disposal screen
- **When** I indicate that this is a partial disposal
- **Then** the system should:
  - Allow me to specify the percentage or value being disposed
  - Calculate the proportional NBV for the disposed portion
  - Calculate the proportional accumulated depreciation
  - Calculate gain/loss based on the partial values
  - Update the asset record to reflect the remaining portion

## Backend Tasks

### API Endpoints

1. **Partial Disposal Calculation API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/disposal/partial`
   - **Query Parameters**:
     - `disposalDate`: The date of disposal (required, format: YYYY-MM-DD)
     - `disposalProceeds`: The amount received from disposal (required, number)
     - `disposalPercentage`: The percentage of the asset being disposed (required, number 0-100)
     - `disposalMethod`: The method of partial disposal ('percentage' or 'value', default: 'percentage')
     - `disposalValue`: The value of the portion being disposed (required if method is 'value', number)
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "assetName": "string",
         "disposalDate": "date",
         "disposalMethod": "string",
         "disposalPercentage": "number",
         "disposalValue": "number",
         "disposalProceeds": "number",
         "originalValues": {
           "assetCost": "number",
           "accumulatedDepreciation": "number",
           "netBookValue": "number"
         },
         "disposedPortion": {
           "assetCost": "number",
           "accumulatedDepreciation": "number",
           "netBookValue": "number",
           "gainLoss": "number",
           "isGain": "boolean"
         },
         "remainingPortion": {
           "assetCost": "number",
           "accumulatedDepreciation": "number",
           "netBookValue": "number"
         },
         "calculationDate": "datetime"
       }
     }
     ```

2. **Process Partial Disposal API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/{assetId}/disposal/partial`
   - **Request Schema**:
     ```json
     {
       "disposalDate": "date",
       "disposalProceeds": "number",
       "disposalPercentage": "number",
       "disposalMethod": "string",
       "disposalValue": "number",
       "notes": "string (optional)"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "disposalId": "string",
         "assetId": "string",
         "disposalDetails": { /* Same as Partial Disposal Calculation API response */ },
         "remainingAssetId": "string",
         "financialEntriesGenerated": "boolean"
       }
     }
     ```

### Database Changes

1. **Update Disposal Table**
   - Add columns to track partial disposal information:
     ```sql
     ALTER TABLE asset_disposals ADD COLUMN is_partial BOOLEAN DEFAULT FALSE;
     ALTER TABLE asset_disposals ADD COLUMN disposal_percentage DECIMAL(5,2);
     ALTER TABLE asset_disposals ADD COLUMN disposal_method VARCHAR(20);
     ALTER TABLE asset_disposals ADD COLUMN original_asset_cost DECIMAL(15,2);
     ALTER TABLE asset_disposals ADD COLUMN disposed_asset_cost DECIMAL(15,2);
     ALTER TABLE asset_disposals ADD COLUMN remaining_asset_cost DECIMAL(15,2);
     ALTER TABLE asset_disposals ADD COLUMN remaining_asset_id VARCHAR(50);
     ```

2. **Create Asset Split History Table**
   - Create a table to track asset splits due to partial disposals:
     ```sql
     CREATE TABLE asset_split_history (
       id SERIAL PRIMARY KEY,
       original_asset_id VARCHAR(50) REFERENCES assets(id),
       disposed_portion_id VARCHAR(50) REFERENCES asset_disposals(id),
       remaining_asset_id VARCHAR(50) REFERENCES assets(id),
       split_date DATE,
       split_percentage DECIMAL(5,2),
       split_method VARCHAR(20),
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

### Business Logic

1. **Partial Disposal Calculation Logic**
   - Implement a function to calculate partial disposal values:
     ```
     function calculatePartialDisposal(assetId, disposalDate, disposalProceeds, disposalPercentage, disposalMethod, disposalValue) {
       // Get asset details
       const asset = getAssetById(assetId);
       
       // Calculate total depreciation up to disposal date
       const totalDepreciation = calculateTotalDepreciationAsOfDate(asset, disposalDate);
       
       // Calculate current NBV
       const netBookValue = asset.assetCost - totalDepreciation;
       
       let disposalPct;
       
       // Determine disposal percentage based on method
       if (disposalMethod === 'value') {
         disposalPct = (disposalValue / asset.assetCost) * 100;
       } else {
         disposalPct = disposalPercentage;
         disposalValue = (disposalPct / 100) * asset.assetCost;
       }
       
       // Calculate disposed portion values
       const disposedAssetCost = (disposalPct / 100) * asset.assetCost;
       const disposedAccumulatedDepreciation = (disposalPct / 100) * totalDepreciation;
       const disposedNBV = disposedAssetCost - disposedAccumulatedDepreciation;
       
       // Calculate gain/loss
       const gainLoss = disposalProceeds - disposedNBV;
       const isGain = gainLoss > 0;
       
       // Calculate remaining portion values
       const remainingAssetCost = asset.assetCost - disposedAssetCost;
       const remainingAccumulatedDepreciation = totalDepreciation - disposedAccumulatedDepreciation;
       const remainingNBV = netBookValue - disposedNBV;
       
       return {
         originalValues: {
           assetCost: asset.assetCost,
           accumulatedDepreciation: totalDepreciation,
           netBookValue
         },
         disposedPortion: {
           assetCost: disposedAssetCost,
           accumulatedDepreciation: disposedAccumulatedDepreciation,
           netBookValue: disposedNBV,
           gainLoss,
           isGain
         },
         remainingPortion: {
           assetCost: remainingAssetCost,
           accumulatedDepreciation: remainingAccumulatedDepreciation,
           netBookValue: remainingNBV
         },
         disposalPercentage: disposalPct,
         disposalValue: disposedAssetCost
       };
     }
     ```

2. **Asset Split Logic**
   - Implement logic to create a new asset record for the remaining portion
   - Copy all relevant attributes from the original asset
   - Update the cost, accumulated depreciation, and NBV
   - Maintain the relationship between original and split assets

3. **Depreciation Schedule Adjustment Logic**
   - Implement logic to adjust the depreciation schedule for the remaining portion
   - Maintain the same depreciation rate and method
   - Scale down the depreciable amount based on the remaining portion

## Frontend Tasks

### UI Components

1. **Partial Disposal Toggle Component**
   - Add a toggle switch to the disposal form to indicate partial disposal
   - Show/hide partial disposal fields based on the toggle state
   - Include a help tooltip explaining partial disposal

2. **Partial Disposal Input Fields**
   - Add input fields for partial disposal parameters:
     - Disposal method selection (percentage or value)
     - Percentage input (if method is percentage)
     - Value input (if method is value)
   - Add validation for inputs (percentage between 0-100, value less than asset cost)
   - Update fields dynamically based on user input

3. **Partial Disposal Summary Component**
   - Create a summary section showing:
     - Original asset values
     - Disposed portion values
     - Remaining portion values
     - Gain/Loss calculation
   - Use visual styling to clearly distinguish the portions
   - Include a diagram or visualization of the split

### API Calls

1. **Calculate Partial Disposal**
   - Call GET `/api/assets/{assetId}/disposal/partial` when partial disposal parameters change
   - Send all required parameters
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Process Partial Disposal**
   - Call POST `/api/assets/{assetId}/disposal/partial` when confirming the disposal
   - Send all required parameters
   - Handle loading states and error scenarios
   - Display success message with details of the split

### User Flows

1. **Enable Partial Disposal**
   - User navigates to asset disposal screen
   - User selects an asset for disposal
   - User toggles "Partial Disposal" switch to ON
   - System displays additional fields for partial disposal

2. **Configure Partial Disposal Parameters**
   - User selects disposal method (percentage or value)
   - User enters percentage or value
   - User enters disposal proceeds
   - System calculates and displays the partial disposal summary
   - User can adjust parameters and see real-time updates

3. **Review and Confirm Partial Disposal**
   - User reviews the partial disposal summary
   - User confirms the disposal
   - System processes the partial disposal
   - System creates a new asset record for the remaining portion
   - System displays confirmation with links to both the disposal record and the new asset

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DI-01 (Display Accumulated Depreciation in Disposal Screen) must be implemented first
- US-DEP-DI-02 (Calculate Gain/Loss on Disposal) must be implemented first
- Asset disposal functionality must be available
- Asset creation/update functionality must be available

### Cross-team Dependencies
- Finance team needs to confirm the partial disposal calculation methodology
- Finance team needs to specify how to handle the remaining portion
- UI/UX team should provide design for the partial disposal interface
- QA team needs to develop test cases for partial disposal scenarios