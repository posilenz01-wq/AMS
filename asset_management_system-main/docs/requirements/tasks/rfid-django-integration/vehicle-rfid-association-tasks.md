# US-RFID-VA-01: Vehicle RFID Tag Association - Task Breakdown

## User Story
**As an** Asset Manager,  
**I want to** associate RFID tags with vehicles,  
**So that** I can automatically track the movement of assets being transported in these vehicles.

## Acceptance Criteria
- I can enter an EPC ID (RFID tag identifier) for each vehicle in the system
- I can scan a vehicle's RFID tag using a handheld reader to automatically populate the EPC ID field
- I can update or change a vehicle's EPC ID if the tag is replaced
- The system validates that the EPC ID is unique across all vehicles
- When a vehicle with an RFID tag is scanned by a fixed reader:
  - The system identifies the vehicle based on the EPC ID
  - All assets associated with that vehicle for transfer are automatically considered checked-in or checked-out
  - The system records the timestamp and location of the scan
- I can view the scanning history for each vehicle

## Backend Tasks

### Database Changes
1. Ensure the `Vehicle` table has the `epcId` field (already included in the vehicle management tasks):
   ```sql
   ALTER TABLE Vehicle ADD COLUMN IF NOT EXISTS epcId VARCHAR(100) UNIQUE;
   ```

2. Create a new `VehicleScan` table to track vehicle scanning history:
   ```sql
   CREATE TABLE IF NOT EXISTS VehicleScan (
     scanId UUID PRIMARY KEY,
     vehicleId UUID NOT NULL REFERENCES Vehicle(vehicleId),
     readerId UUID NOT NULL REFERENCES Reader(readerId),
     locationId UUID NOT NULL REFERENCES Location(locationId),
     scanTimestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
     scanType VARCHAR(20) NOT NULL, -- 'ENTRY', 'EXIT', etc.
     transferId UUID REFERENCES AssetTransfer(transferId),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

3. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_vehicle_scan_vehicle ON VehicleScan(vehicleId);
   CREATE INDEX idx_vehicle_scan_reader ON VehicleScan(readerId);
   CREATE INDEX idx_vehicle_scan_location ON VehicleScan(locationId);
   CREATE INDEX idx_vehicle_scan_timestamp ON VehicleScan(scanTimestamp);
   CREATE INDEX idx_vehicle_scan_transfer ON VehicleScan(transferId);
   ```

### API Endpoints

1. Create an API endpoint for updating a vehicle's EPC ID:
   - **Endpoint**: `PUT /api/vehicles/{vehicleId}/epc`
   - **Request Schema**:
     ```json
     {
       "epcId": "string"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "vehicleId": "uuid",
       "vehicleName": "string",
       "registrationNumber": "string",
       "epcId": "string",
       "updatedAt": "datetime"
     }
     ```

2. Create an API endpoint for scanning a vehicle's RFID tag using a handheld reader:
   - **Endpoint**: `POST /api/vehicles/scan`
   - **Request Schema**:
     ```json
     {
       "epcId": "string",
       "readerId": "uuid"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "vehicle": {
         "vehicleId": "uuid",
         "vehicleName": "string",
         "registrationNumber": "string",
         "epcId": "string"
       },
       "scanId": "uuid",
       "scanTimestamp": "datetime",
       "reader": {
         "readerId": "uuid",
         "readerName": "string",
         "readerType": "string"
       },
       "location": {
         "locationId": "uuid",
         "locationName": "string"
       }
     }
     ```

3. Create an API endpoint for retrieving a vehicle's scanning history:
   - **Endpoint**: `GET /api/vehicles/{vehicleId}/scans`
   - **Query Parameters**:
     - `startDate`: Filter scans from this date
     - `endDate`: Filter scans until this date
     - `page`: Page number
     - `limit`: Items per page
   - **Response Schema**:
     ```json
     {
       "items": [
         {
           "scanId": "uuid",
           "scanTimestamp": "datetime",
           "reader": {
             "readerId": "uuid",
             "readerName": "string",
             "readerType": "string"
           },
           "location": {
             "locationId": "uuid",
             "locationName": "string"
           },
           "scanType": "string",
           "transfer": {
             "transferId": "uuid",
             "transferNumber": "string"
           }
         }
       ],
       "total": "number",
       "page": "number",
       "limit": "number"
     }
     ```

