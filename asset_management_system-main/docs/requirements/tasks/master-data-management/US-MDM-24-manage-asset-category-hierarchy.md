# US-MDM-24: Manage Asset Category Hierarchy - Task Breakdown

## User Story
**As a** Asset Manager,  
**I want to** create and maintain a hierarchical asset category structure for each company,  
**So that** I can organize and classify assets by category within the Asset Management System.

## Acceptance Criteria
- User can create new asset category records with all relevant details (company, name, description, parent category)
- User can establish parent-child relationships between asset categories
- User can view the asset category hierarchy in a tree view for each company
- User can update asset category information
- System prevents creation of duplicate asset categories within the same company
- System maintains the integrity of the asset category hierarchy
- Asset categories created for a parent company will not be reflected in child companies
- There is no limit on the levels of the asset category hierarchy

## Backend Tasks

### Database Changes
1. Create the `AssetCategory` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS AssetCategory (
     categoryId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     name VARCHAR(100) NOT NULL,
     description TEXT,
     parentCategoryId UUID REFERENCES AssetCategory(categoryId),
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create indexes for efficient searching and uniqueness constraints:
   ```sql
   CREATE UNIQUE INDEX idx_asset_category_company_name ON AssetCategory(companyId, LOWER(name));
   CREATE INDEX idx_asset_category_company ON AssetCategory(companyId);
   CREATE INDEX idx_asset_category_parent ON AssetCategory(parentCategoryId);
   CREATE INDEX idx_asset_category_active ON AssetCategory(isActive);
   CREATE INDEX idx_asset_category_name_trgm ON AssetCategory USING gin (name gin_trgm_ops);
   ```

3. Create an `AssetCategoryChangeHistory` table to track changes:
   ```sql
   CREATE TABLE IF NOT EXISTS AssetCategoryChangeHistory (
     historyId UUID PRIMARY KEY,
     categoryId UUID REFERENCES AssetCategory(categoryId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
     changeReason TEXT
   );
   
   CREATE INDEX idx_asset_category_history ON AssetCategoryChangeHistory(categoryId);
   ```

### API Endpoints

1. Implement API endpoint for creating asset categories:
   - **Endpoint**: `POST /api/master/asset-categories`
   - **Request Schema**:
     ```json
     {
       "companyId": "uuid",
       "name": "string",
       "description": "string",
       "parentCategoryId": "uuid",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "categoryId": "uuid",
       "company": {
         "companyId": "uuid",
         "name": "string"
       },
       "name": "string",
       "description": "string",
       "parentCategory": {
         "categoryId": "uuid",
         "name": "string"
       },
       "isActive": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for updating asset categories:
   - **Endpoint**: `PUT /api/master/asset-categories/{categoryId}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "parentCategoryId": "uuid",
       "isActive": "boolean",
       "changeReason": "string"
     }
     ```
   - **Response Schema**: Same as create response

3. Implement API endpoint for retrieving asset category details:
   - **Endpoint**: `GET /api/master/asset-categories/{categoryId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing asset categories:
   - **Endpoint**: `GET /api/master/asset-categories`
   - **Query Parameters**:
     - `companyId`: Filter by company (required)
     - `search`: Search term for name
     - `parentCategoryId`: Filter by parent category (null for top-level categories)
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
           "categoryId": "uuid",
           "company": {
             "companyId": "uuid",
             "name": "string"
           },
           "name": "string",
           "description": "string",
           "parentCategory": {
             "categoryId": "uuid",
             "name": "string"
           },
           "isActive": "boolean",
           "childCount": "integer",
           "assetCount": "integer"
         }
       ]
     }
     ```

5. Implement API endpoint for retrieving asset category hierarchy:
   - **Endpoint**: `GET /api/master/asset-categories/hierarchy`
   - **Query Parameters**:
     - `companyId`: Company ID to get hierarchy for (required)
     - `rootCategoryId`: Optional root category ID to start hierarchy from
     - `includeInactive`: Whether to include inactive categories
   - **Response Schema**:
     ```json
     {
       "categoryId": "uuid",
       "name": "string",
       "description": "string",
       "isActive": "boolean",
       "children": [
         {
           // Recursive structure with same fields
         }
       ]
     }
     ```

6. Implement API endpoint for retrieving asset category change history:
   - **Endpoint**: `GET /api/master/asset-categories/{categoryId}/history`
   - **Response Schema**:
     ```json
     {
       "categoryId": "uuid",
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

1. Implement asset category creation service:
   ```python
   def create_asset_category(category_data, current_user):
       # Validate required fields
       required_fields = ['companyId', 'name']
       for field in required_fields:
           if not category_data.get(field):
               raise ValidationError(f"{field} is required")
       
       # Validate company exists
       company_id = category_data['companyId']
       company = db.get('Company', {'companyId': company_id})
       if not company:
           raise ValidationError("Company not found")
       
       # Check for duplicate name within company
       name = category_data['name']
       if db.exists('AssetCategory', {'companyId': company_id, 'name__iexact': name}):
           raise ValidationError(f"Asset category with name '{name}' already exists in this company")
       
       # Validate parent category if provided
       parent_category_id = category_data.get('parentCategoryId')
       if parent_category_id:
           parent_category = db.get('AssetCategory', {'categoryId': parent_category_id})
           if not parent_category:
               raise ValidationError("Parent category not found")
           
           # Parent category must be in the same company
           if parent_category['companyId'] != company_id:
               raise ValidationError("Parent category must be in the same company")
           
           # Check for circular reference
           if is_circular_reference(None, parent_category_id, []):
               raise ValidationError("Circular reference detected in category hierarchy")
       
       # Generate unique ID
       category_id = generate_uuid()
       
       # Set audit fields
       category_data['categoryId'] = category_id
       category_data['createdBy'] = current_user.id
       category_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('AssetCategory', category_data)
       
       # Return complete category record
       return get_asset_category_by_id(category_id)
   ```

2. Implement asset category update service with history tracking:
   ```python
   def update_asset_category(category_id, update_data, current_user, change_reason=None):
       # Retrieve current category data
       current_category = get_asset_category_by_id(category_id)
       if not current_category:
           raise NotFoundError("Asset category not found")
       
       company_id = current_category['companyId']
       
       # Check for duplicate name within company if name is being changed
       if 'name' in update_data and update_data['name'] != current_category['name']:
           name = update_data['name']
           if db.exists('AssetCategory', {
               'companyId': company_id, 
               'name__iexact': name, 
               'categoryId__ne': category_id
           }):
               raise ValidationError(f"Asset category with name '{name}' already exists in this company")
       
       # Validate parent category if being changed
       if 'parentCategoryId' in update_data and update_data['parentCategoryId'] != current_category.get('parentCategoryId'):
           parent_category_id = update_data['parentCategoryId']
           
           # Cannot set self as parent
           if parent_category_id == category_id:
               raise ValidationError("Category cannot be its own parent")
           
           if parent_category_id:
               parent_category = db.get('AssetCategory', {'categoryId': parent_category_id})
               if not parent_category:
                   raise ValidationError("Parent category not found")
               
               # Parent category must be in the same company
               if parent_category['companyId'] != company_id:
                   raise ValidationError("Parent category must be in the same company")
               
               # Check for circular reference
               if is_circular_reference(category_id, parent_category_id, []):
                   raise ValidationError("Circular reference detected in category hierarchy")
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           if field in current_category and current_category[field] != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'categoryId': category_id,
                   'fieldName': field,
                   'oldValue': current_category[field],
                   'newValue': new_value,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update category record
           db.update('AssetCategory', {'categoryId': category_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('AssetCategoryChangeHistory', change)
       
       # Return updated category
       return get_asset_category_by_id(category_id)
   ```

3. Implement function to check for circular references in category hierarchy:
   ```python
   def is_circular_reference(category_id, parent_id, visited):
       # If we're checking a new parent for an existing category
       if category_id:
           # If the proposed parent is the category itself, it's circular
           if category_id == parent_id:
               return True
           
           # Get all child categories of the category being updated
           children = db.query('AssetCategory', {'parentCategoryId': category_id})
           child_ids = [child['categoryId'] for child in children]
           
           # If the proposed parent is already a child, it's circular
           if parent_id in child_ids:
               return True
           
           # Check recursively for all children
           for child_id in child_ids:
               if child_id in visited:
                   continue
               visited.append(child_id)
               if is_circular_reference(child_id, parent_id, visited):
                   return True
       
       # If we're checking a new category or no circular reference found
       return False
   ```

4. Implement asset category hierarchy retrieval service:
   ```python
   def get_asset_category_hierarchy(company_id, root_category_id=None, include_inactive=False):
       # Validate company exists
       company = db.get('Company', {'companyId': company_id})
       if not company:
           raise NotFoundError("Company not found")
       
       # Build query filters
       filters = {'companyId': company_id}
       
       if not include_inactive:
           filters['isActive'] = True
       
       if root_category_id:
           # Start from specific category
           root_category = db.get('AssetCategory', {'categoryId': root_category_id, 'companyId': company_id})
           if not root_category:
               raise NotFoundError("Root category not found")
           return build_category_tree(root_category_id, filters)
       else:
           # Start from top-level categories
           top_categories = db.query('AssetCategory', {**filters, 'parentCategoryId': None})
           return [build_category_tree(category['categoryId'], filters) for category in top_categories]
   
   def build_category_tree(category_id, filters):
       category = get_asset_category_by_id(category_id)
       
       # Get children
       child_filters = {**filters, 'parentCategoryId': category_id}
       children = db.query('AssetCategory', child_filters)
       
       # Build tree recursively
       category['children'] = [build_category_tree(child['categoryId'], filters) for child in children]
       
       return category
   ```

## Frontend Tasks

### UI Components

1. Create Asset Category List component:
   - Implement search and filter functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view details, and activate/deactivate
   - Include "Add Category" button
   - Add filter by company and parent category

2. Create Asset Category Form component:
   - Implement form with all category fields
   - Add validation for required fields
   - Include company dropdown selector
   - Include parent category dropdown selector (filtered by selected company)
   - Add form submission and cancel buttons
   - Add change reason field for updates

3. Create Asset Category Detail component:
   - Display all category information
   - Show child categories in a sub-grid
   - Show assets in this category in a sub-grid
   - Include tabs for details, child categories, assets, and history
   - Add edit button and activate/deactivate toggle

4. Create Asset Category Hierarchy component:
   - Implement tree view of category hierarchy for a company
   - Allow expanding/collapsing of branches
   - Highlight the selected category
   - Include options to filter by active status
   - Add context menu for quick actions

5. Create Asset Category History component:
   - Display timeline of changes
   - Show before/after values for each change
   - Include user who made the change and reason

### API Integration

1. Implement service for creating asset categories:
   ```typescript
   async function createAssetCategory(categoryData) {
     try {
       const response = await api.post('/api/master/asset-categories', categoryData);
       return response.data;
     } catch (error) {
       console.error('Error creating asset category:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating asset categories:
   ```typescript
   async function updateAssetCategory(categoryId, categoryData) {
     try {
       const response = await api.put(`/api/master/asset-categories/${categoryId}`, categoryData);
       return response.data;
     } catch (error) {
       console.error('Error updating asset category:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching asset category details:
   ```typescript
   async function getAssetCategory(categoryId) {
     try {
       const response = await api.get(`/api/master/asset-categories/${categoryId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching asset category:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing asset categories:
   ```typescript
   async function listAssetCategories(params = {}) {
     try {
       const response = await api.get('/api/master/asset-categories', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing asset categories:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching asset category hierarchy:
   ```typescript
   async function getAssetCategoryHierarchy(companyId, rootCategoryId = null, includeInactive = false) {
     try {
       const params = {
         companyId,
         rootCategoryId,
         includeInactive
       };
       const response = await api.get('/api/master/asset-categories/hierarchy', { params });
       return response.data;
     } catch (error) {
       console.error('Error fetching asset category hierarchy:', error);
       throw error;
     }
   }
   ```

6. Implement service for fetching asset category history:
   ```typescript
   async function getAssetCategoryHistory(categoryId) {
     try {
       const response = await api.get(`/api/master/asset-categories/${categoryId}/history`);
       return response.data;
     } catch (error) {
       console.error('Error fetching asset category history:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement asset category listing flow:
   ```typescript
   async function loadAssetCategories(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listAssetCategories({
         companyId: selectedCompanyId, // Required
         search: searchTerm,
         parentCategoryId: parentCategoryFilter,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setCategories(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load asset categories', error.message);
     }
   }
   
   function handleCompanyChange(companyId) {
     setSelectedCompanyId(companyId);
     setParentCategoryFilter(null); // Reset parent filter when company changes
     setCurrentPage(1); // Reset to first page
     loadAssetCategories({ companyId, page: 1 });
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadAssetCategories({ search: value, page: 1 });
   }
   
   function handleParentFilterChange(value) {
     setParentCategoryFilter(value);
     setCurrentPage(1); // Reset to first page
     loadAssetCategories({ parentCategoryId: value, page: 1 });
   }
   ```

2. Implement asset category creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createAssetCategory(formData);
       setSubmitting(false);
       showSuccessNotification('Asset category created successfully');
       navigateToAssetCategoryList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create asset category', error.message);
     }
   }
   
   // Load parent category options based on selected company
   async function loadParentCategoryOptions(companyId) {
     try {
       setLoadingParents(true);
       const result = await listAssetCategories({
         companyId,
         isActive: true,
         pageSize: 100 // Get a large number of categories
       });
       setParentOptions(result.results.map(cat => ({
         value: cat.categoryId,
         label: cat.name
       })));
       setLoadingParents(false);
     } catch (error) {
       setLoadingParents(false);
       showErrorNotification('Failed to load parent categories', error.message);
     }
   }
   ```

3. Implement asset category update flow:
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
       
       await updateAssetCategory(categoryId, formData);
       setSubmitting(false);
       showSuccessNotification('Asset category updated successfully');
       navigateToAssetCategoryDetail(categoryId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update asset category', error.message);
     }
   }
   ```

4. Implement asset category hierarchy navigation flow:
   ```typescript
   async function loadAssetCategoryHierarchy(companyId, rootId = null) {
     try {
       setLoading(true);
       const hierarchy = await getAssetCategoryHierarchy(companyId, rootId, includeInactive);
       setHierarchyData(hierarchy);
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load asset category hierarchy', error.message);
     }
   }
   
   function handleNodeSelect(categoryId) {
     setSelectedCategoryId(categoryId);
     loadAssetCategoryDetails(categoryId);
   }
   
   function handleNodeExpand(categoryId) {
     setExpandedNodes(prev => [...prev, categoryId]);
   }
   
   function handleNodeCollapse(categoryId) {
     setExpandedNodes(prev => prev.filter(id => id !== categoryId));
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- Database must support case-insensitive uniqueness constraints
- Database must support transactions for atomic updates and history tracking
- Company master data must be available for category-company association

### Cross-team Dependencies
- UI/UX team must provide design mockups for the asset category management interfaces
- Integration team must ensure that asset category data is properly synchronized with any integrated systems
- Asset management functionality depends on asset category implementation for asset classification