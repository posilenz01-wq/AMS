# US-MDM-04: Manage Manufacturers - Task Breakdown

## User Story
**As a** Asset Data Administrator,  
**I want to** create and maintain manufacturer information,  
**So that** we have consistent and standardized manufacturer data across all assets.

## Acceptance Criteria
- User can create new manufacturer records with all relevant details
- User can update existing manufacturer information
- User can view a list of all manufacturers with search and filter capabilities
- System prevents creation of duplicate manufacturers
- System maintains relationships between manufacturers and their models
- User can mark manufacturers as active/inactive

## Backend Tasks

### Database Changes
1. Ensure the `Manufacturer` table is properly created with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Manufacturer (
     manufacturerId UUID PRIMARY KEY,
     name VARCHAR(100) NOT NULL,
     code VARCHAR(50),
     contactPerson VARCHAR(100),
     contactEmail VARCHAR(100),
     contactPhone VARCHAR(50),
     website VARCHAR(255),
     address TEXT,
     notes TEXT,
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create indexes for efficient searching and uniqueness constraints:
   ```sql
   CREATE UNIQUE INDEX idx_manufacturer_name ON Manufacturer(LOWER(name));
   CREATE INDEX idx_manufacturer_code ON Manufacturer(code);
   CREATE INDEX idx_manufacturer_active ON Manufacturer(isActive);
   CREATE INDEX idx_manufacturer_name_trgm ON Manufacturer USING gin (name gin_trgm_ops);
   ```

3. Create a `ManufacturerChangeHistory` table to track changes:
   ```sql
   CREATE TABLE IF NOT EXISTS ManufacturerChangeHistory (
     historyId UUID PRIMARY KEY,
     manufacturerId UUID REFERENCES Manufacturer(manufacturerId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
     changeReason TEXT
   );
   
   CREATE INDEX idx_manufacturer_history ON ManufacturerChangeHistory(manufacturerId);
   ```

### API Endpoints

1. Implement API endpoint for creating manufacturers:
   - **Endpoint**: `POST /api/master/manufacturers`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "code": "string",
       "contactPerson": "string",
       "contactEmail": "string",
       "contactPhone": "string",
       "website": "string",
       "address": "string",
       "notes": "string",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "manufacturerId": "uuid",
       "name": "string",
       "code": "string",
       "contactPerson": "string",
       "contactEmail": "string",
       "contactPhone": "string",
       "website": "string",
       "address": "string",
       "notes": "string",
       "isActive": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for updating manufacturers:
   - **Endpoint**: `PUT /api/master/manufacturers/{manufacturerId}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "code": "string",
       "contactPerson": "string",
       "contactEmail": "string",
       "contactPhone": "string",
       "website": "string",
       "address": "string",
       "notes": "string",
       "isActive": "boolean",
       "changeReason": "string"
     }
     ```
   - **Response Schema**: Same as create response

3. Implement API endpoint for retrieving manufacturer details:
   - **Endpoint**: `GET /api/master/manufacturers/{manufacturerId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing manufacturers:
   - **Endpoint**: `GET /api/master/manufacturers`
   - **Query Parameters**:
     - `search`: Search term for name or code
     - `isActive`: Filter by active status
     - `page`: Page number for pagination
     - `pageSize`: Number of results per page
     - `sortBy`: Field to sort by
     - `sortOrder`: Sort direction (asc/desc)
   - **Response Schema**:
     ```json
     {
       "totalCount": "integer",
       "page": "integer",
       "pageSize": "integer",
       "totalPages": "integer",
       "results": [
         {
           "manufacturerId": "uuid",
           "name": "string",
           "code": "string",
           "contactPerson": "string",
           "contactEmail": "string",
           "contactPhone": "string",
           "website": "string",
           "isActive": "boolean",
           "modelCount": "integer"
         }
       ]
     }
     ```

5. Implement API endpoint for retrieving manufacturer change history:
   - **Endpoint**: `GET /api/master/manufacturers/{manufacturerId}/history`
   - **Response Schema**:
     ```json
     {
       "manufacturerId": "uuid",
       "name": "string",
       "changes": [
         {
           "historyId": "uuid",
           "fieldName": "string",
           "oldValue": "string",
           "newValue": "string",
           "changedAt": "datetime",
           "changedBy": {
             "userId": "uuid",
             "name": "string"
           },
           "changeReason": "string"
         }
       ]
     }
     ```

### Business Logic

1. Implement manufacturer creation service:
   ```python
   def create_manufacturer(manufacturer_data, current_user):
       # Validate required fields
       if not manufacturer_data.get('name'):
           raise ValidationError("Manufacturer name is required")
       
       # Check for duplicate name
       name = manufacturer_data['name']
       if db.exists('Manufacturer', {'name__iexact': name}):
           raise ValidationError(f"Manufacturer with name '{name}' already exists")
       
       # Generate unique ID
       manufacturer_id = generate_uuid()
       
       # Set audit fields
       manufacturer_data['manufacturerId'] = manufacturer_id
       manufacturer_data['createdBy'] = current_user.id
       manufacturer_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('Manufacturer', manufacturer_data)
       
       # Return complete manufacturer record
       return get_manufacturer_by_id(manufacturer_id)
   ```

2. Implement manufacturer update service with history tracking:
   ```python
   def update_manufacturer(manufacturer_id, update_data, current_user, change_reason=None):
       # Retrieve current manufacturer data
       current_manufacturer = get_manufacturer_by_id(manufacturer_id)
       if not current_manufacturer:
           raise NotFoundError("Manufacturer not found")
       
       # Check for duplicate name if name is being changed
       if 'name' in update_data and update_data['name'] != current_manufacturer['name']:
           name = update_data['name']
           if db.exists('Manufacturer', {'name__iexact': name, 'manufacturerId__ne': manufacturer_id}):
               raise ValidationError(f"Manufacturer with name '{name}' already exists")
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           if field in current_manufacturer and current_manufacturer[field] != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'manufacturerId': manufacturer_id,
                   'fieldName': field,
                   'oldValue': current_manufacturer[field],
                   'newValue': new_value,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update manufacturer record
           db.update('Manufacturer', {'manufacturerId': manufacturer_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('ManufacturerChangeHistory', change)
       
       # Return updated manufacturer
       return get_manufacturer_by_id(manufacturer_id)
   ```

3. Implement manufacturer listing service:
   ```python
   def list_manufacturers(search=None, is_active=None, page=1, page_size=20, sort_by='name', sort_order='asc'):
       # Build query filters
       filters = {}
       
       if search:
           filters['$or'] = [
               {'name__ilike': f'%{search}%'},
               {'code__ilike': f'%{search}%'}
           ]
       
       if is_active is not None:
           filters['isActive'] = is_active
       
       # Calculate pagination
       offset = (page - 1) * page_size
       
       # Execute count query
       total_count = db.count('Manufacturer', filters)
       total_pages = math.ceil(total_count / page_size)
       
       # Execute search query with pagination and sorting
       manufacturers = db.query('Manufacturer', filters, 
                              limit=page_size, 
                              offset=offset,
                              order_by=f"{sort_by} {sort_order}")
       
       # Enrich with model count
       for manufacturer in manufacturers:
           manufacturer['modelCount'] = db.count('Model', {'manufacturerId': manufacturer['manufacturerId']})
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'totalPages': total_pages,
           'results': manufacturers
       }
   ```

## Frontend Tasks

### UI Components

1. Create Manufacturer List component:
   - Implement search and filter functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view models, and activate/deactivate
   - Include "Add Manufacturer" button

2. Create Manufacturer Form component:
   - Implement form with all manufacturer fields
   - Add validation for required fields
   - Include form submission and cancel buttons
   - Add change reason field for updates

3. Create Manufacturer Detail component:
   - Display all manufacturer information
   - Show related models in a sub-grid
   - Include tabs for details, models, and history
   - Add edit button and activate/deactivate toggle

4. Create Manufacturer History component:
   - Display timeline of changes
   - Show before/after values for each change
   - Include user who made the change and reason

### API Integration

1. Implement service for creating manufacturers:
   ```typescript
   async function createManufacturer(manufacturerData) {
     try {
       const response = await api.post('/api/master/manufacturers', manufacturerData);
       return response.data;
     } catch (error) {
       console.error('Error creating manufacturer:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating manufacturers:
   ```typescript
   async function updateManufacturer(manufacturerId, manufacturerData) {
     try {
       const response = await api.put(`/api/master/manufacturers/${manufacturerId}`, manufacturerData);
       return response.data;
     } catch (error) {
       console.error('Error updating manufacturer:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching manufacturer details:
   ```typescript
   async function getManufacturer(manufacturerId) {
     try {
       const response = await api.get(`/api/master/manufacturers/${manufacturerId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching manufacturer:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing manufacturers:
   ```typescript
   async function listManufacturers(params = {}) {
     try {
       const response = await api.get('/api/master/manufacturers', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing manufacturers:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching manufacturer history:
   ```typescript
   async function getManufacturerHistory(manufacturerId) {
     try {
       const response = await api.get(`/api/master/manufacturers/${manufacturerId}/history`);
       return response.data;
     } catch (error) {
       console.error('Error fetching manufacturer history:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement manufacturer listing flow:
   ```typescript
   async function loadManufacturers(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listManufacturers({
         search: searchTerm,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setManufacturers(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load manufacturers', error.message);
     }
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadManufacturers({ search: value, page: 1 });
   }
   
   function handleActiveFilterChange(value) {
     setActiveFilter(value);
     setCurrentPage(1); // Reset to first page
     loadManufacturers({ isActive: value, page: 1 });
   }
   ```

2. Implement manufacturer creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createManufacturer(formData);
       setSubmitting(false);
       showSuccessNotification('Manufacturer created successfully');
       navigateToManufacturerList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create manufacturer', error.message);
     }
   }
   ```

3. Implement manufacturer update flow:
   ```typescript
   async function handleUpdateSubmit(formData) {
     try {
       setSubmitting(true);
       
       // Check if anything changed
       const changedFields = getChangedFields(originalData, formData);
       if (changedFields.length > 0 && !formData.changeReason) {
         setShowChangeReasonPrompt(true);
         setSubmitting(false);
         return;
       }
       
       await updateManufacturer(manufacturerId, formData);
       setSubmitting(false);
       showSuccessNotification('Manufacturer updated successfully');
       navigateToManufacturerDetail(manufacturerId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update manufacturer', error.message);
     }
   }
   ```

4. Implement manufacturer activation/deactivation flow:
   ```typescript
   async function handleToggleActive(manufacturer, newActiveState) {
     try {
       setActionInProgress(manufacturer.manufacturerId);
       
       await updateManufacturer(manufacturer.manufacturerId, {
         isActive: newActiveState,
         changeReason: newActiveState ? 'Activated manufacturer' : 'Deactivated manufacturer'
       });
       
       setActionInProgress(null);
       showSuccessNotification(
         newActiveState ? 'Manufacturer activated' : 'Manufacturer deactivated'
       );
       
       // Refresh the list
       loadManufacturers();
     } catch (error) {
       setActionInProgress(null);
       showErrorNotification('Action failed', error.message);
     }
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- Database must support case-insensitive uniqueness constraints
- Database must support transactions for atomic updates and history tracking

### Cross-team Dependencies
- UI/UX team must provide design mockups for the manufacturer management interfaces
- Integration team must ensure that manufacturer data is properly synchronized with any integrated systems
- Model management functionality depends on manufacturer implementation