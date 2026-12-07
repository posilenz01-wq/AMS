# US-RFID-VM-01: Vehicle Registration and Management - Task Breakdown

## User Story
**As an** Asset Manager,  
**I want to** register and manage vehicles in the system,  
**So that** I can track asset movements associated with these vehicles using RFID technology.

## Acceptance Criteria
- I can add a new vehicle with the following fields:
  - Vehicle Name (required)
  - Vehicle Registration Number (required, unique)
  - Vehicle Manufacturer (optional, from Manufacturer Master)
  - Vehicle Model (optional, from Model Master)
  - Description (optional)
  - EPC ID (RFID tag identifier)
- I can view a list of all registered vehicles
- I can edit existing vehicle details
- I can delete a vehicle if it's not associated with any active asset transfer
- The vehicle management interface is available on both web and mobile versions
- I receive appropriate validation messages when entering invalid data
- I can search for vehicles by name, registration number, or manufacturer

## Backend Tasks

### Database Changes
1. Create a new `Vehicle` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Vehicle (
     vehicleId UUID PRIMARY KEY,
     vehicleName VARCHAR(100) NOT NULL,
     registrationNumber VARCHAR(50) UNIQUE NOT NULL,
     manufacturerId UUID REFERENCES Manufacturer(manufacturerId),
     modelId UUID REFERENCES Model(modelId),
     description TEXT,
     epcId VARCHAR(100) UNIQUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_vehicle_name ON Vehicle(vehicleName);
   CREATE INDEX idx_vehicle_registration ON Vehicle(registrationNumber);
   CREATE INDEX idx_vehicle_manufacturer ON Vehicle(manufacturerId);
   CREATE INDEX idx_vehicle_epc ON Vehicle(epcId);
   ```

3. Add a foreign key constraint in the `AssetTransfer` table to reference vehicles:
   ```sql
   ALTER TABLE AssetTransfer ADD COLUMN vehicleId UUID REFERENCES Vehicle(vehicleId);
   ```

### API Endpoints

1. Create a new API endpoint for vehicle creation:
   - **Endpoint**: `POST /api/vehicles`
   - **Request Schema**:
     ```json
     {
       "vehicleName": "string",
       "registrationNumber": "string",
       "manufacturerId": "uuid",
       "modelId": "uuid",
       "description": "string",
       "epcId": "string"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "vehicleId": "uuid",
       "vehicleName": "string",
       "registrationNumber": "string",
       "manufacturer": {
         "manufacturerId": "uuid",
         "name": "string"
       },
       "model": {
         "modelId": "uuid",
         "name": "string"
       },
       "description": "string",
       "epcId": "string",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Create an API endpoint for retrieving all vehicles with pagination and filtering:
   - **Endpoint**: `GET /api/vehicles`
   - **Query Parameters**:
     - `search`: Search term for vehicle name, registration number
     - `manufacturerId`: Filter by manufacturer
     - `page`: Page number
     - `limit`: Items per page
   - **Response Schema**:
     ```json
     {
       "items": [
         {
           "vehicleId": "uuid",
           "vehicleName": "string",
           "registrationNumber": "string",
           "manufacturer": {
             "manufacturerId": "uuid",
             "name": "string"
           },
           "model": {
             "modelId": "uuid",
             "name": "string"
           },
           "description": "string",
           "epcId": "string"
         }
       ],
       "total": "number",
       "page": "number",
       "limit": "number"
     }
     ```

3. Create an API endpoint for retrieving a single vehicle:
   - **Endpoint**: `GET /api/vehicles/{vehicleId}`
   - **Response Schema**: Same as the creation response

4. Create an API endpoint for updating a vehicle:
   - **Endpoint**: `PUT /api/vehicles/{vehicleId}`
   - **Request Schema**: Same as the creation request
   - **Response Schema**: Same as the creation response

5. Create an API endpoint for deleting a vehicle:
   - **Endpoint**: `DELETE /api/vehicles/{vehicleId}`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string"
     }
     ```

### Business Logic

1. Implement vehicle creation service:
   ```python
   def create_vehicle(vehicle_data, current_user):
       # Validate required fields
       validate_required_fields(vehicle_data)
       
       # Validate references to other entities
       validate_references(vehicle_data)
       
       # Validate uniqueness of registration number
       validate_unique_registration(vehicle_data['registrationNumber'])
       
       # Validate uniqueness of EPC ID if provided
       if 'epcId' in vehicle_data and vehicle_data['epcId']:
           validate_unique_epc(vehicle_data['epcId'])
       
       # Generate unique vehicle ID
       vehicle_id = generate_uuid()
       
       # Set audit fields
       vehicle_data['vehicleId'] = vehicle_id
       vehicle_data['createdBy'] = current_user.id
       vehicle_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('Vehicle', vehicle_data)
       
       # Retrieve complete vehicle record with related entities
       return get_vehicle_by_id(vehicle_id)
   ```

2. Implement validation logic:
   ```python
   def validate_required_fields(vehicle_data):
       required_fields = ['vehicleName', 'registrationNumber']
       
       for field in required_fields:
           if field not in vehicle_data or not vehicle_data[field]:
               raise ValidationError(f"Field '{field}' is required")
   
   def validate_unique_registration(registration_number):
       if db.exists('Vehicle', {'registrationNumber': registration_number}):
           raise ValidationError("Registration number must be unique")
   
   def validate_unique_epc(epc_id):
       if db.exists('Vehicle', {'epcId': epc_id}):
           raise ValidationError("EPC ID must be unique")
   
   def validate_references(vehicle_data):
       # Validate manufacturer exists
       if 'manufacturerId' in vehicle_data and vehicle_data['manufacturerId']:
           if not db.exists('Manufacturer', {'manufacturerId': vehicle_data['manufacturerId']}):
               raise ValidationError("Referenced manufacturer does not exist")
       
       # Validate model exists
       if 'modelId' in vehicle_data and vehicle_data['modelId']:
           if not db.exists('Model', {'modelId': vehicle_data['modelId']}):
               raise ValidationError("Referenced model does not exist")
   ```

3. Implement vehicle deletion service with validation:
   ```python
   def delete_vehicle(vehicle_id):
       # Check if vehicle exists
       vehicle = db.get('Vehicle', {'vehicleId': vehicle_id})
       if not vehicle:
           raise NotFoundError("Vehicle not found")
       
       # Check if vehicle is associated with any active asset transfer
       active_transfers = db.query(
           'SELECT COUNT(*) FROM AssetTransfer WHERE vehicleId = %s AND status NOT IN %s',
           [vehicle_id, ('COMPLETED', 'CANCELLED')]
       )
       
       if active_transfers[0][0] > 0:
           raise ValidationError("Cannot delete vehicle associated with active asset transfers")
       
       # Delete vehicle
       db.delete('Vehicle', {'vehicleId': vehicle_id})
       
       return {'success': True, 'message': 'Vehicle deleted successfully'}
   ```

## Frontend Tasks

### UI Components

1. Create Vehicle Form component:
   - Create a form with fields for vehicle name, registration number, manufacturer, model, description, and EPC ID
   - Implement form validation for required fields
   - Add real-time validation feedback
   - Include success/error notifications

2. Create Vehicle List component:
   - Implement a table or card-based list view for vehicles
   - Add pagination controls
   - Implement search functionality
   - Add filtering options for manufacturer
   - Include action buttons for edit and delete operations

3. Create Vehicle Detail component:
   - Display all vehicle details
   - Include edit and delete buttons
   - Show associated asset transfers if any

4. Create entity selection components with search capability:
   - Manufacturer selector with search
   - Model selector (filtered by selected manufacturer)

### API Integration

1. Implement service for vehicle operations:
   ```typescript
   async function createVehicle(vehicleData) {
     try {
       const response = await api.post('/api/vehicles', vehicleData);
       return response.data;
     } catch (error) {
       console.error('Error creating vehicle:', error);
       throw error;
     }
   }

   async function getVehicles(params = {}) {
     try {
       const response = await api.get('/api/vehicles', { params });
       return response.data;
     } catch (error) {
       console.error('Error fetching vehicles:', error);
       throw error;
     }
   }

   async function getVehicleById(vehicleId) {
     try {
       const response = await api.get(`/api/vehicles/${vehicleId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching vehicle:', error);
       throw error;
     }
   }

   async function updateVehicle(vehicleId, vehicleData) {
     try {
       const response = await api.put(`/api/vehicles/${vehicleId}`, vehicleData);
       return response.data;
     } catch (error) {
       console.error('Error updating vehicle:', error);
       throw error;
     }
   }

   async function deleteVehicle(vehicleId) {
     try {
       const response = await api.delete(`/api/vehicles/${vehicleId}`);
       return response.data;
     } catch (error) {
       console.error('Error deleting vehicle:', error);
       throw error;
     }
   }
   ```

2. Implement service for fetching manufacturers and models (reuse from asset master if available):
   ```typescript
   async function fetchManufacturers(searchQuery = '') {
     try {
       const response = await api.get('/api/master/manufacturers', {
         params: { search: searchQuery }
       });
       return response.data;
     } catch (error) {
       console.error('Error fetching manufacturers:', error);
       throw error;
     }
   }

   async function fetchModelsByManufacturer(manufacturerId, searchQuery = '') {
     try {
       const response = await api.get('/api/master/models', {
         params: { 
           manufacturerId,
           search: searchQuery 
         }
       });
       return response.data;
     } catch (error) {
       console.error('Error fetching models:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement form submission flow:
   ```typescript
   async function handleSubmit(formData) {
     try {
       setSubmitting(true);
       const result = await createVehicle(formData);
       setSubmitting(false);
       showSuccessNotification('Vehicle created successfully');
       navigateToVehicleDetails(result.vehicleId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create vehicle', error.message);
     }
   }
   ```

2. Implement dynamic model loading based on manufacturer selection:
   ```typescript
   async function handleManufacturerChange(manufacturerId) {
     setSelectedManufacturer(manufacturerId);
     setSelectedModel(null);
     
     if (manufacturerId) {
       try {
         const models = await fetchModelsByManufacturer(manufacturerId);
         setAvailableModels(models);
       } catch (error) {
         console.error('Error fetching models:', error);
         setAvailableModels([]);
       }
     } else {
       setAvailableModels([]);
     }
   }
   ```

3. Implement vehicle deletion flow with confirmation:
   ```typescript
   async function handleDelete(vehicleId) {
     try {
       const confirmed = await showConfirmationDialog(
         'Delete Vehicle',
         'Are you sure you want to delete this vehicle? This action cannot be undone.'
       );
       
       if (confirmed) {
         setDeleting(true);
         await deleteVehicle(vehicleId);
         setDeleting(false);
         showSuccessNotification('Vehicle deleted successfully');
         navigateToVehicleList();
       }
     } catch (error) {
       setDeleting(false);
       showErrorNotification('Failed to delete vehicle', error.message);
     }
   }
   ```

4. Implement search and filter functionality:
   ```typescript
   function handleSearch(searchTerm) {
     setSearchParams({
       ...searchParams,
       search: searchTerm,
       page: 1 // Reset to first page on new search
     });
   }

   function handleManufacturerFilter(manufacturerId) {
     setSearchParams({
       ...searchParams,
       manufacturerId: manufacturerId || undefined, // Remove param if null
       page: 1 // Reset to first page on new filter
     });
   }

   useEffect(() => {
     fetchVehicles(searchParams);
   }, [searchParams]);
   ```

## Dependencies & Assumptions

### Prerequisites
- Manufacturer and Model entities must be implemented
- Authentication and authorization system must be in place
- API framework must support validation and error handling
- Asset Transfer functionality must be implemented for delete validation

### Cross-team Dependencies
- UI/UX team must provide design mockups for the vehicle management interface
- Database team must create the necessary tables and relationships
- RFID team must provide specifications for EPC ID format and validation

## Mobile Considerations
- Ensure the vehicle management interface is responsive and works on mobile devices
- Optimize the vehicle list view for smaller screens
- Ensure form inputs are touch-friendly
- Consider implementing a simplified view for mobile users