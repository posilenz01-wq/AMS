# US-MDM-21: Manage Company Hierarchy - Task Breakdown

## User Story
**As a** System Administrator,  
**I want to** create and maintain a hierarchical company structure,  
**So that** I can organize and manage multiple companies and their relationships within the Asset Management System.

## Acceptance Criteria
- User can create new company records with all relevant details (name, description, industry, parent company)
- User can establish parent-child relationships between companies
- User can view the company hierarchy in a tree view
- User can update company information
- System prevents creation of duplicate companies
- System maintains the integrity of the company hierarchy
- There is no limit on the levels of the company hierarchy

## Backend Tasks

### Database Changes
1. Create the `Company` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Company (
     companyId UUID PRIMARY KEY,
     name VARCHAR(100) NOT NULL,
     description TEXT,
     industryId UUID REFERENCES Industry(industryId),
     parentCompanyId UUID REFERENCES Company(companyId),
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create indexes for efficient searching and uniqueness constraints:
   ```sql
   CREATE UNIQUE INDEX idx_company_name ON Company(LOWER(name));
   CREATE INDEX idx_company_industry ON Company(industryId);
   CREATE INDEX idx_company_parent ON Company(parentCompanyId);
   CREATE INDEX idx_company_active ON Company(isActive);
   CREATE INDEX idx_company_name_trgm ON Company USING gin (name gin_trgm_ops);
   ```

3. Create a `CompanyChangeHistory` table to track changes:
   ```sql
   CREATE TABLE IF NOT EXISTS CompanyChangeHistory (
     historyId UUID PRIMARY KEY,
     companyId UUID REFERENCES Company(companyId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
     changeReason TEXT
   );
   
   CREATE INDEX idx_company_history ON CompanyChangeHistory(companyId);
   ```

### API Endpoints

1. Implement API endpoint for creating companies:
   - **Endpoint**: `POST /api/master/companies`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "industryId": "uuid",
       "parentCompanyId": "uuid",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "companyId": "uuid",
       "name": "string",
       "description": "string",
       "industry": {
         "industryId": "uuid",
         "name": "string"
       },
       "parentCompany": {
         "companyId": "uuid",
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

2. Implement API endpoint for updating companies:
   - **Endpoint**: `PUT /api/master/companies/{companyId}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "industryId": "uuid",
       "parentCompanyId": "uuid",
       "isActive": "boolean",
       "changeReason": "string"
     }
     ```
   - **Response Schema**: Same as create response

3. Implement API endpoint for retrieving company details:
   - **Endpoint**: `GET /api/master/companies/{companyId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing companies:
   - **Endpoint**: `GET /api/master/companies`
   - **Query Parameters**:
     - `search`: Search term for name
     - `industryId`: Filter by industry
     - `parentCompanyId`: Filter by parent company (null for top-level companies)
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
           "companyId": "uuid",
           "name": "string",
           "description": "string",
           "industry": {
             "industryId": "uuid",
             "name": "string"
           },
           "parentCompany": {
             "companyId": "uuid",
             "name": "string"
           },
           "isActive": "boolean",
           "childCount": "integer"
         }
       ]
     }
     ```

5. Implement API endpoint for retrieving company hierarchy:
   - **Endpoint**: `GET /api/master/companies/hierarchy`
   - **Query Parameters**:
     - `rootCompanyId`: Optional root company ID to start hierarchy from
     - `includeInactive`: Whether to include inactive companies
   - **Response Schema**:
     ```json
     {
       "companyId": "uuid",
       "name": "string",
       "description": "string",
       "industry": {
         "industryId": "uuid",
         "name": "string"
       },
       "isActive": "boolean",
       "children": [
         {
           // Recursive structure with same fields
         }
       ]
     }
     ```

6. Implement API endpoint for retrieving company change history:
   - **Endpoint**: `GET /api/master/companies/{companyId}/history`
   - **Response Schema**:
     ```json
     {
       "companyId": "uuid",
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

1. Implement company creation service:
   ```python
   def create_company(company_data, current_user):
       # Validate required fields
       if not company_data.get('name'):
           raise ValidationError("Company name is required")
       
       # Check for duplicate name
       name = company_data['name']
       if db.exists('Company', {'name__iexact': name}):
           raise ValidationError(f"Company with name '{name}' already exists")
       
       # Validate parent company if provided
       parent_company_id = company_data.get('parentCompanyId')
       if parent_company_id:
           parent_company = db.get('Company', {'companyId': parent_company_id})
           if not parent_company:
               raise ValidationError("Parent company not found")
           
           # Check for circular reference
           if is_circular_reference(None, parent_company_id, []):
               raise ValidationError("Circular reference detected in company hierarchy")
       
       # Validate industry if provided
       industry_id = company_data.get('industryId')
       if industry_id:
           industry = db.get('Industry', {'industryId': industry_id})
           if not industry:
               raise ValidationError("Industry not found")
       
       # Generate unique ID
       company_id = generate_uuid()
       
       # Set audit fields
       company_data['companyId'] = company_id
       company_data['createdBy'] = current_user.id
       company_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('Company', company_data)
       
       # Return complete company record
       return get_company_by_id(company_id)
   ```

2. Implement company update service with history tracking:
   ```python
   def update_company(company_id, update_data, current_user, change_reason=None):
       # Retrieve current company data
       current_company = get_company_by_id(company_id)
       if not current_company:
           raise NotFoundError("Company not found")
       
       # Check for duplicate name if name is being changed
       if 'name' in update_data and update_data['name'] != current_company['name']:
           name = update_data['name']
           if db.exists('Company', {'name__iexact': name, 'companyId__ne': company_id}):
               raise ValidationError(f"Company with name '{name}' already exists")
       
       # Validate parent company if being changed
       if 'parentCompanyId' in update_data and update_data['parentCompanyId'] != current_company.get('parentCompanyId'):
           parent_company_id = update_data['parentCompanyId']
           
           # Cannot set self as parent
           if parent_company_id == company_id:
               raise ValidationError("Company cannot be its own parent")
           
           if parent_company_id:
               parent_company = db.get('Company', {'companyId': parent_company_id})
               if not parent_company:
                   raise ValidationError("Parent company not found")
               
               # Check for circular reference
               if is_circular_reference(company_id, parent_company_id, []):
                   raise ValidationError("Circular reference detected in company hierarchy")
       
       # Validate industry if being changed
       if 'industryId' in update_data and update_data['industryId'] != current_company.get('industryId'):
           industry_id = update_data['industryId']
           if industry_id:
               industry = db.get('Industry', {'industryId': industry_id})
               if not industry:
                   raise ValidationError("Industry not found")
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           if field in current_company and current_company[field] != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'companyId': company_id,
                   'fieldName': field,
                   'oldValue': current_company[field],
                   'newValue': new_value,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update company record
           db.update('Company', {'companyId': company_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('CompanyChangeHistory', change)
       
       # Return updated company
       return get_company_by_id(company_id)
   ```

3. Implement function to check for circular references in company hierarchy:
   ```python
   def is_circular_reference(company_id, parent_id, visited):
       # If we're checking a new parent for an existing company
       if company_id:
           # If the proposed parent is the company itself, it's circular
           if company_id == parent_id:
               return True
           
           # Get all child companies of the company being updated
           children = db.query('Company', {'parentCompanyId': company_id})
           child_ids = [child['companyId'] for child in children]
           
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
       
       # If we're checking a new company or no circular reference found
       return False
   ```

4. Implement company hierarchy retrieval service:
   ```python
   def get_company_hierarchy(root_company_id=None, include_inactive=False):
       # Build query filters
       filters = {}
       
       if not include_inactive:
           filters['isActive'] = True
       
       if root_company_id:
           # Start from specific company
           root_company = db.get('Company', {'companyId': root_company_id})
           if not root_company:
               raise NotFoundError("Root company not found")
           return build_company_tree(root_company_id, filters)
       else:
           # Start from top-level companies
           top_companies = db.query('Company', {**filters, 'parentCompanyId': None})
           return [build_company_tree(company['companyId'], filters) for company in top_companies]
   
   def build_company_tree(company_id, filters):
       company = get_company_by_id(company_id)
       
       # Get children
       child_filters = {**filters, 'parentCompanyId': company_id}
       children = db.query('Company', child_filters)
       
       # Build tree recursively
       company['children'] = [build_company_tree(child['companyId'], filters) for child in children]
       
       return company
   ```

## Frontend Tasks

### UI Components

1. Create Company List component:
   - Implement search and filter functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view details, and activate/deactivate
   - Include "Add Company" button
   - Add filter by industry and parent company

2. Create Company Form component:
   - Implement form with all company fields
   - Add validation for required fields
   - Include industry dropdown selector
   - Include parent company dropdown selector
   - Add form submission and cancel buttons
   - Add change reason field for updates

3. Create Company Detail component:
   - Display all company information
   - Show child companies in a sub-grid
   - Include tabs for details, child companies, and history
   - Add edit button and activate/deactivate toggle

4. Create Company Hierarchy component:
   - Implement tree view of company hierarchy
   - Allow expanding/collapsing of branches
   - Highlight the selected company
   - Include options to filter by active status
   - Add context menu for quick actions

5. Create Company History component:
   - Display timeline of changes
   - Show before/after values for each change
   - Include user who made the change and reason

### API Integration

1. Implement service for creating companies:
   ```typescript
   async function createCompany(companyData) {
     try {
       const response = await api.post('/api/master/companies', companyData);
       return response.data;
     } catch (error) {
       console.error('Error creating company:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating companies:
   ```typescript
   async function updateCompany(companyId, companyData) {
     try {
       const response = await api.put(`/api/master/companies/${companyId}`, companyData);
       return response.data;
     } catch (error) {
       console.error('Error updating company:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching company details:
   ```typescript
   async function getCompany(companyId) {
     try {
       const response = await api.get(`/api/master/companies/${companyId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching company:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing companies:
   ```typescript
   async function listCompanies(params = {}) {
     try {
       const response = await api.get('/api/master/companies', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing companies:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching company hierarchy:
   ```typescript
   async function getCompanyHierarchy(rootCompanyId = null, includeInactive = false) {
     try {
       const params = {
         rootCompanyId,
         includeInactive
       };
       const response = await api.get('/api/master/companies/hierarchy', { params });
       return response.data;
     } catch (error) {
       console.error('Error fetching company hierarchy:', error);
       throw error;
     }
   }
   ```

6. Implement service for fetching company history:
   ```typescript
   async function getCompanyHistory(companyId) {
     try {
       const response = await api.get(`/api/master/companies/${companyId}/history`);
       return response.data;
     } catch (error) {
       console.error('Error fetching company history:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement company listing flow:
   ```typescript
   async function loadCompanies(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listCompanies({
         search: searchTerm,
         industryId: industryFilter,
         parentCompanyId: parentCompanyFilter,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setCompanies(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load companies', error.message);
     }
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadCompanies({ search: value, page: 1 });
   }
   
   function handleIndustryFilterChange(value) {
     setIndustryFilter(value);
     setCurrentPage(1); // Reset to first page
     loadCompanies({ industryId: value, page: 1 });
   }
   
   function handleParentCompanyFilterChange(value) {
     setParentCompanyFilter(value);
     setCurrentPage(1); // Reset to first page
     loadCompanies({ parentCompanyId: value, page: 1 });
   }
   ```

2. Implement company creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createCompany(formData);
       setSubmitting(false);
       showSuccessNotification('Company created successfully');
       navigateToCompanyList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create company', error.message);
     }
   }
   ```

3. Implement company update flow:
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
       
       await updateCompany(companyId, formData);
       setSubmitting(false);
       showSuccessNotification('Company updated successfully');
       navigateToCompanyDetail(companyId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update company', error.message);
     }
   }
   ```

4. Implement company hierarchy navigation flow:
   ```typescript
   async function loadCompanyHierarchy(rootId = null) {
     try {
       setLoading(true);
       const hierarchy = await getCompanyHierarchy(rootId, includeInactive);
       setHierarchyData(hierarchy);
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load company hierarchy', error.message);
     }
   }
   
   function handleNodeSelect(companyId) {
     setSelectedCompanyId(companyId);
     loadCompanyDetails(companyId);
   }
   
   function handleNodeExpand(companyId) {
     setExpandedNodes(prev => [...prev, companyId]);
   }
   
   function handleNodeCollapse(companyId) {
     setExpandedNodes(prev => prev.filter(id => id !== companyId));
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- Database must support case-insensitive uniqueness constraints
- Database must support transactions for atomic updates and history tracking
- Industry master data must be available for company-industry association

### Cross-team Dependencies
- UI/UX team must provide design mockups for the company management interfaces
- Integration team must ensure that company data is properly synchronized with any integrated systems
- Department management functionality depends on company implementation