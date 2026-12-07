# Asset Lifecycle Management - User Stories

## Asset Acquisition

### US-ALM-01: Create New Asset Record
**As an** Asset Manager,  
**I want to** create a new asset record in the system,  
**So that** I can track the asset throughout its lifecycle from the moment of acquisition.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I navigate to the asset acquisition form
- Then I should be able to enter all asset identification details (name, description, type)
- And I should be able to enter procurement information (purchase date, cost, vendor)
- And I should be able to enter technical specifications (manufacturer, model, serial number)
- And I should be able to upload purchase documents
- When I submit the form
- Then a new asset should be created with "New" status
- And I should receive a confirmation message

### US-ALM-02: Bulk Asset Creation
**As an** Asset Manager,  
**I want to** create multiple asset records at once,  
**So that** I can efficiently process bulk acquisitions.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I navigate to the bulk asset creation page
- Then I should be able to upload a CSV file with multiple asset details
- Or I should be able to enter multiple asset records in a grid interface
- When I submit the form
- Then all valid assets should be created in the system
- And I should receive a summary of created assets
- And any errors should be clearly highlighted with reasons

### US-ALM-03: Assign RFID Tags
**As an** Asset Manager,  
**I want to** assign RFID tags to assets during the intake process,  
**So that** assets can be tracked electronically throughout their lifecycle.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I am processing a new asset
- Then I should be able to assign an RFID tag to the asset
- And I should be able to verify the RFID tag is working
- When I complete the assignment
- Then the asset record should be updated with the RFID tag information
- And the system should recognize the tag in future scans

### US-ALM-04: Asset Acquisition Approval
**As an** Department Head,  
**I want to** review and approve asset acquisitions above a certain value,  
**So that** I can ensure compliance with budget constraints and procurement policies.

**Acceptance Criteria:**
- Given I am logged in as a Department Head
- When an asset acquisition above the threshold value is submitted
- Then I should receive a notification for approval
- And I should be able to view all details of the acquisition
- And I should be able to approve or reject with comments
- When I approve the acquisition
- Then the asset should proceed to the next stage in the workflow
- When I reject the acquisition
- Then the submitter should be notified with my comments

## Asset Deployment

### US-ALM-05: Deploy Asset to Location
**As an** Asset Manager,  
**I want to** deploy an asset to a specific location,  
**So that** the asset can be utilized and its location can be tracked.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I select an asset with "New" status
- Then I should be able to initiate the deployment process
- And I should be able to select a destination location
- And I should be able to enter deployment notes
- When I complete the deployment
- Then the asset status should change to "Deployed"
- And the asset's location should be updated
- And a lifecycle event should be recorded

### US-ALM-06: Assign Asset to Custodian
**As an** Asset Manager,  
**I want to** assign an asset to a specific custodian,  
**So that** responsibility for the asset is clearly documented.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I select a deployed asset
- Then I should be able to assign it to a custodian
- And I should be able to capture the custodian's signature electronically
- And I should be able to specify the assignment date
- When I complete the assignment
- Then the asset record should be updated with custodian information
- And the custodian should receive a notification
- And a lifecycle event should be recorded

### US-ALM-07: Complete Deployment Checklist
**As an** Asset Manager,  
**I want to** complete a deployment checklist,  
**So that** I can ensure all deployment procedures are followed consistently.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I am deploying an asset
- Then I should be presented with a deployment checklist
- And I should be able to mark each item as completed
- And I should be able to add notes to any checklist item
- When all mandatory items are checked
- Then I should be able to complete the deployment
- And the checklist should be saved with the deployment record

## Asset Utilization

### US-ALM-08: View Asset Details
**As an** Asset User,  
**I want to** view detailed information about an asset,  
**So that** I can understand its specifications and current status.

**Acceptance Criteria:**
- Given I am logged in as an Asset User
- When I scan an asset's RFID tag or search for the asset
- Then I should see the asset's complete details
- And I should see its current status and location
- And I should see its custodian information
- And I should see its maintenance history
- And I should see its technical specifications

### US-ALM-09: Transfer Asset
**As an** Asset Manager,  
**I want to** transfer an asset to a new location or custodian,  
**So that** the asset's current location and responsibility are accurately tracked.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I select an asset to transfer
- Then I should be able to specify the new location
- And I should be able to specify the new custodian
- And I should be able to enter the reason for transfer
- When I complete the transfer
- Then the asset record should be updated with new location/custodian
- And both the previous and new custodians should be notified
- And a lifecycle event should be recorded

### US-ALM-10: View Asset Utilization Metrics
**As a** Department Manager,  
**I want to** view utilization metrics for assets in my department,  
**So that** I can identify underutilized assets and optimize resource allocation.

**Acceptance Criteria:**
- Given I am logged in as a Department Manager
- When I navigate to the asset utilization dashboard
- Then I should see utilization metrics for all assets in my department
- And I should be able to filter by asset type, location, and time period
- And I should see utilization trends over time
- And I should be able to identify assets with low utilization rates
- And I should be able to export the data for further analysis

## Asset Maintenance

