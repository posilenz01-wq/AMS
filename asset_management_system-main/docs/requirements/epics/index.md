# Epics

This section contains the high-level epics that define major functional areas of the Asset Management System.

## Overview

Epics represent large bodies of work that can be broken down into multiple features and user stories. Each epic delivers significant business value and typically spans multiple sprints or releases.

## Available Epics

### [Audit Management](audit-management.md)

The Audit Management epic defines a comprehensive framework for creating, executing, and managing asset audits within the Asset Management System. It includes:

- **Audit Request Management**: System for creating and managing audit requests with specific parameters
- **Audit Task Execution**: Functionality for performing audits and recording verification results
- **Audit Lifecycle Management**: Framework for tracking audit status from creation to completion
- **Audit Notifications**: System for alerting users about pending audits and verification responsibilities

### [Asset Disposal](asset-disposal.md)

The Asset Disposal epic defines a comprehensive framework for removing assets from the active inventory through a structured request and approval process. It includes:

- **Asset Disposal Access Management**: System for controlling access to disposal functionality
- **Single Asset Disposal Process**: Functionality for disposing individual assets
- **Multi-Asset Disposal Process**: System for bulk disposal of multiple assets
- **Disposed Assets Management**: Framework for tracking and reporting on disposed assets
- **Asset Disposal Workflow Integration**: Integration with approval workflows for disposal requests

### [Workflow Management](workflow-management.md)

The Workflow Management epic defines a comprehensive framework for configuring and executing approval workflows within the Asset Management System. It includes:

- **Workflow Definition Framework**: Tools for creating and configuring workflow templates
- **Condition Builder System**: Functionality for creating conditions that trigger workflows
- **Multi-level Approval Configuration**: System for configuring approval levels, modes, and SLAs
- **Workflow Execution and Tracking**: Functionality for processing workflow tasks and tracking status
- **Specialized Workflow Templates**: Pre-configured workflows for common asset management processes

### [User Management](user-management.md)

The User Management epic defines a comprehensive framework for managing organizations, users, roles, and permissions across the Asset Management System. It includes:

- **Admin Portal Management**: Dedicated portal for GWC administrators to manage organizations
- **Organization Management**: Functionality to create and configure organizations
- **SSO Integration**: Framework for connecting organization identity providers
- **User Role Management**: System for defining custom roles with specific permissions
- **User Management**: Functionality for creating and managing users
- **Asset Access Control**: System for restricting asset visibility based on roles

### [Schedule Management](schedule-management.md)

The Schedule Management epic defines a comprehensive framework for creating and managing scheduled activities within the Asset Management System. It includes:

- **Schedule Master Data Management**: System for managing activity types and user groups
- **Schedule Template Management**: Tools for creating cost and checklist templates
- **Schedule Definition and Configuration**: Functionality for creating and configuring schedules
- **Schedule Activity Management**: System for generating, executing, and tracking scheduled activities

### [Asset Transfer](asset-transfer.md)

The Asset Transfer epic defines a comprehensive framework for moving assets from one location to another through a structured request and approval process. It includes:

- **Asset Transfer Access Management**: System for controlling access to transfer functionality
- **Single Asset Transfer Process**: Functionality for transferring individual assets
- **Multi-Asset Transfer Process**: System for bulk transfer of multiple assets
- **Asset Transfer Workflow Integration**: Integration with approval workflows for transfer requests

### [Depreciation Module](depreciation-module.md)

The Depreciation Module epic defines a comprehensive framework for managing asset depreciation throughout the asset lifecycle. It includes:

- **Automatic Depreciation Schedules**: System for generating and managing depreciation schedules
- **Batch Depreciation Processing**: Functionality for processing multiple assets efficiently
- **Depreciation Calculation Engine**: Core system implementing straight-line depreciation methodology
- **Asset Revaluation**: System for managing asset value adjustments and depreciation impacts
- **Financial System Integration**: Framework for connecting with ERP and accounting systems

### [Dashboard Reporting](dashboard-reporting.md)

The Dashboard Reporting epic defines a comprehensive framework for visualizing key metrics and data through charts and graphs within the Asset Management System. It includes:

- **Dashboard Visualization Framework**: Core system for displaying charts based on user permissions
- **Asset Status Visualization**: Charts showing asset status, condition, location, and category distributions
- **Activity Metrics Visualization**: Visualizations for tracking SLA adherence in activities
- **Asset Disposal Visualization**: Charts tracking asset disposal metrics over time
- **Asset Transfer Visualization**: Visualizations showing asset transfer patterns
- **Dashboard Customization**: Functionality for creating personalized dashboard views

### [RFID Integration](rfid-integration.md)

