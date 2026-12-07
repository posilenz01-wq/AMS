# Transfer Request Validation

## US-RFID-DJANGO-22: Transfer Request Validation for RFID-Enabled Transfers

As an Asset Manager, I want the system to validate asset transfer requests with RFID tracking enabled, so that conflicts and invalid transfers are prevented.

### Acceptance Criteria

- The system validates that an asset is not already part of an open transfer request before allowing a new transfer
- The system validates that an asset does not have an open disposal request before allowing a transfer
- The system validates that an asset is not part of a scheduled activity involving movement before allowing a transfer
- If vehicle tracking is enabled for a transfer, the system validates that:
  - The selected vehicle is not already associated with another open transfer request
  - The selected vehicle is not associated with any open activities
  - The selected vehicle has a valid RFID tag registered
- The system provides clear error messages when validation fails, explaining the specific reason
- The system logs all validation failures for audit purposes
- The validation is performed in real-time during transfer request creation
- The validation rules are configurable by administrators

### Dependencies

- Asset Transfer functionality must be implemented
- Vehicle Master must be implemented
- Schedule and Activity management must be implemented
- RFID integration with asset transfers must be implemented

### Notes

- Validation rules ensure data integrity and prevent conflicts in asset movement tracking
- The system should provide suggestions for resolving validation failures when possible
- Validation should be performed both in the UI and at the API level to ensure consistency