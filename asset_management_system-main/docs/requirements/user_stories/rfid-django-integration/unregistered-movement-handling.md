# US-RFID-DJANGO-41: Unregistered Movement Handling

## User Story
As an Asset Manager, I want the system to track and report on unregistered asset movements (those without an associated transfer request), so that I can identify unauthorized movements and take appropriate action.

## Acceptance Criteria
1. The system shall detect when an asset or vehicle is scanned by an entry or exit reader without an associated open transfer request
2. The system shall record these unregistered movements with the following information:
   - Asset/Vehicle ID
   - Reader ID and description
   - Reader location
   - Timestamp
   - Reader type (Entry/Exit)
   - EPC ID
   - Whether it was a vehicle RFID or asset RFID
3. The system shall provide a dedicated "Unregistered Asset Movement Report" with filtering and sorting capabilities
4. The system shall allow administrators to associate an unregistered movement with a transfer request created after the fact
5. The system shall provide notifications for unregistered movements based on configurable rules
6. The system shall maintain a history of all unregistered movements for audit purposes

## Dependencies
- RFID Reader infrastructure must be implemented
- Asset and Vehicle master data must be implemented
- RFID event processing must be implemented

## Notes
- Unregistered movements can occur in several scenarios:
  - No asset transfer request was created before movement
  - An asset was moved without proper authorization
  - The asset's tag was read unexpectedly
- This feature is important for security and compliance purposes
- This is a Django backend feature that processes data received from the middleware

## Implementation Status
Planned