# Vehicle Transfer Integration

## User Story

As an Asset Manager, I want to associate vehicles with asset transfer requests, so that I can track the movement of multiple assets efficiently using vehicle-based RFID scanning.

## Acceptance Criteria

- When creating an asset transfer request, I can enable "Movement Tracking" option
- If Movement Tracking is enabled, I can select either "Vehicle Tracking" or "Asset Tracking"
- If "Vehicle Tracking" is selected, I can choose a vehicle from a dropdown list of registered vehicles
- The system validates that the selected vehicle is not already associated with another open transfer request
- When a vehicle associated with a transfer request is scanned by an exit reader at the source location:
  - All assets in the transfer request are automatically marked as checked-out
  - The system records the timestamp and location of the scan
- When a vehicle associated with a transfer request is scanned by an entry reader at the destination location:
  - All assets in the transfer request are automatically marked as checked-in
  - The system records the timestamp and location of the scan
- I can view the vehicle and its movement details in the asset transfer request

## Dependencies

- Vehicle registration functionality must be implemented
- Asset transfer request functionality must be implemented
- RFID reader infrastructure must be in place

## Notes

- The system assumes that all assets in the transfer request are present in the vehicle when it is scanned
- If a vehicle is not selected for a transfer request, each asset must be individually tracked