# Audit Task Execution User Stories

This document contains user stories related to viewing and executing audit tasks in the Asset Management System.

## US-ATE-01: View Pending Audit Tasks

**As an** auditor,  
**I want to** view a list of audit tasks assigned to me,  
**So that** I can see what audits I need to complete.

### Acceptance Criteria:
- I can navigate to Audit -> Pending Audit to see my assigned audit tasks
- For each audit task, I can see:
  - Audit Name
  - Audit Code
  - Audit Type (Specific Asset / Detailed Audit)
  - Start Date
  - End Date
  - Total Assets count
  - Verified Assets count
  - Unverified Assets count
- I receive in-app notifications for pending audits
- Audit tasks are only visible between their start and end dates
- Expired audits are automatically removed from the Pending Audits section

### Dependencies:
- Audit request creation system
- Notification system

## US-ATE-02: View All Assets in Audit

**As an** auditor,  
**I want to** view all assets included in an audit task,  
**So that** I can see the complete scope of the audit.

### Acceptance Criteria:
- I can click on "View All Assets" for an audit task to see the full list of assets
- For each asset, I can see:
  - Asset Code
  - Asset Name
  - Status (Present / Not Present / No Action)
  - Verification Date and Time (if verified)
  - Verified User (if verified)
  - Remark (if any)
- I can also see any additional fields that were selected during audit creation
- The list can be sorted and filtered

### Dependencies:
- US-ATE-01: View Pending Audit Tasks

## US-ATE-03: View Verified Assets

**As an** auditor,  
**I want to** view only the assets that have been verified in an audit,  
**So that** I can review what has been completed.

### Acceptance Criteria:
- I can click on "View Verified Assets" for an audit task to see assets that have been verified
- The list includes assets marked as both Present and Not Present
- For each asset, I can see:
  - Asset Code
  - Asset Name
  - Status (Present / Not Present)
  - Verification Date and Time
  - Verified User
  - Remark (if any)
- I can also see any additional fields that were selected during audit creation

### Dependencies:
- US-ATE-01: View Pending Audit Tasks
- US-ATE-02: View All Assets in Audit

## US-ATE-04: View Unverified Assets

**As an** auditor,  
**I want to** view only the assets that have not been verified in an audit,  
**So that** I can focus on what still needs to be done.

### Acceptance Criteria:
- I can click on "View Unverified Assets" for an audit task to see assets that have not been verified
- For each asset, I can see:
  - Asset Code
  - Asset Name
  - Status (No Action)
  - Any additional fields that were selected during audit creation
- The list can be sorted and filtered

### Dependencies:
- US-ATE-01: View Pending Audit Tasks
- US-ATE-02: View All Assets in Audit

## US-ATE-05: Mark Asset as Present

**As an** auditor,  
**I want to** mark an asset as present during an audit,  
**So that** I can record that the asset was physically verified.

### Acceptance Criteria:
- I can select an asset and mark it as "Present"
- I can add remarks or comments about the asset
- The system records:
  - The date and time of verification
  - My user information as the verifier
  - Any remarks I've added
- The asset's status is updated to "Present" in the audit
- The verified assets count is incremented

### Dependencies:
- US-ATE-02: View All Assets in Audit

## US-ATE-06: Mark Asset as Not Present

**As an** auditor,  
**I want to** mark an asset as not present during an audit,  
**So that** I can record that the asset could not be found.

### Acceptance Criteria:
- I can select an asset and mark it as "Not Present"
- I can add remarks or comments explaining why the asset wasn't found
- The system records:
  - The date and time of verification
  - My user information as the verifier
  - Any remarks I've added
- The asset's status is updated to "Not Present" in the audit
- The verified assets count is incremented

### Dependencies:
- US-ATE-02: View All Assets in Audit

## US-ATE-07: Add Extra Asset

**As an** auditor,  
**I want to** add an extra asset that I discovered during the audit,  
**So that** I can record assets that weren't in the original audit scope.

### Acceptance Criteria:
- I can click on "Add Extra Asset" to access the asset addition form
- I can enter the following details for the new asset:
  - Asset Name
  - Manufacturer
  - Model
  - Category
  - Asset Location
  - Department
- The system automatically generates an Asset Code
- The new asset is added to the audit and marked as verified
- The verified assets count is incremented
- The extra asset is categorized appropriately in the audit summary

### Dependencies:
- US-ATE-02: View All Assets in Audit
- Asset management system for generating asset codes

## US-ATE-08: Track Verification Progress

**As an** auditor,  
**I want to** see the progress of my audit verification,  
**So that** I can track how much work is left to complete.

### Acceptance Criteria:
- I can see the total number of assets in the audit
- I can see the number of verified assets (both Present and Not Present)
- I can see the number of unverified assets
- The progress information is updated in real-time as I verify assets
- I can easily identify how much of the audit is complete

### Dependencies:
- US-ATE-01: View Pending Audit Tasks
- US-ATE-05: Mark Asset as Present
- US-ATE-06: Mark Asset as Not Present