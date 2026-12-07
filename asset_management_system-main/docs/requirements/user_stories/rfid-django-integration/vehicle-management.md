# Vehicle Registration and Management

## User Story

As an Asset Manager, I want to register and manage vehicles in the system, so that I can track asset movements associated with these vehicles using RFID technology.

## Acceptance Criteria

- I can add a new vehicle with the following fields:
  - Vehicle Name (required)
  - Vehicle Registration Number (required, unique)
  - Vehicle Manufacturer (optional, from Manufacturer Master)
  - Vehicle Model (optional, from Model Master)
  - Description (optional)
  - EPC ID (RFID tag identifier)
- I can view a list of all registered vehicles
- I can edit existing vehicle details
- I can delete a vehicle if it's not associated with any active asset transfer
- The vehicle management interface is available on both web and mobile versions
- I receive appropriate validation messages when entering invalid data
- I can search for vehicles by name, registration number, or manufacturer

## Dependencies

- Manufacturer Master must be set up with appropriate manufacturers
- Model Master must be set up with appropriate models
- RFID tag infrastructure must be in place for vehicle tagging

## Notes

- The EPC ID can be entered manually or scanned using a handheld RFID reader
- Vehicles with RFID tags will be used to track the movement of assets associated with them during transfers