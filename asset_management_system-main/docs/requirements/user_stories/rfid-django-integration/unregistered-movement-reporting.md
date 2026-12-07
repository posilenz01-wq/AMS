# Unregistered Movement Reporting

## US-RFID-DJANGO-28: Unregistered Asset Movement Report

As a Security Manager, I want to generate reports showing all assets scanned without an associated open transfer or maintenance request, so that I can identify unauthorized asset movements.

### Acceptance Criteria

- I can generate a report showing all assets and vehicles scanned without an associated open transfer or maintenance request
- The report includes the following fields:
  - Reader ID
  - Reader Description
  - Location
  - Timestamp
  - Reader Type (Entry/Exit)
  - EPC ID
  - Vehicle RFID (Yes/No)
  - Asset ID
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
- The report includes a severity indicator based on asset value or classification
- I can configure notifications to be sent when high-value assets are detected in this report

### Dependencies

- RFID reader infrastructure must be implemented
- Asset and Vehicle Master must be implemented
- RFID integration with asset transfers must be implemented
- Reporting framework must be implemented

### Notes

- This report is critical for security and compliance purposes
- Unregistered movements may indicate unauthorized asset transfers or security breaches
- The report should be reviewed regularly as part of security procedures