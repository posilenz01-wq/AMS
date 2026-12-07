# US-RFID-DJANGO-31: Reader Type Configuration

## User Story
As an administrator, I want to configure the type of RFID reader (Entry/Exit/Other), so that the system can correctly interpret and process the RFID data based on the reader's purpose.

## Acceptance Criteria
1. The system shall provide a dropdown field for Reader Type with options: Entry / Exit / Other
2. The Reader Type field shall be available in the Reader Master screen
3. The Reader Type shall be editable when creating or updating a reader
4. The Reader Type shall be stored with the reader configuration
5. The system shall use the Reader Type to determine how to process RFID data:
   - Entry readers track assets entering a location
   - Exit readers track assets leaving a location
   - Other readers (like warehouse readers) track asset presence without entry/exit context
6. The Reader Type configuration shall be available in both web and mobile versions

## Dependencies
- US-RFID-DJANGO-30: Reader Registration and Management

## Notes
- Entry and Exit readers are used for asset movement tracking in transfers and activities
- Other readers are primarily used for warehouse monitoring and asset location verification
- The Reader Type determines which reports the reader's data will appear in