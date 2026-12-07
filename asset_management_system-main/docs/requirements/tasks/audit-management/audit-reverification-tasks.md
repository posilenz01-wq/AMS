# Audit Reverification Tasks

This document outlines the tasks required to implement the audit reverification functionality based on the user story US-ALM-03: Re-verify Audit Results.

## Backend Tasks

### API Endpoints

1. Add approve audit endpoint
   - Create a new action `approve` in the `AuditRequestViewSet`
   - Method: POST to `/api/v1/audits/audit-requests/{id}/approve/`
   - Validate that the user is the assigned re-verifier
   - Validate that the audit is in "pending_reverifier" status
   - Update the audit status to "completed"
   - Create a status history entry
   - Return success response

2. Add decline audit endpoint
   - Create a new action `decline` in the `AuditRequestViewSet`
   - Method: POST to `/api/v1/audits/audit-requests/{id}/decline/`
   - Validate that the user is the assigned re-verifier
   - Validate that the audit is in "pending_reverifier" status
   - Require a revised end date parameter
   - Reset all asset statuses to "no_action"
   - Update the audit status to "pending"
   - Update the audit end date to the revised end date
   - Create a status history entry
   - Return success response

3. Enhance pending audits endpoint
   - Update the `pending_audits` action in `AuditRequestViewSet`
   - Ensure it correctly returns audits with "pending_reverifier" status for re-verifiers
   - Fix any issues with the existing filtering logic

### Database Changes

No database schema changes are required as the existing models already support reverification:
- `AuditRequest` has a `re_verifier` field
- `AuditStatus` includes a `PENDING_REVERIFIER` status
- `AuditAsset` has fields for `reverified_by`, `reverified_at`, and `reverification_remarks`

### Business Logic

1. Update `AuditStatusService` to handle reverification status changes
   - Add method to approve an entire audit
   - Add method to decline an entire audit and reset asset statuses

## Frontend Tasks

### UI Components

1. Add a new "Reverifier Audits" menu item in the main navigation
   - Visible to all users who have audits assigned to them for reverification
   - Links to a dedicated page for reverifier audits

2. Create a new `ReverifierAuditsPage` component
   - Dedicated page to list all audits pending reverification for the current user
   - Include page title, description, and list of audits

3. Create a new `ReverifierAuditList` component
   - Similar to `PendingAuditList` but specifically for audits pending reverification
   - Display audits with "pending_reverifier" status assigned to the current user
   - Show progress information and action buttons

4. Create a new `ReverifierAuditDetailPage` component
   - Display audit details and assets for reverification
   - Include approve and decline buttons
   - For decline action, include a date picker for the revised end date

5. Create a new `ReverificationActions` component
   - Include approve button with confirmation dialog
   - Include decline button with form for revised end date and comments

6. Update `AuditRequestDetail` component
   - Add a section showing reverification status when applicable
   - Display re-verifier information

### API Calls

1. Update `auditService.ts` to implement the missing functions:
   - Implement `approveAudit(auditRequestId, comments)` to call the new approve endpoint
   - Implement `declineAudit(auditRequestId, revisedEndDate, comments)` to call the new decline endpoint
   - Ensure `getPendingAudits()` correctly fetches audits pending reverification

2. Add a new function to fetch audits pending reverification:
   - Add `getPendingReverificationAudits()` to fetch audits with "pending_reverifier" status assigned to the current user

### User Flows

1. Re-verifier notification
   - When an audit is ready for re-verification, the re-verifier should receive a notification
   - Clicking the notification should navigate to the reverification page

2. Reverification workflow
   - Re-verifier views list of audits pending their review
   - Re-verifier selects an audit to review
   - Re-verifier reviews the verified assets
   - Re-verifier chooses to approve or decline the audit
   - If declining, re-verifier provides a revised end date
   - System updates the audit status accordingly

3. Error handling
   - Handle cases where the re-verifier attempts to approve/decline an audit that is not in the correct state
   - Display appropriate error messages

## Dependencies & Assumptions

### Prerequisites
- The audit verification functionality is already implemented
- The notification system is in place to notify re-verifiers

### Cross-team Needs
- Coordination with the notifications team to ensure re-verifiers are notified when an audit is ready for their review