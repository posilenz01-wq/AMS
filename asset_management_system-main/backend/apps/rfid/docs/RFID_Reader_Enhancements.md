# RFID Enhancements – Functional Requirements

**V 0.3**

# Contents

- [Overview](#overview)
- [Scope](#scope)
- [Fixed Reader - Functional Requirements](#fixed-reader---functional-requirements)
- [Reader Master](#reader-master)
- [Vehicle Master](#vehicle-master)
- [Asset Transfer Enhancements](#asset-transfer-enhancements)
- [Assumptions](#assumptions)
- [New UI/Options in Asset Transfer Screen](#new-uioptions-in-asset-transfer-screen)
- [Asset Transfer Status Flow](#asset-transfer-status-flow)
- [Force Completion](#force-completion)
- [Location Matching](#location-matching)
- [Asset Transfer Creation - Validations](#asset-transfer-creation---validations)
- [Tracking History](#tracking-history)
- [Schedule Enhancements](#schedule-enhancements)
- [Assumptions](#assumptions-1)
- [Create Schedule - Asset Movement Configuration](#create-schedule---asset-movement-configuration)
- [Activity Enhancements](#activity-enhancements)
- [Activity Lifecycle for Scheduled Asset Movement](#activity-lifecycle-for-scheduled-asset-movement)
- [One-Off Activity](#one-off-activity)
- [Location Matching](#location-matching-1)
- [Reporting – Fixed readers](#reporting-fixed-readers)
- [Reader-wise Asset Report – Entry and Exit](#reader-wise-asset-report-entry-and-exit)
- [Unregistered Asset Movement Report](#unregistered-asset-movement-report)
- [Fixed Readers for Warehouse – Functional Requirements](#fixed-readers-for-warehouse-functional-requirements)
- [Asset – New Field](#asset-new-field)
- [Reader Scanning Process](#reader-scanning-process)
- [Fixed Readers for Warehouse - Reporting](#fixed-readers-for-warehouse---reporting)
- [Asset Location Mismatch report](#asset-location-mismatch-report)
- [Handheld Readers – Functional Requirements](#handheld-readers-functional-requirements)
- [Device Registration](#device-registration)
- [Pairing](#pairing)
- [User Journeys](#user-journeys)
- [Asset Transfer](#asset-transfer)
- [Asset Disposal](#asset-disposal)
- [Audit](#audit)

# Overview

This document covers the enhancements to be made to AMS to set-up RFID readers and the changes to be made in the existing AMS journeys.

# Scope

The first section covers the enhancements required for registering the Fixed Readers, handling entrance/exit scenarios and the monitoring scenarios. In the next section, we cover the journeys around hand-held readers.

This fixed reader section contains the following sub-sections

1.  Reader configuration

2.  Fixed Readers – Entrance/Exit Monitoring

    1.  Vehicle master maintenance

    2.  Asset transfer tracking and status automation

    3.  Schedule-level asset movement control

        1.  Activity lifecycle management for asset/vehicle movements

    4.  Reporting of reader-wise and unregistered asset movements

3.  Fixed Readers – Warehouse Monitoring

    1.  Reporting

The hand-held reader section contains the following sub-sections.

1.  Reader Configuration

2.  Pairing with Hand-held reader software

3.  Asset Scanning

# Fixed Reader - Functional Requirements

## Reader Master

Reader Master allows management of RFID reader details, for both Fixed and Handheld readers.

The following fields must be present in the master screen for Fixed Readers. This screen will be enhanced further for handheld readers.

<table>
<colgroup>
<col style="width: 15%" />
<col style="width: 34%" />
<col style="width: 49%" />
</colgroup>
<thead>
<tr class="header">
<th>Field</th>
<th>Type / Source</th>
<th>Notes</th>
</tr>
</thead>
<tbody>
<tr class="odd">
<td>Reader Name</td>
<td>Text (Required)</td>
<td>Unique name</td>
</tr>
<tr class="even">
<td>Device ID</td>
<td>Text (Required)</td>
<td>This will be unique</td>
</tr>
<tr class="odd">
<td>IP Address</td>
<td>Valid IP address (Required for Fixed)</td>
<td>This will be revisited once more clarity is obtained on reader</td>
</tr>
<tr class="even">
<td>Port</td>
<td>Numeric (Required for Fixed)</td>
<td>This will be revisited once more clarity is obtained on reader</td>
</tr>
<tr class="odd">
<td>Key</td>
<td>Text (Required)</td>
<td><p>Authentication key</p>
<p>This will be revisited once more clarity is obtained on reader</p></td>
</tr>
<tr class="even">
<td>Location</td>
<td>Dropdown (Location Master) (Required)</td>
<td></td>
</tr>
<tr class="odd">
<td>Reader Type</td>
<td>Dropdown: Entry / Exit / Other</td>
<td></td>
</tr>
</tbody>
</table>

The above feature will be available both in mobile and web versions.

## Vehicle Master

This screen will be used to register the vehicles used in asset transfer. By tracking these vehicles, the assets carried in this vehicle will automatically be considered as checked out/in.

The following fields will be present in this screen.

| **Field**                   | **Type / Source**                                                                                                                           | **Notes** |
|-----------------------------|---------------------------------------------------------------------------------------------------------------------------------------------|-----------|
| Vehicle Name                | Text (Required)                                                                                                                             |           |
| Vehicle Registration Number | Text (Required)                                                                                                                             | Unique    |
| Vehicle Manufacturer        | Dropdown (Manufacturer Master)                                                                                                              | Optional  |
| Vehicle Model               | Dropdown (Model Master)                                                                                                                     | Optional  |
| Description                 | Text (Optional)                                                                                                                             |           |
| EPC ID                      | This is EPC ID of the vehicle. This will be entered to start with. Or the EPC ID can be extracted by scanning the tag with handheld reader. |           |

The above feature will be available both in mobile and web versions.

## Asset Transfer Enhancements

This section covers the changes requited to extend asset transfer to track movement via vehicle or asset tracking.

### Assumptions

1.  The key assumption is that there will be separate entry and exit readers. The readers will be marked whether it covers the entry or exit of a location.

2.  For asset movement, the vehicle may be used which will have its own tag. If we associate an asset with a vehicle for a transfer, the vehicle will be scanned which means the underlying assets are considered to be scanned too.

3.  In case of asset movement without a vehicle, the parent-child scanning feature (explained in Warehouse scenario) will be applicable here as well. If the Parent scanning sufficient flag is enabled, the child is assumed to be scanned as well.

4.  If there are no tags with Vehicle, the asset movement will not be tracked at all.

### New UI/Options in Asset Transfer Screen

The following changes will be done in Asset Transfer screen.

- Add a new Checkbox: *Enable Movement Tracking*

- If the above option is selected, the user must select either of the following options: Radio: *Vehicle Tracking* / *Asset Tracking*

- If Vehicle Tracking = Yes → Dropdown to select vehicle (source: Vehicle Master).

### Asset Transfer Status Flow

An asset transfer request will undergo the following status change in its journey.

1.  Transfer Request Created

2.  Request Approved *(approval workflow if defined)*

3.  Check-out

4.  Check-out Approved *(if a workflow is defined for check-out flow)*

5.  Check-in

6.  Check-in Complete *(if a workflow is defined for check-in flow)*

There is a possibility that any of the above process can be missed due to any issue. The below section covers the possible scenarios and user actions.

#### Scenarios

##### No Asset Transfer Request Created

###### Check-out Scanned

If no asset transfer request is created and the check-out(exit) of an asset has happened in a location, the check-out record cannot be associated with any request. This will be recorded as unregistered movement.

###### Check-in Scanned

If no asset transfer record is created even before scanning, the check-in(entry) will also be registered as unregistered movement.

If the asset transfer request is created before check-in and after check-out, the check-in(entry) will be associated with the request and will be considered as an authorised asset movement.

##### Missed Check-out

Assume an asset transfer request is created and approved. If the check-out(exit) is missed out and the asset/vehicle is scanned in an entry in another location(destination), the system should link the check-in with asset transfer request. In the movement tracking section of asset transfer, the check-out must be missing and check-in will be present.

#### Missed Check-in

If the asset check-out is successful and the check-in is missed, the system will not recognize whether the asset reached destination. If the asset has reached destination and check-in has not happened, the user can complete the transfer request by updating the comments.

### Force Completion

The user will be able to complete the transfer request by updating the comments though the check-out and check-in scans are not available. The check-in record will be present in Unregistered asset movement report.

Destination will change after approval of asset request.

### Location Matching

Once an asset scan record is received from the scanner, the system tries to match it up with an open request (transfer or disposal or maintenance). If any open request is available, the system will proceed to the check whether the reader location and asset’s designated location(In case of asset transfer request, check-out (exit) location must match with source location of the asset transfer request. Similarly the check-in(entry) location must match with destination location of the asset transfer request).

Location creation can be hierarchical and it can be granular to any level including floor, section etc. There is no necessity that the movement tracking Fixed RFID reader will be placed in the exact hierarchy of the asset. So the record can considered to be matched even if the match happens in any levels of the hierarchy above. For example, if an asset is mapped to a location, Aamal towers \> Building 1 \> Floor 2 \> Blue Zone and if the check-out has been tracked at Aamal towers entry, the locations should be matched. It will be considered to be matched even if it is tracked against Building 1 or Floor 2.

### Asset Transfer Creation - Validations

1.  If an open disposal request for an asset exists, new transfer cannot be raised.

2.  If an existing asset transfer request for the asset is in any status other than “Complete”, new transfer cannot be raised.

3.  If a schedule involving asset movement is present, new transfer cannot be raised.

4.  If a vehicle is enabled for the request, the chosen vehicle must not be associated with any open asset transfer request and activities.

### Tracking History

Every asset and vehicle should have the tracking history maintained with the location, reader, Check in/out, timestamp. If a vehicle is chosen during an asset transfer request and when the vehicle is tracked for a check-out from the location, the assets associated with the vehicle must be tracked for a check-out.

Only the readers that have been nominated as Entry and Exit will be part of this flow. The data from these readers alone will be considered for asset movement tracking in Asset Transfer.

## Schedule Enhancements

### Assumptions

- We assume that for certain type of maintenance activities, the asset may have to be taken out of the premises and the in/out movement from the premises must be tracked. This will not have a source and destination. Only Check-out and Check-in to the same location is expected.

### Create Schedule - Asset Movement Configuration

In Schedule creation screen, the following must be added.

*Asset Movement Tracking Required?* (Yes/No)

If Yes:

- Option: Vehicle Tracking or Asset Tracking

- Vehicle number will not be chosen in Schedule, it will be chosen as a part of activity

### Activity Enhancements

At present, the activity is executed in one-go with the user filling in the checklist and submitting the activity. If the Asset Movement is enabled for the schedule, the activity will follow a different life cycle.

If Vehicle option is enabled, the initiator must choose a vehicle from the list of vehicles.

The user should initiate the activity and proceed to make asset movement after that. The activity can be closed only if the asset is moved back to original location.

The lifecycle is covered below:

### Activity Lifecycle for Scheduled Asset Movement

- **Preconditions:** Schedule with Asset Movement Required = Yes.

- **Process Flow:**

  1.  **Initiate Activity** → Status: *In Progress*.

  2.  **Check-out** → History updated; status remains *In Progress*.

  3.  **Check-in** → History updated; status remains *In Progress*.

  4.  **Close Activity** → Status: *Completed*. Valid check-out and check-ins are tracked to this request.

  5.  **Force Closure:** Allowed if check-out or check-in not recorded; history must show movement details.

- **Validation Scenarios:**

  - Check-out before initiation

    - The out activity cannot be associated with any open request. So this movement will be shown in Unregistered Asset Movement Report.

    - Subsequent check-in can also be not associated with request and so this will be shown in Unregistered Asset Movement Report.

    - User will have to do a Closure by filling up other details and adding appropriate comments.

  - Check-in without matching check-out → **Unregistered Check-in**.

    - If a check-in is missed after a successful check-out, the user will have to complete the activity by adding appropriate comments. The Check-in will be recorded in Unregistered Asset Movement Report.

### One-Off Activity

The following controls must be added to one-off activity creation.

*Asset Movement Tracking Required?* (Yes/No)

If Yes:

- Option: Vehicle Tracking or Asset Tracking

- If Vehicle Tracking → Choose vehicle from Vehicle Master.

Like an activity generated for schedule with asset movement, the one-off activity with asset movement will follow similar flow.

- **Initiate Activity** → Status: *In Progress*.

- **Check-out** → History updated; status remains *In Progress*.

- **Check-in** → History updated; status remains *In Progress*.

- **Close Activity** → Status: *Completed*.

- **Force Closure:** Allowed if check-in not recorded; history must show movement details.

### Location Matching

Location matching rules defined for Asset Transfer is applicable for this one as well.

## Reporting – Fixed readers

### Reader-wise Asset Report – Entry and Exit

This report shows all vehicles and assets scanned by each reader. This will only cover the readers of type – Entrance In/Out.

| **Field**          | **Description**                                                                               |
|--------------------|-----------------------------------------------------------------------------------------------|
| Reader ID          | From Reader Master. Only the readers marked Entrance In/Out will be covered here.             |
| Reader Description |                                                                                               |
| Location           | Location of the reader                                                                        |
| Timestamp          | Scan time                                                                                     |
| Reader Type        | Entry/Exit                                                                                    |
| Vehicle Tracking   | Yes/No. Is this asset tracked through vehicle or is the asset itself tracked in the movement? |
| Vehicle Type       | From Vehicle Master                                                                           |
| Asset ID           |                                                                                               |
| EPC ID             | RFID EPC                                                                                      |

### Unregistered Asset Movement Report

This report will list all the assets scanned without an associated open transfer/maintenance request. This will only cover the readers of type – Entrance In/Out.

| **Field**          | **Description**                                                                               |
|--------------------|-----------------------------------------------------------------------------------------------|
| Reader ID          |                                                                                               |
| Reader Description |                                                                                               |
| Location           | Location of the reader                                                                        |
| Timestamp          | Timestamp of the scan                                                                         |
| Reader Type        | Entry/Exit                                                                                    |
| EPC ID             |                                                                                               |
| Vehicle RFID       | Yes/No. Is this asset tracked through vehicle or is the asset itself tracked in the movement? |
| Asset ID           |                                                                                               |

## Fixed Readers for Warehouse – Functional Requirements

Fixed RFID readers are installed in warehouses too and this will be used to track whether an asset is in designated place or not.

The principle for readers categorized as “Others” is as follows:

- We assume that the readers would be used to verify whether the assets are static and are in the location they are supposed to be.

- **<u>KEY ASSUMPTION: If assets are held in pallet and if pallet has its own tag, the user must associate the pallet as the parent entity for the asset.</u>**

- A new option “Associate with Parent asset scanning” will be added. If this is selected, the child ID will be considered as scanned if the parent asset is scanned.

### Asset – New Field

If the user selects an asset as a parent, the following option will be shown and the user must select Yes/No.

- Associate with Parent asset scanning

If this is set as “Yes”, the scanning of parent would mean that the child is also present and will not be reported in missing assets report.

### Reader Scanning Process

RFID reader will be scanning several times within a minute(based on configuration done in antenna) and send the details to the middleware. A threshold will be set internally, say 60 minutes and the asset record will be updated from the feed received from the RFID reader.

The asset information will hold the following values which will be updated from the reader

- Last Scanned at – Date and Time

- Last Scanned Location

If there is a mismatch between asset location and scanned location, the field will be highlighted in red in Asset Information screen.

## Fixed Readers for Warehouse - Reporting

### Asset Location Mismatch report

The following fields will be present in the report

- Asset ID

- Asset Name

- Asset Location

- Scanned Reader ID

- Scanned Location

- Scanned TimeStamp

# Handheld Readers – Functional Requirements

## Device Registration

The device registration can be done in reader master as it is done for fixed readers however the parameters for hand-held readers are different to the ones for Fixed Readers.

To start with, we will not associate the hand-held reader with any department or location or user. The device will just be registered and when a scan is done, the reader ID alone is validated to confirm whether the scan is done with registered reader only.

Hand-held reader parameters must be revisited after SDK analysis. This will have the following parameters to start with.

| **Field**        | **Description**                |
|------------------|--------------------------------|
| Device ID        | Unique Hardware ID or IMEI     |
| Device Name      | User must assign a unique name |
| User Credentials | TBC                            |

The above feature will be available both in mobile and web versions.

## Pairing

This section needs to be revisited once the SDK analysis is complete. There will be no separate pairing between the application and handheld reader. The hand-held reader will have a computer(mobile) and the mobile application will be installed there.

By opening the app in the hand-held computer and invoking the scan, the pairing should automatically be done.

## User Journeys

This is covered in Mobile requirements. Copying it here just to ensure the comprehensiveness of this document.

### Asset Transfer

The user will be able to invoke the hand-held reader and scan the RFID tags or bar codes of several assets in one-go. All the scanned asset IDs will be displayed in the mobile screen and the user will b able to initiate the asset transfer journey. Asset Transfer process has been covered in separate requirement document.

The asset transfers initiated from mobile should also undergo workflow process if workflows have been set up for the same.

### Asset Disposal

The user should be able to invoke the reader and scan a bar code or RFID and the system must fetch the details of the asset and the user must enter the details related to asset disposal and proceed to make a disposal. The asset disposal process is covered in detail in a separate requirement document.

While scanning, the user should be able to scan multiple assets and initiate asset disposal together. As soon as the user scans the asset, the assets must be listed and the user should be able to initiate an asset disposal for all the assets scanned thus far.

The asset disposals initiated from mobile should also undergo workflow process if workflows have been set up for the same. The asset disposal history and status must be maintained in the system like the web app.

### Audit

Like web version, the user will be able to create and view audit requests. During the execution of audit requests, hand-held readers will be used extensively.

Creation of an audit request and viewing of pending requests have been covered in separate requitements. If the audit is assigned to a person or part of the group, the user will be able to view the pending audits. The user can click on the scan option in the audit request and will be able to scan multiple assets and the assets thus scanned will be marked as present.

It is necessary that the user first selects the audit activity and proceed to do the scan.

The user will be able to scan the assets and marking of assets will be done automatically.

- If the scanned asset is present in the scope of asset audit, it will be marked as Present automatically.

- If there is an asset scanned and it is not in scope of asset audit, the scanned asset will be marked as invalid asset.

- Rest of the assets in the original scope of asset audit will continue to be “Not Present”.

There is no necessity that the all the assets in a request must be scanned in one-go. The user can do the scans any number of times and the user has to do the submission through the mobile app to close the audit task.
