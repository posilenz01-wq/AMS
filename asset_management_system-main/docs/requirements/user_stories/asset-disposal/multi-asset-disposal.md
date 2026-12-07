# Multi-Asset Disposal User Stories

This document contains user stories for the Multi-Asset Disposal features in the Asset Management System.

## [F-ADP-12]: Multiple Asset Selection

### User Story 1: Select Multiple Assets
**As a** user with disposal permissions,  
**I want to** select multiple assets from the asset listing,  
**So that** I can dispose of them in a single operation.

**Acceptance Criteria:**
- Given I am on the asset listing page
- When I view the list of assets
- Then I should see checkboxes or a similar selection mechanism for each asset
- And I should be able to select any number of assets from the displayed list
- And selected assets should be clearly highlighted in the interface
- And already disposed assets should not be selectable

### User Story 2: Manage Asset Selection
**As a** user selecting multiple assets for disposal,  
**I want to** easily select, deselect, and view my selections,  
**So that** I can efficiently prepare a bulk disposal.

**Acceptance Criteria:**
- Given I am selecting assets for disposal
- When I interact with the selection controls
- Then I should be able to select/deselect all displayed assets with a single action
- And my selections should persist when navigating between pages of results
- And I should see a count of currently selected assets
- And I should be able to review which assets are currently selected
- And I should be able to deselect individual assets if needed

## [F-ADP-13]: Bulk Disposal Dialog

### User Story 1: Review Selected Assets
**As a** user initiating a bulk disposal,  
**I want to** view all selected assets in a comprehensive dialog,  
**So that** I can verify the assets being disposed.

**Acceptance Criteria:**
- Given I have selected multiple assets for disposal
- When I initiate the bulk disposal process
- Then I should see a dialog listing all selected assets
- And each asset should be displayed with key identifying information
- And the list should be organized in a clear, readable format
- And I should see the total number of assets selected
- And I should be able to review the complete list even if it's long

### User Story 2: Modify Asset Selection
**As a** user reviewing a bulk disposal,  
**I want to** remove individual assets from the selection if needed,  
**So that** I can correct my selection before proceeding.

**Acceptance Criteria:**
- Given I am viewing the bulk disposal dialog
- When I review the selected assets
- Then I should be able to remove individual assets from the selection
- And the system should update the display immediately after removal
- And the total count of selected assets should update accordingly
- And I should receive clear feedback about the removal action
- And the system should warn me if removing assets would impact the disposal process

## [F-ADP-14]: Common Disposal Parameters

### User Story 1: Specify Shared Parameters
**As a** user processing a bulk disposal,  
**I want to** specify common disposal details for all selected assets,  
**So that** I don't need to enter the same information repeatedly.

**Acceptance Criteria:**
- Given I am completing a bulk disposal form
- When I need to specify disposal parameters
- Then I should see fields for reason, disposal date, and comments that apply to all assets
- And these common parameters should be clearly distinguished from individual parameters
- And the selected values should be applied to all assets in the batch
- And the interface should clearly indicate which fields apply to all assets

### User Story 2: Validate Common Parameters
**As a** system processing a bulk disposal,  
**I want to** validate that common parameters are appropriate for all selected assets,  
**So that** data integrity is maintained.

**Acceptance Criteria:**
- Given common parameters have been specified for a bulk disposal
- When the system processes the disposal
- Then it should verify the parameters are valid for all selected assets
- And if any parameters are incompatible with specific assets, the system should alert the user
- And the system should suggest appropriate corrections if issues are found
- And validation should occur before the disposal is submitted for approval

## [F-ADP-15]: Individual Financial Recording

### User Story 1: Enter Individual Financial Data
**As a** user processing a bulk disposal,  
**I want to** enter specific financial information for each asset,  
**So that** I can accurately record the financial impact of each disposal.

**Acceptance Criteria:**
- Given I am completing a bulk disposal form
- When I need to specify financial information
- Then I should see individual financial fields for each selected asset
- And I should be able to enter a specific sold value for each asset
- And the system should display purchase value and accumulated depreciation for reference
- And the system should calculate the price difference for each asset based on entered values

### User Story 2: Efficiently Manage Financial Data
**As a** user entering financial data for multiple assets,  
**I want to** have efficient data entry mechanisms,  
**So that** I can complete the process quickly and accurately.

**Acceptance Criteria:**
- Given I am entering financial data for multiple assets
- When I interact with the financial fields
- Then I should be able to navigate efficiently between fields
- And I should have the option to apply the same sold value to all assets if appropriate
- And the system should provide validation feedback as I enter values
- And I should see financial totals for the entire batch calculated and displayed
- And the interface should support keyboard shortcuts for efficient data entry

## [F-ADP-16]: Bulk Documentation Upload

### User Story 1: Upload Shared Documents
**As a** user processing a bulk disposal,  
**I want to** upload documents that apply to all selected assets,  
**So that** I can provide supporting evidence for the entire disposal.

**Acceptance Criteria:**
- Given I am completing a bulk disposal form
- When I need to attach supporting documents
- Then I should see an interface for uploading files
- And I should be able to upload multiple documents
- And the system should accept common file formats (PDF, DOC, JPG, etc.)
- And uploaded documents should be linked to all assets in the bulk disposal
- And the system should clearly indicate that uploads apply to all selected assets

### User Story 2: Manage Bulk Documentation
**As a** user processing a bulk disposal,  
**I want to** review and manage uploaded documents,  
**So that** I can ensure the correct files are attached before submission.

**Acceptance Criteria:**
- Given I have uploaded documents to a bulk disposal
- When I review the uploaded files
- Then I should see a list of all uploaded documents with file names
- And I should be able to delete documents if needed before submission
- And I should see clear indications of file size limits and supported formats
- And the system should validate that uploads are complete and not corrupted
- And the interface should clearly show which assets the documents apply to

## [F-ADP-17]: Individual Disposal Records

### User Story 1: Generate Separate Records
**As a** system processing a bulk disposal,  
**I want to** create individual disposal records for each asset,  
**So that** asset histories remain complete and accurate.

**Acceptance Criteria:**
- Given a bulk disposal has been approved
- When the system processes the disposal
- Then it should create a separate disposal record for each asset
- And each record should contain both common and individual parameters
- And each record should be properly linked to the asset's history
- And the system should handle large numbers of records efficiently
- And each asset's status should be updated appropriately

### User Story 2: Maintain Bulk Relationship
**As a** user reviewing disposal history,  
**I want to** see which disposals were part of the same bulk operation,  
**So that** I can understand the complete context of disposal decisions.

**Acceptance Criteria:**
- Given multiple assets were disposed of in a bulk operation
- When I view disposal records
- Then I should see an indication that the disposal was part of a bulk operation
- And I should be able to identify which other assets were included in the same operation
- And I should be able to view the common parameters that were applied to all assets
- And the relationship between individual disposal records should be maintained for reporting