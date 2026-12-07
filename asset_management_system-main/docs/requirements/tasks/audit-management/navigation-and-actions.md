# Audit Management - Navigation and User Actions

## Overview
This document outlines how users can navigate to the audit management screens and perform various actions within the audit management module. It serves as a reference for developers implementing the frontend components and pages.

## Navigation Paths

### For Audit Managers

1. **Access Audit Request Management**
   - Navigate to: `Audit -> Audit Request`
   - This displays the `AuditRequestList` component showing all audit requests
   - From here, managers can view, create, edit, or delete audit requests

2. **Create New Audit Request**
   - Navigate to: `Audit -> Audit Request -> Create`
   - This displays the `AuditRequestFormPage` with the `AuditRequestForm` component
   - Here managers can specify audit type, name, dates, and toggle between Specific Asset and Detailed Audit options

3. **View Audit Details**
   - From the Audit Request list, click on "View" for a specific audit
   - This navigates to the `AuditRequestDetailPage` showing the `AuditRequestDetail` component
   - Here managers can see configuration details, assets covered, and audit status/history

### For Auditors

1. **View Pending Audits**
   - Navigate to: `Audit -> Pending Audit`
   - This displays the `PendingAuditList` component showing audits assigned to the current user
   - Each audit shows name, code, type, dates, and progress statistics

2. **View Audit Assets**
   - From the Pending Audits list, click on:
     - "View All Assets" to see all assets in the audit
     - "View Verified Assets" to see only verified assets
     - "View Unverified Assets" to see only unverified assets
   - This navigates to the `AuditAssetsPage` with the `AuditAssetList` component and appropriate filter

### For Re-verifiers

1. **Access Re-verification Screen**
   - Re-verifiers receive a notification when an audit is ready for re-verification
   - They can click on the notification to access the `AuditReverificationPage`
   - Alternatively, they can access a dedicated screen similar to the Pending Audit view for re-verification

## User Actions

### Audit Request Management (for Audit Managers)

1. **Create Audit Request**
   - Fill out the audit request form with required details
   - Specify audit type (Self or Aided)
   - Provide a unique name for the audit
   - Set start and end dates
   - Toggle between Specific Asset and Detailed Audit options
   - Select which asset fields should be visible during the audit
   - Submit the form to create the audit request

2. **Configure Detailed Audit**
   - When "Detailed Audit" option is selected, configure:
     - Select multiple categories from dropdown
     - Select multiple locations from dropdown
     - Select multiple departments from dropdown
     - Select multiple asset statuses from dropdown
     - Select multiple asset conditions from dropdown
     - Assign a specific user to perform the audit

3. **Configure Specific Asset Audit**
   - When "Specific Asset" option is selected, configure:
     - Upload a file containing asset identifiers, or
     - Manually select multiple asset identifiers
     - Assign a re-verifier to confirm the audit results

4. **Edit Audit Request**
   - Click "Edit" for an audit request (only available if verification has not started)
   - Update all fields except the audit name
   - Submit the form to update the audit request

5. **Delete Audit Request**
   - Click "Delete" for an audit request (only available if verification has not started)
   - Confirm deletion when prompted

6. **View Audit Results Summary**
   - For completed audits, view summary of findings with assets categorized as:
     - Present (assets that were found)
     - Not Present (assets that were not found)
     - Invalid Assets (assets incorrectly included)
     - Extra Assets (assets found but not in original scope)

### Audit Task Execution (for Auditors)

1. **View Audit Progress**
   - See total number of assets in the audit
   - See number of verified assets (both Present and Not Present)
   - See number of unverified assets
   - Track progress in real-time as assets are verified

2. **Verify Assets**
   - Select an asset and mark it as "Present" or "Not Present"
   - Add remarks or comments about the asset
   - The system records verification date/time, user information, and remarks

3. **Add Extra Asset**
   - Click "Add Extra Asset" to access the asset addition form
   - Enter details for the new asset (name, manufacturer, model, category, location, department)
   - Submit the form to add the extra asset to the audit

### Audit Re-verification (for Re-verifiers)

1. **Review Audit Results**
   - Review all verified assets and their statuses
   - Choose to "Verify" (approve) the audit results, or
   - Choose to "Decline" the audit results
   - If declining, provide a Revised End Date and comments

### Notification Management (for All Users)

1. **Manage Notification Preferences**
   - Access notification settings in user profile
   - Enable/disable different types of audit notifications
   - Choose notification delivery methods
   - Set notification frequency preferences

## UI Components and Routes

### Main Routes
- `/audit/requests` - Audit Request Management page
- `/audit/requests/create` - Create Audit Request page
- `/audit/requests/:id` - Audit Request Detail page
- `/audit/requests/:id/edit` - Edit Audit Request page
- `/audit/pending` - Pending Audits page
- `/audit/:id/assets` - Audit Assets page (all assets)
- `/audit/:id/assets/verified` - Audit Assets page (verified assets)
- `/audit/:id/assets/unverified` - Audit Assets page (unverified assets)
- `/audit/:id/reverify` - Audit Re-verification page
- `/user/notification-preferences` - Notification Preferences page

### Key Components
1. **AuditRequestForm** - For creating and editing audit requests
2. **DetailedAuditConfig** - For configuring detailed audits
3. **SpecificAssetConfig** - For configuring specific asset audits
4. **AuditRequestList** - For displaying a list of audit requests
5. **AuditRequestDetail** - For displaying audit request details
6. **PendingAuditList** - For displaying pending audits assigned to the user
7. **AuditAssetList** - For displaying and verifying assets in an audit
8. **AssetVerification** - For verifying assets during an audit
9. **AddExtraAsset** - For adding extra assets discovered during an audit
10. **AuditReverification** - For re-verifying audit results
11. **AuditSummary** - For displaying a summary of audit results
12. **NotificationPreferences** - For managing audit notification preferences

## Workflow Diagrams

### Audit Creation and Execution Workflow
1. Audit Manager creates audit request
2. Audit Manager configures audit (Detailed or Specific Asset)
3. System notifies assigned Auditor(s)
4. Auditor views pending audits
5. Auditor verifies assets (marks as Present/Not Present)
6. Auditor adds extra assets if discovered
7. When all assets are verified:
   - If no re-verifier: Audit status changes to "Completed"
   - If re-verifier assigned: Audit status changes to "Pending with Reverifier"
8. If re-verifier assigned:
   - Re-verifier receives notification
   - Re-verifier reviews and approves/declines results
   - If approved: Audit status changes to "Completed"
   - If declined: Audit resets to "Pending" for re-verification

### Audit Status Transitions
- Pending → In Progress (when first asset is verified)
- In Progress → Pending with Reverifier (when all assets verified and re-verifier assigned)
- In Progress → Completed (when all assets verified and no re-verifier)
- Pending with Reverifier → Completed (when re-verifier approves)
- Pending with Reverifier → Pending (when re-verifier declines)
- Pending/In Progress → Expired (when end date reached)