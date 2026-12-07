# User Management Features

These features relate to the comprehensive user management system that supports both manual user creation and SSO-based user provisioning, allowing assignment of users to roles, departments, and locations.

## Features

### [F-USM-UM-01]: User Profile Creation
**Description:** Functionality for organization owners to create users with basic information to provide access to the AMS system.
**User Story:** As an organization owner, I want to create users with basic information so that they can access the AMS system.
**Acceptance Criteria:**
- Organization owners can create users with required fields (First Name, Last Name, Email Address, Employee ID, Contact Number)
- Email addresses must be unique within the system
- The system validates input data format (email, phone number)
- The system confirms successful user creation
**Dependencies:** None
**Priority:** H - Essential for user onboarding

### [F-USM-UM-02]: Role Assignment
**Description:** Functionality to assign roles to users to provide appropriate permissions for system access.
**User Story:** As an organization owner, I want to assign roles to users so that they have appropriate permissions.
**Acceptance Criteria:**
- Organization owners can assign one or more roles to users
- Role assignments determine user permissions in the system
- Roles can be updated after user creation
- The UI clearly shows which roles are assigned to a user
**Dependencies:** F-USM-UM-01, F-USM-RM-01
**Priority:** H - Critical for access control

### [F-USM-UM-03]: Department Assignment
**Description:** Functionality to assign users to departments for proper organizational structure.
**User Story:** As an organization owner, I want to assign users to departments so that they are properly organized in the system.
**Acceptance Criteria:**
- Organization owners can assign users to one or more departments
- Department assignments are used for organizational reporting
- Department assignments can be updated after user creation
- The UI clearly shows which departments a user belongs to
**Dependencies:** F-USM-UM-01
**Priority:** M - Important for organizational structure

### [F-USM-UM-04]: Location Assignment
**Description:** Functionality to assign users to locations to enable access to location-specific assets.
**User Story:** As an organization owner, I want to assign users to locations so that they can access location-specific assets.
**Acceptance Criteria:**
- Organization owners can assign users to one or more locations
- Location assignments affect which assets users can access
- Location assignments can be updated after user creation
- The UI clearly shows which locations a user is assigned to
**Dependencies:** F-USM-UM-01
**Priority:** M - Important for location-based access control

### [F-USM-UM-05]: Reporting Hierarchy Configuration
**Description:** Functionality to set reporting managers for users to enable approval workflows based on organizational hierarchy.
**User Story:** As an organization owner, I want to set reporting managers for users so that approval workflows can follow the organizational hierarchy.
**Acceptance Criteria:**
- Organization owners can assign a reporting manager to each user
- Reporting relationships are used in approval workflows
- Reporting managers can be updated after user creation
- The system prevents circular reporting relationships
**Dependencies:** F-USM-UM-01
**Priority:** M - Important for workflow management

### [F-USM-UM-06]: User Invitation System
**Description:** Functionality to invite users to the system so they can set up their accounts.
**User Story:** As an organization owner, I want to invite users to the system so that they can set up their accounts.
**Acceptance Criteria:**
- The system sends email invitations to new users with a secure link
- Users can set up their passwords through the invitation link
- Invitations expire after a configurable time period
- The system allows resending invitations if needed
- The system tracks invitation status (sent, accepted, expired)
**Dependencies:** F-USM-UM-01
**Priority:** H - Essential for secure user onboarding

### [F-USM-UM-07]: User Management Dashboard
**Description:** A comprehensive dashboard for viewing and managing users within an organization.
**User Story:** As an organization owner, I want to view and manage all users in my organization so that I can maintain appropriate access control.
**Acceptance Criteria:**
- The dashboard displays a list of all users with key information
- Users can be filtered and searched
- The dashboard provides links to detailed user management
- The dashboard shows user status (active, pending invitation, etc.)
**Dependencies:** F-USM-UM-01
**Priority:** M - Important for efficient user administration

### [F-USM-UM-08]: Multi-Organization User Support
**Description:** Support for users to be owners of multiple organizations while maintaining separation between organizations.
**User Story:** As a user, I want to access multiple organizations I'm an owner of so that I can manage them separately.
**Acceptance Criteria:**
- Users can be owners of multiple organizations
- Users must select an organization when logging in
- Users can only view one organization at a time
- The system provides a way to switch between organizations
**Dependencies:** F-USM-UM-01, F-USM-RM-07
**Priority:** L - Desirable for users managing multiple organizations