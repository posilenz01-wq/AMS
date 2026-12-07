# Appendix B — Field Validation Reference

**Reference Document** &nbsp;|&nbsp; **Audience:** All Users

---

## Overview

This appendix provides a consolidated reference of all field validation rules across AMS modules. Use this when preparing data for manual entry or bulk upload.

---

## B.1 Text Field Validations

| Field | Module | Allowed Characters | Min Length | Max Length |
|---|---|---|---|---|
| Asset Tag | Asset | `A-Z`, `a-z`, `0-9` only | 2 | 50 |
| Serial Number | Asset | `A-Z`, `a-z`, `0-9` only | — | 100 |
| RFID EPC ID | Asset / Vehicle | `0-9`, `A-F`, `a-f` (hex); must start with `30`–`39` | 16 | 24 |
| Asset Name | Asset | Any | — | 100 |
| Department Code | Department | Screen accepts `A-Z`, `0-9` (uppercase); the server accepts **letters only** (digits are rejected: "must contain only alphabets"). Use 3 uppercase letters | 3 (screen) | 3 (screen) |
| Department Name | Department | Any | — | 100 |
| Country Code | Country (pre-loaded, no screen) | Any | — | 3 |
| State Code | State (pre-loaded, no screen) | Any | — | 10 |
| Employee ID | User | `0-9` only | — | 50 |
| Contact Number | User | `0-9`, `+`, `-`, space only | — | — |
| Email | User / Supplier | Valid email format (RFC 5322) | — | — |
| Password | User | Any | 8 | — |
| Workflow Template Name | Workflow | Any | — | 100 |
| Location Name | Location | Any | — | 100 |
| Category Name | Category | Any | — | 100 |
| Manufacturer Name | Manufacturer | Any | — | 100 |
| Model Name | Model | Any | — | 255 |
| Model Code | Model | Any | — | 50 |
| Supplier Name | Supplier | Any | — | 100 |
| Reader Name | RFID | Any | — | 100 |
| Reader Device ID | RFID | Any | — | 100 |
| Reader Type Code | RFID | Any | — | 20 |
| Vehicle Name | RFID | Any | — | 100 |
| Vehicle Registration | RFID | Any | — | 50 |
| Site Name | Site | Any | — | 100 |
| Site Address Line 1 / Line 2 | Site | Any | — | 255 |
| Site City | Site | Any | — | 100 |
| Site ZIP/Postal Code | Site | Letters, digits and spaces only | 3 | 10 |
| Asset Status Name | Asset Status | Any | — | 100 |
| Asset Condition Name | Asset Condition | Any | — | 100 |
| Manufacturer Website | Manufacturer | Valid URL | — | — |
| Floor Plan Description | Floor Plan (upload dialog) | Any | — | 500 |
| Floor Plan Name | Floor Plan | Any | 2 (upload dialog) | 100 on the upload dialog; 255 at server |
| Audit Name | Audit | Any | — | 255 |
| Schedule Name | Schedule | Any | — | 100 |
| Activity Type Name | Activity Type | Any | — | 100 |
| User Group Name | User Group | Any | — | 100 |
| Role Name | Role | Any | — | 100 |
| Checklist Question | Checklist | Any | — | 255 |
| Cost Label | Cost Template | Any | — | 100 |

---

## B.2 Numeric Field Validations

| Field | Module | Min Value | Max Value | Max Digits | Decimal Places |
|---|---|---|---|---|---|
| Purchase Value | Asset | — | — | 15 | 2 |
| Current Value | Asset | — | — | 15 | 2 |
| Depreciation Rate (%) | Asset Financial | > 0 | 100 | 5 | 2 (percentage) |
| Residual Value | Asset Financial | 0 | — | — | 2 (currency amount, not %) |
| Accumulated Depreciation | Asset Financial | — | — | 15 | 2 |
| Transfer Cost | Transfer | 0 | — | 15 | 2 |
| Sold Value | Disposal | 0 | — | — | 2 |
| Reminder SLA Value | Workflow | > 0 | — | — | 0 (integer) |
| Escalation SLA Value | Workflow | > 0 | — | — | 0 (integer) |
| Frequency (days) | Schedule | 1 | — | — | 0 (integer) |
| Execution Before (days) | Schedule | 1 | — | — | 0 (integer) |
| Reminder Before (days) | Schedule | 1 | — | — | 0 (integer) |
| Floor Plan file size | Floor Plan upload | 100 KB | 5 MB | — | — |
| Floor Plan image dimensions | Floor Plan upload (JPG/PNG) | 400 × 300 px | — | — | — |
| Tolerance Zone (meters) | RFID Detection | 0.1 | 100.0 | 5 | 2 |
| Detection Threshold (sec) | RFID Detection | 1 | 3,600 | — | 0 (integer) |
| Grace Period (min) | RFID Detection | 1 | 1,440 | — | 0 (integer) |
| Cost Item Value | Activity Cost | — | — | 15 | 2 |
| Latitude | Location | -180 | 180 | 15 | 6 |
| Longitude | Location | -180 | 180 | 15 | 6 |
| Default Depreciation Rate (%) | Category | 0.01 on screen (server accepts 0) | 100 | 5 | 2 (percentage of annual depreciation; required) |
| Default Useful Life (Years) | Category | 1 (must be > 0) | — | — | 0 (integer; required) |
| Default Residual Value (%) | Category | 0 | 100 | 5 | 2 (percentage of purchase price — converted to currency amount at asset level; required) |

