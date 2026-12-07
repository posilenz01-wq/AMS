# US-MDM-05: Manage Models - Task Breakdown

## User Story
**As a** Asset Data Administrator,  
**I want to** create and maintain model information for each manufacturer,  
**So that** we have consistent and standardized model data across all assets.

## Acceptance Criteria
- User can create new model records with all relevant details
- User can associate models with specific manufacturers
- User can update existing model information
- User can view a list of all models with search and filter capabilities
- System prevents creation of duplicate models
- User can specify detailed specifications for each model
- User can mark models as active/inactive

## Backend Tasks

### Database Changes
1. Ensure the `Model` table is properly created with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Model (
     modelId UUID PRIMARY KEY,
     manufacturerId UUID NOT NULL REFERENCES Manufacturer(manufacturerId),
     name VARCHAR(100) NOT NULL,
     code VARCHAR(50),
     description TEXT,
     specifications JSONB,
     supportEndDate DATE,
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
   CREATE UNIQUE INDEX idx_model_manufacturer_name ON Model(manufacturerId, LOWER(name));
   CREATE INDEX idx_model_code ON Model(code);
   CREATE INDEX idx_model_active ON Model(isActive);
   CREATE INDEX idx_model_name_trgm ON Model USING gin (name gin_trgm_ops);
   CREATE INDEX idx_model_manufacturer ON Model(manufacturerId);
   ```

3. Create a `ModelChangeHistory` table to track changes:
   ```sql
   CREATE TABLE IF NOT EXISTS ModelChangeHistory (
     historyId UUID PRIMARY KEY,
     modelId UUID REFERENCES Model(modelId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
     changeReason TEXT
   );
   
   CREATE INDEX idx_model_history ON ModelChangeHistory(modelId);
   ```

### API Endpoints

1. Implement API endpoint for creating models:
   - **Endpoint**: `POST /api/master/models`
   - **Request Schema**:
     ```json
     {
       "manufacturerId": "uuid",
       "name": "string",
       "code": "string",
       "description": "string",
       "specifications": "object",
       "supportEndDate": "date",
       "notes": "string",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "modelId": "uuid",
       "manufacturer": {
         "manufacturerId": "uuid",
         "name": "string"
       },
       "name": "string",
       "code": "string",
       "description": "string",
       "specifications": "object",
       "supportEndDate": "date",
       "notes": "string",
       "isActive": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for updating models:
   - **Endpoint**: `PUT /api/master/models/{modelId}`
   - **Request Schema**:
     ```json
     {
       "manufacturerId": "uuid",
       "name": "string",
       "code": "string",
       "description": "string",
       "specifications": "object",
       "supportEndDate": "date",
       "notes": "string",
       "isActive": "boolean",
       "changeReason": "string"
     }
     ```
   - **Response Schema**: Same as create response

3. Implement API endpoint for retrieving model details:
   - **Endpoint**: `GET /api/master/models/{modelId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing models:
   - **Endpoint**: `GET /api/master/models`
   - **Query Parameters**:
     - `search`: Search term for name or code
     - `manufacturerId`: Filter by manufacturer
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
           "modelId": "uuid",
           "manufacturer": {
             "manufacturerId": "uuid",
             "name": "string"
           },
           "name": "string",
           "code": "string",
           "description": "string",
           "supportEndDate": "date",
           "isActive": "boolean",
           "assetCount": "integer"
         }
       ]
     }
     ```

5. Implement API endpoint for retrieving models by manufacturer:
   - **Endpoint**: `GET /api/master/manufacturers/{manufacturerId}/models`
   - **Query Parameters**:
     - `search`: Search term for name or code
     - `isActive`: Filter by active status
     - `page`: Page number for pagination
     - `pageSize`: Number of results per page
   - **Response Schema**: Same as list models response

6. Implement API endpoint for retrieving model change history:
   - **Endpoint**: `GET /api/master/models/{modelId}/history`
   - **Response Schema**:
     ```json
     {
       "modelId": "uuid",
       "name": "string",
       "manufacturer": {
         "manufacturerId": "uuid",
         "name": "string"
       },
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

1. Implement model creation service:
   ```python
   def create_model(model_data, current_user):
       # Validate required fields
       if not model_data.get('name'):
           raise ValidationError("Model name is required")
       
       if not model_data.get('manufacturerId'):
           raise ValidationError("Manufacturer is required")
       
       # Validate manufacturer exists
       manufacturer_id = model_data['manufacturerId']
       manufacturer = db.query_one('Manufacturer', {'manufacturerId': manufacturer_id})
       if not manufacturer:
           raise ValidationError(f"Manufacturer with ID {manufacturer_id} does not exist")
       
       # Check for duplicate name within the same manufacturer
       name = model_data['name']
       if db.exists('Model', {'name__iexact': name, 'manufacturerId': manufacturer_id}):
           raise ValidationError(f"Model with name '{name}' already exists for this manufacturer")
       
       # Generate unique ID
       model_id = generate_uuid()
       
       # Set audit fields
       model_data['modelId'] = model_id
       model_data['createdBy'] = current_user.id
       model_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('Model', model_data)
       
       # Return complete model record with manufacturer info
       return get_model_by_id(model_id)
   ```

2. Implement model update service with history tracking:
   ```python
   def update_model(model_id, update_data, current_user, change_reason=None):
       # Retrieve current model data
       current_model = get_model_by_id(model_id)
       if not current_model:
           raise NotFoundError("Model not found")
       
       # Check for duplicate name if name or manufacturer is being changed
       name_changed = 'name' in update_data and update_data['name'] != current_model['name']
       manufacturer_changed = 'manufacturerId' in update_data and update_data['manufacturerId'] != current_model['manufacturer']['manufacturerId']
       
       if (name_changed or manufacturer_changed) and 'name' in update_data:
           name = update_data['name']
           manufacturer_id = update_data.get('manufacturerId', current_model['manufacturer']['manufacturerId'])
           
           if db.exists('Model', {
               'name__iexact': name, 
               'manufacturerId': manufacturer_id,
               'modelId__ne': model_id
           }):
               raise ValidationError(f"Model with name '{name}' already exists for this manufacturer")
       
       # Validate manufacturer exists if being changed
       if manufacturer_changed:
           manufacturer_id = update_data['manufacturerId']
           manufacturer = db.query_one('Manufacturer', {'manufacturerId': manufacturer_id})
           if not manufacturer:
               raise ValidationError(f"Manufacturer with ID {manufacturer_id} does not exist")
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           old_value = None
           
           # Handle nested manufacturer field
           if field == 'manufacturerId':
               old_value = current_model['manufacturer']['manufacturerId']
           else:
               old_value = current_model.get(field)
           
           if old_value != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'modelId': model_id,
                   'fieldName': field,
                   'oldValue': str(old_value) if old_value is not None else None,
                   'newValue': str(new_value) if new_value is not None else None,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update model record
           db.update('Model', {'modelId': model_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('ModelChangeHistory', change)
       
       # Return updated model
       return get_model_by_id(model_id)
   ```

3. Implement model listing service:
   ```python
   def list_models(search=None, manufacturer_id=None, is_active=None, page=1, page_size=20, sort_by='name', sort_order='asc'):
       # Build query filters
       filters = {}
       
       if search:
           filters['$or'] = [
               {'name__ilike': f'%{search}%'},
               {'code__ilike': f'%{search}%'}
           ]
       
       if manufacturer_id:
           filters['manufacturerId'] = manufacturer_id
       
       if is_active is not None:
           filters['isActive'] = is_active
       
       # Calculate pagination
       offset = (page - 1) * page_size
       
       # Execute count query
       total_count = db.count('Model', filters)
       total_pages = math.ceil(total_count / page_size)
       
       # Execute search query with pagination and sorting
       models = db.query('Model', filters, 
                       limit=page_size, 
                       offset=offset,
                       order_by=f"{sort_by} {sort_order}")
       
       # Enrich with manufacturer info and asset count
       for model in models:
           manufacturer = db.query_one('Manufacturer', 
                                     {'manufacturerId': model['manufacturerId']},
                                     fields=['manufacturerId', 'name'])
           
           model['manufacturer'] = manufacturer
           model['assetCount'] = db.count('AssetMaster', {'modelId': model['modelId']})
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'totalPages': total_pages,
           'results': models
       }
   ```

## Frontend Tasks

### UI Components

1. Create Model List component:
   - Implement search and filter functionality
   - Add manufacturer dropdown filter
   - Create sortable and paginated data grid
   - Add action buttons for edit, view assets, and activate/deactivate
   - Include "Add Model" button

2. Create Model Form component:
   - Implement form with all model fields
   - Add manufacturer selection dropdown
   - Create dynamic specifications form section
   - Add validation for required fields
   - Include form submission and cancel buttons
   - Add change reason field for updates

3. Create Model Detail component:
   - Display all model information
   - Show related assets in a sub-grid
   - Include tabs for details, assets, and history
   - Add edit button and activate/deactivate toggle
   - Display specifications in a structured format

4. Create Model History component:
   - Display timeline of changes
   - Show before/after values for each change
   - Include user who made the change and reason

5. Create Specifications Editor component:
   - Allow adding key-value pairs for specifications
   - Support different data types (text, number, boolean)
   - Provide template selection for common specification sets
   - Include validation for specification values

### API Integration

1. Implement service for creating models:
   ```typescript
   async function createModel(modelData) {
     try {
       const response = await api.post('/api/master/models', modelData);
       return response.data;
     } catch (error) {
       console.error('Error creating model:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating models:
   ```typescript
   async function updateModel(modelId, modelData) {
     try {
       const response = await api.put(`/api/master/models/${modelId}`, modelData);
       return response.data;
     } catch (error) {
       console.error('Error updating model:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching model details:
   ```typescript
   async function getModel(modelId) {
     try {
       const response = await api.get(`/api/master/models/${modelId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching model:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing models:
   ```typescript
   async function listModels(params = {}) {
     try {
       const response = await api.get('/api/master/models', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing models:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching models by manufacturer:
   ```typescript
   async function getModelsByManufacturer(manufacturerId, params = {}) {
     try {
       const response = await api.get(`/api/master/manufacturers/${manufacturerId}/models`, { params });
       return response.data;
     } catch (error) {
       console.error('Error fetching models by manufacturer:', error);
       throw error;
     }
   }
   ```

6. Implement service for fetching model history:
   ```typescript
   async function getModelHistory(modelId) {
     try {
       const response = await api.get(`/api/master/models/${modelId}/history`);
       return response.data;
     } catch (error) {
       console.error('Error fetching model history:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement model listing flow:
   ```typescript
   async function loadModels(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listModels({
         search: searchTerm,
         manufacturerId: selectedManufacturer,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setModels(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load models', error.message);
     }
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadModels({ search: value, page: 1 });
   }
   
   function handleManufacturerChange(value) {
     setSelectedManufacturer(value);
     setCurrentPage(1); // Reset to first page
     loadModels({ manufacturerId: value, page: 1 });
   }
   ```

2. Implement model creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       
       // Format specifications if needed
       if (formData.specifications) {
         formData.specifications = formatSpecifications(formData.specifications);
       }
       
       await createModel(formData);
       setSubmitting(false);
       showSuccessNotification('Model created successfully');
       navigateToModelList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create model', error.message);
     }
   }
   
   function formatSpecifications(specs) {
     // Convert from form format to storage format
     const formattedSpecs = {};
     
     specs.forEach(spec => {
       if (spec.key && spec.value !== undefined) {
         formattedSpecs[spec.key] = spec.value;
       }
     });
     
     return formattedSpecs;
   }
   ```

3. Implement model update flow:
   ```typescript
   async function handleUpdateSubmit(formData) {
     try {
       setSubmitting(true);
       
       // Format specifications if needed
       if (formData.specifications) {
         formData.specifications = formatSpecifications(formData.specifications);
       }
       
       // Check if anything changed
       const changedFields = getChangedFields(originalData, formData);
       if (changedFields.length > 0 && !formData.changeReason) {
         setShowChangeReasonPrompt(true);
         setSubmitting(false);
         return;
       }
       
       await updateModel(modelId, formData);
       setSubmitting(false);
       showSuccessNotification('Model updated successfully');
       navigateToModelDetail(modelId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update model', error.message);
     }
   }
   ```

4. Implement specifications editing flow:
   ```typescript
   function handleAddSpecification() {
     setSpecifications([
       ...specifications,
       { key: '', value: '', type: 'string' }
     ]);
   }
   
   function handleRemoveSpecification(index) {
     const newSpecs = [...specifications];
     newSpecs.splice(index, 1);
     setSpecifications(newSpecs);
   }
   
   function handleSpecificationChange(index, field, value) {
     const newSpecs = [...specifications];
     newSpecs[index][field] = value;
     setSpecifications(newSpecs);
   }
   
   function handleApplyTemplate(template) {
     // Apply a predefined template of specifications
     setSpecifications([...specifications, ...template]);
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Manufacturer entity must be fully implemented
- User authentication and authorization system must be in place
- Database must support JSONB data type for specifications
- Database must support transactions for atomic updates and history tracking

### Cross-team Dependencies
- UI/UX team must provide design mockups for the model management interfaces
- Manufacturer management functionality must be implemented before model management
- Integration team must ensure that model data is properly synchronized with any integrated systems