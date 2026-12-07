# US-DEP-DCE-02: Calculate Annual Depreciation

## User Story
**As a** Finance Analyst,  
**I want to** have the system automatically calculate the annual depreciation for an asset,  
**So that** I can accurately determine the yearly reduction in asset value.

## Acceptance Criteria
- **Given** an asset with a defined depreciable amount and depreciation rate
- **When** the system calculates annual depreciation
- **Then** it should multiply the depreciable amount by the depreciation rate
- **And** the result should be the annual depreciation amount

## Backend Tasks

### API Endpoints

1. **Calculate Annual Depreciation API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/depreciation/annual`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "depreciableAmount": "number",
         "depreciationRate": "number",
         "annualDepreciation": "number",
         "calculationDate": "datetime"
       }
     }
     ```

2. **Update Existing Depreciation Calculation API**
   - Modify existing depreciation calculation endpoints to include annual depreciation in the response

### Database Changes

1. **Add Annual Depreciation to Depreciation Calculations Table**
   - If a depreciation calculations table exists, ensure it has a column for annual depreciation:
     ```sql
     ALTER TABLE depreciation_calculations ADD COLUMN annual_depreciation DECIMAL(15,2);
     ```

2. **Use Existing Depreciation Calculations Table**
   - Utilize the depreciation_calculations table created in US-DEP-DCE-01

### Business Logic

1. **Annual Depreciation Calculation Logic**
   - Implement a function to calculate annual depreciation:
     ```
     function calculateAnnualDepreciation(depreciableAmount, depreciationRate) {
       // Convert percentage rate to decimal (e.g., 10% -> 0.1)
       const rateDecimal = depreciationRate / 100;
       
       // Calculate annual depreciation
       return depreciableAmount * rateDecimal;
     }
     ```

2. **Edge Case Handling**
   - Handle cases where depreciable amount is zero
   - Handle cases where depreciation rate is zero
   - Handle cases where depreciable amount or depreciation rate is null or undefined
   - Handle cases where depreciation rate is negative or exceeds 100%

3. **Integration with Depreciation Calculation Flow**
   - Ensure the annual depreciation calculation follows the depreciable amount calculation
   - Store the calculated annual depreciation for use in subsequent calculations

## Frontend Tasks

### UI Components

1. **Annual Depreciation Display Component**
   - Add a field to display the annual depreciation in the asset depreciation section
   - Include a tooltip explaining the calculation (Depreciable Amount × Depreciation Rate)
   - Format the value as currency
   - Show the depreciation rate as a percentage

2. **Depreciation Calculation Form Enhancement**
   - Update the depreciation calculation form to show the annual depreciation
   - Make the field read-only as it's calculated automatically
   - Update the display when depreciable amount or depreciation rate changes

### API Calls

1. **Fetch Annual Depreciation**
   - Call GET `/api/assets/{assetId}/depreciation/annual` when loading the depreciation section
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Real-time Calculation**
   - Implement client-side calculation to update the displayed annual depreciation in real-time when the user changes depreciable amount or depreciation rate
   - Validate the server-calculated value when it's received

### User Flows

1. **View Annual Depreciation**
   - User navigates to asset details page
   - User views the depreciation section
   - System displays the annual depreciation along with depreciable amount and depreciation rate
   - User can see how the annual depreciation is calculated

2. **Update Parameters Affecting Annual Depreciation**
   - User updates asset cost, residual value, or depreciation rate
   - System recalculates depreciable amount (if needed)
   - System recalculates and displays the new annual depreciation in real-time
   - System shows a visual indication that the value has changed
   - When the user saves the changes, the server confirms the calculation

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DCE-01 (Calculate Depreciable Amount) must be implemented first
- Depreciation rate must be available for the asset
- Depreciable amount must be calculated correctly

### Cross-team Dependencies
- Finance team needs to confirm the annual depreciation calculation formula
- Finance team needs to specify how to handle rounding (e.g., round to nearest cent)
- UI/UX team should provide design for displaying the annual depreciation
- QA team needs to develop test cases for annual depreciation calculation