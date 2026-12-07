# US-RFID-VT-01: Vehicle Transfer Integration - Task Breakdown

## User Story
**As an** Asset Manager,  
**I want to** associate vehicles with asset transfer requests,  
**So that** I can track the movement of multiple assets efficiently using vehicle-based RFID scanning.

## Acceptance Criteria
- When creating an asset transfer request, I can enable "Movement Tracking" option
- If Movement Tracking is enabled, I can select either "Vehicle Tracking" or "Asset Tracking"
- If "Vehicle Tracking" is selected, I can choose a vehicle from a dropdown list of registered vehicles
- The system validates that the selected vehicle is not already associated with another open transfer request
- When a vehicle associated with a transfer request is scanned by an exit reader at the source location:
  - All assets in the transfer request are automatically marked as checked-out
  - The system records the timestamp and location of the scan
- When a vehicle associated with a transfer request is scanned by an entry reader at the destination location:
  - All assets in the transfer request are automatically marked as checked-in
  - The system records the timestamp and location of the scan
- I can view the vehicle and its movement details in the asset transfer request

## Backend Tasks

### Database Changes
1. Update the `AssetTransfer` table to include movement tracking fields:
   ```sql
   ALTER TABLE AssetTransfer 
   ADD COLUMN IF NOT EXISTS movementTrackingEnabled BOOLEAN DEFAULT FALSE,
   ADD COLUMN IF NOT EXISTS trackingType VARCHAR(20) CHECK (trackingType IN ('VEHICLE', 'ASSET')),
   ADD COLUMN IF NOT EXISTS vehicleId UUID REFERENCES Vehicle(vehicleId),
   ADD COLUMN IF NOT EXISTS departureTimestamp TIMESTAMP,
   ADD COLUMN IF NOT EXISTS arrivalTimestamp TIMESTAMP;
   ```

2. Create indexes for the new fields:
   ```sql
   CREATE INDEX IF NOT EXISTS idx_asset_transfer_vehicle ON AssetTransfer(vehicleId);
   CREATE INDEX IF NOT EXISTS idx_asset_transfer_tracking ON AssetTransfer(movementTrackingEnabled, trackingType);
   ```

### API Endpoints

