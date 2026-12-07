# User Management User Stories

These user stories relate to the comprehensive user management system that supports both manual user creation and SSO-based user provisioning, allowing assignment of users to roles, departments, and locations.

## User Stories

### [US-USM-UM-01]: Create User Profiles

**Feature Reference:** [F-USM-UM-01]

**As an** organization owner,  
**I want to** create users with basic information,  
**So that** they can access the AMS system.

**Acceptance Criteria:**
```gherkin
Given I am logged into the main AMS portal as an organization owner
When I navigate to the user management section
And I create a new user with required fields (First Name, Last Name, Email Address, Employee ID, Contact Number)
Then the user should be created with the provided details
And the email address should be validated for uniqueness within the system
And the system should validate input data format (email, phone number)
And I should receive confirmation of successful user creation
```

**Dependencies:**
- None

**Notes:**
- Email addresses must be unique within the system
- The system validates input data format (email, phone number)
- Frontend will need to implement user creation form with validation
- Backend will need to implement user creation API with uniqueness and format validation

---

### [US-USM-UM-02]: Assign Roles to Users

**Feature Reference:** [F-USM-UM-02]

**As an** organization owner,  
**I want to** assign roles to users,  
**So that** they have appropriate permissions.

**Acceptance Criteria:**
```gherkin
Given I am managing a user in my organization
When I assign one or more roles to the user
Then the system should save these role assignments
And the user's permissions should be determined by their assigned roles
And I should be able to update role assignments after user creation
And the UI should clearly show which roles are assigned to the user
```

**Dependencies:**
- US-USM-UM-01: Create User Profiles
- US-USM-RM-01: Create Custom Roles

**Notes:**
- Role assignments determine user permissions in the system
- Users can have multiple roles (permissions are the union of all assigned roles)
- Frontend will need to implement role assignment UI
- Backend will need to implement role assignment and permission resolution logic

---

### [US-USM-UM-03]: Assign Users to Departments

**Feature Reference:** [F-USM-UM-03]

**As an** organization owner,  
**I want to** assign users to departments,  
**So that** they are properly organized in the system.

**Acceptance Criteria:**
```gherkin
Given I am managing a user in my organization
When I assign the user to one or more departments
Then the system should save these department assignments
And department assignments should be used for organizational reporting
And I should be able to update department assignments after user creation
And the UI should clearly show which departments a user belongs to
```

**Dependencies:**
- US-USM-UM-01: Create User Profiles

**Notes:**
- Department assignments are used for organizational structure and reporting
- Users can be assigned to multiple departments
- Frontend will need to implement department assignment UI
- Backend will need to implement department assignment logic and reporting capabilities

---

### [US-USM-UM-04]: Assign Users to Locations

**Feature Reference:** [F-USM-UM-04]

**As an** organization owner,  
**I want to** assign users to locations,  
**So that** they can access location-specific assets.

**Acceptance Criteria:**
```gherkin
Given I am managing a user in my organization
When I assign the user to one or more locations
Then the system should save these location assignments
And location assignments should affect which assets users can access
And I should be able to update location assignments after user creation
And the UI should clearly show which locations a user is assigned to
```

**Dependencies:**
- US-USM-UM-01: Create User Profiles

**Notes:**
- Location assignments affect which assets users can access
- Users can be assigned to multiple locations
- This works in conjunction with role-based location access
- Frontend will need to implement location assignment UI
- Backend will need to implement location assignment logic and access control

---

### [US-USM-UM-05]: Configure Reporting Hierarchy

**Feature Reference:** [F-USM-UM-05]

**As an** organization owner,  
**I want to** set reporting managers for users,  
**So that** approval workflows can follow the organizational hierarchy.

**Acceptance Criteria:**
```gherkin
Given I am managing a user in my organization
When I assign a reporting manager to the user
Then the system should save this reporting relationship
And reporting relationships should be used in approval workflows
And I should be able to update reporting managers after user creation
And the system should prevent circular reporting relationships
```

**Dependencies:**
- US-USM-UM-01: Create User Profiles

**Notes:**
- Reporting relationships are used in approval workflows
- The system must prevent circular reporting relationships
- Frontend will need to implement reporting manager assignment UI
- Backend will need to implement reporting hierarchy logic with circular reference prevention

---

### [US-USM-UM-06]: Invite Users to the System

**Feature Reference:** [F-USM-UM-06]

**As an** organization owner,  
**I want to** invite users to the system,  
**So that** they can set up their accounts.

**Acceptance Criteria:**
```gherkin
Given I have created a new user
When the system sends an email invitation with a secure link
Then the user should be able to set up their password through the invitation link
And invitations should expire after a configurable time period
And I should be able to resend invitations if needed
And the system should track invitation status (sent, accepted, expired)
```

**Dependencies:**
- US-USM-UM-01: Create User Profiles

**Notes:**
- The invitation system is essential for secure user onboarding
- Invitations should have a configurable expiration period
- The system should support resending invitations
- Frontend will need to implement invitation management UI and password setup flow
- Backend will need to implement secure invitation generation, email sending, and status tracking

---

### [US-USM-UM-07]: View User Management Dashboard

**Feature Reference:** [F-USM-UM-07]

**As an** organization owner,  
**I want to** view and manage all users in my organization,  
**So that** I can maintain appropriate access control.

**Acceptance Criteria:**
```gherkin
Given I am logged into the main AMS portal as an organization owner
When I navigate to the user management dashboard
Then I should see a list of all users with key information
And I should be able to filter and search users
And I should see user status (active, pending invitation, etc.)
And I should have access to detailed user management options
```

**Dependencies:**
- US-USM-UM-01: Create User Profiles

**Notes:**
- The dashboard is important for efficient user administration
- The dashboard should provide a comprehensive view of all users in the organization
- Frontend will need to implement the dashboard with filtering and search functionality
- Backend will need to implement user listing API with status information

---

### [US-USM-UM-08]: Access Multiple Organizations

**Feature Reference:** [F-USM-UM-08]

**As a** user,  
**I want to** access multiple organizations I'm an owner of,  
**So that** I can manage them separately.

**Acceptance Criteria:**
```gherkin
Given I am an owner of multiple organizations
When I log in to the AMS system
Then I should be prompted to select an organization
And I should only be able to view one organization at a time
And the system should provide a way for me to switch between organizations
And each organization's data should be completely separate
```

**Dependencies:**
- US-USM-UM-01: Create User Profiles
- US-USM-RM-07: Use System-Defined Roles

**Notes:**
- This feature is desirable for users managing multiple organizations
- Users must select an organization when logging in
- Users can only view one organization at a time
- The system should provide a way to switch between organizations
- Frontend will need to implement organization selection and switching UI
- Backend will need to implement multi-organization support with proper data isolation