# Reader-Based Reporting

## US-RFID-DJANGO-27: Reader-wise Asset Report

As an Asset Manager, I want to generate reports showing all vehicles and assets scanned by each reader, so that I can analyze movement patterns and verify proper system operation.

### Acceptance Criteria

- I can generate a report showing all assets and vehicles scanned by each reader
- The report includes the following fields:
  - Reader ID
  - Reader Description
  - Location
  - Timestamp
  - Reader Type (Entry/Exit)
  - Vehicle Tracking (Yes/No)
  - Vehicle Type (if applicable)
  - Asset ID
  - EPC ID
- I can filter the report by:
  - Date range
  - Reader ID/Location
  - Reader Type
  - Asset ID/Type
  - Vehicle ID/Type
- I can sort the report by any column
- I can export the report to standard formats (CSV, Excel, PDF)
- The report only includes readers of type Entry/Exit
- The report is available in the web interface
- The report data is updated in real-time as new scans occur

### Dependencies

- RFID reader infrastructure must be implemented
- Asset and Vehicle Master must be implemented
- RFID integration with asset transfers must be implemented
- Reporting framework must be implemented

### Notes

- This report is focused on entry/exit readers and movement tracking
- The report helps verify that readers are functioning correctly
- The report can be used to analyze traffic patterns and optimize reader placement