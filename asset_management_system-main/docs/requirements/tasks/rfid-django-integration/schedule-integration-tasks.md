# Schedule Integration with RFID Movement Tracking

This document contains the detailed tasks for implementing the integration between scheduled maintenance activities and RFID movement tracking as described in user story [US-RFID-DJANGO-24](../../user_stories/rfid-django-integration/schedule-integration.md).

## Overview

The integration will allow asset movements for maintenance purposes to be automatically tracked using the existing RFID infrastructure. Unlike transfers, scheduled activities with movement tracking don't have a source and destination - only check-out and check-in to the same location. Vehicle selection happens at the activity level, not at the schedule level.

## Implementation Tasks

For the detailed implementation tasks, please refer to:

[RFID Schedule Integration Tasks](../rfid-schedule-integration-tasks.md)

## Key Features

1. Enable "Asset Movement Tracking Required" option when creating or editing a schedule or one-off activity
2. Select either "Vehicle Tracking" or "Asset Tracking" when movement tracking is enabled
3. Validate that assets in the schedule/activity are not already part of open transfer requests
4. Track asset movements related to scheduled and one-off activities
5. Record check-out events when assets/vehicles are scanned by exit readers
6. Record check-in events when assets/vehicles are scanned by entry readers
7. Update activity status based on movement events
8. Provide a view of all asset movements related to activities
9. Prevent closing an activity until all assets have been checked back in (unless force completed)

## Dependencies

- Schedule and Activity management must be implemented
- RFID reader infrastructure must be implemented
- Asset Master must be implemented
- Vehicle Master must be implemented (for vehicle tracking)