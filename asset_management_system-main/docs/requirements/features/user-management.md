# User Management Features

This document provides an overview of the features related to the User Management epic in the Asset Management System. For detailed features, please refer to the specific feature categories in the user-management directory.

## Feature Overview

The User Management framework in AMS is designed to provide a comprehensive solution for managing organizations, users, roles, and permissions across two main portals: the Admin Portal (for GWC users) and the Main AMS Portal (for organization users). The framework enables organization-specific user management with role-based access control and optional SSO integration.

## Feature Categories

The User Management features are organized into the following categories:

1. [Admin Portal Features](user-management/admin-portal.md) - Features related to the dedicated admin portal for GWC administrators
2. [Organization Management Features](user-management/organization-management.md) - Features for creating and configuring organizations
3. [SSO Integration Features](user-management/sso-integration.md) - Features for connecting organization identity providers
4. [User Role Management Features](user-management/role-management.md) - Features for defining custom roles with specific permissions
5. [User Management Features](user-management/user-management.md) - Features for creating and managing users
6. [Asset Access Control Features](user-management/asset-access-control.md) - Features for restricting asset visibility based on roles

## Feature ID Structure

User Management features follow this ID structure:

- **F-USM-AP-##**: Admin Portal features
- **F-USM-OM-##**: Organization Management features
- **F-USM-SSO-##**: SSO Integration features
- **F-USM-RM-##**: Role Management features
- **F-USM-UM-##**: User Management features
- **F-USM-AAC-##**: Asset Access Control features

## Key Features Summary

### Admin Portal
- Dedicated portal for GWC administrators
- Organization creation and management
- SSO configuration
- Owner user creation

### Organization Management
- Organization profile management
- Logo management
- Status management
- Authentication configuration
- Flat organization structure

### SSO Integration
- SSO configuration management
- Connection testing
- Authentication flow
- User directory search
- Automatic user profile creation

### User Role Management
- Custom role creation
- Category, location, and status access assignment
- Granular permission configuration
- System-defined roles

### User Management
- User profile creation
- Role, department, and location assignment
- Reporting hierarchy configuration
- User invitation system
- Multi-organization user support

### Asset Access Control
- Category, location, and status-based asset visibility
- Role-based asset creation restrictions
- Automatic access restriction enforcement

## Traceability

Each feature is mapped to the [User Management Epic](../epics/user-management.md) and can be traced to specific user stories and requirements in the original documentation.