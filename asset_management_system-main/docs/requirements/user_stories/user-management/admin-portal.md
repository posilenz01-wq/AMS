# Admin Portal User Stories

These user stories relate to the dedicated admin portal for GWC administrators to manage organizations, configure SSO settings, and create owner users.

## User Stories

### [US-USM-AP-01]: Access Dedicated Admin Portal

**Feature Reference:** [F-USM-AP-01]

**As a** GWC administrator,  
**I want to** access a dedicated admin portal separate from the main AMS portal,  
**So that** I can manage organizations in a secure, isolated environment.

**Acceptance Criteria:**
```gherkin
Given I am a GWC administrator
When I navigate to the admin portal URL
And I enter my dedicated admin credentials
Then I should be logged into the admin portal
And I should see the admin dashboard with organization management options
And the portal should have a distinct visual identity from the main AMS portal
```

**Dependencies:**
- Authentication system implementation
- Admin portal UI design

**Notes:**
- The admin portal requires a separate URL and authentication system from the main AMS portal
- Only GWC administrators should have access to this portal
- Frontend will need to implement a separate login page and dashboard for the admin portal
- Backend will need to implement admin-specific authentication and authorization

---

### [US-USM-AP-02]: Create New Organizations

**Feature Reference:** [F-USM-AP-02]

**As a** GWC administrator,  
**I want to** create new organizations with basic information,  
**So that** new clients can be onboarded to the system.

**Acceptance Criteria:**
```gherkin
Given I am logged into the admin portal
When I navigate to the organization management section
And I click on "Create New Organization"
And I enter the required organization details (name and description)
And I submit the form
Then a new organization should be created in the system
And I should see a success confirmation message
And the new organization should appear in the organization list
```

**Dependencies:**
- US-USM-AP-01: Access Dedicated Admin Portal

**Notes:**
- Each organization must have a unique identifier in the system
- Organization creation functionality should only be available in the admin portal
- Frontend will need to implement organization creation form
- Backend will need to implement organization creation API endpoint

---

### [US-USM-AP-03]: View Organization Management Dashboard

**Feature Reference:** [F-USM-AP-03]

**As a** GWC administrator,  
**I want to** view and manage all organizations in a single interface,  
**So that** I can efficiently administer the system.

**Acceptance Criteria:**
```gherkin
Given I am logged into the admin portal
When I navigate to the organization management dashboard
Then I should see a list of all organizations with key information
And I should be able to filter and search organizations
And I should see the status of each organization
And I should have access to detailed management options for each organization
```

**Dependencies:**
- US-USM-AP-01: Access Dedicated Admin Portal
- US-USM-AP-02: Create New Organizations

**Notes:**
- The dashboard should provide a comprehensive view of all organizations
- Search and filtering capabilities are essential for managing large numbers of organizations
- Frontend will need to implement the dashboard with filtering and search functionality
- Backend will need to implement organization listing API with filtering and search capabilities

---

### [US-USM-AP-04]: Create Owner Users for Organizations

**Feature Reference:** [F-USM-AP-04]

**As a** GWC administrator,  
**I want to** create owner users for organizations,  
**So that** they can manage their organization in the main AMS portal.

**Acceptance Criteria:**
```gherkin
Given I am logged into the admin portal
And I have selected an organization
When I navigate to the user management section
And I click on "Create Owner User"
And I enter the required user details (first name, last name, email, employee ID, contact number)
And I submit the form
Then a new owner user should be created for the selected organization
And the system should send an invitation email to the new owner user
And the new owner user should be assigned the Owner role with full permissions
```

**Dependencies:**
- US-USM-AP-01: Access Dedicated Admin Portal
- US-USM-AP-02: Create New Organizations
- Role management system implementation

**Notes:**
- Owner users should have full permissions to manage their organization
- The system should support creating owner users for both SSO and non-SSO enabled organizations
- Frontend will need to implement owner user creation form
- Backend will need to implement owner user creation API and email invitation system

---

### [US-USM-AP-05]: Configure SSO Settings for Organizations

**Feature Reference:** [F-USM-AP-05]

**As a** GWC administrator,  
**I want to** configure SSO settings for organizations,  
**So that** users can authenticate using their corporate identity systems.

**Acceptance Criteria:**
```gherkin
Given I am logged into the admin portal
And I have selected an organization
When I navigate to the SSO configuration section
And I toggle SSO enablement for the organization
And I enter all required SSO configuration fields
And I test the SSO connection
And I save the configuration
Then the organization's SSO settings should be updated
And users of that organization should be able to authenticate using SSO
```

**Dependencies:**
- US-USM-AP-01: Access Dedicated Admin Portal
- US-USM-AP-02: Create New Organizations

**Notes:**
- Required SSO configuration fields include: Client ID, Client Secret, Domain, Organization ID, Authorization URL, Token URL, Redirect URL, JWKS URL, Issuer, Audience
- The system should provide a test connection feature to verify SSO configuration
- SSO settings should be updatable after initial configuration
- Frontend will need to implement SSO configuration form with test connection functionality
- Backend will need to implement SSO configuration API and integration with Auth0