4. Create an API endpoint for handling fixed reader scans:
   - **Endpoint**: `POST /api/readers/{readerId}/scan`
   - **Request Schema**:
     ```json
     {
       "epcIds": ["string"],
       "scanTimestamp": "datetime"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "scannedVehicles": [
         {
           "vehicleId": "uuid",
           "vehicleName": "string",
           "registrationNumber": "string",
           "epcId": "string",
           "scanId": "uuid",
           "scanTimestamp": "datetime",
           "transferUpdated": "boolean",
           "transferId": "uuid"
         }
       ],
       "scannedAssets": [
         {
           "assetId": "uuid",
           "assetTag": "string",
           "assetName": "string",
           "epcId": "string",
           "scanId": "uuid",
           "scanTimestamp": "datetime"
         }
       ],
       "unrecognizedEpcIds": ["string"]
     }
     ```

### Business Logic

1. Implement EPC ID update service:
   ```python
   def update_vehicle_epc(vehicle_id, epc_id):
       # Check if vehicle exists
       vehicle = db.get('Vehicle', {'vehicleId': vehicle_id})
       if not vehicle:
           raise NotFoundError("Vehicle not found")
       
       # Validate uniqueness of EPC ID if provided
       if epc_id:
           existing_vehicle = db.get('Vehicle', {'epcId': epc_id})
           if existing_vehicle and existing_vehicle['vehicleId'] != vehicle_id:
               raise ValidationError("EPC ID is already associated with another vehicle")
       
       # Update vehicle EPC ID
       db.update('Vehicle', 
                {'vehicleId': vehicle_id}, 
                {'epcId': epc_id, 'updatedAt': datetime.now()})
       
       # Retrieve updated vehicle
       return db.get('Vehicle', {'vehicleId': vehicle_id})
   ```

2. Implement handheld reader scan service:
   ```python
   def handle_handheld_scan(epc_id, reader_id):
       # Check if reader exists and is a handheld type
       reader = db.get('Reader', {'readerId': reader_id})
       if not reader:
           raise NotFoundError("Reader not found")
       
       if reader['readerType'] != 'HANDHELD':
           raise ValidationError("Reader is not a handheld type")
       
       # Find vehicle by EPC ID
       vehicle = db.get('Vehicle', {'epcId': epc_id})
       if not vehicle:
           # If no vehicle found, return empty result
           return {
               'vehicle': None,
               'scanId': None,
               'scanTimestamp': datetime.now(),
               'reader': reader,
               'location': db.get('Location', {'locationId': reader['locationId']})
           }
       
       # Create scan record
       scan_id = generate_uuid()
       scan_data = {
           'scanId': scan_id,
           'vehicleId': vehicle['vehicleId'],
           'readerId': reader_id,
           'locationId': reader['locationId'],
           'scanTimestamp': datetime.now(),
           'scanType': 'HANDHELD'
       }
       
       db.insert('VehicleScan', scan_data)
       
       # Return scan result
       return {
           'vehicle': vehicle,
           'scanId': scan_id,
           'scanTimestamp': scan_data['scanTimestamp'],
           'reader': reader,
           'location': db.get('Location', {'locationId': reader['locationId']})
       }
   ```

3. Implement fixed reader scan service:
   ```python
   def handle_fixed_reader_scan(reader_id, epc_ids, scan_timestamp=None):
       # Check if reader exists and is a fixed type
       reader = db.get('Reader', {'readerId': reader_id})
       if not reader:
           raise NotFoundError("Reader not found")
       
       if reader['readerType'] not in ['ENTRY', 'EXIT', 'OTHER']:
           raise ValidationError("Reader is not a fixed type")
       
       # Use provided timestamp or current time
       timestamp = scan_timestamp or datetime.now()
       
       # Initialize result containers
       scanned_vehicles = []
       scanned_assets = []
       unrecognized_epc_ids = []
       
       # Process each EPC ID
       for epc_id in epc_ids:
           # Check if EPC ID belongs to a vehicle
           vehicle = db.get('Vehicle', {'epcId': epc_id})
           if vehicle:
               # Process vehicle scan
               scan_result = process_vehicle_scan(vehicle, reader, timestamp)
               scanned_vehicles.append(scan_result)
               continue
           
           # Check if EPC ID belongs to an asset
           asset = db.get('Asset', {'epcId': epc_id})
           if asset:
               # Process asset scan
               scan_result = process_asset_scan(asset, reader, timestamp)
               scanned_assets.append(scan_result)
               continue
           
           # If EPC ID is not recognized
           unrecognized_epc_ids.append(epc_id)
       
       return {
           'scannedVehicles': scanned_vehicles,
           'scannedAssets': scanned_assets,
           'unrecognizedEpcIds': unrecognized_epc_ids
       }
   ```

