# User Management Tasks

## Overview
These tasks cover the implementation of user management features for the Asset Management System, focusing on role management, permissions, and access control. Each task breaks down the user stories into detailed backend and frontend implementation steps.

## Role Management Tasks
- [Create Custom Roles](./US-USM-RM-01-create-custom-roles.md)
- [Assign Category Access to Roles](./US-USM-RM-02-assign-category-access.md)
- [Assign Location Access to Roles](./US-USM-RM-03-assign-location-access.md)
- [Configure Asset Status Visibility](./US-USM-RM-04-configure-asset-status-visibility.md)
- [Configure Granular Permissions](./US-USM-RM-05-configure-granular-permissions.md)
- [View Role Management Dashboard](./US-USM-RM-06-view-role-management-dashboard.md)
- [Use System-Defined Roles](./US-USM-RM-07-use-system-defined-roles.md)
- [Role Management](./US-USM-RM-08-role-management.md)
This section contains tasks related to user management in the Asset Management System.

## Overview
User management is a critical component of the Asset Management System, enabling administrators to create, invite, and manage users with appropriate roles and permissions. The system integrates with Auth0 for authentication and authorization. Note that Auth0 uses "org_id" in its API responses and metadata, which we consistently map to "company_id" in our local database.

## User Management Tasks
- [User Record Insertion](./US-UM-01-user-record-insertion.md) - Tasks for creating and inviting users to the system
- [User Activation Workflow](./US-UM-02-user-activation-workflow.md) - Tasks for tracking user invitation status and activation process

## Related Documentation
- [Auth0 Setup](../../../auth0-setup.md)
- [User Management Features](../../features/user-management/index.md)
