# Disposal Integration User Stories

These user stories cover the integration of depreciation calculations with the asset disposal process, including displaying accumulated depreciation in the disposal screen and calculating financial impacts of disposal.

## US-DEP-DI-01: Display Accumulated Depreciation in Disposal Screen

**As a** Finance Analyst,  
**I want to** see the accumulated depreciation value in the asset disposal screen,  
**So that** I can accurately account for the financial impact of disposing the asset.

### Acceptance Criteria
- **Given** I am on the asset disposal screen
- **When** I select an asset for disposal
- **Then** the system should automatically display the Total Depreciation Till Date in the Accumulated Depreciation field
- **And** this value should be calculated up to the disposal date

### Notes
- The accumulated depreciation should be calculated in real-time based on the disposal date
- The value should be read-only and cannot be manually edited

## US-DEP-DI-02: Calculate Gain/Loss on Disposal

**As a** Finance Manager,  
**I want to** have the system automatically calculate the gain or loss on asset disposal,  
**So that** I can accurately record the financial impact of the disposal.

### Acceptance Criteria
- **Given** I am on the asset disposal screen
- **When** I enter the disposal proceeds amount
- **Then** the system should:
  - Calculate the Net Book Value at disposal date
  - Subtract the NBV from the disposal proceeds
  - Display the resulting gain (if positive) or loss (if negative)
  - Allow me to review and confirm the calculation

### Notes
- The gain/loss calculation should be clearly labeled and explained
- The system should handle zero-value disposals (scrapping)

## US-DEP-DI-03: Generate Disposal Financial Entries

**As a** Finance Manager,  
**I want to** have the system generate the necessary financial entries for asset disposal,  
**So that** I can ensure accurate accounting for the disposal transaction.

### Acceptance Criteria
- **Given** I have completed the asset disposal process
- **When** I confirm the disposal
- **Then** the system should:
  - Generate entries to remove the asset from the books
  - Generate entries to remove accumulated depreciation
  - Generate entries to record the disposal proceeds
  - Generate entries to record the gain or loss
  - Provide a summary of all generated entries

### Notes
- The entries should follow standard accounting principles
- The system should allow review before posting to the financial system

## US-DEP-DI-04: Handle Partial Asset Disposal

**As a** Finance Analyst,  
**I want to** process partial disposals of assets,  
**So that** I can accurately account for situations where only a portion of an asset is disposed.

### Acceptance Criteria
- **Given** I am on the asset disposal screen
- **When** I indicate that this is a partial disposal
- **Then** the system should:
  - Allow me to specify the percentage or value being disposed
  - Calculate the proportional NBV for the disposed portion
  - Calculate the proportional accumulated depreciation
  - Calculate gain/loss based on the partial values
  - Update the asset record to reflect the remaining portion

### Notes
- The system should maintain the depreciation schedule for the remaining portion
- The system should validate that the partial disposal amount does not exceed the total asset value

## US-DEP-DI-05: View Disposal Financial History

**As a** Finance Auditor,  
**I want to** view the complete financial history of disposed assets,  
**So that** I can audit disposal transactions and verify compliance with accounting policies.

### Acceptance Criteria
- **Given** I am reviewing disposed assets
- **When** I select a disposed asset
- **Then** the system should display:
  - Original asset cost
  - Accumulated depreciation at disposal
  - Net Book Value at disposal
  - Disposal proceeds
  - Gain or loss on disposal
  - All financial entries generated for the disposal
  - Date and user who processed the disposal

### Notes
- The history should be read-only
- The history should be exportable to CSV or PDF format