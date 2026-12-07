# Depreciation Calculation Engine

## Feature Details

### [F-DEP-14]: Depreciable Amount Calculation

**Description:** Functionality to calculate the depreciable amount for assets.

**User Story:** As an accountant, I want the system to accurately calculate the depreciable amount for assets so that depreciation is applied to the correct value.

**Acceptance Criteria:**
- System calculates depreciable amount as Asset Cost minus Residual Value
- System handles zero or null residual values appropriately
- System recalculates depreciable amount when asset cost or residual value changes
- System maintains history of depreciable amount calculations
- System provides clear visibility of the depreciable amount in the UI

**Dependencies:** F-DEP-10, F-DEP-13

**Priority:** H - Critical component of depreciation calculation

### [F-DEP-15]: Annual Depreciation Calculation

**Description:** Functionality to calculate annual depreciation amounts for assets.

**User Story:** As a finance manager, I want the system to calculate annual depreciation amounts so that I can plan for yearly financial impacts.

**Acceptance Criteria:**
- System calculates annual depreciation as Depreciable Amount multiplied by Depreciation Rate
- System supports different depreciation methods for annual calculations
- System handles partial years appropriately
- System maintains history of annual depreciation calculations
- System provides clear visibility of annual depreciation amounts in reports

**Dependencies:** F-DEP-14

**Priority:** H - Critical component of depreciation calculation

### [F-DEP-16]: Daily Depreciation Rate Calculation

**Description:** Functionality to calculate daily depreciation rates for precise period calculations.

**User Story:** As an accountant, I want the system to calculate daily depreciation rates so that I can accurately determine depreciation for specific periods.

**Acceptance Criteria:**
- System calculates daily depreciation as Annual Depreciation divided by 365
- System handles leap years appropriately
- System maintains precision in calculations to avoid rounding errors
- System allows configuration of the daily calculation basis (365/366/360 days)
- System provides clear documentation of the daily rate calculation methodology

**Dependencies:** F-DEP-15

**Priority:** H - Essential for accurate period-based depreciation

### [F-DEP-17]: Period-Based Depreciation Calculation

**Description:** Functionality to calculate depreciation for specific date ranges.

**User Story:** As a financial analyst, I want to calculate depreciation for specific date ranges so that I can generate accurate financial reports for any period.

**Acceptance Criteria:**
- System calculates depreciation for any specified date range
- System determines elapsed days between start date and report date
- System ensures elapsed days do not exceed the asset's useful life
- System applies daily depreciation rate to the elapsed days
- System adds the calculated amount to any opening accumulated depreciation
- System maintains history of period-based calculations

**Dependencies:** F-DEP-16

**Priority:** H - Essential for financial reporting

### [F-DEP-18]: Depreciation Schedule Generation

**Description:** Functionality to generate complete depreciation schedules for assets.

**User Story:** As a finance manager, I want to generate complete depreciation schedules for assets so that I can view the projected depreciation over the asset's entire useful life.

**Acceptance Criteria:**
- System generates depreciation schedules showing depreciation for each period over the asset's useful life
- System includes key information in schedules (period, depreciation amount, accumulated depreciation, net book value)
- System allows configuration of schedule periods (monthly, quarterly, yearly)
- System regenerates schedules when depreciation parameters change
- System provides export capabilities for schedules
- System maintains history of generated schedules

**Dependencies:** F-DEP-14, F-DEP-15, F-DEP-16, F-DEP-17

**Priority:** M - Important for financial planning but dependent on core calculation features