# Movement Tracking Configuration

## User Story

As an Asset Manager, I want to configure RFID movement tracking options for asset transfers, so that I can automate the check-out and check-in process using RFID technology.

## Acceptance Criteria

- I can enable or disable movement tracking for each asset transfer request
- When movement tracking is enabled, I can select between "Vehicle Tracking" and "Asset Tracking" options
- If "Vehicle Tracking" is selected, I can choose a vehicle from a dropdown populated from the Vehicle Master
- The system validates that the selected vehicle is not already associated with another open transfer request
- The system clearly indicates whether movement tracking is enabled for a transfer request
- I can modify the tracking configuration before the transfer is executed
- The tracking configuration is preserved in the transfer history
- The movement tracking option is available in both web and mobile interfaces

## Dependencies

- Vehicle Master must be implemented
- RFID Reader Master must be implemented
- Asset Transfer functionality must be implemented

## Notes

- Vehicle Tracking assumes that all assets in the transfer request are present in the vehicle when it is scanned
- Asset Tracking requires individual asset tags to be scanned
- If a vehicle does not have an RFID tag, asset movement tracking will not be automated