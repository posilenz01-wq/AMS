# US-MDM-26: Manage Country List - Task Breakdown

## User Story
**As a** System Administrator,  
**I want to** create and maintain a list of countries,  
**So that** I can associate countries with site locations in the Asset Management System.

## Acceptance Criteria
- User can create new country records with name
- User can update existing country information
- User can view a list of all countries with search capabilities
- System prevents creation of duplicate countries
- User can mark countries as active/inactive

## Backend Tasks

### Database Changes
1. Create the `Country` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Country (
     countryId UUID PRIMARY KEY,
     name VARCHAR(100) NOT NULL,
     code VARCHAR(3) NOT NULL,
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create indexes for efficient searching and uniqueness constraints:
   ```sql
   CREATE UNIQUE INDEX idx_country_name ON Country(LOWER(name));
   CREATE UNIQUE INDEX idx_country_code ON Country(code);
   CREATE INDEX idx_country_active ON Country(isActive);
   CREATE INDEX idx_country_name_trgm ON Country USING gin (name gin_trgm_ops);
   ```

3. Create a `CountryChangeHistory` table to track changes:
   ```sql
   CREATE TABLE IF NOT EXISTS CountryChangeHistory (
     historyId UUID PRIMARY KEY,
     countryId UUID REFERENCES Country(countryId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
     changeReason TEXT
   );
   
   CREATE INDEX idx_country_history ON CountryChangeHistory(countryId);
   ```

### API Endpoints

1. Implement API endpoint for creating countries:
   - **Endpoint**: `POST /api/master/countries`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "code": "string",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "countryId": "uuid",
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

2. Implement API endpoint for updating countries:
   - **Endpoint**: `PUT /api/master/countries/{countryId}`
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

3. Implement API endpoint for retrieving country details:
   - **Endpoint**: `GET /api/master/countries/{countryId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing countries:
   - **Endpoint**: `GET /api/master/countries`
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
           "countryId": "uuid",
           "name": "string",
           "code": "string",
           "isActive": "boolean",
           "stateCount": "integer"
         }
       ]
     }
     ```

5. Implement API endpoint for retrieving country change history:
   - **Endpoint**: `GET /api/master/countries/{countryId}/history`
   - **Response Schema**:
     ```json
     {
       "countryId": "uuid",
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

1. Implement country creation service:
   ```python
   def create_country(country_data, current_user):
       # Validate required fields
       required_fields = ['name', 'code']
       for field in required_fields:
           if not country_data.get(field):
               raise ValidationError(f"{field} is required")
       
       # Validate code format (3 characters)
       code = country_data['code']
       if len(code) != 3:
           raise ValidationError("Country code must be exactly 3 characters")
       
       # Check for duplicate name
       name = country_data['name']
       if db.exists('Country', {'name__iexact': name}):
           raise ValidationError(f"Country with name '{name}' already exists")
       
       # Check for duplicate code
       if db.exists('Country', {'code': code}):
           raise ValidationError(f"Country with code '{code}' already exists")
       
       # Generate unique ID
       country_id = generate_uuid()
       
       # Set audit fields
       country_data['countryId'] = country_id
       country_data['createdBy'] = current_user.id
       country_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('Country', country_data)
       
       # Return complete country record
       return get_country_by_id(country_id)
   ```

2. Implement country update service with history tracking:
   ```python
   def update_country(country_id, update_data, current_user, change_reason=None):
       # Retrieve current country data
       current_country = get_country_by_id(country_id)
       if not current_country:
           raise NotFoundError("Country not found")
       
       # Validate code format if being changed
       if 'code' in update_data:
           code = update_data['code']
           if len(code) != 3:
               raise ValidationError("Country code must be exactly 3 characters")
           
           # Check for duplicate code
           if code != current_country['code'] and db.exists('Country', {'code': code}):
               raise ValidationError(f"Country with code '{code}' already exists")
       
       # Check for duplicate name if name is being changed
       if 'name' in update_data and update_data['name'] != current_country['name']:
           name = update_data['name']
           if db.exists('Country', {'name__iexact': name, 'countryId__ne': country_id}):
               raise ValidationError(f"Country with name '{name}' already exists")
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           if field in current_country and current_country[field] != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'countryId': country_id,
                   'fieldName': field,
                   'oldValue': current_country[field],
                   'newValue': new_value,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update country record
           db.update('Country', {'countryId': country_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('CountryChangeHistory', change)
       
       # Return updated country
       return get_country_by_id(country_id)
   ```

3. Implement country listing service:
   ```python
   def list_countries(search=None, is_active=None, page=1, page_size=20, sort_by='name', sort_order='asc'):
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
       total_count = db.count('Country', filters)
       total_pages = math.ceil(total_count / page_size)
       
       # Execute search query with pagination and sorting
       countries = db.query('Country', filters, 
                          limit=page_size, 
                          offset=offset,
                          order_by=f"{sort_by} {sort_order}")
       
       # Enrich with state count
       for country in countries:
           country['stateCount'] = db.count('State', {'countryId': country['countryId']})
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'totalPages': total_pages,
           'results': countries
       }
   ```

## Frontend Tasks

### UI Components

1. Create Country List component:
   - Implement search functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view details, and activate/deactivate
   - Include "Add Country" button

2. Create Country Form component:
   - Implement form with all country fields
   - Add validation for required fields and code format
   - Include form submission and cancel buttons
   - Add change reason field for updates

3. Create Country Detail component:
   - Display all country information
   - Show related states in a sub-grid
   - Include tabs for details, states, and history
   - Add edit button and activate/deactivate toggle

4. Create Country History component:
   - Display timeline of changes
   - Show before/after values for each change
   - Include user who made the change and reason

### API Integration

1. Implement service for creating countries:
   ```typescript
   async function createCountry(countryData) {
     try {
       const response = await api.post('/api/master/countries', countryData);
       return response.data;
     } catch (error) {
       console.error('Error creating country:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating countries:
   ```typescript
   async function updateCountry(countryId, countryData) {
     try {
       const response = await api.put(`/api/master/countries/${countryId}`, countryData);
       return response.data;
     } catch (error) {
       console.error('Error updating country:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching country details:
   ```typescript
   async function getCountry(countryId) {
     try {
       const response = await api.get(`/api/master/countries/${countryId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching country:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing countries:
   ```typescript
   async function listCountries(params = {}) {
     try {
       const response = await api.get('/api/master/countries', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing countries:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching country history:
   ```typescript
   async function getCountryHistory(countryId) {
     try {
       const response = await api.get(`/api/master/countries/${countryId}/history`);
       return response.data;
     } catch (error) {
       console.error('Error fetching country history:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement country listing flow:
   ```typescript
   async function loadCountries(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listCountries({
         search: searchTerm,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setCountries(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load countries', error.message);
     }
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadCountries({ search: value, page: 1 });
   }
   
   function handleActiveFilterChange(value) {
     setActiveFilter(value);
     setCurrentPage(1); // Reset to first page
     loadCountries({ isActive: value, page: 1 });
   }
   ```

2. Implement country creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createCountry(formData);
       setSubmitting(false);
       showSuccessNotification('Country created successfully');
       navigateToCountryList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create country', error.message);
     }
   }
   ```

3. Implement country update flow:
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
       
       await updateCountry(countryId, formData);
       setSubmitting(false);
       showSuccessNotification('Country updated successfully');
       navigateToCountryDetail(countryId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update country', error.message);
     }
   }
   ```

4. Implement country activation/deactivation flow:
   ```typescript
   async function handleToggleActive(country, newActiveState) {
     try {
       setActionInProgress(country.countryId);
       
       await updateCountry(country.countryId, {
         isActive: newActiveState,
         changeReason: newActiveState ? 'Activated country' : 'Deactivated country'
       });
       
       setActionInProgress(null);
       showSuccessNotification(
         newActiveState ? 'Country activated' : 'Country deactivated'
       );
       
       // Refresh the list
       loadCountries();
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
- UI/UX team must provide design mockups for the country management interfaces
- State management functionality depends on country implementation
- Location management functionality depends on country implementation