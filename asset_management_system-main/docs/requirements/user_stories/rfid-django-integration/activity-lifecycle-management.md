# Activity Lifecycle Management

## US-RFID-DJANGO-25: Activity Lifecycle Management with RFID Integration

As a Maintenance Manager, I want the system to manage the lifecycle of maintenance activities with RFID movement tracking, so that activities requiring asset movement follow a consistent process.

### Acceptance Criteria

- For activities with Asset Movement Tracking enabled, the system supports the following lifecycle:
  - Initiate Activity → Status: In Progress
  - Check-out (via RFID) → History updated; status remains In Progress
  - Check-in (via RFID) → History updated; status remains In Progress
  - Close Activity → Status: Completed (only allowed after check-in is recorded)
- If Vehicle Tracking is enabled for an activity, I can select a vehicle from the list of available vehicles
- The system validates that the selected vehicle is not already associated with another open activity or transfer
- The system prevents closing an activity until all assets have been checked back in
- I can force close an activity if check-out or check-in was missed, but I must provide comments explaining the reason
- The system maintains a complete history of the activity lifecycle, including:
  - All status changes with timestamps
  - All RFID scan events (check-out/check-in)
  - All manual interventions (force closure) with user information and comments
- The system handles one-off activities with the same lifecycle as scheduled activities
- For one-off activities, I can enable Asset Movement Tracking and select tracking options during creation

### Dependencies

- Schedule and Activity management must be implemented
- RFID reader infrastructure must be implemented
- Asset Master must be implemented
- Vehicle Master must be implemented (for vehicle tracking)

### Notes

- Activities with movement tracking follow a different lifecycle than regular activities
- Check-out and check-in events are automatically recorded via RFID scans
- Force closure should only be used when normal scanning processes have failed
- One-off activities follow the same movement tracking process as scheduled activities