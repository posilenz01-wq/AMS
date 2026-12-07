# Audit Notifications User Stories

This document contains user stories related to audit notifications in the Asset Management System.

## US-ANT-01: Receive Pending Audit Notifications

**As an** auditor,  
**I want to** receive notifications about pending audits assigned to me,  
**So that** I am aware of audits I need to complete.

### Acceptance Criteria:
- I receive in-app notifications when an audit is assigned to me
- For Self Audits, notifications are sent to all users who have access rights to the assets in the audit
- For Aided Audits, notifications are sent only to the specifically assigned auditor
- Notifications appear in the Pending Audits section
- Notifications are visible only between the audit's start and end dates
- Notifications include basic information about the audit (name, type, dates)
- I can click on a notification to go directly to the audit task

### Dependencies:
- Audit request creation system
- User management system
- Notification system

## US-ANT-02: Receive Re-verification Notifications

**As a** re-verifier,  
**I want to** receive notifications when an audit is ready for re-verification,  
**So that** I know when I need to review and approve/decline audit results.

### Acceptance Criteria:
- I receive in-app notifications when an audit transitions to "Pending with Reverifier" status and I am the assigned re-verifier
- The notification includes the audit name and other relevant details
- I can click on the notification to go directly to the re-verification screen
- The notification remains visible until I take action (approve or decline)

### Dependencies:
- US-ALM-03: Re-verify Audit Results
- Notification system

## US-ANT-03: Receive Audit Status Change Notifications

**As an** audit manager,  
**I want to** receive notifications when audit statuses change,  
**So that** I can monitor the progress of audits.

### Acceptance Criteria:
- I receive notifications when an audit transitions to a new status (In Progress, Pending with Reverifier, Completed, Expired)
- The notification includes the audit name, new status, and timestamp
- I can click on the notification to view the audit details
- I can configure which status changes trigger notifications

### Dependencies:
- US-ALM-01: Track Audit Status
- US-ALM-02: Manage Audit Lifecycle Transitions
- Notification system

## US-ANT-04: Manage Notification Preferences

**As a** system user,  
**I want to** manage my audit notification preferences,  
**So that** I can control which notifications I receive and how.

### Acceptance Criteria:
- I can access notification settings in my user profile
- I can enable/disable different types of audit notifications
- I can choose notification delivery methods (in-app only, email, etc.)
- I can set notification frequency preferences
- My preferences are saved and applied to future notifications

### Dependencies:
- User profile management system
- Notification system