---

## B.3 Date Field Validations

### Single Date Rules

| Date Field | Module | Rule |
|---|---|---|
| Purchase Date | Asset | Cannot be in the future (≤ today) |
| Invoice Date | Asset | Cannot be in the future (≤ today) |
| Depreciation Start Date | Asset Financial | Cannot be in the future (≤ today) |

### Cross-Field Date Rules

| Date A | Relation | Date B | Module |
|---|---|---|---|
| Depreciation Start Date | must be before | Expected End Date | Asset Financial |
| Warranty From | must be before | Warranty To | Asset Warranty |
| Insurance Start Date | must be before | Insurance End Date | Asset Insurance |
| AMC Start Date | must be before | AMC End Date | Asset AMC |
| Audit Start Date | must be before | Audit End Date | Audit |
| Schedule Start Date | must be before | Schedule End Date | Schedule |
| Delegation Start Date | must be before | Delegation End Date | Workflow Delegation |

---

## B.4 Uniqueness Constraints

| Field(s) | Scope | Module |
|---|---|---|
| (Asset Tag, Serial Number) | Per Company (non-deleted) | Asset |
| Name | Per Company (non-deleted; checked **case-insensitively**) | Asset Category, Asset Status, Asset Condition, Department, Supplier, Activity Type, User Group, Checklist Template, Cost Template, Site |
| Department Code | Per Company (non-deleted) | Department |
| (Name, Manufacturer) | Non-deleted; case-insensitive | Model |
| Name | Non-deleted (across the whole system) | Manufacturer |
| Email | Global | User |
| (Name, Site, Parent Location) | Non-deleted; case-insensitive | Location |
| Code | Global | Country (pre-loaded, no screen) |
| (Code, Country) | Per Country | State (pre-loaded, no screen) |
| Device ID | Global | RFID Reader |
| Name | Global | RFID Reader |
| Registration Number | Global | Vehicle |
| Code | Global | Reader Type |
| (Name, Event Type, Entity Type) | Per Company (non-deleted) | Workflow Template |
| (Name, Location) | Non-deleted | Floor Plan |
| Name | Global | Audit Request |

---

## B.5 Conditional Required Fields

| Field | Condition | Module |
|---|---|---|
| Assets (multi-select) | Required when "Specific Assets" toggle = On | Audit |
| User Role | Required when Approval Mode = "User Role" | Workflow |
| Specific User | Required when Approval Mode = "Specific User" | Workflow |
| Tracking Type | Visible and relevant when "Enable Movement Tracking" = On | Transfer / Schedule |
| Vehicle | Visible and relevant when Tracking Type = "Vehicle" | Transfer / Schedule |
| Parent Location Type / Parent Location | Required for every Location Type except Building (a Building has none) | Location |
| Depreciation Start Date | Required if financial section is used | Asset |
| Expected End Date | Required if financial section is used | Asset |

---

## B.6 Field Dependency Summary

| Dependent Field | Enabled/Filtered By | Module |
|---|---|---|
| Serial Number | Asset Tag (disabled until Asset Tag is entered) | Asset |
| Model dropdown | Manufacturer selection (disabled until selected) | Asset, Vehicle |
| State dropdown | Country selection (filtered by country; disabled until a Country is chosen) | Site |
| Parent Location Type | Location Type (hidden for Building; lists the higher levels allowed) | Location |
| Parent Location | Site + Parent Location Type (tree filtered by type; disabled until both are chosen) | Location |
| Manufacturer | Locked on edit once a Model exists | Model |
| Parent Category | Cannot select self or own children | Category |
| Floor plan area sub-location | Only the floor plan's Location and its descendants; one area per Location | Floor Plan editor |
| Event Type | Entity Type (available events change) | Workflow |
| Modifiable Fields | Entity Type + Event Type | Workflow |

---

## B.7 Location Hierarchy Rules

| Location Type | Allowed parent types | Notes |
|---|---|---|
| Building | none | Must be the first location created in a Site |
| Block | Building | — |
| Floor | Building, Block | — |
| Zone | Building, Block, Floor | — |
| Room | Building, Block, Floor, Zone | — |
| Sub Location | Building, Block, Floor, Zone, Room | — |

The parent must be in the same Site, must not be deleted, and the full chain above it must follow the same rule. Changing a location's type or parent is refused if it would invalidate any of its existing children.

---

**Back to:** [Index](index.md)
