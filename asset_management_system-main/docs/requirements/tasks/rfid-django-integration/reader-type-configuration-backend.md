# Reader Type Configuration - Backend Tasks

## Overview

This document outlines the backend tasks required to implement the Reader Type Configuration functionality as described in the user story US-RFID-DJANGO-31. The implementation will allow administrators to configure RFID reader types (Entry/Exit/Other) to correctly interpret and process RFID data based on the reader's purpose.

## User Story Reference

**US-RFID-DJANGO-31: Reader Type Configuration**

As an administrator, I want to configure the type of RFID reader (Entry/Exit/Other), so that the system can correctly interpret and process the RFID data based on the reader's purpose.

## Backend Tasks

### Database Changes

1. **Update Reader Model**
   - Add a `reader_type` field to the Reader model with choices:
     ```python
     READER_TYPE_CHOICES = [
         ('ENTRY', 'Entry'),
         ('EXIT', 'Exit'),
         ('OTHER', 'Other'),
     ]
     reader_type = models.CharField(
         max_length=10,
         choices=READER_TYPE_CHOICES,
         default='OTHER',
         verbose_name='Reader Type'
     )
     ```
   - Create and run a migration to apply the database changes
   - Add appropriate indexes for query optimization

2. **Update Existing Data**
   - Create a data migration to set default reader types for existing readers

### API Endpoints

1. **Update Reader API**
   - Modify the Reader serializer to include the `reader_type` field:
     ```python
     class ReaderSerializer(serializers.ModelSerializer):
         class Meta:
             model = Reader
             fields = [..., 'reader_type', ...]
     ```
   - Ensure the `reader_type` field is included in:
     - GET /api/readers/ (list endpoint)
     - GET /api/readers/{id}/ (detail endpoint)
     - POST /api/readers/ (create endpoint)
     - PUT/PATCH /api/readers/{id}/ (update endpoint)

2. **Add Validation**
   - Add validation to ensure `reader_type` is one of the allowed values
   - Return appropriate error messages for invalid values

3. **Add Filtering**
   - Add filtering capability to the Reader API to filter by `reader_type`
   - Example: GET /api/readers/?reader_type=ENTRY

### Business Logic

1. **Reader Type Processing Logic**
   - Implement logic to process RFID data differently based on reader type:
     ```python
     def process_rfid_data(reader_id, tag_data):
         reader = Reader.objects.get(id=reader_id)
         
         if reader.reader_type == 'ENTRY':
             # Logic for entry readers (asset entering a location)
             process_asset_entry(reader, tag_data)
         elif reader.reader_type == 'EXIT':
             # Logic for exit readers (asset leaving a location)
             process_asset_exit(reader, tag_data)
         else:  # OTHER
             # Logic for other readers (warehouse monitoring, etc.)
             process_asset_presence(reader, tag_data)
     ```

2. **Entry Reader Logic**
   - Implement `process_asset_entry` function to handle assets entering a location
   - Update asset location records
   - Create movement records
   - Match with transfer requests if applicable

3. **Exit Reader Logic**
   - Implement `process_asset_exit` function to handle assets leaving a location
   - Update asset location records
   - Create movement records
   - Match with transfer requests if applicable

4. **Other Reader Logic**
   - Implement `process_asset_presence` function to handle asset presence detection
   - Update last seen timestamp
   - Do not create movement records unless configured to do so

### Testing

1. **Unit Tests**
   - Write unit tests for the Reader model with the new `reader_type` field
   - Test validation of `reader_type` values
   - Test default value assignment

2. **API Tests**
   - Write tests for the updated Reader API endpoints
   - Test creation, retrieval, update, and filtering by `reader_type`

3. **Integration Tests**
   - Write integration tests for the RFID data processing logic
   - Test different scenarios for each reader type

## Dependencies

- Reader Registration and Management functionality must be implemented
- Location Master must be set up with appropriate locations
- Asset tracking functionality must be implemented

## Assumptions

- The system already has a Reader model for storing reader information
- The system has an API for managing readers
- The system has a mechanism for processing RFID data

## Notes

- The reader type determines how the system interprets RFID data:
  - Entry readers track assets entering a location
  - Exit readers track assets leaving a location
  - Other readers track asset presence without entry/exit context
- The implementation should be flexible to accommodate future reader types if needed