# Asset Disposal Management - User Stories

## Asset Disposal Framework

### US-ADM-01: Access Asset Disposal Module
**As a** user with Asset Disposal rights,  
**I want to** access a dedicated disposal screen,  
**So that** I can initiate the disposal process for assets.

**Acceptance Criteria:**
- Given I am logged in with Asset Disposal rights
- When I navigate to the Asset Management menu
- Then I should see an "Asset Disposal" option
- When I select the Asset Disposal option
- Then I should be directed to the Asset Disposal screen
- And I should only see assets for which I have access

### US-ADM-02: Configure Disposal Parameters
**As a** system administrator,  
**I want to** configure disposal parameters and settings,  
**So that** proper governance and authorization are maintained.

**Acceptance Criteria:**
- Given I am logged in as a system administrator
- When I navigate to the disposal configuration section
- Then I should be able to define disposal parameters
- And I should be able to set approval thresholds based on asset value
- And I should be able to configure notification settings
- When I save the configuration
- Then the parameters should be applied to future disposal requests

### US-ADM-03: Track Financial Aspects of Disposal
**As a** finance officer,  
**I want to** track the financial aspects of disposed assets,  
**So that** I can reconcile accounts properly and calculate financial impact.

**Acceptance Criteria:**
- Given I am logged in as a finance officer
- When I view a disposed asset
- Then I should see its purchase value
- And I should see its accumulated depreciation
- And I should see its sold value
- And I should see the calculated price difference
- And I should be able to generate financial reports on disposed assets
- And I should be able to export financial data for accounting purposes

### US-ADM-04: Maintain Historical Disposal Records
**As an** auditor,  
**I want to** access disposal records,  
**So that** I can verify compliance with disposal policies.

**Acceptance Criteria:**
- Given I am logged in as an auditor
- When I navigate to the disposed assets section
- Then I should see a complete list of disposed assets
- And I should be able to filter by disposal date, reason, and method
- And I should be able to view all details of each disposal
- And I should be able to access supporting documentation
- And I should be able to see the approval history
- And I should be able to export disposal records for audit purposes

## Single Asset Disposal Process

### US-ADM-05: Search and Select Asset for Disposal
**As an** asset manager,  
**I want to** search for and select a specific asset for disposal,  
**So that** I can initiate its retirement process.

**Acceptance Criteria:**
- Given I am logged in as an asset manager
- When I navigate to the Asset Disposal screen
- Then I should be able to search for assets by various criteria
- And I should be able to view search results with key asset information
- And I should be able to select a specific asset for disposal
- When I select an asset
- Then I should see its complete details before proceeding with disposal

### US-ADM-06: Record Disposal Financial Information
**As a** finance officer,  
**I want to** record the sold value of a disposed asset,  
**So that** I can calculate profit/loss and update financial records.

**Acceptance Criteria:**
- Given I am logged in as a finance officer
- When I process an asset disposal
- Then I should be able to enter the sold value
- And I should see the purchase value automatically populated
- And I should see the accumulated depreciation automatically populated
- And I should see the price difference automatically calculated
- When I save the information
- Then the financial records should be updated accordingly

### US-ADM-07: Specify Disposal Reason
**As an** asset manager,  
**I want to** specify the reason for disposal from a standardized list,  
**So that** disposal trends can be analyzed.

**Acceptance Criteria:**
- Given I am logged in as an asset manager
- When I process an asset disposal
- Then I should be presented with a standardized list of disposal reasons
- And I should be able to select the appropriate reason
- And I should be able to add comments for additional context
- When I save the disposal record
- Then the reason should be recorded with the disposal

### US-ADM-08: Upload Disposal Documentation
**As an** asset manager,  
**I want to** upload supporting documentation for disposal,  
**So that** I can maintain proper records for compliance and audit purposes.

**Acceptance Criteria:**
- Given I am logged in as an asset manager
- When I process an asset disposal
- Then I should be able to upload multiple supporting documents
- And I should be able to add descriptions for each document
- And I should be able to see a list of uploaded documents
- And I should be able to remove documents if needed
- When I complete the disposal
- Then the documents should be permanently associated with the disposal record

## Multi-Asset Disposal Process

### US-ADM-09: Select Multiple Assets for Disposal
**As an** asset manager,  
**I want to** select multiple assets for disposal,  
**So that** I can process them as a batch.

**Acceptance Criteria:**
- Given I am logged in as an asset manager
- When I navigate to the Asset Disposal screen
- Then I should be able to search for assets by various criteria
- And I should be able to select multiple assets from the search results
- And I should be able to see a count of selected assets
- And I should be able to review the list of selected assets
- When I proceed with the batch disposal
- Then all selected assets should be included in the disposal process

### US-ADM-10: View Consolidated Batch Disposal Screen
**As an** asset manager,  
**I want to** view all selected assets in a consolidated screen,  
**So that** I can review them before disposal.

**Acceptance Criteria:**
- Given I am logged in as an asset manager
- When I have selected multiple assets for disposal
- Then I should see a consolidated view of all selected assets
- And I should see key information for each asset
- And I should be able to remove assets from the selection if needed
- And I should be able to sort and filter the list
- When I proceed with the disposal
- Then I should be able to process all assets in the batch

### US-ADM-11: Enter Individual Financial Information for Batch Assets
**As a** finance officer,  
**I want to** enter financial disposal information for each asset in a batch,  
**So that** I can accurately record their financial impact.

