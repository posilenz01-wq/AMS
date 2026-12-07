# US-RFID-DJANGO-40: Hierarchical Location Matching

## User Story
As an Asset Manager, I want the system to match RFID scan locations with asset transfer locations using hierarchical location matching, so that transfers can be processed correctly even when readers are not at the exact same hierarchical level as the asset's designated location.

## Acceptance Criteria
1. The system shall implement hierarchical location matching for RFID events
2. When an asset is scanned by a reader, the system shall match the reader's location with the asset's source/destination location in any open transfer request
3. The match shall be considered valid if:
   - The locations are exactly the same, OR
   - The reader's location is a parent of the asset's location in the hierarchy, OR
   - The reader's location is a child of the asset's location in the hierarchy
4. For example, if an asset is mapped to "Aamal towers > Building 1 > Floor 2 > Blue Zone" and is scanned at a reader located at "Aamal towers" or "Aamal towers > Building 1", the locations shall be considered a match
5. The system shall log the hierarchical relationship between the matched locations for audit purposes
6. The system shall provide configuration options to control the depth of hierarchical matching

## Dependencies
- Location hierarchy must be implemented in the system
- Reader location assignment must be implemented
- Asset transfer functionality must be implemented

## Notes
- This feature is critical for practical RFID deployment as readers cannot always be placed at the exact hierarchical level of every asset's location
- The hierarchical matching applies to both check-out (exit) and check-in (entry) operations
- This is a Django backend feature that processes data received from the middleware

## Implementation Status
Planned