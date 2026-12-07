# Features Overview

This directory contains detailed feature specifications for the Asset Management System.

## Feature Collections

### Audit Management
- [Audit Management Features](audit-management/index.md)
  - Comprehensive audit request creation, task execution, and lifecycle management
  - Organized into categories for audit requests, task execution, lifecycle management, and notifications

### Workflow Management
- [Workflow Management Features](workflow-management/index.md)
  - Comprehensive workflow definition, configuration, and tracking capabilities
  - Organized into categories for different aspects of workflow management

### User Management
- [User Management Features](user-management.md)
  - Comprehensive organization, user, role, and permission management
  - Features for SSO integration and asset access control

### Asset Transfer
- [Asset Transfer Features](asset-transfer/index.md)
  - Comprehensive asset transfer functionality for single and multiple assets
  - Organized into categories for access management, transfer processes, and workflow integration

### Asset Disposal
- [Asset Disposal Features](asset-disposal/index.md)
  - Comprehensive asset disposal functionality for single and multiple assets
  - Organized into categories for access management, disposal processes, disposed assets management, and workflow integration

### Depreciation Module
- [Depreciation Module Features](depreciation-module/index.md)
  - Comprehensive depreciation calculation engine with asset parameters management, NBV calculation, and disposal integration
  - Organized into categories for asset parameters, calculation engine, NBV calculation, disposal integration, and reporting

### Dashboard Reporting
- [Dashboard Reporting Features](dashboard-reporting/index.md)
  - Comprehensive dashboard visualization framework with charts for asset status, activities, disposals, and transfers
  - Organized into categories for visualization framework, asset status, activity metrics, asset disposal, asset transfer, and dashboard customization

### RFID Integration
- [RFID Integration Features](rfid-integration.md)
  - Comprehensive RFID technology integration for automated asset tracking and monitoring
  - Organized into categories for reader infrastructure, asset movement tracking, warehouse monitoring, operational enhancements, and reporting

### RFID Edge Gateway
- [RFID Edge Gateway Features](rfid-edge-gateway/index.md)
  - Standalone edge gateway for Morx CR20 UHF RFID readers
  - Organized into categories for authentication, configuration, reader communication, MQTT publishing, web interface, logging, and deployment

### Fixed RFID Reader Infrastructure Enhancement
- [Fixed RFID Reader Infrastructure Enhancement Features](rfid-fixed-reader-enhancement/index.md)
  - Enhanced reader master management, vehicle master management, and reader authentication
  - Organized into categories for edge device management, vehicle master management, and reader authentication and security

### Asset Transfer RFID Tracking Enhancement
- [Asset Transfer RFID Tracking Enhancement Features](rfid-asset-transfer-enhancement/index.md)
  - Enhanced asset transfer process with RFID tracking capabilities
  - Organized into categories for movement tracking configuration, automated status updates, and transfer history tracking

### Schedule and Activity RFID Integration
- [Schedule and Activity RFID Integration Features](rfid-schedule-activity-integration/index.md)
  - Integration of RFID tracking with scheduled and one-off activities
  - Organized into categories for schedule enhancement, activity lifecycle management, and one-off activity enhancement

### Warehouse RFID Monitoring System
- [Warehouse RFID Monitoring System Features](rfid-warehouse-monitoring/index.md)
  - RFID-based monitoring in warehouses for asset location tracking
  - Organized into categories for parent-child asset management, location monitoring, and scanning configuration

### RFID Reporting and Analytics Enhancement
- [RFID Reporting and Analytics Enhancement Features](rfid-reporting-analytics/index.md)
  - Enhanced reporting and analytics capabilities for RFID-tracked assets
  - Organized into categories for reader-based reporting, movement analysis, and location verification reporting

### Handheld RFID Reader Enhancement
- [Handheld RFID Reader Enhancement Features](rfid-handheld-reader/index.md)
  - Enhanced capabilities of handheld RFID readers for mobile asset operations
  - Organized into categories for device management, mobile integration, and operational integration

## Feature Organization

Features are organized by epic and categorized to provide a clear understanding of the system's capabilities. Each feature document includes:
- Unique feature identifier
- Detailed description
- User stories
- Acceptance criteria
- Dependencies
- Priority

