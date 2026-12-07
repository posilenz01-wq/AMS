# Location Mismatch Reporting

## US-RFID-DJANGO-29: Asset Location Mismatch Report

As a Warehouse Manager, I want to generate reports showing assets whose scanned location doesn't match their designated location, so that I can identify misplaced assets and correct their locations.

### Acceptance Criteria

- I can generate a report showing all assets whose scanned location doesn't match their designated location
- The report includes the following fields:
  - Asset ID
  - Asset Name
  - Asset Designated Location
  - Scanned Reader ID
  - Scanned Location
  - Scanned Timestamp
- I can filter the report by:
  - Date range
  - Asset ID/Type
  - Designated Location
  - Scanned Location
  - Time since last scan
- I can sort the report by any column
- I can export the report to standard formats (CSV, Excel, PDF)
- The report only includes readers of type "Other" (warehouse readers)
- The report is available in the web interface
- The report data is updated in real-time as new scans occur
- The report includes a severity indicator based on how long the asset has been in the wrong location
- I can configure notifications to be sent when high-value assets are detected in this report

### Dependencies

- RFID reader infrastructure must be implemented in warehouse locations
- Asset Master must be implemented with location assignment
- Warehouse RFID integration must be implemented
- Reporting framework must be implemented

### Notes

- This report is focused on warehouse readers and location verification
- The report helps ensure assets are stored in their proper locations
- Parent-child relationships should be considered when determining location mismatches
- If a parent asset has the "Associate with Parent asset scanning" flag enabled, its children should not be reported as misplaced if the parent is in the correct location