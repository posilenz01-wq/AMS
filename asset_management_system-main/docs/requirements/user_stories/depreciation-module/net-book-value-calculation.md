# Net Book Value Calculation User Stories

These user stories cover the calculation of Net Book Value (NBV) for assets in the system, including residual value protection and point-in-time valuation.

## US-DEP-NBV-01: Calculate Net Book Value

**As a** Finance Analyst,  
**I want to** have the system automatically calculate the Net Book Value for an asset,  
**So that** I can determine the current accounting value of the asset at any point in time.

### Acceptance Criteria
- **Given** an asset with a defined cost and calculated total depreciation
- **When** the system calculates Net Book Value
- **Then** it should subtract the total depreciation from the asset cost (NBV = Asset Cost - Total Depreciation Till Date)
- **And** display the NBV along with the calculation date

### Notes
- The NBV calculation should be performed automatically whenever depreciation is calculated
- The system should maintain a history of NBV calculations for audit purposes

## US-DEP-NBV-02: Implement Residual Value Protection

**As a** Finance Manager,  
**I want to** ensure that an asset's Net Book Value never falls below its residual value,  
**So that** we maintain accurate financial records in accordance with accounting principles.

### Acceptance Criteria
- **Given** an asset with a defined residual value
- **When** the system calculates Net Book Value
- **Then** it should compare the calculated NBV with the residual value
- **And** if the calculated NBV is less than the residual value, the system should set NBV equal to the residual value

### Notes
- The system should log when an asset reaches its residual value
- The system should stop calculating further depreciation once residual value is reached

## US-DEP-NBV-03: Calculate Point-in-Time NBV

**As a** Finance Analyst,  
**I want to** calculate the Net Book Value of an asset at any specific date,  
**So that** I can perform historical analysis and generate accurate financial reports.

### Acceptance Criteria
- **Given** an asset with defined depreciation parameters
- **When** I specify a date for NBV calculation
- **Then** the system should:
  - Calculate the total depreciation up to the specified date
  - Subtract this from the asset cost to determine NBV
  - Apply residual value protection if necessary
  - Return the NBV as of the specified date

### Notes
- The calculation should work for past, present, and future dates within the asset's useful life
- For dates beyond the expected end date, the NBV should equal the residual value

## US-DEP-NBV-04: Generate NBV Projection

**As a** Finance Manager,  
**I want to** generate a projection of an asset's NBV over its useful life,  
**So that** I can plan for future asset replacements and financial reporting.

### Acceptance Criteria
- **Given** an asset with defined depreciation parameters
- **When** I request an NBV projection
- **Then** the system should:
  - Calculate the NBV at regular intervals (monthly/quarterly/yearly) over the asset's useful life
  - Present the results in both tabular and graphical formats
  - Clearly indicate when residual value is reached

### Notes
- The projection should allow for different interval options (monthly, quarterly, yearly)
- The projection should be exportable to Excel or PDF format

## US-DEP-NBV-05: Compare Actual vs. Projected NBV

**As a** Finance Analyst,  
**I want to** compare actual NBV against projected NBV for an asset,  
**So that** I can identify any discrepancies and adjust future projections.

### Acceptance Criteria
- **Given** an asset with historical NBV data and a previous projection
- **When** I request an NBV comparison
- **Then** the system should:
  - Display actual NBV values alongside projected values
  - Calculate and highlight variances
  - Provide options to adjust future projections based on actual data

### Notes
- The comparison should be available in both tabular and graphical formats
- The system should suggest possible reasons for significant variances