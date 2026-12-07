# Features Extraction Summary

This document summarizes the process of extracting features from the requirements documents for the Asset Management System.

## Overview

Features are extracted from the requirements documents and organized by epic. Each feature is assigned a unique identifier and includes a detailed description, user stories, acceptance criteria, dependencies, and priority.

## Extraction Process

1. **Requirements Analysis**: The requirements documents are analyzed to understand the scope and user needs.
2. **Feature Identification**: Explicit and implicit features are identified from the requirements.
3. **Feature Structuring**: Each feature is structured with a clear definition and acceptance criteria.
4. **Dependency Identification**: Dependencies between features are identified.
5. **Feature Organization**: Features are organized logically by epic and category.

## Extracted Features

### User Management Features

The User Management features were extracted from the following documents:
- AMS User Management v0 3.docx
- docs/requirements/epics/user-management.md

The features were organized into the following categories:
1. **Admin Portal Features**: Features related to the dedicated admin portal for GWC administrators
2. **Organization Management Features**: Features for creating and configuring organizations
3. **SSO Integration Features**: Features for connecting organization identity providers
4. **User Role Management Features**: Features for defining custom roles with specific permissions
5. **User Management Features**: Features for creating and managing users
6. **Asset Access Control Features**: Features for restricting asset visibility based on roles

A total of 34 features were extracted for the User Management epic:
- 5 Admin Portal features
- 5 Organization Management features
- 6 SSO Integration features
- 7 User Role Management features
- 8 User Management features
- 5 Asset Access Control features

### Workflow Management Features

The Workflow Management features were extracted from the workflow management requirements documents and organized into categories. Details can be found in the [Workflow Management Features](features/workflow-management/index.md) documentation.

## Feature ID Structure

Each feature is assigned a unique identifier based on its epic and category:

- **F-AIM-##**: Asset Information Management features
- **F-ATG-##**: Asset Tagging and RFID Integration features
- **F-ATT-##**: Asset Transfer and Tracking features
- **F-WFM-##**: Workflow Management features
- **F-AUD-##**: Asset Audit with RFID features
- **F-DEP-##**: Depreciation Module features
- **F-DAR-##**: Dashboard and Reporting features
- **F-MOB-##**: Mobile Application features
- **F-FRD-##**: Fixed RFID Reader Asset Tracking features
- **F-FPI-##**: Floor Plan Integration features
- **F-AMH-##**: Asset Maintenance and Help Desk features
- **F-INV-##**: Inventory Management features
- **F-SEC-##**: Security and Compliance features
- **F-USM-##**: User Management features (with subcategories AP, OM, SSO, RM, UM, AAC)

## Traceability

Each feature is mapped to its corresponding epic to maintain traceability and ensure comprehensive coverage of requirements. The features are also linked to specific user stories from the epics.

## Next Steps

1. **Feature Refinement**: Continue to refine features based on stakeholder feedback.
2. **Technical Specifications**: Develop detailed technical specifications for high-priority features.
3. **Implementation Planning**: Plan the implementation of features based on priority and dependencies.