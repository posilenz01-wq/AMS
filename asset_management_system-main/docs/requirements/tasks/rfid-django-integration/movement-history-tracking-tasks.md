# Movement History Tracking Tasks

This document outlines the tasks required to implement the "Movement History Tracking" user story for RFID integration with the asset transfer system.

## User Story Reference

**As an Asset Manager, I want the system to maintain a comprehensive history of asset and vehicle movements detected by RFID readers, so that I have a complete audit trail for tracking and compliance purposes.**

## Current System Analysis

The existing system already has partial implementation of movement tracking:

1. The system has models for tracking RFID scans:
   - `AssetScan` for tracking asset scans
   - `VehicleScan` for tracking vehicle scans
   - `AssetMovement` for tracking asset movements between locations

2. The system tracks transfer status changes in:
   - `TransferStatusHistory` for recording status changes in transfers

3. The system already processes RFID scans through:
   - `VehicleScanService` for processing vehicle scans
   - `TransferStatusAutomationService` for updating transfer statuses based on scans

## Backend Tasks

### API Endpoints

1. **Enhance Movement History API**
   - Create GET `/api/rfid/movements/` endpoint with filtering options for retrieving movement history
   - Create GET `/api/rfid/movements/asset/{asset_id}/` endpoint to retrieve movement history for a specific asset
   - Create GET `/api/rfid/movements/vehicle/{vehicle_id}/` endpoint to retrieve movement history for a specific vehicle
   - Create GET `/api/rfid/movements/transfer/{transfer_id}/` endpoint to retrieve movement history for a specific transfer

2. **Export API**
   - Create GET `/api/rfid/movements/export/` endpoint with format parameter (csv, excel, pdf)
   - Implement export functionality for different formats

### Database Enhancements

1. **Enhance AssetMovement Model**
   - Add additional fields to the existing `AssetMovement` model:
     - `transfer_request` (Foreign Key to AssetTransferRequest, nullable)
     - `activity` (Foreign Key to Activity, nullable)
     - `is_authorized` (Boolean, to distinguish between authorized and unauthorized movements)
     - `details` (JSONField, for storing additional movement details)

2. **Create VehicleMovement Model**
   - Create a new model to track vehicle movements:
     - `id` (Primary Key)
     - `vehicle` (Foreign Key to Vehicle)
     - `reader` (Foreign Key to RFID Reader)
     - `location` (Foreign Key to Location)
     - `timestamp` (DateTime)
     - `movement_type` (Enum: "ENTRY", "EXIT", "PRESENCE")
     - `transfer_request` (Foreign Key to AssetTransferRequest, nullable)
     - `is_authorized` (Boolean)
     - `details` (JSONField)

3. **Indexes and Constraints**
   - Add indexes to optimize query performance
   - Add constraints to ensure data integrity

### Business Logic

1. **Movement Recording Enhancement**
   - Enhance the existing scan processing logic to create movement records
   - Implement logic to determine if a movement is authorized or unauthorized
   - Associate movements with transfer requests and activities when applicable
   - Handle vehicle-based transfers by recording movements for all associated assets

2. **Query and Filtering Logic**
   - Implement filtering by date range, location, movement type, and authorization status
   - Implement filtering by associated request/activity
   - Implement pagination for large result sets
   - Optimize queries for performance

3. **Export Logic**
   - Implement CSV export functionality
   - Implement Excel export functionality
   - Implement PDF export functionality

## Frontend Tasks

### UI Components

1. **Movement History Dashboard**
   - Create a dedicated page for viewing movement history
   - Implement data table with columns for all relevant movement information
   - Add filtering controls for date range, location, movement type, and authorization status
   - Add pagination controls for navigating large result sets
   - Add export buttons for different formats
   - Implement visualization components (charts, graphs) for movement patterns

2. **Asset Detail View Enhancement**
   - Add movement history tab to asset detail view
   - Display movement history specific to the asset
   - Include filtering and export functionality
   - Add timeline visualization for asset movements

3. **Vehicle Detail View Enhancement**
   - Add movement history tab to vehicle detail view
   - Display movement history specific to the vehicle
   - Include filtering and export functionality
   - Add timeline visualization for vehicle movements

4. **Transfer Detail View Enhancement**
   - Add movement history section to transfer detail view
   - Display movement events associated with the transfer
   - Add visual indicators for check-out and check-in events

### API Integration

1. **Movement History Retrieval**
   - Implement API calls to retrieve movement history with filter parameters
   - Handle response data to display in data table and visualizations
   - Implement pagination logic for API calls
   - Add caching for frequently accessed data

2. **Asset/Vehicle-Specific Movement History**
   - Implement API calls to retrieve asset/vehicle-specific movement history
   - Display movement history in respective detail views
   - Implement real-time updates for new movements

3. **Export Functionality**
   - Implement API calls for exporting movement history in different formats
   - Handle file download for different formats
   - Show progress indicators during export generation

### User Flows

1. **Movement History Browsing**
   - Implement filter application and reset functionality
   - Update data display when filters change
   - Implement sorting by different columns
   - Add saved filter presets for common queries

2. **Unauthorized Movement Handling**
   - Highlight unauthorized movements in the UI
   - Implement workflow for investigating unauthorized movements
   - Add ability to mark movements as reviewed

3. **Navigation Between Related Views**
   - Add links from movement history to related assets, vehicles, transfers, and activities
   - Implement navigation from asset/vehicle detail to movement history
   - Add contextual actions based on movement type and status

4. **Error States and Edge Cases**
   - Handle and display errors when API calls fail
   - Implement empty state display when no movement records match filters
   - Handle partial data availability gracefully

## Testing Tasks

1. **Unit Tests**
   - Test movement recording logic
   - Test filtering and query logic
   - Test export functionality

2. **Integration Tests**
   - Test end-to-end movement recording and retrieval
   - Test integration with transfer status automation
   - Test performance with large datasets

3. **UI Tests**
   - Test filtering and pagination functionality
   - Test visualization components
   - Test export functionality
   - Test mobile responsiveness

## Dependencies & Assumptions

### Prerequisites

- RFID reader infrastructure is already implemented
- Asset and Vehicle Master are already implemented
- RFID integration with asset transfers is already implemented
- Movement Tracking Configuration is already implemented

### Cross-team Needs

- UI/UX team must provide mockups for movement history views
- RFID team must provide specifications for movement event data format
- Integration with export libraries may require additional dependencies

## Notes

- Movement history is critical for audit and compliance purposes
- The history should include both authorized movements (associated with transfer requests) and unauthorized movements
- For vehicle-based transfers, the system assumes all assets in the transfer are present in the vehicle when it is scanned
- Consider performance implications for queries on large movement history datasets
- Consider data retention policies for movement history records
- Implement appropriate access controls for movement history data