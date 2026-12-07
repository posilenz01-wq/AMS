# Warehouse Monitoring Integration

## US-RFID-DJANGO-26: Warehouse Monitoring Integration with RFID

As a Warehouse Manager, I want to integrate warehouse RFID readers with the asset management system, so that I can verify whether assets are in their designated locations.

### Acceptance Criteria

- The system processes scan data from warehouse RFID readers (type "Other")
- The system compares the scanned location of assets with their designated locations in the system
- The system updates the following asset information based on RFID scans:
  - Last Scanned at – Date and Time
  - Last Scanned Location
- If there is a mismatch between an asset's designated location and its scanned location, the system:
  - Highlights the discrepancy in the Asset Information screen
  - Includes the asset in the Asset Location Mismatch report
- I can configure a parent-child relationship between assets (e.g., pallet and items on the pallet)
- I can enable "Associate with Parent asset scanning" flag for child assets
- If the "Associate with Parent asset scanning" flag is enabled for a child asset:
  - When the parent asset is scanned, all child assets are considered present at the same location
  - Child assets are not reported as missing if their parent is scanned
- The system provides a configurable threshold (e.g., 60 minutes) for how frequently asset location data should be updated
- The system maintains a history of all location scans for audit purposes

### Dependencies

- Asset Master must be implemented with location assignment
- RFID reader infrastructure must be implemented in warehouse locations
- Parent-child asset relationship functionality must be implemented

### Notes

- Warehouse readers are used to verify whether assets are in their designated locations
- The scanning frequency is configured at the reader level
- The threshold for updating asset records is configured at the system level
- Parent-child scanning is particularly useful for assets held in pallets or containers