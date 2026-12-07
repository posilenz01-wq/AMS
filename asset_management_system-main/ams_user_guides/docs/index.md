# Asset Management System (AMS) — User Guide 

**Version:** 1.0 &nbsp;|&nbsp; **Last Updated:** 2026-11-11 &nbsp;|&nbsp; **Classification:** Internal — All Users

---

## Welcome

The **Asset Management System (AMS)** is an enterprise-grade, multi-tenant platform that manages the complete lifecycle of organizational assets — from acquisition through depreciation to disposal. This documentation set provides step-by-step instructions for every module, the business rules behind each screen (why a button, status or restriction behaves the way it does), field-level validation rules, and master-data dependency maps.

> **Tip:** the **Help (?)** icon in the application header opens this guide in a new tab on the chapter that matches the screen you are on.

---

## Documentation Index

### Getting Started

| Document | Description | Audience |
|---|---|---|
| [Getting Started & Navigation](01-getting-started.md) | Login, accepting an invitation, screen layout (header, sidebar), Dashboard and custom dashboards, profile, menu permissions, and common UI patterns | All Users |
| [Grid & Table Customization](19-grid-customization.md) | Show/hide, reorder, and resize columns; saved views; filters, sorting and paging; row actions; shared across all list screens | All Users |

### Core Operations

| Document | Description | Audience |
|---|---|---|
| [Asset Management](03-asset-management.md) | Creating, viewing, editing, and managing assets (multi-step wizard) | All Users |
| [Asset Tag Printing](18-asset-tag-printing.md) | Design asset tag templates and print barcode/QR tags for one or many assets | All Users |
| [Asset Transfer](04-asset-transfer.md) | Single and bulk asset transfers with movement tracking | All Users |
| [Asset Disposal](05-asset-disposal.md) | Single and bulk disposal requests with financial tracking | Admin, Owner |
| [Audit Management](06-audit-management.md) | Audit requests, execution, RFID scanning, and re-verification | Admin, Owner |
| [Permits](17-permits.md) | Official PDF documents generated automatically on transfer/disposal approval or activity creation | All Users |

### Planning & Maintenance

| Document | Description | Audience |
|---|---|---|
| [Schedule & Activity Management](07-schedule-activity-management.md) | Recurring schedules, one-off activities, checklists, cost tracking, SLA | Admin, Owner |
| [Depreciation Management](08-depreciation-management.md) | Depreciation dashboard, calculation engine, and asset-level detail | Admin, Owner |

### Infrastructure & Tracking

| Document | Description | Audience |
|---|---|---|
| [RFID Management](09-rfid-management.md) | Readers, vehicles, gate-scan processing, movement sessions, and RFID-driven notifications for transfers and activities | Admin |
| [Floor Plan Management](10-floor-plan-management.md) | Floor plan upload, interactive editor, asset positioning, mislocation detection | Admin, Owner |

### Automation & Reporting

| Document | Description | Audience |
|---|---|---|
| [Workflow Management](11-workflow-management.md) | Templates, conditions, approval levels, SLA, escalation, delegation | Admin, Owner |
| [Reports](12-reports.md) | Pre-built reports for assets, transfers, disposals, audits, activities, and RFID movement (Location Mismatch, Reader-wise Asset, Unregistered Asset Movement) | Admin, Owner |
| [Bulk Upload](13-bulk-upload.md) | Importing data via CSV/Excel for all entity types | Admin, Owner |

### Administration

| Document | Description | Audience |
|---|---|---|
| [Master Data Configuration](02-master-data-configuration.md) | Setup guide for all foundational data (categories, locations, departments, etc.) | Admin, Owner |
| [Custom Forms & Fields](19-custom-forms.md) | Add custom fields and sections to core entity forms; manage reusable option lists and system field visibility | Admin, Owner |
| [User & Role Management](14-user-role-management.md) | User invitation or direct creation, resend invitation, password reset, application access, roles, permissions, data access restrictions, reporting hierarchy | Admin, Owner |
| [Notifications](15-notifications.md) | Notification bell and page, notification types, per-type preferences, and what is actually delivered | All Users |
| [Admin Portal](16-admin-portal.md) | Organization and tenant management (Super Admin only) | Super Admin |

### Reference

| Document | Description |
|---|---|
| [Appendix A — Master Data Dependencies](appendix-a-master-data-dependencies.md) | Visual dependency map and recommended setup order |
| [Appendix B — Field Validation Reference](appendix-b-field-validation-reference.md) | Text patterns, numeric ranges, date rules, uniqueness constraints |
| [Appendix C — Module & Master Mapping](appendix-c-module-master-mapping.md) | Two-way mapping between modules and master data |
| [Appendix D — Glossary](appendix-d-glossary.md) | Definitions of domain terms used throughout the system |

---

## System Overview

AMS is composed of two web applications:

| Application | Purpose |
|---|---|
| **Main Portal** | Day-to-day asset operations, transfers, audits, schedules, reports, users and roles, notifications |
| **Admin Portal** | Organization onboarding, tenant management (Super Admin only) |

### Key Capabilities

- Multi-tenant architecture with company-level data isolation
- Role-based access control (RBAC): granular permissions per entity and action, plus data access restrictions by category, location, status and department
- Personal dashboards with summary cards and configurable chart widgets
- Custom forms and custom fields that extend core entity forms, with reusable list masters
- Customizable grids: your own columns, saved views, filters and sorting on every list
- Permits (official PDFs) generated on transfer/disposal approval and activity creation
- Asset tag template designer and barcode/QR tag printing
- Multi-step workflow engine with approval levels, SLAs, and escalations
- RFID integration for automated asset and vehicle tracking, including gate-scan movement sessions and location-mismatch detection
- Interactive floor plan management with asset positioning
- Straight-line depreciation engine with dashboard analytics
- Scheduled maintenance and activity management with checklists and cost tracking
- Comprehensive audit management with RFID scanner support
- Bulk upload for high-volume data import
- Notifications with per-type preferences (in-app and email are delivered; SMS and push can be selected but are not yet delivered)

### Audience Guide

| Role | Start With |
|---|---|
| End User (Member) | [Getting Started](01-getting-started.md) → [Asset Management](03-asset-management.md) |
| Manager / Approver | [Getting Started](01-getting-started.md) → [Workflow Management](11-workflow-management.md) |
| Administrator | [Master Data Configuration](02-master-data-configuration.md) → all documents |
| Super Admin | [Admin Portal](16-admin-portal.md) → all documents |

---

*For technical support, contact your system administrator.*