1. Update the asset transfer creation endpoint to include movement tracking options:
   - **Endpoint**: `POST /api/transfers`
   - **Request Schema** (updated):
     ```json
     {
       "sourceLocationId": "uuid",
       "destinationLocationId": "uuid",
       "transferDate": "date",
       "description": "string",
       "assets": [
         {
           "assetId": "uuid",
           "notes": "string"
         }
       ],
       "movementTrackingEnabled": "boolean",
       "trackingType": "string", // "VEHICLE" or "ASSET"
       "vehicleId": "uuid" // Required if trackingType is "VEHICLE"
     }
     ```
   - **Response Schema** (updated):
     ```json
     {
       "transferId": "uuid",
       "transferNumber": "string",
       "sourceLocation": {
         "locationId": "uuid",
         "name": "string"
       },
       "destinationLocation": {
         "locationId": "uuid",
         "name": "string"
       },
       "transferDate": "date",
       "description": "string",
       "status": "string",
       "assets": [
         {
           "assetId": "uuid",
           "assetTag": "string",
           "assetName": "string",
           "notes": "string",
           "checkedOut": "boolean",
           "checkedIn": "boolean"
         }
       ],
       "movementTrackingEnabled": "boolean",
       "trackingType": "string",
       "vehicle": {
         "vehicleId": "uuid",
         "vehicleName": "string",
         "registrationNumber": "string"
       },
       "departureTimestamp": "datetime",
       "arrivalTimestamp": "datetime",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Update the asset transfer update endpoint to include movement tracking options:
   - **Endpoint**: `PUT /api/transfers/{transferId}`
   - **Request Schema**: Same as creation with updated fields
   - **Response Schema**: Same as creation response

3. Create an API endpoint for checking vehicle availability:
   - **Endpoint**: `GET /api/vehicles/{vehicleId}/availability`
   - **Response Schema**:
     ```json
     {
       "vehicleId": "uuid",
       "available": "boolean",
       "activeTransfer": {
         "transferId": "uuid",
         "transferNumber": "string",
         "status": "string"
       }
     }
     ```

4. Update the reader scan endpoint to handle vehicle-based transfer updates:
   - **Endpoint**: `POST /api/readers/{readerId}/scan`
   - This endpoint is already defined in the vehicle RFID association tasks, but the backend implementation will be enhanced to handle transfer updates

### Business Logic

1. Implement vehicle availability check:
   ```python
   def check_vehicle_availability(vehicle_id):
       # Check if vehicle exists
       vehicle = db.get('Vehicle', {'vehicleId': vehicle_id})
       if not vehicle:
           raise NotFoundError("Vehicle not found")
       
       # Check if vehicle is associated with any active transfer
       active_transfer = db.get('AssetTransfer', {
           'vehicleId': vehicle_id,
           'status': ['PENDING', 'APPROVED', 'IN_TRANSIT']
       })
       
       return {
           'vehicleId': vehicle_id,
           'available': active_transfer is None,
           'activeTransfer': active_transfer
       }
   ```

2. Update transfer creation service to handle movement tracking:
   ```python
   def create_transfer(transfer_data, current_user):
       # Existing validation logic...
       
       # Additional validation for movement tracking
       if transfer_data.get('movementTrackingEnabled'):
           if not transfer_data.get('trackingType'):
               raise ValidationError("Tracking type is required when movement tracking is enabled")
           
           if transfer_data['trackingType'] == 'VEHICLE':
               if not transfer_data.get('vehicleId'):
                   raise ValidationError("Vehicle ID is required for vehicle tracking")
               
               # Check vehicle availability
               availability = check_vehicle_availability(transfer_data['vehicleId'])
               if not availability['available']:
                   raise ValidationError(
                       f"Vehicle is already associated with transfer {availability['activeTransfer']['transferNumber']}"
                   )
       
       # Generate transfer ID and number
       transfer_id = generate_uuid()
       transfer_number = generate_transfer_number()
       
       # Set initial status
       transfer_data['status'] = 'PENDING'
       
       # Set audit fields
       transfer_data['transferId'] = transfer_id
       transfer_data['transferNumber'] = transfer_number
       transfer_data['createdBy'] = current_user.id
       transfer_data['updatedBy'] = current_user.id
       
       # Insert transfer record
       db.insert('AssetTransfer', transfer_data)
       
       # Process assets
       process_transfer_assets(transfer_id, transfer_data['assets'])
       
       # Return complete transfer record
       return get_transfer_by_id(transfer_id)
   ```

3. Update transfer update service to handle movement tracking changes:
   ```python
   def update_transfer(transfer_id, transfer_data, current_user):
       # Get existing transfer
       existing_transfer = db.get('AssetTransfer', {'transferId': transfer_id})
       if not existing_transfer:
           raise NotFoundError("Transfer not found")
       
       # Validate status allows updates
       if existing_transfer['status'] not in ['PENDING', 'APPROVED']:
           raise ValidationError(f"Cannot update transfer in {existing_transfer['status']} status")
       
       # Additional validation for movement tracking
       if transfer_data.get('movementTrackingEnabled'):
           if not transfer_data.get('trackingType'):
               raise ValidationError("Tracking type is required when movement tracking is enabled")
           
           if transfer_data['trackingType'] == 'VEHICLE':
               if not transfer_data.get('vehicleId'):
                   raise ValidationError("Vehicle ID is required for vehicle tracking")
               
               # If vehicle is changing, check availability of new vehicle
               if transfer_data['vehicleId'] != existing_transfer.get('vehicleId'):
                   availability = check_vehicle_availability(transfer_data['vehicleId'])
                   if not availability['available']:
                       raise ValidationError(
                           f"Vehicle is already associated with transfer {availability['activeTransfer']['transferNumber']}"
                       )
       
       # Set audit fields
       transfer_data['updatedBy'] = current_user.id
       transfer_data['updatedAt'] = datetime.now()
       
       # Update transfer record
       db.update('AssetTransfer', {'transferId': transfer_id}, transfer_data)
       
       # If assets are updated, process them
       if 'assets' in transfer_data:
           process_transfer_assets(transfer_id, transfer_data['assets'])
       
       # Return updated transfer record
       return get_transfer_by_id(transfer_id)
   ```

4. Enhance the reader scan processing to handle vehicle-based transfer updates:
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
           'status': ['PENDING', 'APPROVED', 'IN_TRANSIT'],
           'movementTrackingEnabled': True,
           'trackingType': 'VEHICLE'
       })
       
       transfer_updated = False
       transfer_id = None
       
       if active_transfer:
           transfer_id = active_transfer['transferId']
           scan_data['transferId'] = transfer_id
           
           # Update transfer status based on reader type and location
           if reader['readerType'] == 'EXIT' and active_transfer['sourceLocationId'] == reader['locationId']:
               # Vehicle departing from source location
               if active_transfer['status'] in ['PENDING', 'APPROVED']:
                   # Update transfer status to IN_TRANSIT
                   db.update('AssetTransfer', 
                            {'transferId': transfer_id}, 
                            {
                                'status': 'IN_TRANSIT',
                                'departureTimestamp': timestamp,
                                'updatedAt': timestamp
                            })
                   
                   # Mark all assets as checked out
                   db.update('AssetTransferItem',
                            {'transferId': transfer_id},
                            {'checkedOut': True, 'checkedOutAt': timestamp})
                   
                   transfer_updated = True
           
           elif reader['readerType'] == 'ENTRY' and active_transfer['destinationLocationId'] == reader['locationId']:
               # Vehicle arriving at destination location
               if active_transfer['status'] == 'IN_TRANSIT':
                   # Update transfer status to DELIVERED
                   db.update('AssetTransfer', 
                            {'transferId': transfer_id}, 
                            {
                                'status': 'DELIVERED',
                                'arrivalTimestamp': timestamp,
                                'updatedAt': timestamp
                            })
                   
                   # Mark all assets as checked in
                   db.update('AssetTransferItem',
                            {'transferId': transfer_id},
                            {'checkedIn': True, 'checkedInAt': timestamp})
                   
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
           'transferId': transfer_id,
           'transferStatus': active_transfer['status'] if active_transfer else None
       }
   ```

