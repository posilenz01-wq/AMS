# User Management Epics

This document contains the epics extracted from the AMS User Management Requirements document. These epics define the high-level functionality for the user management framework in the Asset Management System.

## Epic Overview

The user management framework in AMS is designed to provide a comprehensive solution for managing organizations, users, roles, and permissions across two main portals: the Admin Portal (for GWC users) and the Main AMS Portal (for organization users). The framework enables organization-specific user management with role-based access control and optional SSO integration.

## Epics

### EPIC: Admin Portal Management

**DESCRIPTION:** Implement a dedicated admin portal for GWC users to manage organizations, configure SSO settings, and create owner users. This portal will be separate from the main AMS portal and will have restricted access.

**BUSINESS VALUE:** 
- Provides centralized administration of organizations
- Ensures secure separation between administrative and operational functions
- Enables efficient organization onboarding and configuration
- Supports governance through controlled access to administrative functions

**STAKEHOLDERS:** 
- GWC Administrators
- System Administrators
- Security Officers
- Organization Owners

**SIZE:** Medium (Moderate complexity, focused implementation effort)

**USER STORIES:**
- As a GWC administrator, I want to access a dedicated admin portal so that I can manage organizations separately from the main AMS portal
- As a GWC administrator, I want to create organizations with basic information so that new clients can be onboarded to the system
- As a GWC administrator, I want to configure SSO settings for organizations so that users can authenticate using their corporate identity systems
- As a GWC administrator, I want to create owner users for organizations so that they can manage their organization in the main AMS portal
- As a GWC administrator, I want to view and manage all organizations in a single interface so that I can efficiently administer the system

### EPIC: Organization Management

**DESCRIPTION:** Develop comprehensive organization management functionality that allows administrators to create and configure organizations with specific details, logos, and SSO settings. The system will support flat organization structures without parent-child relationships.

**BUSINESS VALUE:**
- Enables efficient client onboarding
- Provides clear organization identification through logos and descriptions
- Supports flexible authentication options (SSO or local)
- Ensures proper organization data isolation

**STAKEHOLDERS:**
- GWC Administrators
- Organization Owners
- System Administrators
- Security Officers

**SIZE:** Small (Low complexity, focused implementation effort)

**USER STORIES:**
- As a GWC administrator, I want to create organizations with name and description so that they can be properly identified in the system
- As a GWC administrator, I want to upload organization logos so that users can visually identify their organization
- As a GWC administrator, I want to enable/disable SSO for organizations so that I can configure the appropriate authentication method
- As a GWC administrator, I want to set organization status so that I can control which organizations are active in the system
- As a GWC administrator, I want to manage organizations without parent-child relationships so that the system remains simple and flat

### EPIC: SSO Integration

**DESCRIPTION:** Implement a flexible SSO integration framework that allows organizations to connect their identity providers to AMS. The system will support configurable SSO settings, user directory search, and seamless authentication flows.

**BUSINESS VALUE:**
- Enhances security through integration with corporate identity systems
- Improves user experience with simplified login processes
- Reduces administrative overhead for user management
- Ensures consistent user identity across systems

**STAKEHOLDERS:**
- GWC Administrators
- Organization IT Administrators
- Security Officers
- End Users

**SIZE:** Large (High complexity, significant implementation effort)

**USER STORIES:**
- As a GWC administrator, I want to configure SSO settings for organizations so that users can authenticate using their corporate identity systems
- As a GWC administrator, I want to test SSO connections so that I can verify the configuration is working correctly
- As an organization user, I want to log in with SSO so that I don't need to remember separate credentials for AMS
- As a GWC administrator, I want to search for users in the organization's directory so that I can easily add them to AMS
- As a system administrator, I want SSO-enabled organizations to have a "Log in with SSO" option so that users can choose the appropriate authentication method

### EPIC: User Role Management