4. Implement vehicle scan processing:
   ```python
   def process_vehicle_scan(vehicle, reader, timestamp):
       # Create scan record
       scan_id = generate_uuid()
       scan_data = {
           'scanId': scan_id,
           'vehicleId': vehicle['vehicleId'],
           'readerId': reader['readerId'],
           'locationId': reader['locationId'],
           'scanTimestamp': timestamp,
           'scanType': reader['readerType']
       }
       
       # Find active transfer associated with this vehicle
       active_transfer = db.get('AssetTransfer', {
           'vehicleId': vehicle['vehicleId'],
           'status': 'IN_TRANSIT'
       })
       
       transfer_updated = False
       transfer_id = None
       
       if active_transfer:
           transfer_id = active_transfer['transferId']
           scan_data['transferId'] = transfer_id
           
           # Update transfer status based on reader type
           if reader['readerType'] == 'ENTRY' and active_transfer['destinationLocationId'] == reader['locationId']:
               # Vehicle arrived at destination
               update_transfer_status(transfer_id, 'ARRIVED', timestamp)
               transfer_updated = True
           elif reader['readerType'] == 'EXIT' and active_transfer['sourceLocationId'] == reader['locationId']:
               # Vehicle departed from source
               update_transfer_status(transfer_id, 'IN_TRANSIT', timestamp)
               transfer_updated = True
       
       # Save scan record
       db.insert('VehicleScan', scan_data)
       
       # Return scan result
       return {
           'vehicleId': vehicle['vehicleId'],
           'vehicleName': vehicle['vehicleName'],
           'registrationNumber': vehicle['registrationNumber'],
           'epcId': vehicle['epcId'],
           'scanId': scan_id,
           'scanTimestamp': timestamp,
           'transferUpdated': transfer_updated,
           'transferId': transfer_id
       }
   ```

5. Implement transfer status update:
   ```python
   def update_transfer_status(transfer_id, new_status, timestamp):
       # Update transfer status
       db.update('AssetTransfer', 
                {'transferId': transfer_id}, 
                {'status': new_status, 'updatedAt': timestamp})
       
       # Get all assets in this transfer
       transfer_assets = db.query(
           'SELECT * FROM AssetTransferItem WHERE transferId = %s',
           [transfer_id]
       )
       
       # Update status of all assets in the transfer
       for asset in transfer_assets:
           if new_status == 'ARRIVED':
               # Mark assets as checked-in at destination
               db.update('AssetTransferItem',
                        {'transferItemId': asset['transferItemId']},
                        {'checkedIn': True, 'checkedInAt': timestamp})
           elif new_status == 'IN_TRANSIT':
               # Mark assets as checked-out from source
               db.update('AssetTransferItem',
                        {'transferItemId': asset['transferItemId']},
                        {'checkedOut': True, 'checkedOutAt': timestamp})
   ```

## Frontend Tasks

### UI Components

1. Update Vehicle Form component to handle EPC ID:
   - Add EPC ID field to the vehicle form
   - Add a "Scan" button next to the EPC ID field for handheld reader integration
   - Implement validation for EPC ID uniqueness
   - Add success/error notifications for EPC ID updates

2. Create Vehicle Scan History component:
   - Implement a table view for vehicle scan history
   - Add date range filter controls
   - Include columns for scan timestamp, reader name, location, scan type, and transfer ID
   - Add pagination controls

3. Create Handheld Reader Scan component:
   - Implement a dedicated interface for handheld reader scanning
   - Display scanned vehicle details when a tag is scanned
   - Provide option to associate the scanned tag with a vehicle
   - Include success/error notifications

