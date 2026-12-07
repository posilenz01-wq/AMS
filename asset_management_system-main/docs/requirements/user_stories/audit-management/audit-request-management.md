# Audit Request Management User Stories

This document contains user stories related to creating, configuring, and managing audit requests in the Asset Management System.

## US-ARM-01: Create Audit Request

**As an** audit manager,  
**I want to** create a new audit request,  
**So that** I can initiate the process of verifying assets.

### Acceptance Criteria:
- I can navigate to Audit -> Audit Request -> Create to access the audit creation form
- I can specify the audit type (Self or Aided)
- I can provide a unique name for the audit
- I can set start and end dates for the audit
- I can toggle between Specific Asset and Detailed Audit options
- I can select which asset fields should be visible during the audit
- The system validates that the audit name is unique
- The system confirms successful creation of the audit request

### Dependencies:
- User management system for assigning audits
- Asset database for selecting assets to audit

## US-ARM-02: Configure Detailed Audit

**As an** audit manager,  
**I want to** configure a detailed audit by specifying categories, locations, departments, asset statuses, and conditions,  
**So that** I can define the scope of assets to be audited.

### Acceptance Criteria:
- When I select "Detailed Audit" option, I can see the detailed audit configuration section
- I can select multiple categories from a dropdown
- I can select multiple locations from a dropdown
- I can select multiple departments from a dropdown
- I can select multiple asset statuses from a dropdown
- I can select multiple asset conditions from a dropdown
- I can assign a specific user to perform the audit
- The system applies these filters to determine which assets are included in the audit

### Dependencies:
- US-ARM-01: Create Audit Request
- Master data for categories, locations, departments, statuses, and conditions

## US-ARM-03: Configure Specific Asset Audit

**As an** audit manager,  
**I want to** configure a specific asset audit by selecting individual assets,  
**So that** I can audit only the assets I'm interested in.

### Acceptance Criteria:
- When I select "Specific Asset" option, I can see the specific asset configuration section
- I can upload a file containing asset identifiers
- I can manually select multiple asset identifiers
- I can assign a re-verifier to confirm the audit results
- The system validates that the selected assets exist in the database
- The system confirms the assets have been added to the audit

### Dependencies:
- US-ARM-01: Create Audit Request
- Asset database for selecting specific assets

## US-ARM-04: Assign Re-verifier

**As an** audit manager,  
**I want to** assign a re-verifier to an audit,  
**So that** audit results can be validated by a second person for accuracy.

### Acceptance Criteria:
- I can select a user from a dropdown to be the re-verifier
- The system notifies the assigned re-verifier when the audit is ready for re-verification
- The re-verifier can approve or decline the audit results
- If declined, the re-verifier can provide a revised end date
- If declined, the audit is reset to Pending status and all asset statuses are reset

### Dependencies:
- US-ARM-01: Create Audit Request
- User management system for selecting re-verifiers

## US-ARM-05: View Audit Requests

**As an** audit manager,  
**I want to** view a list of all audit requests,  
**So that** I can monitor and manage the audit process.

### Acceptance Criteria:
- I can navigate to Audit -> Audit Request to see a list of all audit requests
- For each audit, I can see:
  - Audit ID
  - Audit Name
  - Audit Type
  - Start Date
  - End Date
  - Status (Pending/Pending with Reverifier/Closed)
  - Created by
  - Created Date
- I can filter and sort the list based on different criteria
- I can search for specific audits by name or ID

## US-ARM-06: View Audit Details

**As an** audit manager,  
**I want to** view the details of a specific audit request,  
**So that** I can review its configuration and progress.

### Acceptance Criteria:
- I can click on "View" for an audit request to see its details
- I can see all the configuration details of the audit in non-editable mode
- I can see the list of assets covered in the audit
- If the audit is complete, I can see a summary of findings with assets categorized as:
  - Present
  - Not Present
  - Invalid Assets
  - Extra Assets
- The system displays the verification status of each asset

### Dependencies:
- US-ARM-05: View Audit Requests

## US-ARM-07: Edit Audit Request

**As an** audit manager,  
**I want to** edit an existing audit request,  
**So that** I can update its configuration before it starts.

### Acceptance Criteria:
- I can click on "Edit" for an audit request to modify its details
- I can update all fields except the audit name
- The edit option is only available if verification has not started and the start date has not been reached
- The system validates the updated configuration
- The system confirms successful update of the audit request

### Dependencies:
- US-ARM-05: View Audit Requests

## US-ARM-08: Delete Audit Request

**As an** audit manager,  
**I want to** delete an audit request,  
**So that** I can remove audits that are no longer needed.

### Acceptance Criteria:
- I can click on "Delete" for an audit request to remove it
- The delete option is only available if verification has not started and the start date has not been reached
- The system asks for confirmation before deleting
- The system confirms successful deletion of the audit request

### Dependencies:
- US-ARM-05: View Audit Requests