# User Management Epic Extraction Summary

## Source Document
- **Document**: AMS User Management v0.3
- **Date**: June 2025
- **Version**: 0.3

## Document Analysis

### Key Objectives
The user management requirements document outlines the functional requirements for a comprehensive user management framework in the Asset Management System (AMS). The primary objective is to provide a solution for managing organizations, users, roles, and permissions across two main portals: the Admin Portal (for GWC users) and the Main AMS Portal (for organization users).

### Document Structure
The document is organized into several key sections:
1. Objective - Outlining the purpose of the user management framework
2. Solution Overview - Providing a high-level view of the two-portal approach
3. Admin Portal - Detailing organization management and SSO configuration
4. Main AMS Portal - Describing role and user management within organizations
5. Asset Access Control - Explaining how asset visibility is restricted based on roles

### Key Insights
- The system uses two separate portals: Admin Portal for GWC users and Main AMS Portal for organization users
- Organizations are created and managed in the Admin Portal with optional SSO integration
- The system supports flat organization structures without parent-child relationships
- Roles are defined with specific permissions, category access, location access, and asset status visibility
- Users can be created manually or through SSO authentication
- Asset visibility is restricted based on user roles and assigned categories/locations

## Epic Extraction Process

### Methodology
1. Analyzed the document to identify key functional areas
2. Grouped related requirements into logical epics
3. Defined clear boundaries between epics
4. Ensured comprehensive coverage of all requirements
5. Validated epics against business objectives

### Extracted Epics
From the requirements document, the following epics were identified:

1. **Admin Portal Management**
   - Dedicated portal for GWC administrators to manage organizations
   - Includes organization creation, SSO configuration, and owner user management

2. **Organization Management**
   - Functionality to create and configure organizations with specific details
   - Includes organization naming, logo upload, and status management

3. **SSO Integration**
   - Framework for connecting organization identity providers to AMS
   - Includes SSO configuration, testing, and user directory integration

4. **User Role Management**
   - System for defining custom roles with specific permissions
   - Includes category, location, and asset status access control

5. **User Management**
   - Functionality for creating and managing users with different access levels
   - Supports both manual user creation and SSO-based user provisioning

6. **Asset Access Control**
   - System for restricting asset visibility based on user roles
   - Ensures users only see assets in their assigned categories and locations

### Mapping to Requirements
Each epic was carefully mapped to specific sections of the requirements document:

| Epic | Requirements Sections |
|------|----------------------|
| Admin Portal Management | Admin Portal (p.2), Solution Overview (p.2) |
| Organization Management | Organization (p.2-3) |
| SSO Integration | SSO Settings (p.3-4), SSO Enabled Organization (p.5-6) |
| User Role Management | Roles (p.4-5) |
| User Management | Owner (p.3), Users (p.5-6), Non SSO Enabled Organizations (p.5) |
| Asset Access Control | View Assets (Asset Listing) (p.6) |

## Business Value Assessment

### Primary Value Drivers
- **Security and Access Control**: Ensures appropriate data access based on user roles
- **Organizational Flexibility**: Supports different authentication methods (SSO or local)
- **Administrative Efficiency**: Provides centralized organization management
- **User Experience**: Simplifies login process through SSO integration
- **Governance and Compliance**: Enables fine-grained permission control

### Stakeholder Benefits
- **GWC Administrators**: Gain centralized control over organization management
- **Organization Owners**: Receive tools to manage users and roles within their organization
- **IT Administrators**: Benefit from SSO integration for simplified user management
- **Department Managers**: Get ability to control access based on organizational structure
- **End Users**: Experience appropriate access to relevant assets and functions

## Constraints and Limitations

### Identified Constraints
- No parent-child relationships for organizations in the initial implementation
- Limited to flat organization structures
- SSO integration limited to specified identity provider protocols
- Initial implementation focuses on specified permissions and access controls

### Future Considerations
- Support for hierarchical organization structures
- Enhanced SSO capabilities with additional identity providers
- More granular permission controls
- Advanced user provisioning and lifecycle management

## Conclusion
The extracted epics provide a comprehensive framework for implementing the user management requirements outlined in the document. They establish a flexible system that supports both SSO and non-SSO organizations while ensuring appropriate access control through role-based permissions. The two-portal approach clearly separates administrative functions from day-to-day operations, providing a secure and efficient user management solution.