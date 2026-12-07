# Net Book Value Calculation

## Feature Details

### [F-DEP-19]: Net Book Value (NBV) Calculation

**Description:** Functionality to calculate the current net book value of assets based on depreciation.

**User Story:** As a finance manager, I want to calculate the net book value of assets at any point in time so that I can accurately report asset values on financial statements.

**Acceptance Criteria:**
- System calculates NBV as Asset Cost minus Total Depreciation Till Date
- System ensures NBV is never less than the Residual Value
- System recalculates NBV when depreciation parameters change
- System maintains history of NBV calculations
- System provides clear visibility of NBV in asset records and reports

**Dependencies:** F-DEP-17

**Priority:** H - Critical for financial reporting

### [F-DEP-20]: Residual Value Protection

**Description:** Functionality to ensure that net book value never falls below the residual value.

**User Story:** As an accountant, I want the system to enforce residual value protection so that assets are never depreciated below their expected salvage value.

**Acceptance Criteria:**
- System implements logic to compare calculated NBV with residual value
- System sets NBV equal to residual value if calculated NBV would be lower
- System stops further depreciation once residual value is reached
- System provides clear indication when an asset has reached residual value
- System maintains audit trail of residual value protection events

**Dependencies:** F-DEP-19

**Priority:** H - Essential for accurate depreciation calculations

### [F-DEP-21]: Point-in-Time Asset Valuation

**Description:** Functionality to determine asset value at any specific date.

**User Story:** As a financial analyst, I want to determine asset values at any specific date so that I can generate accurate historical financial reports.

**Acceptance Criteria:**
- System calculates asset values for any specified date
- System applies appropriate depreciation up to the specified date
- System handles dates in the past, present, and future
- System maintains consistency in calculations regardless of the specified date
- System provides clear documentation of the valuation methodology

**Dependencies:** F-DEP-19

**Priority:** M - Important for financial analysis but dependent on core NBV calculation

### [F-DEP-22]: Asset Value Reporting

**Description:** Functionality to generate reports showing asset values and depreciation status.

**User Story:** As a finance manager, I want to generate reports showing asset values and depreciation status so that I can monitor the financial position of our asset portfolio.

**Acceptance Criteria:**
- System generates reports showing current NBV for all assets
- System provides filtering and grouping options for asset value reports
- System includes key metrics in reports (original cost, accumulated depreciation, NBV, remaining useful life)
- System allows customization of report formats
- System supports export of reports to various formats (PDF, Excel, CSV)

**Dependencies:** F-DEP-19, F-DEP-09

**Priority:** M - Important for financial reporting but dependent on core calculation features