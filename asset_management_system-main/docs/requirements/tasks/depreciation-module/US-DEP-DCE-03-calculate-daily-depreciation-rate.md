# US-DEP-DCE-03: Calculate Daily Depreciation Rate

## User Story
**As a** Finance Analyst,  
**I want to** have the system automatically calculate the daily depreciation rate,  
**So that** I can accurately determine depreciation for partial periods.

## Acceptance Criteria
- **Given** an asset with a calculated annual depreciation amount
- **When** the system calculates the daily depreciation rate
- **Then** it should divide the annual depreciation by 365 days
- **And** the result should be the daily depreciation amount

## Backend Tasks

### API Endpoints

1. **Calculate Daily Depreciation Rate API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/depreciation/daily-rate`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "annualDepreciation": "number",
         "dailyDepreciationRate": "number",
         "calculationDate": "datetime"
       }
     }
     ```

2. **Update Existing Depreciation Calculation API**
   - Modify existing depreciation calculation endpoints to include daily depreciation rate in the response

### Database Changes

1. **Add Daily Depreciation Rate to Depreciation Calculations Table**
   - If a depreciation calculations table exists, ensure it has a column for daily depreciation rate:
     ```sql
     ALTER TABLE depreciation_calculations ADD COLUMN daily_depreciation_rate DECIMAL(15,6);
     ```

2. **Use Existing Depreciation Calculations Table**
   - Utilize the depreciation_calculations table created in US-DEP-DCE-01

### Business Logic

1. **Daily Depreciation Rate Calculation Logic**
   - Implement a function to calculate daily depreciation rate:
     ```
     function calculateDailyDepreciationRate(annualDepreciation) {
       // Use 365 days for all years (including leap years) for consistency
       const daysInYear = 365;
       
       // Calculate daily depreciation rate
       return annualDepreciation / daysInYear;
     }
     ```

2. **Precision Handling**
   - Store the daily depreciation rate with sufficient precision (at least 6 decimal places)
   - Implement proper rounding rules for financial calculations
   - Ensure consistency in calculations across the system

3. **Edge Case Handling**
   - Handle cases where annual depreciation is zero
   - Handle cases where annual depreciation is null or undefined
   - Handle cases where annual depreciation is negative

4. **Integration with Depreciation Calculation Flow**
   - Ensure the daily depreciation rate calculation follows the annual depreciation calculation
   - Store the calculated daily depreciation rate for use in subsequent calculations

## Frontend Tasks

### UI Components

1. **Daily Depreciation Rate Display Component**
   - Add a field to display the daily depreciation rate in the asset depreciation section
   - Include a tooltip explaining the calculation (Annual Depreciation ÷ 365)
   - Format the value as currency with appropriate precision
   - Include a note about using 365 days for all years for consistency

2. **Depreciation Calculation Form Enhancement**
   - Update the depreciation calculation form to show the daily depreciation rate
   - Make the field read-only as it's calculated automatically
   - Update the display when annual depreciation changes

### API Calls

1. **Fetch Daily Depreciation Rate**
   - Call GET `/api/assets/{assetId}/depreciation/daily-rate` when loading the depreciation section
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Real-time Calculation**
   - Implement client-side calculation to update the displayed daily depreciation rate in real-time when the user changes parameters that affect annual depreciation
   - Validate the server-calculated value when it's received

### User Flows

1. **View Daily Depreciation Rate**
   - User navigates to asset details page
   - User views the depreciation section
   - System displays the daily depreciation rate along with annual depreciation
   - User can see how the daily depreciation rate is calculated

2. **Update Parameters Affecting Daily Depreciation Rate**
   - User updates parameters that affect annual depreciation (asset cost, residual value, or depreciation rate)
   - System recalculates annual depreciation
   - System recalculates and displays the new daily depreciation rate in real-time
   - System shows a visual indication that the value has changed
   - When the user saves the changes, the server confirms the calculation

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DCE-02 (Calculate Annual Depreciation) must be implemented first
- Annual depreciation must be calculated correctly

### Cross-team Dependencies
- Finance team needs to confirm the daily depreciation rate calculation formula
- Finance team needs to specify the required precision for daily depreciation rate
- Finance team needs to confirm the use of 365 days for all years (including leap years)
- UI/UX team should provide design for displaying the daily depreciation rate
- QA team needs to develop test cases for daily depreciation rate calculation