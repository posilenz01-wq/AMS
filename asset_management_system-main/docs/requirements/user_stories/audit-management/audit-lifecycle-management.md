# Audit Lifecycle Management User Stories

This document contains user stories related to tracking audit status and managing the audit lifecycle in the Asset Management System.

## US-ALM-01: Track Audit Status

**As an** audit manager,  
**I want to** track the status of audits throughout their lifecycle,  
**So that** I can monitor progress and ensure audits are completed on time.

### Acceptance Criteria:
- I can see the status of each audit (Pending, In Progress, Pending with Reverifier, Completed, Expired)
- The system automatically updates the audit status based on the following rules:
  - Initial status is "Pending" when the audit is created
  - Status changes to "In Progress" when the first asset is verified
  - Status changes to "Pending with Reverifier" when all assets are verified and a re-verifier is assigned
  - Status changes to "Completed" when all assets are verified (if no re-verifier) or when the re-verifier approves
  - Status changes to "Expired" if the end date is reached and the audit is still Pending or In Progress
- I can filter audits by status
- I can see when each status change occurred

### Dependencies:
- Audit request creation system
- Asset verification system

## US-ALM-02: Manage Audit Lifecycle Transitions

**As an** audit manager,  
**I want to** the system to automatically manage audit lifecycle transitions,  
**So that** the audit process follows the defined workflow.

### Acceptance Criteria:
- When an audit is created, it is set to "Pending" status
- When the first asset is verified, the audit automatically transitions to "In Progress"
- When all assets are verified and a re-verifier is assigned, the audit automatically transitions to "Pending with Reverifier"
- When all assets are verified and no re-verifier is assigned, the audit automatically transitions to "Completed"
- When the end date is reached and the audit is still Pending or In Progress, it automatically transitions to "Expired"
- Each status transition is logged with a timestamp

### Dependencies:
- US-ALM-01: Track Audit Status
- Asset verification system

## US-ALM-03: Re-verify Audit Results

**As a** re-verifier,  
**I want to** review and approve or decline audit results,  
**So that** I can ensure the accuracy of the audit.

### Acceptance Criteria:
- I receive a notification when an audit is ready for re-verification
- I can access a dedicated screen similar to the Pending Audit view for re-verification
- I can review all verified assets and their statuses
- I can choose to "Verify" (approve) the audit results
- I can choose to "Decline" the audit results
- If I decline, I must provide a Revised End Date
- If I decline, the audit status is reset to "Pending" and all asset statuses are reset to "No Action"
- If I approve, the audit status changes to "Completed"

### Dependencies:
- US-ALM-01: Track Audit Status
- US-ALM-02: Manage Audit Lifecycle Transitions
- Notification system

## US-ALM-04: Handle Audit Expiration

**As an** audit manager,  
**I want to** the system to automatically handle expired audits,  
**So that** incomplete audits are properly managed.

### Acceptance Criteria:
- When the end date is reached for an audit that is still in "Pending" or "In Progress" status, the system automatically changes its status to "Expired"
- Expired audits are removed from the Pending Audits section
- Expired audits remain accessible for reporting and reference purposes via the Reports section
- I can see which audits have expired and when
- I cannot modify expired audits

### Dependencies:
- US-ALM-01: Track Audit Status
- US-ALM-02: Manage Audit Lifecycle Transitions

## US-ALM-05: View Audit Results Summary

**As an** audit manager,  
**I want to** view a summary of audit results,  
**So that** I can quickly understand the outcome of completed audits.

### Acceptance Criteria:
- For completed audits, I can see a summary of findings with assets categorized as:
  - Present (assets that were found)
  - Not Present (assets that were not found)
  - Invalid Assets (assets that were incorrectly included in the audit)
  - Extra Assets (assets that were found but not in the original audit scope)
- I can see the count of assets in each category
- I can drill down into each category to see the specific assets
- I can export the summary report

### Dependencies:
- US-ALM-01: Track Audit Status
- Asset verification system