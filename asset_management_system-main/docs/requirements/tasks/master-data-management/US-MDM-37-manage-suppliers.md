# US-MDM-37: Manage Suppliers - Task Breakdown

## User Story
**As a** Asset Data Administrator,  
**I want to** create and maintain supplier information,  
**So that** I can associate suppliers with assets throughout their lifecycle.

## Acceptance Criteria
- User can create new supplier records with all relevant details
- User can update existing supplier information
- User can view a list of all suppliers with search and filter capabilities
- System prevents creation of duplicate suppliers
- User can associate suppliers with asset categories, locations, and transaction types
- User can mark suppliers as active/inactive

## Backend Tasks

### Database Changes
1. Create the `Supplier` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Supplier (
     supplierId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     supplierName VARCHAR(100) NOT NULL,
     supplierEmail VARCHAR(100),
     contactPersonId UUID REFERENCES User(userId),
     cellPhone VARCHAR(20),
     landLinePhone VARCHAR(20),
     comments TEXT,
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create junction tables for supplier associations:
   ```sql
   -- For asset category associations
   CREATE TABLE IF NOT EXISTS SupplierAssetCategory (
     supplierId UUID REFERENCES Supplier(supplierId),
     categoryId UUID REFERENCES AssetCategory(categoryId),
     PRIMARY KEY (supplierId, categoryId)
   );

   -- For location associations
   CREATE TABLE IF NOT EXISTS SupplierLocation (
     supplierId UUID REFERENCES Supplier(supplierId),
     locationId UUID REFERENCES Location(locationId),
     PRIMARY KEY (supplierId, locationId)
   );

   -- For transaction type associations
   CREATE TABLE IF NOT EXISTS SupplierTransactionType (
     supplierId UUID REFERENCES Supplier(supplierId),
     transactionTypeId UUID REFERENCES TransactionType(transactionTypeId),
     PRIMARY KEY (supplierId, transactionTypeId)
   );
   ```

3. Create indexes for efficient searching:
   ```sql
   CREATE UNIQUE INDEX idx_supplier_company_name ON Supplier(companyId, LOWER(supplierName));
   CREATE INDEX idx_supplier_company ON Supplier(companyId);
   CREATE INDEX idx_supplier_contact ON Supplier(contactPersonId);
   CREATE INDEX idx_supplier_active ON Supplier(isActive);
   CREATE INDEX idx_supplier_name_trgm ON Supplier USING gin (supplierName gin_trgm_ops);
   CREATE INDEX idx_supplier_email_trgm ON Supplier USING gin (supplierEmail gin_trgm_ops);
   ```

### API Endpoints

1. Implement API endpoint for creating suppliers:
   - **Endpoint**: `POST /api/master/suppliers`
   - **Request Schema**:
     ```json
     {
       "companyId": "uuid",
       "supplierName": "string",
       "supplierEmail": "string",
       "contactPersonId": "uuid",
       "cellPhone": "string",
       "landLinePhone": "string",
       "comments": "string",
       "isActive": "boolean",
       "assetCategoryIds": ["uuid"],
       "locationIds": ["uuid"],
       "transactionTypeIds": ["uuid"]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "supplierId": "uuid",
       "company": {
         "companyId": "uuid",
         "name": "string"
       },
       "supplierName": "string",
       "supplierEmail": "string",
       "contactPerson": {
         "userId": "uuid",
         "name": "string",
         "email": "string"
       },
       "cellPhone": "string",
       "landLinePhone": "string",
       "comments": "string",
       "isActive": "boolean",
       "assetCategories": [
         {
           "categoryId": "uuid",
           "categoryName": "string"
         }
       ],
       "locations": [
         {
           "locationId": "uuid",
           "name": "string"
         }
       ],
       "transactionTypes": [
         {
           "transactionTypeId": "uuid",
           "name": "string"
         }
       ],
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for updating suppliers:
   - **Endpoint**: `PUT /api/master/suppliers/{supplierId}`
   - **Request Schema**: Same as create request
   - **Response Schema**: Same as create response

3. Implement API endpoint for retrieving supplier details:
   - **Endpoint**: `GET /api/master/suppliers/{supplierId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing suppliers:
   - **Endpoint**: `GET /api/master/suppliers`
   - **Query Parameters**:
     - `companyId`: Filter by company
     - `search`: Search term for name or email
     - `categoryId`: Filter by associated asset category
     - `locationId`: Filter by associated location
     - `transactionTypeId`: Filter by associated transaction type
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
           "supplierId": "uuid",
           "company": {
             "companyId": "uuid",
             "name": "string"
           },
           "supplierName": "string",
           "supplierEmail": "string",
           "contactPerson": {
             "userId": "uuid",
             "name": "string"
           },
           "cellPhone": "string",
           "landLinePhone": "string",
           "isActive": "boolean",
           "assetCategoryCount": "integer",
           "locationCount": "integer",
           "transactionTypeCount": "integer"
         }
       ]
     }
     ```

### Business Logic

1. Implement supplier creation service:
   ```python
   def create_supplier(supplier_data, current_user):
       # Validate required fields
       required_fields = ['companyId', 'supplierName']
       for field in required_fields:
           if not supplier_data.get(field):
               raise ValidationError(f"{field} is required")
       
       # Validate company exists
       company_id = supplier_data['companyId']
       company = db.get('Company', {'companyId': company_id})
       if not company:
           raise ValidationError("Company not found")
       
       # Check for duplicate name within company
       supplier_name = supplier_data['supplierName']
       if db.exists('Supplier', {'companyId': company_id, 'supplierName__iexact': supplier_name}):
           raise ValidationError(f"Supplier with name '{supplier_name}' already exists in this company")
       
       # Validate contact person if provided
       contact_person_id = supplier_data.get('contactPersonId')
       if contact_person_id:
           contact_person = db.get('User', {'userId': contact_person_id})
           if not contact_person:
               raise ValidationError("Contact person not found")
       
       # Extract association IDs
       asset_category_ids = supplier_data.pop('assetCategoryIds', [])
       location_ids = supplier_data.pop('locationIds', [])
       transaction_type_ids = supplier_data.pop('transactionTypeIds', [])
       
       # Validate asset categories if provided
       for category_id in asset_category_ids:
           category = db.get('AssetCategory', {'categoryId': category_id})
           if not category:
               raise ValidationError(f"Asset category with ID {category_id} not found")
           if category['companyId'] != company_id:
               raise ValidationError(f"Asset category with ID {category_id} does not belong to the selected company")
       
       # Validate locations if provided
       for location_id in location_ids:
           location = db.get('Location', {'locationId': location_id})
           if not location:
               raise ValidationError(f"Location with ID {location_id} not found")
           # Check if location belongs to the company (through site)
           site = db.get('Site', {'siteId': location['siteId']})
           if site['companyId'] != company_id:
               raise ValidationError(f"Location with ID {location_id} does not belong to the selected company")
       
       # Validate transaction types if provided
       for transaction_type_id in transaction_type_ids:
           transaction_type = db.get('TransactionType', {'transactionTypeId': transaction_type_id})
           if not transaction_type:
               raise ValidationError(f"Transaction type with ID {transaction_type_id} not found")
       
       # Generate unique ID
       supplier_id = generate_uuid()
       
       # Set audit fields
       supplier_data['supplierId'] = supplier_id
       supplier_data['createdBy'] = current_user.id
       supplier_data['updatedBy'] = current_user.id
       
       # Begin transaction
       with db.transaction():
           # Insert supplier record
           db.insert('Supplier', supplier_data)
           
           # Insert asset category associations
           for category_id in asset_category_ids:
               db.insert('SupplierAssetCategory', {
                   'supplierId': supplier_id,
                   'categoryId': category_id
               })
           
           # Insert location associations
           for location_id in location_ids:
               db.insert('SupplierLocation', {
                   'supplierId': supplier_id,
                   'locationId': location_id
               })
           
           # Insert transaction type associations
           for transaction_type_id in transaction_type_ids:
               db.insert('SupplierTransactionType', {
                   'supplierId': supplier_id,
                   'transactionTypeId': transaction_type_id
               })
       
       # Return complete supplier record
       return get_supplier_by_id(supplier_id)
   ```

2. Implement supplier update service:
   ```python
   def update_supplier(supplier_id, update_data, current_user):
       # Retrieve current supplier data
       current_supplier = get_supplier_by_id(supplier_id)
       if not current_supplier:
           raise NotFoundError("Supplier not found")
       
       company_id = current_supplier['companyId']
       
       # Check for duplicate name within company if name is being changed
       if 'supplierName' in update_data and update_data['supplierName'] != current_supplier['supplierName']:
           supplier_name = update_data['supplierName']
           if db.exists('Supplier', {
               'companyId': company_id, 
               'supplierName__iexact': supplier_name, 
               'supplierId__ne': supplier_id
           }):
               raise ValidationError(f"Supplier with name '{supplier_name}' already exists in this company")
       
       # Validate contact person if being changed
       if 'contactPersonId' in update_data and update_data['contactPersonId'] != current_supplier.get('contactPersonId'):
           contact_person_id = update_data['contactPersonId']
           if contact_person_id:
               contact_person = db.get('User', {'userId': contact_person_id})
               if not contact_person:
                   raise ValidationError("Contact person not found")
       
       # Extract association IDs
       asset_category_ids = update_data.pop('assetCategoryIds', None)
       location_ids = update_data.pop('locationIds', None)
       transaction_type_ids = update_data.pop('transactionTypeIds', None)
       
       # Validate asset categories if provided
       if asset_category_ids is not None:
           for category_id in asset_category_ids:
               category = db.get('AssetCategory', {'categoryId': category_id})
               if not category:
                   raise ValidationError(f"Asset category with ID {category_id} not found")
               if category['companyId'] != company_id:
                   raise ValidationError(f"Asset category with ID {category_id} does not belong to the selected company")
       
       # Validate locations if provided
       if location_ids is not None:
           for location_id in location_ids:
               location = db.get('Location', {'locationId': location_id})
               if not location:
                   raise ValidationError(f"Location with ID {location_id} not found")
               # Check if location belongs to the company (through site)
               site = db.get('Site', {'siteId': location['siteId']})
               if site['companyId'] != company_id:
                   raise ValidationError(f"Location with ID {location_id} does not belong to the selected company")
       
       # Validate transaction types if provided
       if transaction_type_ids is not None:
           for transaction_type_id in transaction_type_ids:
               transaction_type = db.get('TransactionType', {'transactionTypeId': transaction_type_id})
               if not transaction_type:
                   raise ValidationError(f"Transaction type with ID {transaction_type_id} not found")
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update supplier record
           db.update('Supplier', {'supplierId': supplier_id}, update_data)
           
           # Update asset category associations if provided
           if asset_category_ids is not None:
               # Delete existing associations
               db.delete('SupplierAssetCategory', {'supplierId': supplier_id})
               
               # Insert new associations
               for category_id in asset_category_ids:
                   db.insert('SupplierAssetCategory', {
                       'supplierId': supplier_id,
                       'categoryId': category_id
                   })
           
           # Update location associations if provided
           if location_ids is not None:
               # Delete existing associations
               db.delete('SupplierLocation', {'supplierId': supplier_id})
               
               # Insert new associations
               for location_id in location_ids:
                   db.insert('SupplierLocation', {
                       'supplierId': supplier_id,
                       'locationId': location_id
                   })
           
           # Update transaction type associations if provided
           if transaction_type_ids is not None:
               # Delete existing associations
               db.delete('SupplierTransactionType', {'supplierId': supplier_id})
               
               # Insert new associations
               for transaction_type_id in transaction_type_ids:
                   db.insert('SupplierTransactionType', {
                       'supplierId': supplier_id,
                       'transactionTypeId': transaction_type_id
                   })
       
       # Return updated supplier
       return get_supplier_by_id(supplier_id)
   ```

3. Implement supplier listing service:
   ```python
   def list_suppliers(company_id=None, search=None, category_id=None, location_id=None, transaction_type_id=None, is_active=None, page=1, page_size=20, sort_by='supplierName', sort_order='asc'):
       # Build query filters
       filters = {}
       
       if company_id:
           filters['companyId'] = company_id
       
       if search:
           filters['$or'] = [
               {'supplierName__ilike': f'%{search}%'},
               {'supplierEmail__ilike': f'%{search}%'}
           ]
       
       if is_active is not None:
           filters['isActive'] = is_active
       
       # Calculate pagination
       offset = (page - 1) * page_size
       
       # Execute count query
       total_count = db.count('Supplier', filters)
       total_pages = math.ceil(total_count / page_size)
       
       # Execute search query with pagination and sorting
       suppliers = db.query('Supplier', filters, 
                          limit=page_size, 
                          offset=offset,
                          order_by=f"{sort_by} {sort_order}")
       
       # Filter by category if specified
       if category_id:
           supplier_ids = db.query('SupplierAssetCategory', {'categoryId': category_id}, fields=['supplierId'])
           supplier_ids = [s['supplierId'] for s in supplier_ids]
           suppliers = [s for s in suppliers if s['supplierId'] in supplier_ids]
       
       # Filter by location if specified
       if location_id:
           supplier_ids = db.query('SupplierLocation', {'locationId': location_id}, fields=['supplierId'])
           supplier_ids = [s['supplierId'] for s in supplier_ids]
           suppliers = [s for s in suppliers if s['supplierId'] in supplier_ids]
       
       # Filter by transaction type if specified
       if transaction_type_id:
           supplier_ids = db.query('SupplierTransactionType', {'transactionTypeId': transaction_type_id}, fields=['supplierId'])
           supplier_ids = [s['supplierId'] for s in supplier_ids]
           suppliers = [s for s in suppliers if s['supplierId'] in supplier_ids]
       
       # Enrich with company data and counts
       for supplier in suppliers:
           company = db.get('Company', {'companyId': supplier['companyId']})
           supplier['company'] = {
               'companyId': company['companyId'],
               'name': company['name']
           }
           
           if supplier.get('contactPersonId'):
               contact_person = db.get('User', {'userId': supplier['contactPersonId']})
               if contact_person:
                   supplier['contactPerson'] = {
                       'userId': contact_person['userId'],
                       'name': f"{contact_person['firstName']} {contact_person['lastName']}",
                   }
           
           supplier['assetCategoryCount'] = db.count('SupplierAssetCategory', {'supplierId': supplier['supplierId']})
           supplier['locationCount'] = db.count('SupplierLocation', {'supplierId': supplier['supplierId']})
           supplier['transactionTypeCount'] = db.count('SupplierTransactionType', {'supplierId': supplier['supplierId']})
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'totalPages': total_pages,
           'results': suppliers
       }
   ```

## Frontend Tasks

### UI Components

1. Create Supplier List component:
   - Implement search and filter functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view details, and activate/deactivate
   - Include "Add Supplier" button
   - Add filters for company, asset category, location, and transaction type

2. Create Supplier Form component:
   - Implement form with all supplier fields
   - Add validation for required fields
   - Include company dropdown selector
   - Include contact person dropdown selector
   - Create multi-select components for asset categories, locations, and transaction types
   - Add form submission and cancel buttons

3. Create Supplier Detail component:
   - Display all supplier information
   - Show associated asset categories in a sub-grid
   - Show associated locations in a sub-grid
   - Show associated transaction types in a sub-grid
   - Include tabs for details and associations
   - Add edit button and activate/deactivate toggle

### API Integration

1. Implement service for creating suppliers:
   ```typescript
   async function createSupplier(supplierData) {
     try {
       const response = await api.post('/api/master/suppliers', supplierData);
       return response.data;
     } catch (error) {
       console.error('Error creating supplier:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating suppliers:
   ```typescript
   async function updateSupplier(supplierId, supplierData) {
     try {
       const response = await api.put(`/api/master/suppliers/${supplierId}`, supplierData);
       return response.data;
     } catch (error) {
       console.error('Error updating supplier:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching supplier details:
   ```typescript
   async function getSupplier(supplierId) {
     try {
       const response = await api.get(`/api/master/suppliers/${supplierId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching supplier:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing suppliers:
   ```typescript
   async function listSuppliers(params = {}) {
     try {
       const response = await api.get('/api/master/suppliers', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing suppliers:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement supplier listing flow:
   ```typescript
   async function loadSuppliers(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listSuppliers({
         companyId: companyFilter,
         search: searchTerm,
         categoryId: categoryFilter,
         locationId: locationFilter,
         transactionTypeId: transactionTypeFilter,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setSuppliers(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load suppliers', error.message);
     }
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadSuppliers({ search: value, page: 1 });
   }
   
   function handleCompanyFilterChange(value) {
     setCompanyFilter(value);
     setCategoryFilter(null); // Reset category filter when company changes
     setLocationFilter(null); // Reset location filter when company changes
     setCurrentPage(1); // Reset to first page
     loadSuppliers({ companyId: value, categoryId: null, locationId: null, page: 1 });
   }
   
   function handleCategoryFilterChange(value) {
     setCategoryFilter(value);
     setCurrentPage(1); // Reset to first page
     loadSuppliers({ categoryId: value, page: 1 });
   }
   
   function handleLocationFilterChange(value) {
     setLocationFilter(value);
     setCurrentPage(1); // Reset to first page
     loadSuppliers({ locationId: value, page: 1 });
   }
   
   function handleTransactionTypeFilterChange(value) {
     setTransactionTypeFilter(value);
     setCurrentPage(1); // Reset to first page
     loadSuppliers({ transactionTypeId: value, page: 1 });
   }
   ```

2. Implement supplier creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createSupplier(formData);
       setSubmitting(false);
       showSuccessNotification('Supplier created successfully');
       navigateToSupplierList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create supplier', error.message);
     }
   }
   
   // Load asset categories based on selected company
   async function loadAssetCategories(companyId) {
     try {
       setLoadingCategories(true);
       const result = await listAssetCategories({ companyId });
       setCategoryOptions(result.results.map(category => ({
         value: category.categoryId,
         label: category.categoryName
       })));
       setLoadingCategories(false);
     } catch (error) {
       setLoadingCategories(false);
       showErrorNotification('Failed to load asset categories', error.message);
     }
   }
   
   // Load locations based on selected company
   async function loadLocations(companyId) {
     try {
       setLoadingLocations(true);
       const sites = await listSites({ companyId });
       const siteIds = sites.results.map(site => site.siteId);
       
       const locationOptions = [];
       for (const siteId of siteIds) {
         const locations = await listLocations({ siteId });
         locationOptions.push(...locations.results.map(location => ({
           value: location.locationId,
           label: `${location.name} (${sites.results.find(site => site.siteId === siteId)?.name || 'Unknown Site'})`
         })));
       }
       
       setLocationOptions(locationOptions);
       setLoadingLocations(false);
     } catch (error) {
       setLoadingLocations(false);
       showErrorNotification('Failed to load locations', error.message);
     }
   }
   
   // Load transaction types
   async function loadTransactionTypes() {
     try {
       setLoadingTransactionTypes(true);
       const result = await listTransactionTypes();
       setTransactionTypeOptions(result.map(type => ({
         value: type.transactionTypeId,
         label: type.name
       })));
       setLoadingTransactionTypes(false);
     } catch (error) {
       setLoadingTransactionTypes(false);
       showErrorNotification('Failed to load transaction types', error.message);
     }
   }
   ```

3. Implement supplier update flow:
   ```typescript
   async function handleUpdateSubmit(formData) {
     try {
       setSubmitting(true);
       await updateSupplier(supplierId, formData);
       setSubmitting(false);
       showSuccessNotification('Supplier updated successfully');
       navigateToSupplierDetail(supplierId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update supplier', error.message);
     }
   }
   ```

4. Implement supplier activation/deactivation flow:
   ```typescript
   async function handleToggleActive(supplier, newActiveState) {
     try {
       setActionInProgress(supplier.supplierId);
       
       await updateSupplier(supplier.supplierId, {
         isActive: newActiveState
       });
       
       setActionInProgress(null);
       showSuccessNotification(
         newActiveState ? 'Supplier activated' : 'Supplier deactivated'
       );
       
       // Refresh the list
       loadSuppliers();
     } catch (error) {
       setActionInProgress(null);
       showErrorNotification('Action failed', error.message);
     }
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- Company, AssetCategory, Location, and TransactionType entities must be implemented
- Database must support case-insensitive uniqueness constraints
- Database must support transactions for atomic updates

### Cross-team Dependencies
- UI/UX team must provide design mockups for the supplier management interfaces
- Integration team must ensure that supplier data is properly synchronized with any integrated systems
- Asset management functionality depends on supplier implementation for asset lifecycle tracking

### Assumptions
- Supplier name is unique within a company (case-insensitive)
- Users have appropriate permissions to manage suppliers
- The system will maintain the integrity of supplier associations
- Transaction types are already defined in the system