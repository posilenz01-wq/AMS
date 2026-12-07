# Audit Notifications Features

This document outlines the features related to audit notifications within the Audit Management epic.

## Feature List

### [F-ADM-15]: Pending Audit Notifications
**Description:** Functionality to notify users about pending audit tasks assigned to them.
**User Story:** As an auditor, I want to receive notifications about pending audits so that I am aware of my verification responsibilities.
**Acceptance Criteria:**
- System sends in-app notifications to eligible users based on audit type and assignment
- For Self audits, system notifies all users with access to the assets
- For Aided audits, system notifies only the specifically assigned user
- System displays notifications in the Pending Audits section
- System shows notifications only between audit start and end dates
- System removes notifications when audits expire or are completed
**Dependencies:** F-ADM-01, F-ADM-02
**Priority:** M - Important for user awareness but not critical for core functionality

### [F-ADM-16]: Re-verification Notifications
**Description:** Functionality to notify re-verifiers when audits require their review.
**User Story:** As a re-verifier, I want to receive notifications when audits require my review so that I can complete the verification process promptly.
**Acceptance Criteria:**
- System sends in-app notifications to assigned re-verifiers when all assets are verified
- System displays notification when audit status changes to "Pending with Reverifier"
- System provides direct link to re-verification interface from notification
- System removes notification when re-verification is completed
- System includes audit name and completion date in notification
**Dependencies:** F-ADM-05, F-ADM-12
**Priority:** M - Important for re-verifier awareness but dependent on re-verification process