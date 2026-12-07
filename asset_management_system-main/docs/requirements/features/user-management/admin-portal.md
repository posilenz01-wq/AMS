# Admin Portal Features

These features relate to the dedicated admin portal for GWC administrators to manage organizations, configure SSO settings, and create owner users.

## Features

### [F-USM-AP-01]: Admin Portal Access
**Description:** A dedicated portal for GWC administrators that is separate from the main AMS portal with restricted access.
**User Story:** As a GWC administrator, I want to access a dedicated admin portal so that I can manage organizations separately from the main AMS portal.
**Acceptance Criteria:**
- The admin portal has a separate URL from the main AMS portal
- The admin portal requires dedicated credentials for access
- Only GWC users can access the admin portal
- The admin portal has a distinct visual identity from the main AMS portal
**Dependencies:** Authentication system
**Priority:** H - Critical for secure administration of the system

### [F-USM-AP-02]: Organization Creation
**Description:** Functionality for GWC administrators to create new organizations in the system with basic information.
**User Story:** As a GWC administrator, I want to create organizations with basic information so that new clients can be onboarded to the system.
**Acceptance Criteria:**
- GWC administrators can create new organizations with name and description
- Each organization has a unique identifier in the system
- Organization creation is only available in the admin portal
- The system confirms successful organization creation
**Dependencies:** F-USM-AP-01
**Priority:** H - Essential for onboarding new clients

### [F-USM-AP-03]: Organization Management Dashboard
**Description:** A centralized dashboard for viewing and managing all organizations in the system.
**User Story:** As a GWC administrator, I want to view and manage all organizations in a single interface so that I can efficiently administer the system.
**Acceptance Criteria:**
- The dashboard displays a list of all organizations with key information
- Organizations can be filtered and searched
- The dashboard provides links to detailed organization management
- Organization status is clearly visible
**Dependencies:** F-USM-AP-01, F-USM-AP-02
**Priority:** M - Important for efficient administration

### [F-USM-AP-04]: Owner User Creation
**Description:** Functionality for GWC administrators to create owner users for organizations who will have full access to manage their organization in the main AMS portal.
**User Story:** As a GWC administrator, I want to create owner users for organizations so that they can manage their organization in the main AMS portal.
**Acceptance Criteria:**
- GWC administrators can create owner users with basic information (first name, last name, email, employee ID, contact number)
- Owner users are automatically assigned the Owner role with full permissions
- The system sends invitations to new owner users to set up their accounts
- Owner users can be created for both SSO and non-SSO enabled organizations
**Dependencies:** F-USM-AP-01, F-USM-AP-02, F-USM-RM-01
**Priority:** H - Essential for delegating organization management

### [F-USM-AP-05]: SSO Configuration
**Description:** Functionality for GWC administrators to configure SSO settings for organizations to enable authentication using corporate identity systems.
**User Story:** As a GWC administrator, I want to configure SSO settings for organizations so that users can authenticate using their corporate identity systems.
**Acceptance Criteria:**
- GWC administrators can enable/disable SSO for organizations
- All required SSO configuration fields can be entered (Client ID, Client Secret, Domain, Organization ID, Authorization URL, Token URL, Redirect URL, JWKS URL, Issuer, Audience)
- The system provides a test connection feature to verify SSO configuration
- SSO settings can be updated after initial configuration
**Dependencies:** F-USM-AP-01, F-USM-AP-02
**Priority:** M - Important for organizations using corporate identity systems