## Frontend Tasks

### UI Components

1. Update Asset Transfer Form component to include movement tracking options:
   - Add "Movement Tracking" toggle switch
   - Add radio buttons for "Vehicle Tracking" and "Asset Tracking"
   - Add vehicle selector dropdown (conditionally visible when "Vehicle Tracking" is selected)
   - Add validation for vehicle selection

2. Update Asset Transfer Detail component to show vehicle and tracking information:
   - Display movement tracking type
   - Show vehicle details if vehicle tracking is enabled
   - Display departure and arrival timestamps
   - Show vehicle scan history related to the transfer

3. Create Vehicle Selector component:
   - Implement a dropdown or searchable selector for vehicles
   - Add loading state for vehicle data fetching
   - Include vehicle details (name, registration number) in the options
   - Add validation for vehicle availability

4. Update Transfer Status component to show vehicle-related status:
   - Add indicators for vehicle departure and arrival
   - Show vehicle location based on latest scan
   - Display tracking method (vehicle or asset)

### API Integration

1. Update transfer service to include movement tracking options:
   ```typescript
   async function createTransfer(transferData) {
     try {
       const response = await api.post('/api/transfers', transferData);
       return response.data;
     } catch (error) {
       console.error('Error creating transfer:', error);
       throw error;
     }
   }

   async function updateTransfer(transferId, transferData) {
     try {
       const response = await api.put(`/api/transfers/${transferId}`, transferData);
       return response.data;
     } catch (error) {
       console.error('Error updating transfer:', error);
       throw error;
     }
   }
   ```

