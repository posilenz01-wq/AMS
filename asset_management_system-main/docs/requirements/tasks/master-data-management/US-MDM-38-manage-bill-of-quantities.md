# US-MDM-38: Manage Bill of Quantities - Task Breakdown

## User Story
**As a** Asset Data Administrator,  
**I want to** create and maintain bill of quantities (BOQ) information,  
**So that** I can associate parent asset types with child asset types and define their relationships.

## Acceptance Criteria
- User can create new BOQ records with parent and child asset categories
- User can specify the number of units of child assets required for each parent asset
- User can update existing BOQ information
- User can view a list of all BOQ entries with search and filter capabilities
- System prevents creation of duplicate BOQ entries for the same parent-child asset category combination
- User can add descriptions and purpose information to BOQ entries

## Backend Tasks

### Database Changes
1. Create the `BillOfQuantities` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS BillOfQuantities (
     boqId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     parentCategoryId UUID NOT NULL REFERENCES AssetCategory(categoryId),
     childCategoryId UUID NOT NULL REFERENCES AssetCategory(categoryId),
     description TEXT,
     units NUMERIC(10, 2) NOT NULL,
     purpose TEXT,
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create indexes for efficient searching and uniqueness constraints:
   ```sql
   CREATE UNIQUE INDEX idx_boq_parent_child ON BillOfQuantities(companyId, parentCategoryId, childCategoryId);
   CREATE INDEX idx_boq_company ON BillOfQuantities(companyId);
   CREATE INDEX idx_boq_parent_category ON BillOfQuantities(parentCategoryId);
   CREATE INDEX idx_boq_child_category ON BillOfQuantities(childCategoryId);
   CREATE INDEX idx_boq_active ON BillOfQuantities(isActive);
   ```

### API Endpoints

1. Implement API endpoint for creating BOQ entries:
   - **Endpoint**: `POST /api/master/boq`
   - **Request Schema**:
     ```json
     {
       "companyId": "uuid",
       "parentCategoryId": "uuid",
       "childCategoryId": "uuid",
       "description": "string",
       "units": "number",
       "purpose": "string",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "boqId": "uuid",
       "company": {
         "companyId": "uuid",
         "name": "string"
       },
       "parentCategory": {
         "categoryId": "uuid",
         "categoryName": "string"
       },
       "childCategory": {
         "categoryId": "uuid",
         "categoryName": "string"
       },
       "description": "string",
       "units": "number",
       "purpose": "string",
       "isActive": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for updating BOQ entries:
   - **Endpoint**: `PUT /api/master/boq/{boqId}`
   - **Request Schema**:
     ```json
     {
       "description": "string",
       "units": "number",
       "purpose": "string",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**: Same as create response

3. Implement API endpoint for retrieving BOQ details:
   - **Endpoint**: `GET /api/master/boq/{boqId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing BOQ entries:
   - **Endpoint**: `GET /api/master/boq`
   - **Query Parameters**:
     - `companyId`: Filter by company
     - `parentCategoryId`: Filter by parent asset category
     - `childCategoryId`: Filter by child asset category
     - `search`: Search term for description or purpose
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
           "boqId": "uuid",
           "company": {
             "companyId": "uuid",
             "name": "string"
           },
           "parentCategory": {
             "categoryId": "uuid",
             "categoryName": "string"
           },
           "childCategory": {
             "categoryId": "uuid",
             "categoryName": "string"
           },
           "description": "string",
           "units": "number",
           "purpose": "string",
           "isActive": "boolean"
         }
       ]
     }
     ```

### Business Logic

1. Implement BOQ creation service:
   ```python
   def create_boq(boq_data, current_user):
       # Validate required fields
       required_fields = ['companyId', 'parentCategoryId', 'childCategoryId', 'units']
       for field in required_fields:
           if not boq_data.get(field):
               raise ValidationError(f"{field} is required")
       
       # Validate company exists
       company_id = boq_data['companyId']
       company = db.get('Company', {'companyId': company_id})
       if not company:
           raise ValidationError("Company not found")
       
       # Validate parent category exists and belongs to the company
       parent_category_id = boq_data['parentCategoryId']
       parent_category = db.get('AssetCategory', {'categoryId': parent_category_id})
       if not parent_category:
           raise ValidationError("Parent asset category not found")
       if parent_category['companyId'] != company_id:
           raise ValidationError("Parent asset category does not belong to the selected company")
       
       # Validate child category exists and belongs to the company
       child_category_id = boq_data['childCategoryId']
       child_category = db.get('AssetCategory', {'categoryId': child_category_id})
       if not child_category:
           raise ValidationError("Child asset category not found")
       if child_category['companyId'] != company_id:
           raise ValidationError("Child asset category does not belong to the selected company")
       
       # Check for duplicate BOQ entry
       if db.exists('BillOfQuantities', {
           'companyId': company_id,
           'parentCategoryId': parent_category_id,
           'childCategoryId': child_category_id
       }):
           raise ValidationError("A BOQ entry already exists for this parent-child category combination")
       
       # Validate units is a positive number
       units = boq_data['units']
       if not isinstance(units, (int, float)) or units <= 0:
           raise ValidationError("Units must be a positive number")
       
       # Generate unique ID
       boq_id = generate_uuid()
       
       # Set audit fields
       boq_data['boqId'] = boq_id
       boq_data['createdBy'] = current_user.id
       boq_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('BillOfQuantities', boq_data)
       
       # Return complete BOQ record
       return get_boq_by_id(boq_id)
   ```

2. Implement BOQ update service:
   ```python
   def update_boq(boq_id, update_data, current_user):
       # Retrieve current BOQ data
       current_boq = get_boq_by_id(boq_id)
       if not current_boq:
           raise NotFoundError("BOQ entry not found")
       
       # Prevent updating company, parent category, or child category
       # These fields define the uniqueness of the BOQ entry
       for field in ['companyId', 'parentCategoryId', 'childCategoryId']:
           if field in update_data:
               raise ValidationError(f"Cannot update {field}")
       
       # Validate units is a positive number if being updated
       if 'units' in update_data:
           units = update_data['units']
           if not isinstance(units, (int, float)) or units <= 0:
               raise ValidationError("Units must be a positive number")
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Update BOQ record
       db.update('BillOfQuantities', {'boqId': boq_id}, update_data)
       
       # Return updated BOQ
       return get_boq_by_id(boq_id)
   ```

3. Implement BOQ listing service:
   ```python
   def list_boq(company_id=None, parent_category_id=None, child_category_id=None, search=None, is_active=None, page=1, page_size=20, sort_by='parentCategory.categoryName', sort_order='asc'):
       # Build query filters
       filters = {}
       
       if company_id:
           filters['companyId'] = company_id
       
       if parent_category_id:
           filters['parentCategoryId'] = parent_category_id
       
       if child_category_id:
           filters['childCategoryId'] = child_category_id
       
       if search:
           filters['$or'] = [
               {'description__ilike': f'%{search}%'},
               {'purpose__ilike': f'%{search}%'}
           ]
       
       if is_active is not None:
           filters['isActive'] = is_active
       
       # Calculate pagination
       offset = (page - 1) * page_size
       
       # Execute count query
       total_count = db.count('BillOfQuantities', filters)
       total_pages = math.ceil(total_count / page_size)
       
       # Determine sort field and join if needed
       if sort_by.startswith('parentCategory.') or sort_by.startswith('childCategory.') or sort_by.startswith('company.'):
           # Handle sorting by related entity fields
           parts = sort_by.split('.')
           related_entity = parts[0]
           related_field = parts[1]
           
           if related_entity == 'parentCategory':
               join_table = 'AssetCategory'
               join_field = 'parentCategoryId'
               join_key = 'categoryId'
           elif related_entity == 'childCategory':
               join_table = 'AssetCategory'
               join_field = 'childCategoryId'
               join_key = 'categoryId'
           elif related_entity == 'company':
               join_table = 'Company'
               join_field = 'companyId'
               join_key = 'companyId'
           
           # Execute query with join and sorting
           boq_entries = db.query_with_join(
               'BillOfQuantities', 
               join_table,
               f'BillOfQuantities.{join_field} = {join_table}.{join_key}',
               filters,
               order_by=f"{join_table}.{related_field} {sort_order}",
               limit=page_size,
               offset=offset
           )
       else:
           # Simple sorting on BOQ fields
           boq_entries = db.query('BillOfQuantities', filters, 
                                limit=page_size, 
                                offset=offset,
                                order_by=f"{sort_by} {sort_order}")
       
       # Enrich with related entity data
       for entry in boq_entries:
           # Add company data
           company = db.get('Company', {'companyId': entry['companyId']})
           entry['company'] = {
               'companyId': company['companyId'],
               'name': company['name']
           }
           
           # Add parent category data
           parent_category = db.get('AssetCategory', {'categoryId': entry['parentCategoryId']})
           entry['parentCategory'] = {
               'categoryId': parent_category['categoryId'],
               'categoryName': parent_category['categoryName']
           }
           
           # Add child category data
           child_category = db.get('AssetCategory', {'categoryId': entry['childCategoryId']})
           entry['childCategory'] = {
               'categoryId': child_category['categoryId'],
               'categoryName': child_category['categoryName']
           }
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'totalPages': total_pages,
           'results': boq_entries
       }
   ```

## Frontend Tasks

### UI Components

1. Create BOQ List component:
   - Implement search and filter functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view details, and activate/deactivate
   - Include "Add BOQ Entry" button
   - Add filters for company, parent category, and child category

2. Create BOQ Form component:
   - Implement form with all BOQ fields
   - Add validation for required fields
   - Include company dropdown selector
   - Include parent category dropdown selector (filtered by selected company)
   - Include child category dropdown selector (filtered by selected company)
   - Add numeric input for units with validation
   - Add form submission and cancel buttons

3. Create BOQ Detail component:
   - Display all BOQ information
   - Show parent and child category details
   - Include tabs for details and related assets
   - Add edit button and activate/deactivate toggle

### API Integration

1. Implement service for creating BOQ entries:
   ```typescript
   async function createBoq(boqData) {
     try {
       const response = await api.post('/api/master/boq', boqData);
       return response.data;
     } catch (error) {
       console.error('Error creating BOQ entry:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating BOQ entries:
   ```typescript
   async function updateBoq(boqId, boqData) {
     try {
       const response = await api.put(`/api/master/boq/${boqId}`, boqData);
       return response.data;
     } catch (error) {
       console.error('Error updating BOQ entry:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching BOQ details:
   ```typescript
   async function getBoq(boqId) {
     try {
       const response = await api.get(`/api/master/boq/${boqId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching BOQ entry:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing BOQ entries:
   ```typescript
   async function listBoq(params = {}) {
     try {
       const response = await api.get('/api/master/boq', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing BOQ entries:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement BOQ listing flow:
   ```typescript
   async function loadBoqEntries(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listBoq({
         companyId: companyFilter,
         parentCategoryId: parentCategoryFilter,
         childCategoryId: childCategoryFilter,
         search: searchTerm,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setBoqEntries(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load BOQ entries', error.message);
     }
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadBoqEntries({ search: value, page: 1 });
   }
   
   function handleCompanyFilterChange(value) {
     setCompanyFilter(value);
     setParentCategoryFilter(null); // Reset parent category filter when company changes
     setChildCategoryFilter(null); // Reset child category filter when company changes
     setCurrentPage(1); // Reset to first page
     loadBoqEntries({ 
       companyId: value, 
       parentCategoryId: null, 
       childCategoryId: null, 
       page: 1 
     });
   }
   
   function handleParentCategoryFilterChange(value) {
     setParentCategoryFilter(value);
     setCurrentPage(1); // Reset to first page
     loadBoqEntries({ parentCategoryId: value, page: 1 });
   }
   
   function handleChildCategoryFilterChange(value) {
     setChildCategoryFilter(value);
     setCurrentPage(1); // Reset to first page
     loadBoqEntries({ childCategoryId: value, page: 1 });
   }
   ```

2. Implement BOQ creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createBoq(formData);
       setSubmitting(false);
       showSuccessNotification('BOQ entry created successfully');
       navigateToBoqList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create BOQ entry', error.message);
     }
   }
   
   // Load asset categories based on selected company
   async function loadAssetCategories(companyId) {
     try {
       setLoadingCategories(true);
       const result = await listAssetCategories({ companyId });
       
       // Set parent category options
       setParentCategoryOptions(result.results.map(category => ({
         value: category.categoryId,
         label: category.categoryName
       })));
       
       // Set child category options
       setChildCategoryOptions(result.results.map(category => ({
         value: category.categoryId,
         label: category.categoryName
       })));
       
       setLoadingCategories(false);
     } catch (error) {
       setLoadingCategories(false);
       showErrorNotification('Failed to load asset categories', error.message);
     }
   }
   
   // Handle company selection
   function handleCompanyChange(companyId) {
     setSelectedCompany(companyId);
     setSelectedParentCategory(null);
     setSelectedChildCategory(null);
     
     if (companyId) {
       loadAssetCategories(companyId);
     } else {
       setParentCategoryOptions([]);
       setChildCategoryOptions([]);
     }
   }
   ```

3. Implement BOQ update flow:
   ```typescript
   async function handleUpdateSubmit(formData) {
     try {
       setSubmitting(true);
       
       // Only include fields that can be updated
       const updateData = {
         description: formData.description,
         units: formData.units,
         purpose: formData.purpose,
         isActive: formData.isActive
       };
       
       await updateBoq(boqId, updateData);
       setSubmitting(false);
       showSuccessNotification('BOQ entry updated successfully');
       navigateToBoqDetail(boqId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update BOQ entry', error.message);
     }
   }
   ```

4. Implement BOQ activation/deactivation flow:
   ```typescript
   async function handleToggleActive(boq, newActiveState) {
     try {
       setActionInProgress(boq.boqId);
       
       await updateBoq(boq.boqId, {
         isActive: newActiveState
       });
       
       setActionInProgress(null);
       showSuccessNotification(
         newActiveState ? 'BOQ entry activated' : 'BOQ entry deactivated'
       );
       
       // Refresh the list
       loadBoqEntries();
     } catch (error) {
       setActionInProgress(null);
       showErrorNotification('Action failed', error.message);
     }
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- Company and AssetCategory entities must be implemented
- Database must support uniqueness constraints
- Database must support transactions for atomic updates

### Cross-team Dependencies
- UI/UX team must provide design mockups for the BOQ management interfaces
- Asset category management functionality must be implemented before BOQ management
- Asset management functionality depends on BOQ implementation for asset relationship tracking

### Assumptions
- There will be no validation to check whether a child category is set up as parent in BOQ and its parent being set up as child (as mentioned in the document)
- The units field will be a numeric value representing the number of child assets required for each parent asset
- The purpose field is a free-form text field to describe the purpose of the BOQ entry
- Users have appropriate permissions to manage BOQ entries