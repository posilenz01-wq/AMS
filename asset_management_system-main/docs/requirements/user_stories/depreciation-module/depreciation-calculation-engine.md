# Depreciation Calculation Engine User Stories

These user stories cover the calculation of depreciation for assets in the system, including depreciable amount, annual depreciation, daily depreciation rate, and period-based depreciation.

## US-DEP-DCE-01: Calculate Depreciable Amount

**As a** Finance Analyst,  
**I want to** have the system automatically calculate the depreciable amount for an asset,  
**So that** I can ensure accurate depreciation calculations based on asset cost and residual value.

### Acceptance Criteria
- **Given** an asset with a defined cost and residual value
- **When** the system calculates depreciation
- **Then** it should first determine the depreciable amount as (Asset Cost - Residual Value)
- **And** the depreciable amount should be used as the basis for all depreciation calculations

### Notes
- The depreciable amount calculation should be performed automatically whenever depreciation is calculated
- The system should handle edge cases where residual value equals or exceeds asset cost

## US-DEP-DCE-02: Calculate Annual Depreciation

**As a** Finance Analyst,  
**I want to** have the system automatically calculate the annual depreciation for an asset,  
**So that** I can accurately determine the yearly reduction in asset value.

### Acceptance Criteria
- **Given** an asset with a defined depreciable amount and depreciation rate
- **When** the system calculates annual depreciation
- **Then** it should multiply the depreciable amount by the depreciation rate
- **And** the result should be the annual depreciation amount

### Notes
- The annual depreciation calculation should support straight-line method (equal amounts each year)
- The system should handle changes to depreciation parameters and recalculate accordingly

## US-DEP-DCE-03: Calculate Daily Depreciation Rate

**As a** Finance Analyst,  
**I want to** have the system automatically calculate the daily depreciation rate,  
**So that** I can accurately determine depreciation for partial periods.

### Acceptance Criteria
- **Given** an asset with a calculated annual depreciation amount
- **When** the system calculates the daily depreciation rate
- **Then** it should divide the annual depreciation by 365 days
- **And** the result should be the daily depreciation amount

### Notes
- The system should use 365 days for all years (including leap years) for consistency
- The daily rate should be calculated with sufficient precision to avoid rounding errors

## US-DEP-DCE-04: Calculate Depreciation for a Specific Date

**As a** Finance Analyst,  
**I want to** calculate the total depreciation for an asset up to a specific date,  
**So that** I can determine the accumulated depreciation at any point in time.

### Acceptance Criteria
- **Given** an asset with defined depreciation parameters
- **When** I specify a report date for valuation
- **Then** the system should:
  - Calculate the elapsed days between the Depreciation Start Date and the Report Date
  - Ensure elapsed days does not exceed days until Expected End Date
  - Multiply the daily depreciation rate by the elapsed days
  - Add this to any Accumulated Depreciation Opening Balance
  - Return the total depreciation up to the specified date

### Notes
- The calculation should respect the asset's useful life (not calculate depreciation beyond Expected End Date)
- The system should handle cases where the report date is before the depreciation start date

## US-DEP-DCE-05: Recalculate Depreciation After Parameter Changes

**As a** Finance Manager,  
**I want to** have the system automatically recalculate depreciation when parameters change,  
**So that** depreciation values remain accurate after updates to asset information.

### Acceptance Criteria
- **Given** an asset with existing depreciation calculations
- **When** I update any depreciation parameter (rate, start date, expected end date, residual value)
- **Then** the system should automatically recalculate all depreciation values
- **And** provide a comparison of before and after values
- **And** allow me to confirm or cancel the changes

### Notes
- The system should maintain historical depreciation records for audit purposes
- The recalculation should be performed in real-time for immediate feedback