2. Implement service for checking vehicle availability:
   ```typescript
   async function checkVehicleAvailability(vehicleId) {
     try {
       const response = await api.get(`/api/vehicles/${vehicleId}/availability`);
       return response.data;
     } catch (error) {
       console.error('Error checking vehicle availability:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching vehicles:
   ```typescript
   async function getAvailableVehicles(params = {}) {
     try {
       const response = await api.get('/api/vehicles', { 
         params: { 
           ...params,
           available: true // Only fetch available vehicles
         } 
       });
       return response.data;
     } catch (error) {
       console.error('Error fetching available vehicles:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement movement tracking selection flow:
   ```typescript
   function handleMovementTrackingChange(enabled) {
     setMovementTrackingEnabled(enabled);
     
     if (!enabled) {
       // Reset tracking type and vehicle when disabled
       setTrackingType(null);
       setSelectedVehicle(null);
       
       // Update form data
       setFormData({
         ...formData,
         movementTrackingEnabled: false,
         trackingType: null,
         vehicleId: null
       });
     } else {
       // Default to asset tracking when enabled
       setTrackingType('ASSET');
       
       // Update form data
       setFormData({
         ...formData,
         movementTrackingEnabled: true,
         trackingType: 'ASSET'
       });
     }
   }
   ```

2. Implement tracking type selection flow:
   ```typescript
   function handleTrackingTypeChange(type) {
     setTrackingType(type);
     
     if (type !== 'VEHICLE') {
       // Reset vehicle when not using vehicle tracking
       setSelectedVehicle(null);
       
       // Update form data
       setFormData({
         ...formData,
         trackingType: type,
         vehicleId: null
       });
     } else {
       // Update form data
       setFormData({
         ...formData,
         trackingType: type
       });
       
       // Load available vehicles
       loadAvailableVehicles();
     }
   }
   ```

3. Implement vehicle selection flow with availability check:
   ```typescript
   async function handleVehicleChange(vehicleId) {
     try {
       if (!vehicleId) {
         setSelectedVehicle(null);
         setFormData({
           ...formData,
           vehicleId: null
         });
         return;
       }
       
       setCheckingAvailability(true);
       const availability = await checkVehicleAvailability(vehicleId);
       setCheckingAvailability(false);
       
       if (availability.available) {
         setSelectedVehicle(vehicleId);
         setFormData({
           ...formData,
           vehicleId
         });
         setVehicleError(null);
       } else {
         setVehicleError(`Vehicle is already associated with transfer ${availability.activeTransfer.transferNumber}`);
         setSelectedVehicle(null);
         setFormData({
           ...formData,
           vehicleId: null
         });
       }
     } catch (error) {
       setCheckingAvailability(false);
       setVehicleError('Error checking vehicle availability');
       console.error('Error checking vehicle availability:', error);
     }
   }
   ```

4. Implement available vehicles loading:
   ```typescript
   async function loadAvailableVehicles() {
     try {
       setLoadingVehicles(true);
       const result = await getAvailableVehicles();
       setLoadingVehicles(false);
       setAvailableVehicles(result.items);
     } catch (error) {
       setLoadingVehicles(false);
       showErrorNotification('Failed to load vehicles', error.message);
     }
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Vehicle management functionality must be implemented
- Vehicle RFID association functionality must be implemented
- Asset transfer functionality must be implemented
- RFID reader management functionality must be implemented
- Location management must be implemented

### Cross-team Dependencies
- RFID hardware team must provide specifications for reader types (entry/exit)
- Hardware integration team must implement the reader firmware for scanning and sending data
- UI/UX team must provide design mockups for the updated transfer forms

## Mobile Considerations
- Ensure the transfer form with vehicle selection is optimized for mobile devices
- Consider simplified views for mobile users
- Ensure all forms and inputs are touch-friendly
- Optimize the transfer detail view with vehicle information for smaller screens