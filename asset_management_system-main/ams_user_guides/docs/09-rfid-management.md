# RFID Management

**Module:** RFID Management &nbsp;|&nbsp; **Audience:** Admin

---

## Table of Contents

- [Overview](#overview)
- [RFID Readers](#rfid-readers)
  - [Creating a Reader](#creating-a-reader)
  - [Reader Detail](#reader-detail)
  - [Reader Types and What They Drive](#reader-types-and-what-they-drive)
- [Vehicle Management](#vehicle-management)
- [How RFID Scan Processing Works](#how-rfid-scan-processing-works)
  - [Ingestion Pipeline](#ingestion-pipeline)
  - [Reader Heartbeat](#reader-heartbeat)
  - [Scan De-Duplication](#scan-de-duplication)
  - [EPC Matching](#epc-matching)
  - [Gate Scan Matching and Movement Sessions](#gate-scan-matching-and-movement-sessions)
- [Warehouse Readers and Location Tracking](#warehouse-readers-and-location-tracking)
- [RFID-Driven Notifications](#rfid-driven-notifications)
- [Master Data Used by This Module](#master-data-used-by-this-module)

---

## Overview

AMS integrates with RFID infrastructure to automate asset and vehicle tracking. Physical readers publish tag reads over MQTT; AMS turns those reads into **RFID Transactions**, matches them against known assets or vehicles, and — for readers positioned at a gate (an entry or exit point) — uses them to automatically advance the status of an in-flight **Asset Transfer** or **Activity** without anyone having to manually check a box.

The module itself manages two things directly: **Readers** (the physical devices) and **Vehicles** (RFID-tagged transport units). Everything else described below — scan ingestion, de-duplication, EPC matching, and gate-scan-driven movement tracking — is automated processing that runs on top of that data; there is no separate configuration screen for it.

> **Access Requirement:** Admin role required for reader and vehicle management.

---

## RFID Readers

**Path:** Sidebar → RFID Management → **RFID Readers** &nbsp;|&nbsp; **URL:** `/rfid/readers`

Configurable grid with search, column filters, sorting, pagination and **Clear Filters**. Clicking a row opens the reader detail. Row actions: View, Edit, Delete and **View Configuration** (gear icon - opens the [Reader MQTT Configuration dialog](#reader-mqtt-configuration-dialog)). **Add Reader** (permission `add_reader_scr`) opens the create form.

**Deleting a reader** asks "Delete RFID reader?" and explains that the reader is **archived**, not destroyed: its name and device ID become available for reuse.

### Creating a Reader

**Path:** RFID Readers → **Add Reader** &nbsp;|&nbsp; **URL:** `/rfid/readers/create` (edit: `/rfid/readers/:id/edit`, same form titled *Edit Reader*)

| Field | Type | Required | Validation | Depends On |
|---|---|---|---|---|
| Reader Name | Text | **Yes** | Unique | — |
| Device ID | Text | **Yes** | Unique; **maximum 16 characters** (it is embedded in the MQTT topic, which some reader firmware limits to 64 characters). The identifier the physical reader publishes with | — |
| Description | Text Area | No | — | — |
| Location | Tree Select | **Yes** | Where the reader is physically installed | **Locations** |
| Reader Type | Dropdown | **Yes** | One of: Entry, Exit, Warehouse, Handheld, Other (default on the form: Other) — see [Reader Types and What They Drive](#reader-types-and-what-they-drive) | — |
| Scan Interval (seconds) | Number | No | Non-negative integer; Default: 5 | — |
| Debounce Time (seconds) | Number | No | Non-negative integer; Default: 2. Also sets the [scan de-duplication window](#scan-de-duplication) for this reader | — |
| Threshold Time (seconds) | Number | No | Non-negative integer; Default: 10. For Warehouse readers, this also controls how often the reader re-syncs asset locations — see [Warehouse Readers](#warehouse-readers-and-location-tracking) | — |

Click **Save Reader** to save (the form validates required fields and non-negative numbers before submitting; server-side duplicate Name / Device ID errors appear on the matching field).

> **Note:** Earlier releases exposed additional reader fields (IP Address, Port, MAC Address, Firmware Version, Model Number, Manufacturer, per-reader auth key generation, and a standalone "Reader Types" master list with its own CRUD screen and an "Activity Logs" event history). These have been removed from the current backend and are no longer part of reader configuration — **Reader Type** is now a fixed dropdown, not a separate master entity. Per-reader credentials are now the MQTT username/password issued by **Revoke & Generate**. Some old screens (reader types, key generation/revocation, reader activity logs, asset scans, transfer-matching configs) may still resolve by direct URL but are not in the sidebar and have no backend support; do not use them.

### Reader Detail

**Path:** RFID Readers → click a reader &nbsp;|&nbsp; **URL:** `/rfid/readers/:id`

| Section | Content |
|---|---|
| **Reader Details** | Device ID, Reader Type, Location, Description, **Last Seen**, Created/Updated timestamps |
| **Scan Settings** | Scan Interval, Debounce Time, Threshold Time |
| **Live Console** | Has **Connect** / **Disconnect** buttons, but live reader log streaming is not available yet - Connect only shows "Live reader streaming is not available yet." |

Header buttons: **Back**, **View Configuration**, **Revoke & Generate** and **Edit**.

- **View Configuration** opens the [Reader MQTT Configuration dialog](#reader-mqtt-configuration-dialog).
- **Revoke & Generate** opens a confirmation: it **immediately invalidates the reader's current MQTT username and password and issues a new pair**. The physical reader stops connecting until it is reconfigured with the new credentials, so do this deliberately (for example when a device is lost or credentials leaked, or for first-time provisioning of a new reader). If the MQTT broker cannot be reached the request fails and the old credentials stay in place. On success the configuration dialog opens automatically so you can copy the new values.

**Last Seen** is the reader's only health indicator: every reader periodically publishes a heartbeat, and this timestamp reflects the last one received (see [Reader Heartbeat](#reader-heartbeat)). There is no separate online/offline flag — a **Last Seen** timestamp that stops advancing means the reader has gone quiet.

### Reader MQTT Configuration dialog

Titled **Reader MQTT Configuration**; the values are generated by AMS and **cannot be edited here**. It lists Hostname, Port, Client ID, Username, Password, Publish topic, Subscription topic and Keep alive, each with a copy icon, plus **Copy All** (copies the whole configuration as JSON) and **Close**. Username, Password and Client ID are blank until credentials have been generated with **Revoke & Generate**. Treat the password as a secret: it is shown in clear text to users who can open this dialog.

### Reader Types and What They Drive

| Reader Type | Behavior |
|---|---|
| **Entry** | Gate reader. A matched scan here checks an asset/vehicle **in** — advances a Transfer from `Checked Out` to `Checked In`, or records an Activity check-in. |
| **Exit** | Gate reader. A matched scan here checks an asset/vehicle **out** — advances a Transfer from `Approved` to `Checked Out`, or records an Activity check-out. |
| **Warehouse** | Not a gate — periodically syncs the current location of any asset it detects. See [Warehouse Readers](#warehouse-readers-and-location-tracking). |
| **Handheld** | Used for manual/mobile scanning (e.g., during an [Audit](06-audit-management.md#rfid-scanner)); does not drive gate matching. |
| **Other** | No automated behavior attached; scans are still recorded as RFID Transactions. |

---

## Vehicle Management

**Path:** Sidebar → RFID Management → **Vehicle Management** &nbsp;|&nbsp; **URL:** `/rfid/vehicles`

Vehicles are RFID-tagged transport units used for asset movement tracking on Transfers and Activities.

### Creating a Vehicle

**Path:** Vehicles → **Add Vehicle** &nbsp;|&nbsp; **URL:** `/rfid/vehicles/create` (edit: `/rfid/vehicles/:id/edit`)

| Field | Type | Required | Validation | Depends On |
|---|---|---|---|---|
| Vehicle Name | Text | **Yes** | Max 100 characters | — |
| Registration Number | Text | **Yes** | Max 50 characters; unique | — |
| Manufacturer | Dropdown | No | — | **Manufacturers** |
| Model | Dropdown | No | **Disabled until Manufacturer is selected**; filtered by manufacturer | **Models** → filtered by **Manufacturer** |
| Description | Text Area | No | — | — |
| EPC ID | Text | No | Free text — no format is currently enforced by the system. Must match the value the vehicle's physical RFID tag actually transmits, or gate-scan matching for that vehicle won't resolve | — |

**Field Dependency:** The Model dropdown is disabled until a Manufacturer is selected (same pattern as asset creation).

Fields marked required are validated on the form ("Name is required", "Registration number is required"); a duplicate Registration Number is rejected by the server. Deleting a vehicle (list row action) asks for confirmation and cannot be undone.

### Vehicle Detail and RFID Tag

**URL:** `/rfid/vehicles/:id`

Shows name, registration, manufacturer, model, description and an **RFID Tag** chip (the EPC ID, or *No Tag Assigned*). The **Assign Tag** / **Change Tag** button opens an *Assign RFID Tag* / *Update RFID Tag* dialog with a single **EPC ID** field and **Cancel** / **Save** buttons. This is the quickest way to bind a physical tag to a vehicle without editing the rest of the record. The EPC must match what the tag actually transmits, otherwise gate scans cannot resolve to the vehicle. (The dialog's hint mentions a hexadecimal 16-24 character format, but this is not currently enforced.)

### Vehicle Availability

Availability is a system check (an API) that reports whether a vehicle is currently tied to an active Transfer, intended to avoid double-booking the same vehicle across two movements. The portal does not currently show it on any screen - the vehicle screens and the *Select Vehicle* dropdown (used on one-off activities) do not display availability - so check the Transfers list for open transfers that use the vehicle before assigning it.

---

## How RFID Scan Processing Works

This section explains what happens, end to end, once a reader reads a tag — useful when troubleshooting why a Transfer or Activity didn't move to the status you expected.

### Ingestion Pipeline

```
RFID Reader → MQTT → rfid-middleware → RabbitMQ (per-tenant queue) → AMS backend → RFID Transaction
```

Each reader publishes tag reads to a per-tenant, per-device MQTT topic (shown in its **View Configuration** dialog). The middleware forwards them to a per-tenant RabbitMQ queue, and the AMS backend consumes that queue and writes each read as an **RFID Transaction** (EPC ID, reader, scanned-at timestamp).

### Reader Heartbeat

Readers also periodically publish a lightweight heartbeat message on the same channel. Receiving one simply updates that reader's **Last Seen** timestamp — it does not create an RFID Transaction or count as a tag scan.

### Scan De-Duplication

A physical tag held near a reader is typically read many times per second. To avoid creating a flood of duplicate transactions, repeat reads of the **same tag on the same reader** within that reader's configured **Debounce Time** are collapsed into a single RFID Transaction. Increase Debounce Time on a reader if it's producing noticeably more duplicate-looking transactions than expected; decrease it if legitimate back-to-back scans of different tags feel like they're being dropped.

### EPC Matching

Once written, an RFID Transaction's tag ID is matched:

1. First against **Asset.rfid_epc_id** (exact, case-sensitive match) — see [Asset Management](03-asset-management.md) for where this is set on an asset.
2. If no asset matches, against **Vehicle.epc_id**.

If neither matches, the transaction is still stored (for traceability) but doesn't drive any automated movement tracking.

### Gate Scan Matching and Movement Sessions

For **Entry** and **Exit** readers only, a matched scan is checked against any Transfer or Activity currently expecting a movement for that asset or vehicle:

- A matched **Exit** scan checks the asset/vehicle **out** — the Transfer/Activity's checkout step is recorded.
- A matched **Entry** scan checks it **in**, but only once an open checkout for it already exists.
- Every checked matching scan is recorded as a **Movement Session** — the audit trail entry showing which reader, which timestamp, and (for a real scan) which RFID Transaction produced it.
- A scan that doesn't correspond to any open Transfer/Activity claim is still recorded (as an unauthorized Movement Session) and triggers a notification to the asset's assigned user — see [RFID-Driven Notifications](#rfid-driven-notifications).
- Asset-tracked Transfers require **every** asset in the transfer to be scanned in a given direction before the transfer's status advances; vehicle-tracked Transfers advance as soon as the vehicle itself is scanned.

This processing is safe to run across multiple backend workers at once — each scan is claimed and processed exactly once, so you won't see a single physical scan double-advance a status.

See [Asset Transfer — RFID-Based Movement Tracking](04-asset-transfer.md#rfid-based-movement-tracking) and [Schedule & Activity Management — Movement Tracking in Activities](07-schedule-activity-management.md#movement-tracking-in-activities) for how this plays out from the Transfer/Activity side, including what happens when a scan never arrives.

---

## Warehouse Readers and Location Tracking

A **Warehouse**-type reader doesn't participate in gate matching. Instead, on an interval controlled by its **Threshold Time**, it re-syncs the recorded location of every asset it currently detects — updating that asset's **Last Scanned Location** and **Last Scanned At**.

If an asset's Last Scanned Location ever disagrees with its assigned Location, the asset is flagged as **mislocated** — this is what feeds the [Asset Location Mismatch Report](12-reports.md#asset-location-mismatch-report).

---

## RFID-Driven Notifications

Gate-scan activity generates in-app notifications through the standard [Notification Center](15-notifications.md) — there is no separate RFID notifications screen. Relevant types:

| Notification Type | Trigger |
|---|---|
| **Unauthorized Asset Movement** | An asset was scanned at an Entry/Exit reader with no open Transfer/Activity expecting that movement; sent to the asset's assigned user |
| **Vehicle Movement Checkout** | A vehicle was matched and checked out at an Exit reader |
| **Vehicle Movement Checkin** | A vehicle was matched and checked in at an Entry reader |

---

## Master Data Used by This Module

| Master Entity | Where Used | Purpose |
|---|---|---|
| **Locations** | Reader location | Where the reader is installed |
| **Floor Plans** | Reader detection zones (configured via the Floor Plan Interactive Editor) | Visual positioning |
| **Manufacturers** | Vehicle manufacturer | Vehicle identification |
| **Models** | Vehicle model (filtered by manufacturer) | Vehicle identification |

---

**Related:** [Asset Transfer](04-asset-transfer.md) · [Audit Management](06-audit-management.md) · [Floor Plan Management](10-floor-plan-management.md) · [Schedule & Activity Management](07-schedule-activity-management.md) · [Reports](12-reports.md) · [Notifications](15-notifications.md)