The RFID Integration epic defines a comprehensive framework for implementing and utilizing RFID technology within the Asset Management System to automate asset tracking, enhance visibility, and improve operational efficiency. It includes:

- **RFID Reader Infrastructure Management**: Setup, configuration, and maintenance of both fixed and handheld RFID readers
- **Asset Movement Tracking**: Tracking of assets as they move between locations using RFID technology
- **Warehouse Asset Monitoring**: Monitoring of assets within warehouses using fixed RFID readers
- **RFID-Enhanced Operations**: Integration of RFID technology with existing operational processes
- **RFID Reporting and Analytics**: Reporting and analytics capabilities related to RFID data

### [Fixed RFID Reader Infrastructure Enhancement](rfid-fixed-reader-enhancement.md)

The Fixed RFID Reader Infrastructure Enhancement epic focuses on enhancing the fixed RFID reader infrastructure to support advanced asset tracking capabilities. It includes:

- **Enhanced Reader Master Management**: Expanded reader configuration with additional parameters
- **Vehicle Master Management**: System for registering and managing vehicles used in asset transfers
- **Reader Authentication and Security**: Implementation of authentication mechanisms for readers
- **Reader Categorization**: Ability to categorize readers by type for different tracking scenarios

### [Asset Transfer RFID Tracking Enhancement](rfid-asset-transfer-enhancement.md)

The Asset Transfer RFID Tracking Enhancement epic enhances the asset transfer process with RFID tracking capabilities. It includes:

- **Movement Tracking Options**: New options in asset transfer for enabling RFID tracking
- **Automated Status Updates**: Automatic updating of transfer status based on RFID scans
- **Transfer Status Flow Enhancement**: Comprehensive status flow for transfers with RFID tracking
- **Tracking History**: Detailed movement history with location, reader, and timestamp information
- **Validation Improvements**: Enhanced validations for transfer requests with RFID tracking

### [Schedule and Activity RFID Integration](rfid-schedule-activity-integration.md)

The Schedule and Activity RFID Integration epic integrates RFID tracking with scheduled and one-off activities. It includes:

- **Schedule Enhancement**: Asset movement tracking options for scheduled activities
- **Activity Lifecycle Modification**: Modified activity lifecycle for activities with asset movement
- **One-Off Activity Enhancement**: Asset movement tracking for one-off activities
- **Movement Validation**: Validation of asset movements against open activities
- **Force Closure Options**: Ability to force-close activities when normal processes are missed

### [Warehouse RFID Monitoring System](rfid-warehouse-monitoring.md)

The Warehouse RFID Monitoring System epic implements RFID-based monitoring in warehouses. It includes:

- **Parent-Child Asset Relationship**: Implementation of parent-child relationships between assets
- **Asset Location Verification**: Continuous monitoring of asset locations within warehouses
- **Scanning Process Configuration**: Configuration of scanning thresholds and frequencies
- **Location Mismatch Highlighting**: Visual highlighting of location mismatches
- **Last Scan Information**: Maintenance of last scanned location and timestamp information

### [RFID Reporting and Analytics Enhancement](rfid-reporting-analytics.md)

The RFID Reporting and Analytics Enhancement epic enhances reporting and analytics capabilities for RFID-tracked assets. It includes:

- **Reader-wise Asset Report**: Reports showing assets scanned by each reader
- **Unregistered Asset Movement Report**: Reports listing unauthorized asset movements
- **Asset Location Mismatch Report**: Reports showing location discrepancies
- **Historical Movement Tracking**: Comprehensive tracking history for assets and vehicles
- **Analytics Capabilities**: Tools to analyze movement patterns and identify optimization opportunities

### [Handheld RFID Reader Enhancement](rfid-handheld-reader.md)

The Handheld RFID Reader Enhancement epic enhances the capabilities of handheld RFID readers for mobile asset operations. It includes:

- **Device Registration**: Enhanced registration process for handheld RFID readers
- **Pairing Mechanism**: Streamlined pairing between handheld readers and mobile applications
- **Asset Transfer Integration**: Integration with the asset transfer process for field operations
- **Asset Disposal Integration**: Integration with the asset disposal process for verification
- **Audit Integration**: Integration with the audit process for efficient asset verification

## Epic Structure

Each epic document follows a consistent structure:

1. **Description**: Overview of the epic and its purpose
2. **Business Value**: The value the epic delivers to the organization
3. **Stakeholders**: Key stakeholders impacted by the epic
4. **Size**: Relative size and complexity of the epic
5. **User Stories**: Key user stories associated with the epic
6. **Dependencies and Constraints**: Related epics and limitations

## Traceability

Each epic is linked to its source requirements document and can be traced to its constituent features and user stories.