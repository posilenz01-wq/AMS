# Appendix C — Module & Master Mapping

**Reference Document** &nbsp;|&nbsp; **Audience:** Admin, Owner

---

## Overview

This appendix provides a two-way mapping between operational modules and master data entities. Use it to understand which master data must be set up before using a module, and which modules are affected when master data changes.

---

## Module → Master Data (What each module needs)

| Module | Required Master Data |
|---|---|
| **Asset Management** | Asset Categories, Asset Statuses, Asset Conditions, Locations, Departments, Manufacturers, Models, Suppliers, Users |
| **Asset Transfer** | Locations, Departments, Users, Vehicles |
| **Asset Disposal** | Asset Categories, Locations, Departments |
| **Audit Management** | Asset Categories, Asset Statuses, Asset Conditions, Locations, Departments, Users |
| **Schedule Management** | Activity Types, Locations, User Groups, Cost Templates, Checklist Templates, Assets, Vehicles |
| **Depreciation** | Asset Categories (for defaults), Assets (financial info) |
| **Workflow Management** | Roles, Users |
| **RFID Management** | Locations, Manufacturers, Models, Floor Plans |
| **Floor Plans** | Locations (the plan's location and its child locations for areas), Assets (shown inside areas by their Location) |
| **Bulk Upload** | All master data (varies by entity type being uploaded); see the dependency order in [Bulk Upload](13-bulk-upload.md#supported-entity-types) |
| **User Management** | Departments, Locations, Roles |
| **Reports** | Asset Categories, Asset Statuses, Locations, Departments, Activity Types, User Groups |

---

## Master Data → Modules (Where each master is used)

| Master Data | Modules That Use It |
|---|---|
| **Asset Categories** | Asset Management, Asset Disposal, Audit Management, Depreciation, Bulk Upload, Reports, Supplier Configuration, Role Access Control |
| **Asset Statuses** | Asset Management, Audit Management, Reports, Role Access Control |
| **Asset Conditions** | Asset Management, Audit Management |
| **Locations** | Asset Management, Floor Plan Management (plan location and area sub-locations), Bulk Upload, Asset Transfer, Audit Management, Schedule Management, RFID Management, Floor Plans, User Management, Reports, Supplier Configuration, Site Configuration |
| **Departments** | Asset Management, Asset Transfer, Asset Disposal, Audit Management, User Management, Reports |
| **Manufacturers** | Asset Management (Purchase Details), RFID Vehicle Management |
| **Models** | Asset Management (Purchase Details — filtered by Manufacturer), RFID Vehicle Management |
| **Suppliers** | Asset Management (Purchase Info, Warranty, AMC) |
| **Sites** | Location Configuration, Bulk Upload |
| **Countries** | Site Configuration (pre-loaded reference data; no screen) |
| **States** | Site Configuration (pre-loaded reference data; no screen) |
| **Activity Types** | Schedule Management |
| **User Groups** | Schedule Management |
| **Cost Templates** | Schedule Management (Activity Execution) |
| **Checklist Templates** | Schedule Management (Activity Execution) |
| **Roles** | User Management, Workflow Management, Role Access Control |
| **Users** | Asset Management (Custodian), Asset Transfer (Assigned To), Audit Management (Auditor, Re-Verifier), Schedule Management (Assigned User), Workflow Management (Approvers, Delegation), User Management (Reporting Manager), Supplier Configuration (Contact Person), Notifications |
| **Floor Plans** | RFID Management (Detection Zones), Floor Plan Management |
| **Vehicles** | Asset Transfer (Movement Tracking), Schedule Management (Movement Tracking) |
| **Workflow Templates** | Asset Management, Asset Transfer, Asset Disposal, User Management (automatic trigger on entity events) |

---

## Impact Analysis: Master Data Changes

When modifying master data, consider the downstream impact:

| Change | Impact |
|---|---|
| **Delete a Category** | Refused while it has child categories or assets, or is used by suppliers, workflow conditions, audits |
| **Delete a Status / Condition** | Refused while assets use it or workflow conditions/audits reference it |
| **Delete a Location** | Refused while it has child locations, assets, transfers, schedules, activities, open audits, workflow conditions, etc. |
| **Delete a Site** | Refused while it still has Locations |
| **Delete a Department** | Refused while assets are assigned to it or workflows/audits reference it |
| **Delete a Manufacturer** | Its Models are deleted too; assets are kept but lose manufacturer and model values |
| **Delete a Model** | Assets are kept but lose the model value |
| **Delete a Supplier** | Assets are kept; the supplier is cleared from their purchase/warranty/AMC vendor fields |
| **Deactivate a Role** | Users with that role lose associated permissions; reassign users first |
| **Modify Category Depreciation Defaults** | Only affects assets created afterwards; use **Apply to Assets** on the category to push the new defaults to existing assets (optionally overriding asset-level values) |
| **Delete a Floor Plan area (sub-location)** | The Location is untouched; assets in it lose their position on that plan |

> **Best Practice:** Site, Location, Department, Category, Status, Condition, Manufacturer, Model and Supplier have no Active/Inactive switch — they are removed by soft-delete (hidden, history kept, name reusable). Because deletion is blocked while records depend on a master, rename a master (with a Reason for Change) rather than deleting it when you only need a label change.

---

**Back to:** [Index](index.md) · [Master Data Configuration](02-master-data-configuration.md)