4. Update Asset Transfer components to show vehicle information:
   - Add vehicle selection to transfer creation form
   - Display vehicle details in transfer view
   - Show vehicle scan history related to the transfer

### API Integration

1. Implement service for updating vehicle EPC ID:
   ```typescript
   async function updateVehicleEpc(vehicleId, epcId) {
     try {
       const response = await api.put(`/api/vehicles/${vehicleId}/epc`, { epcId });
       return response.data;
     } catch (error) {
       console.error('Error updating vehicle EPC ID:', error);
       throw error;
     }
   }
   ```

2. Implement service for handheld reader scanning:
   ```typescript
   async function scanVehicleWithHandheldReader(epcId, readerId) {
     try {
       const response = await api.post('/api/vehicles/scan', { epcId, readerId });
       return response.data;
     } catch (error) {
       console.error('Error scanning vehicle:', error);
       throw error;
     }
   }
   ```

3. Implement service for retrieving vehicle scan history:
   ```typescript
   async function getVehicleScanHistory(vehicleId, params = {}) {
     try {
       const response = await api.get(`/api/vehicles/${vehicleId}/scans`, { params });
       return response.data;
     } catch (error) {
       console.error('Error fetching vehicle scan history:', error);
       throw error;
     }
   }
   ```

4. Implement service for fixed reader scanning:
   ```typescript
   async function processFixedReaderScan(readerId, epcIds, scanTimestamp = null) {
     try {
       const response = await api.post(`/api/readers/${readerId}/scan`, {
         epcIds,
         scanTimestamp
       });
       return response.data;
     } catch (error) {
       console.error('Error processing fixed reader scan:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement EPC ID update flow:
   ```typescript
   async function handleEpcUpdate(vehicleId, epcId) {
     try {
       setUpdating(true);
       const result = await updateVehicleEpc(vehicleId, epcId);
       setUpdating(false);
       showSuccessNotification('Vehicle EPC ID updated successfully');
       setVehicle(result);
     } catch (error) {
       setUpdating(false);
       showErrorNotification('Failed to update EPC ID', error.message);
     }
   }
   ```

2. Implement handheld reader scan flow:
   ```typescript
   async function handleHandheldScan(epcId) {
     try {
       setScanning(true);
       const result = await scanVehicleWithHandheldReader(epcId, selectedReaderId);
       setScanning(false);
       
       if (result.vehicle) {
         showSuccessNotification('Vehicle scanned successfully');
         setScannedVehicle(result.vehicle);
       } else {
         showWarningNotification('No vehicle found with this EPC ID');
         setScannedVehicle(null);
       }
     } catch (error) {
       setScanning(false);
       showErrorNotification('Scan failed', error.message);
     }
   }
   ```

3. Implement scan history loading:
   ```typescript
   async function loadScanHistory(vehicleId, filters = {}) {
     try {
       setLoading(true);
       const result = await getVehicleScanHistory(vehicleId, filters);
       setLoading(false);
       setScanHistory(result.items);
       setPagination({
         total: result.total,
         page: result.page,
         limit: result.limit
       });
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load scan history', error.message);
     }
   }
   ```

4. Implement date range filter for scan history:
   ```typescript
   function handleDateRangeChange(startDate, endDate) {
     setFilters({
       ...filters,
       startDate,
       endDate,
       page: 1 // Reset to first page on new filter
     });
   }

   useEffect(() => {
     loadScanHistory(vehicleId, filters);
   }, [vehicleId, filters]);
   ```

## Dependencies & Assumptions

### Prerequisites
- Vehicle management functionality must be implemented
- RFID reader management functionality must be implemented
- Asset transfer functionality must be implemented
- Location management must be implemented

### Cross-team Dependencies
- RFID hardware team must provide specifications for EPC ID format and validation
- Hardware integration team must implement the reader firmware for scanning and sending data
- Mobile app team must implement the handheld reader interface if applicable

## Mobile Considerations
- Ensure the handheld reader interface is optimized for mobile devices
- Consider implementing a dedicated mobile app for handheld scanning if needed
- Optimize the scan history view for smaller screens
- Ensure all forms and inputs are touch-friendly