### US-ALM-11: Schedule Maintenance
**As an** Asset Manager,  
**I want to** schedule maintenance for an asset,  
**So that** preventive maintenance is performed regularly to extend the asset's lifespan.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I select an asset for maintenance scheduling
- Then I should be able to specify the maintenance type
- And I should be able to set the scheduled date
- And I should be able to assign a service provider
- And I should be able to enter maintenance instructions
- When I save the schedule
- Then a maintenance record should be created
- And relevant parties should be notified before the scheduled date

### US-ALM-12: Record Completed Maintenance
**As a** Maintenance Technician,  
**I want to** record details of completed maintenance,  
**So that** the asset's maintenance history is accurately documented.

**Acceptance Criteria:**
- Given I am logged in as a Maintenance Technician
- When I select a scheduled maintenance task
- Then I should be able to mark it as completed
- And I should be able to enter the completion date
- And I should be able to record findings and actions taken
- And I should be able to enter the maintenance cost
- And I should be able to upload supporting documents
- When I submit the record
- Then the maintenance record should be updated
- And the asset status should be updated accordingly
- And a lifecycle event should be recorded

### US-ALM-13: Create Repair Request
**As an** Asset User,  
**I want to** create a repair request for a malfunctioning asset,  
**So that** the issue can be addressed promptly.

**Acceptance Criteria:**
- Given I am logged in as an Asset User
- When I identify a malfunctioning asset
- Then I should be able to create a repair request
- And I should be able to describe the issue
- And I should be able to specify the urgency
- And I should be able to upload photos of the issue
- When I submit the request
- Then a repair record should be created
- And the asset manager should be notified
- And the asset status should be updated to "In Repair"

### US-ALM-14: View Maintenance History
**As an** Asset Manager,  
**I want to** view the complete maintenance history of an asset,  
**So that** I can make informed decisions about future maintenance or replacement.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I access an asset's maintenance history
- Then I should see all maintenance and repair records
- And I should see the dates, types, and costs of each maintenance
- And I should see who performed each maintenance
- And I should be able to view attached documents
- And I should be able to filter and sort the history
- And I should be able to export the maintenance history

## Asset Disposal

### US-ALM-15: Initiate Asset Disposal
**As an** Asset Manager,  
**I want to** initiate the disposal process for an asset,  
**So that** assets that are no longer needed or functional can be properly disposed of.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I select an asset for disposal
- Then I should be able to specify the disposal method
- And I should be able to enter the disposal reason
- And I should be able to enter the expected disposal value
- And I should be able to upload supporting documents
- When I submit the disposal request
- Then the request should be routed for approval
- And the asset status should be updated to "Pending Disposal"

### US-ALM-16: Approve Asset Disposal
**As a** Finance Manager,  
**I want to** review and approve asset disposal requests,  
**So that** I can ensure compliance with financial regulations and asset management policies.

**Acceptance Criteria:**
- Given I am logged in as a Finance Manager
- When I receive an asset disposal request
- Then I should be able to review all disposal details
- And I should be able to see the asset's acquisition cost and current value
- And I should be able to approve or reject with comments
- When I approve the disposal
- Then the asset status should be updated to "Disposed"
- And the financial records should be updated
- And a disposal record should be created

### US-ALM-17: Record Actual Disposal
**As an** Asset Manager,  
**I want to** record the actual disposal of an asset,  
**So that** the final disposition of the asset is documented.

**Acceptance Criteria:**
- Given I am logged in as an Asset Manager
- When I process an approved disposal
- Then I should be able to record the actual disposal date
- And I should be able to record the actual disposal value
- And I should be able to upload disposal certificates or receipts
- When I complete the record
- Then the asset should be marked as fully disposed
- And the asset data should be archived
- And a final lifecycle event should be recorded

## Asset History and Tracking

### US-ALM-18: View Asset Lifecycle History
**As an** Auditor,  
**I want to** view the complete lifecycle history of an asset,  
**So that** I can verify compliance with policies and procedures.

**Acceptance Criteria:**
- Given I am logged in as an Auditor
- When I access an asset's lifecycle history
- Then I should see all events in the asset's lifecycle
- And I should see who performed each action
- And I should see when each action was performed
- And I should see the details of each status change
- And I should be able to filter events by type and date
- And I should be able to export the history for audit purposes

### US-ALM-19: Generate Asset Lifecycle Reports
**As a** Senior Manager,  
**I want to** generate reports on asset lifecycle metrics,  
**So that** I can analyze trends and make strategic decisions about asset management.

**Acceptance Criteria:**
- Given I am logged in as a Senior Manager
- When I navigate to the reporting section
- Then I should be able to generate asset lifecycle reports
- And I should be able to filter by asset type, department, and time period
- And I should see average asset lifespan by category
- And I should see maintenance costs over time
- And I should see disposal value recovery rates
- And I should be able to export reports in multiple formats
- And I should be able to schedule recurring reports

### US-ALM-20: Track Asset Lifecycle Stage Distribution
**As a** Department Manager,  
**I want to** view the distribution of assets across lifecycle stages,  
**So that** I can understand the current state of assets under my management.

**Acceptance Criteria:**
- Given I am logged in as a Department Manager
- When I access the asset lifecycle dashboard
- Then I should see a visual representation of assets by lifecycle stage
- And I should see the count and value of assets in each stage
- And I should be able to drill down into each category
- And I should be able to filter by asset type and location
- And I should see trends in lifecycle stage distribution over time