# Vehicle RFID Tag Reading

## US-RFID-EDGE-20: Vehicle RFID Tag Reading

As an Asset Manager, I want the RFID edge device to read vehicle RFID tags at entry and exit points, so that I can automatically track the movement of assets being transported in these vehicles.

### Acceptance Criteria

- The RFID reader can detect and read vehicle RFID tags at entry and exit points
- The reader captures the EPC ID of the vehicle tag
- The reader records the timestamp of the scan
- The reader identifies its own location and reader type (entry/exit)
- The reader transmits the following data to the middleware:
  - Vehicle EPC ID
  - Reader ID
  - Reader location
  - Reader type (entry/exit)
  - Timestamp
- The reader handles multiple vehicle tag reads without data loss
- The reader provides visual or audible confirmation when a tag is successfully read
- The reader operates reliably in various environmental conditions

### Dependencies

- RFID reader hardware must be installed at entry and exit points
- Vehicle RFID tags must be properly attached to vehicles
- Network connectivity must be available for data transmission

### Notes

- The system assumes that all assets associated with a vehicle for transfer are present in the vehicle when it is scanned
- The reader should be configured to avoid reading the same tag multiple times within a short period