# Location Hierarchy Matching

## US-RFID-DJANGO-21: Location Hierarchy Matching for Asset Movements

As an Asset Manager, I want the system to match RFID scan locations with asset transfer locations using hierarchical location matching, so that transfers can be properly tracked even when readers are not at the exact same hierarchical level as the asset's designated location.

### Acceptance Criteria

- The system matches RFID scan locations with asset transfer source/destination locations
- The system supports hierarchical location matching, where a match is valid if it occurs at any level of the hierarchy above the specific location
- For check-out (exit) scans, the system matches the reader location with the source location of the asset transfer request
- For check-in (entry) scans, the system matches the reader location with the destination location of the asset transfer request
- The system considers a match valid in the following scenarios:
  - Exact location match
  - Reader location is a parent of the asset's designated location in the hierarchy
  - Reader location is in the same branch of the hierarchy as the asset's designated location
- The system logs the details of location matching for audit purposes
- The system provides configuration options for location matching rules
- The system handles exceptions when location matching fails

### Dependencies

- Location Master with hierarchical location structure must be implemented
- RFID reader location configuration must be implemented
- Asset transfer functionality must be implemented

### Notes

- Location creation can be hierarchical and granular to any level (building, floor, section, etc.)
- RFID readers may not be placed at the exact hierarchy level of the asset's designated location
- Example: If an asset is mapped to "Aamal towers > Building 1 > Floor 2 > Blue Zone" and is scanned at "Aamal towers" entry, the locations should match