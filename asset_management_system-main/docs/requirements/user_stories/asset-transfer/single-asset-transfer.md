# Single Asset Transfer User Stories

This document contains user stories for the Single Asset Transfer features in the Asset Management System.

## [F-ATR-04]: Asset Search and Selection

### User Story 1: Search for Assets by Code
**As a** user initiating an asset transfer,  
**I want to** search for assets by their unique code,  
**So that** I can quickly find specific assets to transfer.

**Acceptance Criteria:**
- Given I am on the asset transfer screen
- When I enter an asset code in the search field
- Then the system should display matching assets as I type
- And the search should find exact and partial matches
- And the results should only include assets I have permission to transfer
- And selecting an asset should populate the transfer form with its details

### User Story 2: Search for Assets by Name
**As a** user initiating an asset transfer,  
**I want to** search for assets by their name,  
**So that** I can find assets when I don't know their codes.

**Acceptance Criteria:**
- Given I am on the asset transfer screen
- When I enter an asset name in the search field
- Then the system should display matching assets as I type
- And the search should find exact and partial matches
- And the results should only include assets I have permission to transfer
- And selecting an asset should populate the transfer form with its details

### User Story 3: View Asset Details
**As a** user initiating an asset transfer,  
**I want to** see detailed information about the selected asset,  
**So that** I can verify I'm transferring the correct asset.

**Acceptance Criteria:**
- Given I have selected an asset for transfer
- When the asset is selected
- Then the system should automatically display the asset's details including:
  - Asset category
  - Current location
  - Current department
  - Current custodian
  - Asset status
- And the system should validate that the asset is eligible for transfer
- And if the asset cannot be transferred, the system should display a clear reason

## [F-ATR-05]: Transfer Form Management

### User Story 1: Complete Transfer Form
**As a** user initiating an asset transfer,  
**I want to** complete a comprehensive transfer form,  
**So that** I can provide all necessary information for the transfer.

**Acceptance Criteria:**
- Given I have selected an asset to transfer
- When I access the transfer form
- Then the system should display a form with all required fields
- And mandatory fields should be clearly marked
- And the form should include fields for:
  - Reason for Transfer (dropdown)
  - Destination Location (selector)
  - Target Custodian (user list)
  - Target Department (department list)
  - Comments (optional text area)
- And the system should validate all mandatory fields before submission
- And the system should provide clear error messages for invalid or missing data

### User Story 2: Select Transfer Reason
**As a** user initiating an asset transfer,  
**I want to** select from predefined transfer reasons,  
**So that** transfers are categorized consistently.

**Acceptance Criteria:**
- Given I am completing a transfer form
- When I click on the "Reason for Transfer" field
- Then I should see a dropdown with predefined transfer reasons
- And the reasons should include common options like:
  - Employee Relocation
  - Department Reorganization
  - Maintenance/Repair
  - Project Allocation
  - Return to Storage
- And I should be required to select a reason before submission
- And the selected reason should be recorded with the transfer

### User Story 3: Select Destination Location
**As a** user initiating an asset transfer,  
**I want to** select the destination location from a hierarchical structure,  
**So that** I can specify exactly where the asset will be transferred to.

**Acceptance Criteria:**
- Given I am completing a transfer form
- When I click on the "Destination" field
- Then I should see a location selector showing the location hierarchy
- And I should be able to navigate through the hierarchy to select the specific destination
- And I should only see locations I have access to
- And the system should validate that the selected location is valid for asset transfers
- And the selected location should be recorded with the transfer

## [F-ATR-06]: Transfer History Tracking

### User Story 1: View Asset Transfer History
**As an** asset manager,  
**I want to** view the complete transfer history of an asset,  
**So that** I can track its movement over time.

**Acceptance Criteria:**
- Given I am viewing an asset's details
- When I access the transfer history section
- Then I should see a chronological list of all transfers for that asset
- And each entry should include:
  - Transfer date and time
  - Reason for transfer
  - Source location
  - Destination location
  - Source custodian
  - Target custodian
  - Source department
  - Target department
  - User who initiated the transfer
- And the history should be read-only and cannot be modified
- And I should be able to sort and filter the history

### User Story 2: Export Transfer History
**As an** asset manager,  
**I want to** export an asset's transfer history,  
**So that** I can include it in reports or audits.

**Acceptance Criteria:**
- Given I am viewing an asset's transfer history
- When I click the export button
- Then I should be able to download the history in common formats (CSV, Excel)
- And the export should include all transfer details
- And the export should maintain the same sorting and filtering applied in the view
- And the export should include a timestamp of when it was generated

## [F-ATR-07]: Transfer Cost Recording

### User Story 1: Record Transfer Costs
**As a** financial manager,  
**I want to** record costs associated with asset transfers,  
**So that** I can track financial implications of asset movements.

**Acceptance Criteria:**
- Given I am completing a transfer form
- When I enter the "Cost of Transfer" field
- Then I should be able to input a numeric value
- And the system should validate that the value is a valid number
- And the system should support different currency formats based on organization settings
- And the cost field should be optional
- And the entered cost should be recorded with the transfer

### User Story 2: View Transfer Cost Reports
**As a** financial manager,  
**I want to** view reports of transfer costs,  
**So that** I can analyze transfer-related expenses.

**Acceptance Criteria:**
- Given I have access to financial reporting
- When I access the transfer cost report
- Then I should see a summary of costs for all transfers in a selected period
- And I should be able to filter by:
  - Date range
  - Location
  - Department
  - Reason for transfer
- And I should be able to group costs by these same criteria
- And I should see totals and subtotals for the filtered/grouped data
- And I should be able to export the report in common formats

## [F-ATR-08]: Transfer Documentation

### User Story 1: Upload Transfer Documents
**As a** user initiating an asset transfer,  
**I want to** upload supporting documents with the transfer request,  
**So that** I can provide evidence or authorization for the transfer.

**Acceptance Criteria:**
- Given I am completing a transfer form
- When I access the document upload section
- Then I should be able to upload one or more files
- And the system should support common file formats (PDF, DOC, JPG, etc.)
- And the system should validate file types and sizes
- And I should see a progress indicator during uploads
- And I should be able to add descriptions for each uploaded file
- And the uploaded documents should be saved with the transfer record

### User Story 2: View Transfer Documents
**As a** user reviewing a transfer,  
**I want to** view documents attached to a transfer,  
**So that** I can verify supporting information.

**Acceptance Criteria:**
- Given I am viewing a transfer record
- When I access the documents section
- Then I should see a list of all attached documents
- And each document should show:
  - File name
  - File type
  - Upload date
  - Uploaded by
  - Description (if provided)
- And I should be able to download any document I have permission to access
- And document access should respect user permissions
- And I should be able to preview supported document types directly in the browser