**DESCRIPTION:** Create a comprehensive role management system that allows organization owners to define custom roles with specific permissions, category access, location access, and asset status visibility. The system will support both system-defined and custom roles.

**BUSINESS VALUE:**
- Enables fine-grained access control based on organizational needs
- Ensures users only access appropriate data and functions
- Supports organizational security policies through permission management
- Provides flexibility to adapt to different organizational structures

**STAKEHOLDERS:**
- Organization Owners
- Department Managers
- Security Officers
- End Users

**SIZE:** Medium (Moderate complexity, focused implementation effort)

**USER STORIES:**
- As an organization owner, I want to create custom roles with specific names and descriptions so that I can organize users based on their responsibilities
- As an organization owner, I want to assign category access to roles so that users can only view and manage assets in specific categories
- As an organization owner, I want to assign location access to roles so that users can only view and manage assets in specific locations
- As an organization owner, I want to assign asset status visibility to roles so that users can only view assets with specific statuses
- As an organization owner, I want to configure granular permissions for roles so that I can control exactly what actions users can perform
- As an organization owner, I want to view and manage all roles in my organization so that I can maintain appropriate access control

### EPIC: User Management

**DESCRIPTION:** Implement a comprehensive user management system that supports both manual user creation and SSO-based user provisioning. The system will allow assigning users to roles, departments, and locations, with support for reporting hierarchies.

**BUSINESS VALUE:**
- Enables efficient user onboarding and management
- Supports organizational structures through department and location assignments
- Ensures appropriate access control through role assignments
- Provides flexibility for both SSO and non-SSO organizations

**STAKEHOLDERS:**
- Organization Owners
- Department Managers
- HR Personnel
- End Users

**SIZE:** Medium (Moderate complexity, focused implementation effort)

**USER STORIES:**
- As an organization owner, I want to create users with basic information so that they can access the AMS system
- As an organization owner, I want to assign roles to users so that they have appropriate permissions
- As an organization owner, I want to assign users to departments so that they are properly organized in the system
- As an organization owner, I want to assign users to locations so that they can access location-specific assets
- As an organization owner, I want to set reporting managers for users so that approval workflows can follow the organizational hierarchy
- As an organization owner, I want to invite users to the system so that they can set up their accounts
- As a system administrator, I want SSO-enabled organizations to automatically create user profiles for authenticated users so that user management is simplified

### EPIC: Asset Access Control

**DESCRIPTION:** Develop an asset access control system that restricts asset visibility and management based on user roles, categories, locations, and asset statuses. The system will ensure users can only view and manage assets appropriate to their role and organizational position.

**BUSINESS VALUE:**
- Ensures data security through appropriate access restrictions
- Simplifies user experience by showing only relevant assets
- Supports organizational data segregation policies
- Prevents unauthorized access to sensitive asset information

**STAKEHOLDERS:**
- Organization Owners
- Asset Managers
- Department Managers
- End Users
- Security Officers

**SIZE:** Medium (Moderate complexity, focused implementation effort)

**USER STORIES:**
- As a user, I want to view only assets in categories assigned to my role so that I'm not overwhelmed with irrelevant information
- As a user, I want to view only assets in locations assigned to my role so that I can focus on my area of responsibility
- As a user, I want to view only assets with statuses visible to my role so that I see only relevant assets
- As a user, I want to create assets only in categories, locations, and departments assigned to my role so that I stay within my area of responsibility
- As an organization owner, I want asset access to be automatically restricted based on user roles so that I don't need to configure access for each user individually

## Dependencies and Constraints

### Dependencies
- User authentication system for both SSO and non-SSO login
- Organization management system for organization-specific data isolation
- Role-based permission system for access control
- Asset management system for applying access restrictions

### Constraints
- No parent-child relationships for organizations in the initial implementation
- Limited to flat organization structures
- SSO integration limited to specified identity provider protocols
- Initial implementation focuses on specified permissions and access controls