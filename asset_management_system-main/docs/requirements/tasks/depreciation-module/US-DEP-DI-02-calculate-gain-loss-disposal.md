# US-DEP-DI-02: Calculate Gain/Loss on Disposal

## User Story
**As a** Finance Manager,  
**I want to** have the system automatically calculate the gain or loss on asset disposal,  
**So that** I can accurately record the financial impact of the disposal.

## Acceptance Criteria
- **Given** I am on the asset disposal screen
- **When** I enter the disposal proceeds amount
- **Then** the system should:
  - Calculate the Net Book Value at disposal date
  - Subtract the NBV from the disposal proceeds
  - Display the resulting gain (if positive) or loss (if negative)
  - Allow me to review and confirm the calculation

## Backend Tasks

### API Endpoints

1. **Calculate Gain/Loss on Disposal API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/disposal/gain-loss`
   - **Query Parameters**:
     - `disposalDate`: The date of disposal (required, format: YYYY-MM-DD)
     - `disposalProceeds`: The amount received from disposal (required, number)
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
         "disposalProceeds": "number",
         "accumulatedDepreciation": "number",
         "netBookValue": "number",
         "gainLoss": "number",
         "isGain": "boolean",
         "calculationDate": "datetime"
       }
     }
     ```

2. **Enhance Existing Disposal API**
   - Modify the existing asset disposal API to include gain/loss calculation:
     - GET `/api/assets/{assetId}/disposal` - Add gain/loss to the response
     - POST `/api/assets/{assetId}/disposal` - Accept gain/loss in the request

### Database Changes

1. **Update Disposal Table**
   - If an asset disposal table exists, ensure it has a column for gain/loss:
     ```sql
     ALTER TABLE asset_disposals ADD COLUMN gain_loss DECIMAL(15,2);
     ALTER TABLE asset_disposals ADD COLUMN is_gain BOOLEAN;
     ```

2. **Use Existing Disposal Table**
   - Utilize the asset_disposals table created in US-DEP-DI-01

### Business Logic

1. **Gain/Loss Calculation Logic**
   - Implement a function to calculate gain or loss on disposal:
     ```
     function calculateGainLossOnDisposal(assetId, disposalDate, disposalProceeds) {
       // Get accumulated depreciation and NBV
       const { assetCost, accumulatedDepreciation, netBookValue } = 
         calculateAccumulatedDepreciationForDisposal(assetId, disposalDate);
       
       // Calculate gain/loss
       const gainLoss = disposalProceeds - netBookValue;
       
       // Determine if it's a gain or loss
       const isGain = gainLoss > 0;
       
       return {
         assetId,
         assetCost,
         disposalDate,
         disposalProceeds,
         accumulatedDepreciation,
         netBookValue,
         gainLoss,
         isGain
       };
     }
     ```

2. **Integration with Disposal Process**
   - Ensure gain/loss is calculated automatically when disposal proceeds are entered
   - Update the gain/loss when the disposal date or proceeds change
   - Store the gain/loss value with the disposal record

3. **Validation Logic**
   - Validate that the disposal proceeds is a non-negative number
   - Handle edge cases (e.g., zero proceeds for scrapped assets)
   - Provide appropriate error messages for invalid inputs

## Frontend Tasks

### UI Components

1. **Disposal Proceeds Input Field**
   - Add an input field to the asset disposal form for entering disposal proceeds
   - Format the field as currency
   - Add validation for non-negative numbers
   - Trigger gain/loss calculation when the value changes

2. **Gain/Loss Display Component**
   - Add a read-only field to display the calculated gain or loss
   - Format the value as currency
   - Use different colors for gain (green) and loss (red)
   - Include a label that changes between "Gain on Disposal" and "Loss on Disposal"
   - Add a tooltip explaining the calculation

3. **Disposal Summary Component**
   - Create a summary section in the disposal form showing:
     - Asset Cost
     - Accumulated Depreciation
     - Net Book Value
     - Disposal Proceeds
     - Gain/Loss
   - Format all values as currency
   - Use visual styling to highlight the key figures

### API Calls

1. **Calculate Gain/Loss**
   - Call GET `/api/assets/{assetId}/disposal/gain-loss` when disposal proceeds or date changes
   - Send the asset ID, disposal date, and disposal proceeds
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Include Gain/Loss in Disposal Submission**
   - Include the gain/loss value when submitting the disposal form
   - Validate that the value is present and valid

### User Flows

1. **Enter Disposal Proceeds**
   - User navigates to asset disposal screen
   - User selects an asset for disposal
   - System displays accumulated depreciation and NBV
   - User enters disposal proceeds amount
   - System automatically calculates and displays gain/loss
   - User sees the financial impact of the disposal

2. **Review Disposal Summary**
   - User reviews the disposal summary showing all financial figures
   - User can see clearly whether the disposal results in a gain or loss
   - User can make adjustments to disposal date or proceeds if needed
   - System recalculates gain/loss when changes are made

3. **Submit Disposal with Gain/Loss**
   - User completes the disposal form
   - User reviews the gain/loss value
   - User submits the form
   - System processes the disposal with the gain/loss value
   - System confirms successful disposal with financial impact summary

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DI-01 (Display Accumulated Depreciation in Disposal Screen) must be implemented first
- US-DEP-NBV-01 (Calculate Net Book Value) must be implemented first
- Asset disposal functionality must be available
- Asset depreciation parameters must be configured correctly

### Cross-team Dependencies
- Finance team needs to confirm the gain/loss calculation methodology
- Finance team needs to specify how to handle zero-value disposals (scrapping)
- UI/UX team should provide design for displaying gain/loss in the disposal screen
- QA team needs to develop test cases for gain/loss calculation scenarios