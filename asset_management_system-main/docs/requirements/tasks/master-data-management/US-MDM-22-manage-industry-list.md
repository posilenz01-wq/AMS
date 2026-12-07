# US-MDM-22: Manage Industry List - Task Breakdown

## User Story
**As a** System Administrator,  
**I want to** create and maintain a list of industries,  
**So that** I can categorize companies by their industry type in the Asset Management System.

## Acceptance Criteria
- User can create new industry records with name and description
- User can update existing industry information
- User can view a list of all industries with search capabilities
- System prevents creation of duplicate industries
- User can mark industries as active/inactive
- Industries can be associated with companies

## Backend Tasks

### Database Changes
1. Create the `Industry` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Industry (
     industryId UUID PRIMARY KEY,
     name VARCHAR(100) NOT NULL,
     description TEXT,
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create indexes for efficient searching and uniqueness constraints:
   ```sql
   CREATE UNIQUE INDEX idx_industry_name ON Industry(LOWER(name));
   CREATE INDEX idx_industry_active ON Industry(isActive);
   CREATE INDEX idx_industry_name_trgm ON Industry USING gin (name gin_trgm_ops);
   ```

3. Create an `IndustryChangeHistory` table to track changes:
   ```sql
   CREATE TABLE IF NOT EXISTS IndustryChangeHistory (
     historyId UUID PRIMARY KEY,
     industryId UUID REFERENCES Industry(industryId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
     changeReason TEXT
   );
   
   CREATE INDEX idx_industry_history ON IndustryChangeHistory(industryId);
   ```

### API Endpoints

1. Implement API endpoint for creating industries:
   - **Endpoint**: `POST /api/master/industries`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "industryId": "uuid",
       "name": "string",
       "description": "string",
       "isActive": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for updating industries:
   - **Endpoint**: `PUT /api/master/industries/{industryId}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "isActive": "boolean",
       "changeReason": "string"
     }
     ```
   - **Response Schema**: Same as create response

3. Implement API endpoint for retrieving industry details:
   - **Endpoint**: `GET /api/master/industries/{industryId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing industries:
   - **Endpoint**: `GET /api/master/industries`
   - **Query Parameters**:
     - `search`: Search term for name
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
           "industryId": "uuid",
           "name": "string",
           "description": "string",
           "isActive": "boolean",
           "companyCount": "integer"
         }
       ]
     }
     ```

5. Implement API endpoint for retrieving industry change history:
   - **Endpoint**: `GET /api/master/industries/{industryId}/history`
   - **Response Schema**:
     ```json
     {
       "industryId": "uuid",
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

1. Implement industry creation service:
   ```python
   def create_industry(industry_data, current_user):
       # Validate required fields
       if not industry_data.get('name'):
           raise ValidationError("Industry name is required")
       
       # Check for duplicate name
       name = industry_data['name']
       if db.exists('Industry', {'name__iexact': name}):
           raise ValidationError(f"Industry with name '{name}' already exists")
       
       # Generate unique ID
       industry_id = generate_uuid()
       
       # Set audit fields
       industry_data['industryId'] = industry_id
       industry_data['createdBy'] = current_user.id
       industry_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('Industry', industry_data)
       
       # Return complete industry record
       return get_industry_by_id(industry_id)
   ```

2. Implement industry update service with history tracking:
   ```python
   def update_industry(industry_id, update_data, current_user, change_reason=None):
       # Retrieve current industry data
       current_industry = get_industry_by_id(industry_id)
       if not current_industry:
           raise NotFoundError("Industry not found")
       
       # Check for duplicate name if name is being changed
       if 'name' in update_data and update_data['name'] != current_industry['name']:
           name = update_data['name']
           if db.exists('Industry', {'name__iexact': name, 'industryId__ne': industry_id}):
               raise ValidationError(f"Industry with name '{name}' already exists")
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           if field in current_industry and current_industry[field] != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'industryId': industry_id,
                   'fieldName': field,
                   'oldValue': current_industry[field],
                   'newValue': new_value,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update industry record
           db.update('Industry', {'industryId': industry_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('IndustryChangeHistory', change)
       
       # Return updated industry
       return get_industry_by_id(industry_id)
   ```

3. Implement industry listing service:
   ```python
   def list_industries(search=None, is_active=None, page=1, page_size=20, sort_by='name', sort_order='asc'):
       # Build query filters
       filters = {}
       
       if search:
           filters['name__ilike'] = f'%{search}%'
       
       if is_active is not None:
           filters['isActive'] = is_active
       
       # Calculate pagination
       offset = (page - 1) * page_size
       
       # Execute count query
       total_count = db.count('Industry', filters)
       total_pages = math.ceil(total_count / page_size)
       
       # Execute search query with pagination and sorting
       industries = db.query('Industry', filters, 
                           limit=page_size, 
                           offset=offset,
                           order_by=f"{sort_by} {sort_order}")
       
       # Enrich with company count
       for industry in industries:
           industry['companyCount'] = db.count('Company', {'industryId': industry['industryId']})
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'totalPages': total_pages,
           'results': industries
       }
   ```

## Frontend Tasks

### UI Components

1. Create Industry List component:
   - Implement search functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view details, and activate/deactivate
   - Include "Add Industry" button

2. Create Industry Form component:
   - Implement form with all industry fields
   - Add validation for required fields
   - Include form submission and cancel buttons
   - Add change reason field for updates

3. Create Industry Detail component:
   - Display all industry information
   - Show related companies in a sub-grid
   - Include tabs for details, companies, and history
   - Add edit button and activate/deactivate toggle

4. Create Industry History component:
   - Display timeline of changes
   - Show before/after values for each change
   - Include user who made the change and reason

### API Integration

1. Implement service for creating industries:
   ```typescript
   async function createIndustry(industryData) {
     try {
       const response = await api.post('/api/master/industries', industryData);
       return response.data;
     } catch (error) {
       console.error('Error creating industry:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating industries:
   ```typescript
   async function updateIndustry(industryId, industryData) {
     try {
       const response = await api.put(`/api/master/industries/${industryId}`, industryData);
       return response.data;
     } catch (error) {
       console.error('Error updating industry:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching industry details:
   ```typescript
   async function getIndustry(industryId) {
     try {
       const response = await api.get(`/api/master/industries/${industryId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching industry:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing industries:
   ```typescript
   async function listIndustries(params = {}) {
     try {
       const response = await api.get('/api/master/industries', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing industries:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching industry history:
   ```typescript
   async function getIndustryHistory(industryId) {
     try {
       const response = await api.get(`/api/master/industries/${industryId}/history`);
       return response.data;
     } catch (error) {
       console.error('Error fetching industry history:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement industry listing flow:
   ```typescript
   async function loadIndustries(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listIndustries({
         search: searchTerm,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setIndustries(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load industries', error.message);
     }
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadIndustries({ search: value, page: 1 });
   }
   
   function handleActiveFilterChange(value) {
     setActiveFilter(value);
     setCurrentPage(1); // Reset to first page
     loadIndustries({ isActive: value, page: 1 });
   }
   ```

2. Implement industry creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createIndustry(formData);
       setSubmitting(false);
       showSuccessNotification('Industry created successfully');
       navigateToIndustryList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create industry', error.message);
     }
   }
   ```

3. Implement industry update flow:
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
       
       await updateIndustry(industryId, formData);
       setSubmitting(false);
       showSuccessNotification('Industry updated successfully');
       navigateToIndustryDetail(industryId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update industry', error.message);
     }
   }
   ```

4. Implement industry activation/deactivation flow:
   ```typescript
   async function handleToggleActive(industry, newActiveState) {
     try {
       setActionInProgress(industry.industryId);
       
       await updateIndustry(industry.industryId, {
         isActive: newActiveState,
         changeReason: newActiveState ? 'Activated industry' : 'Deactivated industry'
       });
       
       setActionInProgress(null);
       showSuccessNotification(
         newActiveState ? 'Industry activated' : 'Industry deactivated'
       );
       
       // Refresh the list
       loadIndustries();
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
- UI/UX team must provide design mockups for the industry management interfaces
- Company management functionality depends on industry implementation