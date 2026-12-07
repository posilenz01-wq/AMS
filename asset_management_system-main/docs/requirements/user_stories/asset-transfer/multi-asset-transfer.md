# Multi-Asset Transfer User Stories

This document contains user stories for the Multi-Asset Transfer features in the Asset Management System.

## [F-ATR-09]: Multiple Asset Selection

### User Story 1: Select Multiple Assets
**As a** user initiating a bulk transfer,  
**I want to** select multiple assets from the asset listing page,  
**So that** I can transfer them together in a single operation.

**Acceptance Criteria:**
- Given I am on the asset listing page
- When I view the list of assets
- Then I should see checkboxes next to each asset
- And I should be able to select multiple assets by checking their boxes
- And I should only be able to select assets I have permission to transfer
- And the system should prevent selection of assets that are not eligible for transfer
- And I should see a count of how many assets I have selected

### User Story 2: Maintain Selection State
**As a** user selecting multiple assets,  
**I want to** maintain my selection while navigating between pages,  
**So that** I don't lose my work when browsing through large asset lists.

**Acceptance Criteria:**
- Given I have selected multiple assets across different pages
- When I navigate between pages of the asset listing
- Then my selections should be maintained
- And I should see a persistent indicator showing how many assets are selected
- And I should be able to view all selected assets in a summary view
- And I should be able to deselect individual assets from the summary view
- And the system should maintain the selection state until I complete or cancel the operation

### User Story 3: Filter Assets for Selection
**As a** user initiating a bulk transfer,  
**I want to** filter the asset list before making selections,  
**So that** I can efficiently find and select related assets.

**Acceptance Criteria:**
- Given I am on the asset listing page
- When I use the filtering options
- Then the list should update to show only assets matching my filters
- And I should be able to filter by:
  - Asset category
  - Current location
  - Current department
  - Asset status
  - Custom attributes
- And I should be able to select all filtered assets with a "Select All" option
- And the system should only select eligible assets even when using "Select All"
- And my filters should be maintained while navigating between pages

## [F-ATR-10]: Bulk Transfer Processing

### User Story 1: Apply Common Transfer Parameters
**As a** department manager,  
**I want to** apply the same transfer parameters to multiple assets,  
**So that** I can efficiently process bulk transfers during team relocations.

**Acceptance Criteria:**
- Given I have selected multiple assets for transfer
- When I initiate the bulk transfer process
- Then I should see a form with common transfer parameters
- And the form should include fields for:
  - Reason for Transfer (dropdown)
  - Destination Location (selector)
  - Target Custodian (user list)
  - Target Department (department list)
  - Comments (optional text area)
- And the system should apply these parameters to all selected assets
- And the system should validate all mandatory fields before submission
- And the system should provide clear error messages for invalid or missing data

### User Story 2: Review Bulk Transfer Summary
**As a** user initiating a bulk transfer,  
**I want to** review a summary of all assets being transferred,  
**So that** I can verify the transfer details before submission.

**Acceptance Criteria:**
- Given I have entered common transfer parameters for multiple assets
- When I proceed to the review step
- Then I should see a summary list of all assets being transferred
- And the summary should show:
  - Asset code
  - Asset name
  - Current location
  - Destination location
  - Current custodian
  - Target custodian
  - Current department
  - Target department
- And I should be able to remove individual assets from the bulk transfer
- And I should be able to modify the common parameters if needed
- And I should be required to confirm the transfer before final submission

### User Story 3: Process Bulk Transfer
**As a** system,  
**I want to** process multiple asset transfers as individual records,  
**So that** each transfer maintains its integrity and traceability.

**Acceptance Criteria:**
- Given a user has confirmed a bulk transfer
- When the system processes the request
- Then it should create individual transfer records for each asset
- And each transfer should include all the common parameters
- And each transfer should be processed through the appropriate workflow
- And if some transfers fail, the system should continue with the others
- And the system should provide a summary of successful and failed transfers
- And for failed transfers, the system should provide clear error messages
- And the system should maintain data integrity if the process is interrupted

### User Story 4: Upload Documents for Bulk Transfer
**As a** user initiating a bulk transfer,  
**I want to** upload documents that apply to all selected assets,  
**So that** I can provide supporting documentation efficiently.

**Acceptance Criteria:**
- Given I am completing a bulk transfer form
- When I access the document upload section
- Then I should be able to upload one or more files
- And the system should support common file formats (PDF, DOC, JPG, etc.)
- And the system should validate file types and sizes
- And I should see a progress indicator during uploads
- And I should be able to add descriptions for each uploaded file
- And the uploaded documents should be associated with all transfers in the bulk operation
- And each individual transfer record should reference these documents