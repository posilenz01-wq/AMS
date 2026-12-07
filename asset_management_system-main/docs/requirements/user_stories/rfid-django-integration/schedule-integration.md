# Schedule Integration

## US-RFID-DJANGO-24: Schedule Integration with RFID Movement Tracking

As a Maintenance Manager, I want to integrate scheduled maintenance activities with RFID movement tracking, so that asset movements for maintenance purposes can be automatically tracked.

### Acceptance Criteria

- When creating or editing a schedule, I can enable "Asset Movement Tracking Required" option
- If Asset Movement Tracking is enabled, I can select either "Vehicle Tracking" or "Asset Tracking"
- The system validates that assets in the schedule are not already part of open transfer requests
- When an activity is initiated from a schedule with movement tracking enabled:
  - The system prepares to track asset movements related to the activity
  - The system associates RFID scan events with the activity based on the assets involved
- When an asset/vehicle associated with an activity is scanned by an exit reader:
  - The system records the check-out event and associates it with the activity
  - The system updates the activity status appropriately
- When an asset/vehicle associated with an activity is scanned by an entry reader:
  - The system records the check-in event and associates it with the activity
  - The system updates the activity status appropriately
- The system provides a view of all asset movements related to scheduled activities
- The system prevents closing an activity until all assets have been checked back in (unless force completed)

### Dependencies

- Schedule and Activity management must be implemented
- RFID reader infrastructure must be implemented
- Asset Master must be implemented
- Vehicle Master must be implemented (for vehicle tracking)

### Notes

- For scheduled maintenance activities, assets may be taken out of the premises and brought back to the same location
- Unlike transfers, scheduled activities with movement tracking don't have a source and destination - only check-out and check-in to the same location
- Vehicle selection happens at the activity level, not at the schedule level