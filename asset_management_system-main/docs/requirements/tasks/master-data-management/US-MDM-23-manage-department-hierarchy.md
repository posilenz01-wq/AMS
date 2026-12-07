# US-MDM-23: Manage Department Hierarchy - Task Breakdown

## User Story
**As a** System Administrator,  
**I want to** create and maintain a hierarchical department structure for each company,  
**So that** I can organize and track assets by department within the Asset Management System.

## Acceptance Criteria
- User can create new department records with all relevant details (company, code, name, contact person, description, parent department)
- User can establish parent-child relationships between departments
- User can view the department hierarchy in a tree view for each company
- User can update department information
- System prevents creation of duplicate departments within the same company
- System maintains the integrity of the department hierarchy
- The pair (Company-Department) is unique, and the department name by itself is not unique
- There is no limit on the levels of the department hierarchy

## Backend Tasks

### Database Changes
1. Create the `Department` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Department (
     departmentId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     code VARCHAR(3) NOT NULL,
     name VARCHAR(100) NOT NULL,
     contactPersonId UUID REFERENCES User(userId),
     description TEXT,
     parentDepartmentId UUID REFERENCES Department(departmentId),
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create indexes for efficient searching and uniqueness constraints:
   ```sql
   CREATE UNIQUE INDEX idx_department_company_code ON Department(companyId, code);
   CREATE UNIQUE INDEX idx_department_company_name ON Department(companyId, LOWER(name));
   CREATE INDEX idx_department_company ON Department(companyId);
   CREATE INDEX idx_department_parent ON Department(parentDepartmentId);
   CREATE INDEX idx_department_contact ON Department(contactPersonId);
   CREATE INDEX idx_department_active ON Department(isActive);
   CREATE INDEX idx_department_name_trgm ON Department USING gin (name gin_trgm_ops);
   ```

3. Create a `DepartmentChangeHistory` table to track changes:
   ```sql
   CREATE TABLE IF NOT EXISTS DepartmentChangeHistory (
     historyId UUID PRIMARY KEY,
     departmentId UUID REFERENCES Department(departmentId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
     changeReason TEXT
   );
   
   CREATE INDEX idx_department_history ON DepartmentChangeHistory(departmentId);
   ```

### API Endpoints

1. Implement API endpoint for creating departments:
   - **Endpoint**: `POST /api/master/departments`
   - **Request Schema**:
     ```json
     {
       "companyId": "uuid",
       "code": "string",
       "name": "string",
       "contactPersonId": "uuid",
       "description": "string",
       "parentDepartmentId": "uuid",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "departmentId": "uuid",
       "company": {
         "companyId": "uuid",
         "name": "string"
       },
       "code": "string",
       "name": "string",
       "contactPerson": {
         "userId": "uuid",
         "name": "string",
         "email": "string"
       },
       "description": "string",
       "parentDepartment": {
         "departmentId": "uuid",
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

2. Implement API endpoint for updating departments:
   - **Endpoint**: `PUT /api/master/departments/{departmentId}`
   - **Request Schema**:
     ```json
     {
       "code": "string",
       "name": "string",
       "contactPersonId": "uuid",
       "description": "string",
       "parentDepartmentId": "uuid",
       "isActive": "boolean",
       "changeReason": "string"
     }
     ```
   - **Response Schema**: Same as create response

3. Implement API endpoint for retrieving department details:
   - **Endpoint**: `GET /api/master/departments/{departmentId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing departments:
   - **Endpoint**: `GET /api/master/departments`
   - **Query Parameters**:
     - `companyId`: Filter by company (required)
     - `search`: Search term for code or name
     - `parentDepartmentId`: Filter by parent department (null for top-level departments)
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
           "departmentId": "uuid",
           "company": {
             "companyId": "uuid",
             "name": "string"
           },
           "code": "string",
           "name": "string",
           "contactPerson": {
             "userId": "uuid",
             "name": "string"
           },
           "description": "string",
           "parentDepartment": {
             "departmentId": "uuid",
             "name": "string"
           },
           "isActive": "boolean",
           "childCount": "integer"
         }
       ]
     }
     ```

5. Implement API endpoint for retrieving department hierarchy:
   - **Endpoint**: `GET /api/master/departments/hierarchy`
   - **Query Parameters**:
     - `companyId`: Company ID to get hierarchy for (required)
     - `rootDepartmentId`: Optional root department ID to start hierarchy from
     - `includeInactive`: Whether to include inactive departments
   - **Response Schema**:
     ```json
     {
       "departmentId": "uuid",
       "code": "string",
       "name": "string",
       "contactPerson": {
         "userId": "uuid",
         "name": "string"
       },
       "description": "string",
       "isActive": "boolean",
       "children": [
         {
           // Recursive structure with same fields
         }
       ]
     }
     ```

6. Implement API endpoint for retrieving department change history:
   - **Endpoint**: `GET /api/master/departments/{departmentId}/history`
   - **Response Schema**:
     ```json
     {
       "departmentId": "uuid",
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

1. Implement department creation service:
   ```python
   def create_department(department_data, current_user):
       # Validate required fields
       required_fields = ['companyId', 'code', 'name']
       for field in required_fields:
           if not department_data.get(field):
               raise ValidationError(f"{field} is required")
       
       # Validate company exists
       company_id = department_data['companyId']
       company = db.get('Company', {'companyId': company_id})
       if not company:
           raise ValidationError("Company not found")
       
       # Validate code format (3 characters)
       code = department_data['code']
       if len(code) != 3:
           raise ValidationError("Department code must be exactly 3 characters")
       
       # Check for duplicate code within company
       if db.exists('Department', {'companyId': company_id, 'code': code}):
           raise ValidationError(f"Department with code '{code}' already exists in this company")
       
       # Check for duplicate name within company
       name = department_data['name']
       if db.exists('Department', {'companyId': company_id, 'name__iexact': name}):
           raise ValidationError(f"Department with name '{name}' already exists in this company")
       
       # Validate parent department if provided
       parent_department_id = department_data.get('parentDepartmentId')
       if parent_department_id:
           parent_department = db.get('Department', {'departmentId': parent_department_id})
           if not parent_department:
               raise ValidationError("Parent department not found")
           
           # Parent department must be in the same company
           if parent_department['companyId'] != company_id:
               raise ValidationError("Parent department must be in the same company")
           
           # Check for circular reference
           if is_circular_reference(None, parent_department_id, []):
               raise ValidationError("Circular reference detected in department hierarchy")
       
       # Validate contact person if provided
       contact_person_id = department_data.get('contactPersonId')
       if contact_person_id:
           contact_person = db.get('User', {'userId': contact_person_id})
           if not contact_person:
               raise ValidationError("Contact person not found")
       
       # Generate unique ID
       department_id = generate_uuid()
       
       # Set audit fields
       department_data['departmentId'] = department_id
       department_data['createdBy'] = current_user.id
       department_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('Department', department_data)
       
       # Return complete department record
       return get_department_by_id(department_id)
   ```

2. Implement department update service with history tracking:
   ```python
   def update_department(department_id, update_data, current_user, change_reason=None):
       # Retrieve current department data
       current_department = get_department_by_id(department_id)
       if not current_department:
           raise NotFoundError("Department not found")
       
       company_id = current_department['companyId']
       
       # Validate code format if being changed
       if 'code' in update_data:
           code = update_data['code']
           if len(code) != 3:
               raise ValidationError("Department code must be exactly 3 characters")
           
           # Check for duplicate code within company
           if code != current_department['code'] and db.exists('Department', {
               'companyId': company_id, 
               'code': code, 
               'departmentId__ne': department_id
           }):
               raise ValidationError(f"Department with code '{code}' already exists in this company")
       
       # Check for duplicate name within company if name is being changed
       if 'name' in update_data and update_data['name'] != current_department['name']:
           name = update_data['name']
           if db.exists('Department', {
               'companyId': company_id, 
               'name__iexact': name, 
               'departmentId__ne': department_id
           }):
               raise ValidationError(f"Department with name '{name}' already exists in this company")
       
       # Validate parent department if being changed
       if 'parentDepartmentId' in update_data and update_data['parentDepartmentId'] != current_department.get('parentDepartmentId'):
           parent_department_id = update_data['parentDepartmentId']
           
           # Cannot set self as parent
           if parent_department_id == department_id:
               raise ValidationError("Department cannot be its own parent")
           
           if parent_department_id:
               parent_department = db.get('Department', {'departmentId': parent_department_id})
               if not parent_department:
                   raise ValidationError("Parent department not found")
               
               # Parent department must be in the same company
               if parent_department['companyId'] != company_id:
                   raise ValidationError("Parent department must be in the same company")
               
               # Check for circular reference
               if is_circular_reference(department_id, parent_department_id, []):
                   raise ValidationError("Circular reference detected in department hierarchy")
       
       # Validate contact person if being changed
       if 'contactPersonId' in update_data and update_data['contactPersonId'] != current_department.get('contactPersonId'):
           contact_person_id = update_data['contactPersonId']
           if contact_person_id:
               contact_person = db.get('User', {'userId': contact_person_id})
               if not contact_person:
                   raise ValidationError("Contact person not found")
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           if field in current_department and current_department[field] != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'departmentId': department_id,
                   'fieldName': field,
                   'oldValue': current_department[field],
                   'newValue': new_value,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update department record
           db.update('Department', {'departmentId': department_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('DepartmentChangeHistory', change)
       
       # Return updated department
       return get_department_by_id(department_id)
   ```

3. Implement function to check for circular references in department hierarchy:
   ```python
   def is_circular_reference(department_id, parent_id, visited):
       # If we're checking a new parent for an existing department
       if department_id:
           # If the proposed parent is the department itself, it's circular
           if department_id == parent_id:
               return True
           
           # Get all child departments of the department being updated
           children = db.query('Department', {'parentDepartmentId': department_id})
           child_ids = [child['departmentId'] for child in children]
           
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
       
       # If we're checking a new department or no circular reference found
       return False
   ```

4. Implement department hierarchy retrieval service:
   ```python
   def get_department_hierarchy(company_id, root_department_id=None, include_inactive=False):
       # Validate company exists
       company = db.get('Company', {'companyId': company_id})
       if not company:
           raise NotFoundError("Company not found")
       
       # Build query filters
       filters = {'companyId': company_id}
       
       if not include_inactive:
           filters['isActive'] = True
       
       if root_department_id:
           # Start from specific department
           root_department = db.get('Department', {'departmentId': root_department_id, 'companyId': company_id})
           if not root_department:
               raise NotFoundError("Root department not found")
           return build_department_tree(root_department_id, filters)
       else:
           # Start from top-level departments
           top_departments = db.query('Department', {**filters, 'parentDepartmentId': None})
           return [build_department_tree(department['departmentId'], filters) for department in top_departments]
   
   def build_department_tree(department_id, filters):
       department = get_department_by_id(department_id)
       
       # Get children
       child_filters = {**filters, 'parentDepartmentId': department_id}
       children = db.query('Department', child_filters)
       
       # Build tree recursively
       department['children'] = [build_department_tree(child['departmentId'], filters) for child in children]
       
       return department
   ```

## Frontend Tasks

### UI Components

1. Create Department List component:
   - Implement search and filter functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view details, and activate/deactivate
   - Include "Add Department" button
   - Add filter by company and parent department

2. Create Department Form component:
   - Implement form with all department fields
   - Add validation for required fields and code format
   - Include company dropdown selector
   - Include parent department dropdown selector (filtered by selected company)
   - Include contact person dropdown selector
   - Add form submission and cancel buttons
   - Add change reason field for updates

3. Create Department Detail component:
   - Display all department information
   - Show child departments in a sub-grid
   - Include tabs for details, child departments, and history
   - Add edit button and activate/deactivate toggle

4. Create Department Hierarchy component:
   - Implement tree view of department hierarchy for a company
   - Allow expanding/collapsing of branches
   - Highlight the selected department
   - Include options to filter by active status
   - Add context menu for quick actions

5. Create Department History component:
   - Display timeline of changes
   - Show before/after values for each change
   - Include user who made the change and reason

### API Integration

1. Implement service for creating departments:
   ```typescript
   async function createDepartment(departmentData) {
     try {
       const response = await api.post('/api/master/departments', departmentData);
       return response.data;
     } catch (error) {
       console.error('Error creating department:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating departments:
   ```typescript
   async function updateDepartment(departmentId, departmentData) {
     try {
       const response = await api.put(`/api/master/departments/${departmentId}`, departmentData);
       return response.data;
     } catch (error) {
       console.error('Error updating department:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching department details:
   ```typescript
   async function getDepartment(departmentId) {
     try {
       const response = await api.get(`/api/master/departments/${departmentId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching department:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing departments:
   ```typescript
   async function listDepartments(params = {}) {
     try {
       const response = await api.get('/api/master/departments', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing departments:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching department hierarchy:
   ```typescript
   async function getDepartmentHierarchy(companyId, rootDepartmentId = null, includeInactive = false) {
     try {
       const params = {
         companyId,
         rootDepartmentId,
         includeInactive
       };
       const response = await api.get('/api/master/departments/hierarchy', { params });
       return response.data;
     } catch (error) {
       console.error('Error fetching department hierarchy:', error);
       throw error;
     }
   }
   ```

6. Implement service for fetching department history:
   ```typescript
   async function getDepartmentHistory(departmentId) {
     try {
       const response = await api.get(`/api/master/departments/${departmentId}/history`);
       return response.data;
     } catch (error) {
       console.error('Error fetching department history:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement department listing flow:
   ```typescript
   async function loadDepartments(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listDepartments({
         companyId: selectedCompanyId, // Required
         search: searchTerm,
         parentDepartmentId: parentDepartmentFilter,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setDepartments(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load departments', error.message);
     }
   }
   
   function handleCompanyChange(companyId) {
     setSelectedCompanyId(companyId);
     setParentDepartmentFilter(null); // Reset parent filter when company changes
     setCurrentPage(1); // Reset to first page
     loadDepartments({ companyId, page: 1 });
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadDepartments({ search: value, page: 1 });
   }
   
   function handleParentFilterChange(value) {
     setParentDepartmentFilter(value);
     setCurrentPage(1); // Reset to first page
     loadDepartments({ parentDepartmentId: value, page: 1 });
   }
   ```

2. Implement department creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createDepartment(formData);
       setSubmitting(false);
       showSuccessNotification('Department created successfully');
       navigateToDepartmentList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create department', error.message);
     }
   }
   
   // Load parent department options based on selected company
   async function loadParentDepartmentOptions(companyId) {
     try {
       setLoadingParents(true);
       const result = await listDepartments({
         companyId,
         isActive: true,
         pageSize: 100 // Get a large number of departments
       });
       setParentOptions(result.results.map(dept => ({
         value: dept.departmentId,
         label: dept.name
       })));
       setLoadingParents(false);
     } catch (error) {
       setLoadingParents(false);
       showErrorNotification('Failed to load parent departments', error.message);
     }
   }
   ```

3. Implement department update flow:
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
       
       await updateDepartment(departmentId, formData);
       setSubmitting(false);
       showSuccessNotification('Department updated successfully');
       navigateToDepartmentDetail(departmentId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update department', error.message);
     }
   }
   ```

4. Implement department hierarchy navigation flow:
   ```typescript
   async function loadDepartmentHierarchy(companyId, rootId = null) {
     try {
       setLoading(true);
       const hierarchy = await getDepartmentHierarchy(companyId, rootId, includeInactive);
       setHierarchyData(hierarchy);
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load department hierarchy', error.message);
     }
   }
   
   function handleNodeSelect(departmentId) {
     setSelectedDepartmentId(departmentId);
     loadDepartmentDetails(departmentId);
   }
   
   function handleNodeExpand(departmentId) {
     setExpandedNodes(prev => [...prev, departmentId]);
   }
   
   function handleNodeCollapse(departmentId) {
     setExpandedNodes(prev => prev.filter(id => id !== departmentId));
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- Database must support case-insensitive uniqueness constraints
- Database must support transactions for atomic updates and history tracking
- Company master data must be available for department-company association
- User master data must be available for contact person association

### Cross-team Dependencies
- UI/UX team must provide design mockups for the department management interfaces
- Integration team must ensure that department data is properly synchronized with any integrated systems
- Asset management functionality depends on department implementation for asset assignment to departments