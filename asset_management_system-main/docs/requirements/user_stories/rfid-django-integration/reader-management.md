# Reader Registration and Management

## User Story

As an Asset Manager, I want to register and manage RFID readers in the system, so that I can track and monitor assets using RFID technology.

## Acceptance Criteria

- I can add a new RFID reader with the following required fields:
  - Reader Name (unique text identifier)
  - Device ID (unique text identifier)
  - IP Address (for Fixed readers)
  - Port (numeric, for Fixed readers)
  - Key (authentication key)
  - Location (from Location Master)
  - Reader Type (Entry/Exit/Other)
- I can view a list of all registered RFID readers
- I can edit existing RFID reader details
- I can delete an RFID reader if it's not associated with any active tracking
- The reader management interface is available on both web and mobile versions
- I receive appropriate validation messages when entering invalid data

## Dependencies

- Location Master must be set up with appropriate locations
- Network infrastructure must be in place for fixed readers

## Notes

- IP Address and Port configuration may be revisited once more clarity is obtained on reader specifications
- Authentication key requirements will be revisited once more clarity is obtained on reader specifications