- **F-AIM-##**: Asset Information Management features
- **F-ATG-##**: Asset Tagging and RFID Integration features
- **F-ATT-##**: Asset Transfer and Tracking features
- **F-ATR-##**: Asset Transfer features (with subcategories for access management, single transfer, multi-asset transfer, and workflow integration)
- **F-ADP-##**: Asset Disposal features (with subcategories for access management, single disposal, multi-asset disposal, disposed assets management, and workflow integration)
- **F-WFM-##**: Workflow Management features
- **F-AUD-##**: Asset Audit with RFID features
- **F-DEP-##**: Depreciation Module features
- **F-DAR-##**: Dashboard and Reporting features
- **F-DVF-##**: Dashboard Visualization Framework features
- **F-ASV-##**: Asset Status Visualization features
- **F-AMV-##**: Activity Metrics Visualization features
- **F-ADV-##**: Asset Disposal Visualization features
- **F-ATV-##**: Asset Transfer Visualization features
- **F-DCU-##**: Dashboard Customization features
- **F-MOB-##**: Mobile Application features
- **F-FRD-##**: Fixed RFID Reader Asset Tracking features
- **F-FPI-##**: Floor Plan Integration features
- **F-AMH-##**: Asset Maintenance and Help Desk features
- **F-INV-##**: Inventory Management features
- **F-SEC-##**: Security and Compliance features
- **F-USM-##**: User Management features (with subcategories AP, OM, SSO, RM, UM, AAC)
- **F-SCH-##**: Schedule Management features (with subcategories MD, TM, DC, AM)
- **F-RFI-##**: RFID Integration features
- **F-RFR-##**: Fixed RFID Reader Infrastructure Enhancement features
- **F-RTA-##**: Asset Transfer RFID Tracking Enhancement features
- **F-RSI-##**: Schedule and Activity RFID Integration features
- **F-RWM-##**: Warehouse RFID Monitoring System features
- **F-RRA-##**: RFID Reporting and Analytics Enhancement features
- **F-RHR-##**: Handheld RFID Reader Enhancement features
- **F-REG-##**: RFID Edge Gateway features

- Features are extracted from requirement documents
- Each feature is linked to a specific epic
- Features are continuously refined based on stakeholder feedback

## Traceability

- **H (High)**: Critical features that must be implemented for the system to be functional
- **M (Medium)**: Important features that should be implemented if possible
- **L (Low)**: Desirable features that could be implemented if resources allow

## Epic-Feature Mapping

Each feature is mapped to its corresponding epic to maintain traceability and ensure comprehensive coverage of requirements.

## Feature List

- [Asset Information Management Features](asset-information-management.md)
- [Asset Tagging and RFID Integration Features](asset-tagging-rfid.md)
- [Asset Transfer and Tracking Features](asset-transfer-tracking.md)
- [Asset Transfer Features](asset-transfer/index.md)
- [Asset Disposal Features](asset-disposal/index.md)
- [Asset Audit with RFID Features](asset-audit.md)
- [Audit Management Features](audit-management/index.md)
- [Depreciation Module Features](depreciation-module.md)
- [Depreciation Module Detailed Features](depreciation-module/index.md)
- [Dashboard and Reporting Features](dashboard-reporting/index.md)
- [Mobile Application Features](mobile-application.md)
- [Fixed RFID Reader Asset Tracking Features](fixed-rfid-reader.md)
- [Floor Plan Integration Features](floor-plan-integration.md)
- [Asset Maintenance and Help Desk Features](maintenance-helpdesk.md)
- [Inventory Management Features](inventory-management.md)
- [Security and Compliance Features](security-compliance.md)
- [Workflow Management Features](workflow-management/index.md)
- [User Management Features](user-management.md)
- [Schedule Management Features](schedule-management/index.md)
- [RFID Integration Features](rfid-integration.md)
- [RFID Edge Gateway Features](rfid-edge-gateway/index.md)
- [Fixed RFID Reader Infrastructure Enhancement Features](rfid-fixed-reader-enhancement/index.md)
- [Asset Transfer RFID Tracking Enhancement Features](rfid-asset-transfer-enhancement/index.md)
- [Schedule and Activity RFID Integration Features](rfid-schedule-activity-integration/index.md)
- [Warehouse RFID Monitoring System Features](rfid-warehouse-monitoring/index.md)
- [RFID Reporting and Analytics Enhancement Features](rfid-reporting-analytics/index.md)
- [Handheld RFID Reader Enhancement Features](rfid-handheld-reader/index.md)


## Detailed Technical Specifications

For comprehensive technical specifications of selected features, including implementation plans, technical architecture, data models, API endpoints, and UI/UX specifications, please refer to:

- [Detailed Feature Specifications](../detailed_features/index.md)