**Acceptance Criteria:**
- Given I am logged in as a finance officer
- When I process a batch disposal
- Then I should see a list of all assets in the batch
- And I should be able to enter sold values for each asset individually
- And I should see purchase values and depreciation automatically populated
- And I should see price differences automatically calculated
- And I should be able to save partial information and continue later
- When I save the information
- Then the financial records should be updated for each asset

### US-ADM-12: Apply Common Disposal Parameters
**As an** asset manager,  
**I want to** apply common disposal reasons to multiple assets,  
**So that** I can efficiently process similar disposals.

**Acceptance Criteria:**
- Given I am logged in as an asset manager
- When I process a batch disposal
- Then I should be able to select a common disposal reason for all assets
- And I should be able to enter common comments
- And I should be able to set a common disposal date
- And I should still be able to override individual values if needed
- When I apply the common parameters
- Then they should be applied to all assets in the batch

## Disposed Assets Tracking and Reporting

### US-ADM-17: Access Disposed Assets Screen
**As an** asset manager,  
**I want to** access a dedicated screen for viewing disposed assets,  
**So that** I can review disposal history.

**Acceptance Criteria:**
- Given I am logged in as an asset manager
- When I navigate to the Asset Management section
- Then I should see a "Disposed Assets" option
- When I select this option
- Then I should see a list of all disposed assets
- And I should be able to filter and search the list
- And I should be able to view detailed information for each disposed asset
- And I should be able to see when and why each asset was disposed

### US-ADM-18: View Financial Details of Disposed Assets
**As a** finance officer,  
**I want to** see complete financial details of disposed assets,  
**So that** I can prepare financial reports.

**Acceptance Criteria:**
- Given I am logged in as a finance officer
- When I view the disposed assets screen
- Then I should see financial information for each asset
- And I should see purchase values, depreciation, and sold values
- And I should see calculated price differences
- And I should be able to filter by financial criteria
- And I should be able to generate financial summaries
- And I should be able to export financial data for reporting

### US-ADM-19: Generate Disposed Assets Reports
**As an** asset manager,  
**I want to** generate reports of disposed assets,  
**So that** I can analyze disposal patterns.

**Acceptance Criteria:**
- Given I am logged in as an asset manager
- When I navigate to the reporting section
- Then I should be able to generate disposed assets reports
- And I should be able to filter by date range, asset type, and disposal reason
- And I should be able to group by various criteria
- And I should be able to view disposal trends over time
- And I should be able to export reports in various formats
- And I should be able to save report configurations for future use

### US-ADM-20: Verify Disposal Documentation
**As a** compliance officer,  
**I want to** verify that disposed assets have proper documentation,  
**So that** I can ensure regulatory compliance.

**Acceptance Criteria:**
- Given I am logged in as a compliance officer
- When I review disposed assets
- Then I should be able to see all associated documentation
- And I should be able to verify that required documents are present
- And I should be able to flag assets with incomplete documentation
- And I should be able to request additional documentation if needed
- And I should be able to mark assets as compliant or non-compliant
- When I complete the verification
- Then the compliance status should be updated in the system

## Disposal Reason Management

### US-ADM-21: Manage Disposal Reasons
**As a** system administrator,  
**I want to** manage a standardized list of disposal reasons,  
**So that** disposals are consistently categorized for analysis.

**Acceptance Criteria:**
- Given I am logged in as a system administrator
- When I navigate to the system configuration section
- Then I should be able to access the disposal reasons management screen
- And I should be able to view all existing disposal reasons
- And I should be able to add new disposal reasons
- And I should be able to edit existing reasons
- And I should be able to deactivate reasons without deleting them
- When I save changes
- Then the updated list should be available in the disposal process

### US-ADM-22: Analyze Disposal Reason Trends
**As a** senior manager,  
**I want to** analyze trends in disposal reasons,  
**So that** I can identify patterns and make informed decisions about asset management.

**Acceptance Criteria:**
- Given I am logged in as a senior manager
- When I access the disposal analytics dashboard
- Then I should see a breakdown of disposals by reason
- And I should see trends over time for each reason
- And I should be able to filter by asset type, department, and time period
- And I should be able to compare reasons across different asset categories
- And I should be able to identify the most common disposal reasons
- And I should be able to export the analysis for reporting

## Disposal Documentation Management

### US-ADM-23: Upload Supporting Documentation
**As an** asset manager,  
**I want to** attach supporting documentation to disposal records,  
**So that** I can maintain complete and verifiable disposal information.

**Acceptance Criteria:**
- Given I am logged in as an asset manager
- When I process an asset disposal
- Then I should be able to upload multiple documents
- And I should be able to select document types from a predefined list
- And I should be able to add descriptions for each document
- And I should be able to preview uploaded documents
- And I should be able to replace or remove documents before submission
- When the disposal is completed
- Then all documents should be permanently associated with the disposal record

### US-ADM-24: Access Disposal Documentation
**As an** authorized user,  
**I want to** access documentation for disposed assets,  
**So that** I can review information for audit, compliance, or reference purposes.

**Acceptance Criteria:**
- Given I am logged in as an authorized user
- When I view a disposed asset record
- Then I should see a list of all associated documents
- And I should be able to view document details
- And I should be able to download documents
- And I should be able to see who uploaded each document and when
- And I should be able to search for documents by type or description
- And document access should be restricted based on my permissions