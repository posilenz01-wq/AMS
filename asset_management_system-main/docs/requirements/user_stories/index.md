# User Stories

This directory contains user stories extracted from the detailed feature specifications. Each document provides clear, concise, and actionable user stories written in the standard format:

As a [type of user], I want to [do something], so that [I achieve some goal].

## Available User Stories

- [F-AIM-01: Asset Lifecycle Management User Stories](asset-lifecycle-management.md) - User stories covering asset acquisition, deployment, utilization, maintenance, disposal, and history tracking.
- [F-AIM-02: Master Data Management User Stories](master-data-management.md) - User stories covering asset master data, manufacturer and model management, location registry, warranty management, document management, and data governance.
- [F-AIM-03: Asset Attribute Management User Stories](asset-attribute-management.md) - User stories covering core attribute management, custom fields, bulk updates, search and filtering, and integration with other modules.
- [F-WFM-01: Workflow Management User Stories](workflow-management.md) - User stories covering workflow creation, execution, monitoring, and specialized workflow processes for different asset-related events.
- [F-USM: User Management User Stories](user-management/index.md) - User stories covering admin portal, organization management, SSO integration, role management, user management, and asset access control.
- [F-SCH: Schedule Management User Stories](schedule-management/index.md) - User stories covering activity type management, user group management, template management, schedule definition, and activity management.
- [F-ATR: Asset Transfer User Stories](asset-transfer/index.md) - User stories covering access management, single asset transfer, multi-asset transfer, and workflow integration for asset transfers.
- [F-ADP: Asset Disposal User Stories](asset-disposal/index.md) - User stories covering access management, single asset disposal, multi-asset disposal, disposed assets management, and workflow integration for asset disposals.
- [F-ADM: Audit Management User Stories](audit-management/index.md) - User stories covering audit request management, audit task execution, audit lifecycle management, and audit notifications.
- [F-DRP: Dashboard Reporting User Stories](dashboard-reporting/index.md) - User stories covering dashboard visualization framework, asset status visualization, activity metrics visualization, asset disposal visualization, asset transfer visualization, and dashboard customization.
- [F-DEP: Depreciation Module User Stories](depreciation-module/index.md) - User stories covering asset parameters management, depreciation calculation engine, net book value calculation, disposal integration, and reporting and analytics.
- [F-FPI: Floor Plan Integration User Stories](floor-plan-integration/index.md) - User stories covering floor plan import and management, asset location assignment, real-time tracking and visualization, layer and zone management, reporting and analytics, security and access control, and enterprise integration.

### RFID Enhancement User Stories

- [RFID Edge Device User Stories](rfid-edge-device/index.md) - User stories covering RFID reader configuration, SDK implementation, and data transmission to middleware.
- [RFID Edge Gateway User Stories](rfid-edge-gateway/index.md) - User stories covering Auth0 authentication, configuration management, reader communication, MQTT publishing, web interface, logging, and deployment.
- [RFID Middleware User Stories](rfid-middleware/index.md) - User stories covering data deduplication/normalization, JSON conversion, and message queuing.
- [RFID Django Integration User Stories](rfid-django-integration/index.md) - User stories covering message processing, event association, record updates, and workflow completion.

## Upcoming User Stories

The following features are planned for user story extraction:

- F-AIM-04: Hierarchy and Relationship Management
- F-AIM-05: Customization and Flexibility
- F-AIM-06: Warranty and Permit Management
- F-AIM-07: Integration Capabilities