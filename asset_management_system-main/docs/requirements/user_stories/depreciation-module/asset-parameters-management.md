# Asset Parameters Management User Stories

These user stories cover the configuration and management of depreciation parameters for assets in the system.

## US-DEP-APM-01: Configure Depreciation Parameters

**As a** Finance Manager,  
**I want to** configure depreciation parameters for an asset,  
**So that** the system can accurately calculate depreciation over the asset's useful life.

### Acceptance Criteria
- **Given** I am on the asset details page
- **When** I navigate to the depreciation parameters section
- **Then** I should be able to set the following parameters:
  - Depreciation Rate (% per year for straight-line method)
  - Depreciation Start Date
  - Expected End Date (end of useful life)
  - Residual Value (salvage value at the end of useful life)
  - Accumulated Depreciation Opening Balance (for migrated assets)

### Notes
- The system should validate that the depreciation rate is between 0% and 100%
- The system should validate that the Expected End Date is after the Depreciation Start Date
- The system should validate that the Residual Value is less than the Asset Cost

## US-DEP-APM-02: Bulk Update Depreciation Parameters

**As a** Finance Manager,  
**I want to** update depreciation parameters for multiple assets of the same type at once,  
**So that** I can efficiently manage depreciation settings for similar assets.

### Acceptance Criteria
- **Given** I am on the asset list page
- **When** I select multiple assets of the same type
- **And** I choose to update depreciation parameters
- **Then** I should be able to set common depreciation parameters for all selected assets
- **And** I should be able to review the changes before confirming

### Notes
- The system should validate all parameters for each asset
- The system should provide a summary of changes before confirmation
- The system should allow me to exclude specific assets from the bulk update

## US-DEP-APM-03: View Depreciation Parameters History

**As a** Finance Auditor,  
**I want to** view the history of changes to depreciation parameters for an asset,  
**So that** I can audit changes and ensure compliance with financial policies.

### Acceptance Criteria
- **Given** I am on the asset details page
- **When** I navigate to the depreciation parameters history section
- **Then** I should see a chronological list of all changes to depreciation parameters
- **And** Each entry should show:
  - Date and time of change
  - User who made the change
  - Previous values
  - New values
  - Reason for change (if provided)

### Notes
- The history should be read-only
- The history should be exportable to CSV or PDF format

## US-DEP-APM-04: Import Depreciation Parameters

**As a** System Administrator,  
**I want to** import depreciation parameters for multiple assets from a CSV file,  
**So that** I can efficiently set up depreciation for newly acquired assets.

### Acceptance Criteria
- **Given** I am on the asset management page
- **When** I select the import depreciation parameters option
- **Then** I should be able to upload a CSV file with depreciation parameters
- **And** The system should validate the file format and data
- **And** The system should provide a summary of the import results
- **And** The system should allow me to review and confirm the changes

### Notes
- The system should provide a template CSV file for download
- The system should validate all parameters for each asset
- The system should handle errors gracefully and provide clear error messages