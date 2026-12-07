# Reader Location Assignment

## User Story

As an Asset Manager, I want to assign RFID readers to specific locations in the location hierarchy, so that asset movements can be properly tracked and associated with the correct locations.

## Acceptance Criteria

- I can assign a reader to any location in the location hierarchy
- I can select locations from a dropdown populated from the Location Master
- I can view which readers are assigned to each location
- I can reassign readers to different locations if needed
- The system uses the reader's assigned location for:
  - Matching asset movements with transfer requests
  - Determining entry/exit points for locations
  - Reporting on asset movements by location
- Location assignment is available in both web and mobile interfaces
- When a reader detects an asset, the system associates that scan with the reader's assigned location

## Dependencies

- Location Master with hierarchical location structure must be implemented
- Reader registration functionality must be implemented

## Notes

- The system supports hierarchical location matching, where a scan at a higher level in the hierarchy (e.g., building entrance) can be matched with a transfer request for a more specific location within that hierarchy (e.g., specific room)
- Location matching logic will consider a match valid if it occurs at any level of the hierarchy above the specific location