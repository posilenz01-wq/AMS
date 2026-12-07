# US-MDM-27: Manage State List - Task Breakdown

## User Story
**As a** System Administrator,  
**I want to** create and maintain a list of states for each country,  
**So that** I can associate states with site locations in the Asset Management System.

## Acceptance Criteria
- User can create new state records with name and associated country
- User can update existing state information
- User can view a list of all states with search and filter capabilities
- System prevents creation of duplicate states within the same country
- User can mark states as active/inactive

## Backend Tasks

### Database Changes
1. Create the `State` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS State (
     stateId UUID PRIMARY KEY,
     countryId UUID NOT NULL REFERENCES Country(countryId),
     name VARCHAR(100) NOT NULL,
     code VARCHAR(10),
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create indexes for efficient searching and uniqueness constraints:
   ```sql
   CREATE UNIQUE INDEX idx_state_country_name ON State(countryId, LOWER(name));
   CREATE UNIQUE INDEX idx_state_country_code ON State(countryId, code) WHERE code IS NOT NULL;
   CREATE INDEX idx_state_country ON State(countryId);
   CREATE INDEX idx_state_active ON State(isActive);
   CREATE INDEX idx_state_name_trgm ON State USING gin (name gin_trgm_ops);
   ```

3. Create a `StateChangeHistory` table to track changes:
   ```sql
   CREATE TABLE IF NOT EXISTS StateChangeHistory (
     historyId UUID PRIMARY KEY,
     stateId UUID REFERENCES State(stateId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
     changeReason TEXT
   );
   
   CREATE INDEX idx_state_history ON StateChangeHistory(stateId);
   ```

### API Endpoints

1. Implement API endpoint for creating states:
   - **Endpoint**: `POST /api/master/states`
   - **Request Schema**:
     ```json
     {
       "countryId": "uuid",
       "name": "string",
       "code": "string",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "stateId": "uuid",
       "country": {
         "countryId": "uuid",
         "name": "string"
       },
       "name": "string",
       "code": "string",
       "isActive": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for updating states:
   - **Endpoint**: `PUT /api/master/states/{stateId}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "code": "string",
       "isActive": "boolean",
       "changeReason": "string"
     }
     ```
   - **Response Schema**: Same as create response

3. Implement API endpoint for retrieving state details:
   - **Endpoint**: `GET /api/master/states/{stateId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing states:
   - **Endpoint**: `GET /api/master/states`
   - **Query Parameters**:
     - `countryId`: Filter by country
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
           "stateId": "uuid",
           "country": {
             "countryId": "uuid",
             "name": "string"
           },
           "name": "string",
           "code": "string",
           "isActive": "boolean",
           "siteCount": "integer"
         }
       ]
     }
     ```

5. Implement API endpoint for retrieving state change history:
   - **Endpoint**: `GET /api/master/states/{stateId}/history`
   - **Response Schema**:
     ```json
     {
       "stateId": "uuid",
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

1. Implement state creation service:
   ```python
   def create_state(state_data, current_user):
       # Validate required fields
       required_fields = ['countryId', 'name']
       for field in required_fields:
           if not state_data.get(field):
               raise ValidationError(f"{field} is required")
       
       # Validate country exists
       country_id = state_data['countryId']
       country = db.get('Country', {'countryId': country_id})
       if not country:
           raise ValidationError("Country not found")
       
       # Check for duplicate name within country
       name = state_data['name']
       if db.exists('State', {'countryId': country_id, 'name__iexact': name}):
           raise ValidationError(f"State with name '{name}' already exists in this country")
       
       # Check for duplicate code within country if code is provided
       code = state_data.get('code')
       if code and db.exists('State', {'countryId': country_id, 'code': code}):
           raise ValidationError(f"State with code '{code}' already exists in this country")
       
       # Generate unique ID
       state_id = generate_uuid()
       
       # Set audit fields
       state_data['stateId'] = state_id
       state_data['createdBy'] = current_user.id
       state_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('State', state_data)
       
       # Return complete state record
       return get_state_by_id(state_id)
   ```

2. Implement state update service with history tracking:
   ```python
   def update_state(state_id, update_data, current_user, change_reason=None):
       # Retrieve current state data
       current_state = get_state_by_id(state_id)
       if not current_state:
           raise NotFoundError("State not found")
       
       country_id = current_state['countryId']
       
       # Check for duplicate name within country if name is being changed
       if 'name' in update_data and update_data['name'] != current_state['name']:
           name = update_data['name']
           if db.exists('State', {
               'countryId': country_id, 
               'name__iexact': name, 
               'stateId__ne': state_id
           }):
               raise ValidationError(f"State with name '{name}' already exists in this country")
       
       # Check for duplicate code within country if code is being changed
       if 'code' in update_data and update_data['code'] != current_state.get('code'):
           code = update_data['code']
           if code and db.exists('State', {
               'countryId': country_id, 
               'code': code, 
               'stateId__ne': state_id
           }):
               raise ValidationError(f"State with code '{code}' already exists in this country")
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           if field in current_state and current_state[field] != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'stateId': state_id,
                   'fieldName': field,
                   'oldValue': current_state[field],
                   'newValue': new_value,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update state record
           db.update('State', {'stateId': state_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('StateChangeHistory', change)
       
       # Return updated state
       return get_state_by_id(state_id)
   ```

3. Implement state listing service:
   ```python
   def list_states(country_id=None, search=None, is_active=None, page=1, page_size=20, sort_by='name', sort_order='asc'):
       # Build query filters
       filters = {}
       
       if country_id:
           filters['countryId'] = country_id
       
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
       total_count = db.count('State', filters)
       total_pages = math.ceil(total_count / page_size)
       
       # Execute search query with pagination and sorting
       states = db.query('State', filters, 
                       limit=page_size, 
                       offset=offset,
                       order_by=f"{sort_by} {sort_order}")
       
       # Enrich with country data and site count
       for state in states:
           country = db.get('Country', {'countryId': state['countryId']})
           state['country'] = {
               'countryId': country['countryId'],
               'name': country['name']
           }
           state['siteCount'] = db.count('Site', {'stateId': state['stateId']})
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'totalPages': total_pages,
           'results': states
       }
   ```

## Frontend Tasks

### UI Components

1. Create State List component:
   - Implement search and filter functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view details, and activate/deactivate
   - Include "Add State" button
   - Add filter by country

2. Create State Form component:
   - Implement form with all state fields
   - Add validation for required fields
   - Include country dropdown selector
   - Add form submission and cancel buttons
   - Add change reason field for updates

3. Create State Detail component:
   - Display all state information
   - Show related sites in a sub-grid
   - Include tabs for details, sites, and history
   - Add edit button and activate/deactivate toggle

4. Create State History component:
   - Display timeline of changes
   - Show before/after values for each change
   - Include user who made the change and reason

### API Integration

1. Implement service for creating states:
   ```typescript
   async function createState(stateData) {
     try {
       const response = await api.post('/api/master/states', stateData);
       return response.data;
     } catch (error) {
       console.error('Error creating state:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating states:
   ```typescript
   async function updateState(stateId, stateData) {
     try {
       const response = await api.put(`/api/master/states/${stateId}`, stateData);
       return response.data;
     } catch (error) {
       console.error('Error updating state:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching state details:
   ```typescript
   async function getState(stateId) {
     try {
       const response = await api.get(`/api/master/states/${stateId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching state:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing states:
   ```typescript
   async function listStates(params = {}) {
     try {
       const response = await api.get('/api/master/states', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing states:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching state history:
   ```typescript
   async function getStateHistory(stateId) {
     try {
       const response = await api.get(`/api/master/states/${stateId}/history`);
       return response.data;
     } catch (error) {
       console.error('Error fetching state history:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement state listing flow:
   ```typescript
   async function loadStates(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listStates({
         countryId: countryFilter,
         search: searchTerm,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setStates(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load states', error.message);
     }
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadStates({ search: value, page: 1 });
   }
   
   function handleCountryFilterChange(value) {
     setCountryFilter(value);
     setCurrentPage(1); // Reset to first page
     loadStates({ countryId: value, page: 1 });
   }
   
   function handleActiveFilterChange(value) {
     setActiveFilter(value);
     setCurrentPage(1); // Reset to first page
     loadStates({ isActive: value, page: 1 });
   }
   ```

2. Implement state creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createState(formData);
       setSubmitting(false);
       showSuccessNotification('State created successfully');
       navigateToStateList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create state', error.message);
     }
   }
   ```

3. Implement state update flow:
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
       
       await updateState(stateId, formData);
       setSubmitting(false);
       showSuccessNotification('State updated successfully');
       navigateToStateDetail(stateId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update state', error.message);
     }
   }
   ```

4. Implement state activation/deactivation flow:
   ```typescript
   async function handleToggleActive(state, newActiveState) {
     try {
       setActionInProgress(state.stateId);
       
       await updateState(state.stateId, {
         isActive: newActiveState,
         changeReason: newActiveState ? 'Activated state' : 'Deactivated state'
       });
       
       setActionInProgress(null);
       showSuccessNotification(
         newActiveState ? 'State activated' : 'State deactivated'
       );
       
       // Refresh the list
       loadStates();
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
- Country master data must be available for state-country association

### Cross-team Dependencies
- UI/UX team must provide design mockups for the state management interfaces
- Location management functionality depends on state implementation