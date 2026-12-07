# US-MDM-25: Manage Location Hierarchy - Task Breakdown

## User Story
**As a** Facilities Manager,  
**I want to** create and maintain a hierarchical location structure with both static and dynamic parts,  
**So that** assets can be accurately tracked and located within the organization.

## Acceptance Criteria
- User can create site locations with static address information (country, state, zip code, city, address lines)
- User can create dynamic location hierarchies under each site (e.g., building, floor, room, seat)
- User can establish parent-child relationships between locations
- User can view the location hierarchy in a tree view
- User can update location information
- System prevents creation of duplicate locations
- System maintains the integrity of the location hierarchy
- There is no limit on the levels of the location hierarchy

## Backend Tasks

### Database Changes
1. Create the `Site` table for static location information:
   ```sql
   CREATE TABLE IF NOT EXISTS Site (
     siteId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     name VARCHAR(100) NOT NULL,
     addressLine1 VARCHAR(255) NOT NULL,
     addressLine2 VARCHAR(255),
     city VARCHAR(100) NOT NULL,
     zipCode VARCHAR(20) NOT NULL,
     stateId UUID NOT NULL REFERENCES State(stateId),
     countryId UUID NOT NULL REFERENCES Country(countryId),
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create the `Location` table for dynamic location hierarchy:
   ```sql
   CREATE TABLE IF NOT EXISTS Location (
     locationId UUID PRIMARY KEY,
     siteId UUID NOT NULL REFERENCES Site(siteId),
     name VARCHAR(100) NOT NULL,
     locationType VARCHAR(50) NOT NULL,
     description TEXT,
     parentLocationId UUID REFERENCES Location(locationId),
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

3. Create indexes for efficient searching and uniqueness constraints:
   ```sql
   -- Site indexes
   CREATE UNIQUE INDEX idx_site_company_name ON Site(companyId, LOWER(name));
   CREATE INDEX idx_site_company ON Site(companyId);
   CREATE INDEX idx_site_country ON Site(countryId);
   CREATE INDEX idx_site_state ON Site(stateId);
   CREATE INDEX idx_site_active ON Site(isActive);
   CREATE INDEX idx_site_name_trgm ON Site USING gin (name gin_trgm_ops);
   
   -- Location indexes
   CREATE UNIQUE INDEX idx_location_site_name_parent ON Location(siteId, LOWER(name), COALESCE(parentLocationId, '00000000-0000-0000-0000-000000000000'::uuid));
   CREATE INDEX idx_location_site ON Location(siteId);
   CREATE INDEX idx_location_parent ON Location(parentLocationId);
   CREATE INDEX idx_location_type ON Location(locationType);
   CREATE INDEX idx_location_active ON Location(isActive);
   CREATE INDEX idx_location_name_trgm ON Location USING gin (name gin_trgm_ops);
   ```

4. Create history tracking tables:
   ```sql
   CREATE TABLE IF NOT EXISTS SiteChangeHistory (
     historyId UUID PRIMARY KEY,
     siteId UUID REFERENCES Site(siteId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
     changeReason TEXT
   );
   
   CREATE INDEX idx_site_history ON SiteChangeHistory(siteId);
   
   CREATE TABLE IF NOT EXISTS LocationChangeHistory (
     historyId UUID PRIMARY KEY,
     locationId UUID REFERENCES Location(locationId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
### API Endpoints

1. Implement API endpoint for creating sites:
   - **Endpoint**: `POST /api/master/sites`
   - **Request Schema**:
     ```json
     {
       "companyId": "uuid",
       "name": "string",
       "addressLine1": "string",
       "addressLine2": "string",
       "city": "string",
       "zipCode": "string",
       "stateId": "uuid",
       "countryId": "uuid",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "siteId": "uuid",
       "company": {
         "companyId": "uuid",
         "name": "string"
       },
       "name": "string",
       "addressLine1": "string",
       "addressLine2": "string",
       "city": "string",
       "zipCode": "string",
       "state": {
         "stateId": "uuid",
         "name": "string"
       },
       "country": {
         "countryId": "uuid",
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

2. Implement API endpoint for updating sites:
   - **Endpoint**: `PUT /api/master/sites/{siteId}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "addressLine1": "string",
       "addressLine2": "string",
       "city": "string",
       "zipCode": "string",
       "stateId": "uuid",
       "countryId": "uuid",
       "isActive": "boolean",
       "changeReason": "string"
     }
     ```
   - **Response Schema**: Same as create response

3. Implement API endpoint for retrieving site details:
   - **Endpoint**: `GET /api/master/sites/{siteId}`
   - **Response Schema**: Same as create response

4. Implement API endpoint for listing sites:
   - **Endpoint**: `GET /api/master/sites`
   - **Query Parameters**:
     - `companyId`: Filter by company
     - `search`: Search term for name, address, or city
     - `countryId`: Filter by country
     - `stateId`: Filter by state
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
           "siteId": "uuid",
           "company": {
             "companyId": "uuid",
             "name": "string"
           },
           "name": "string",
           "addressLine1": "string",
           "city": "string",
           "state": {
             "stateId": "uuid",
             "name": "string"
           },
           "country": {
             "countryId": "uuid",
             "name": "string"
           },
           "isActive": "boolean",
           "locationCount": "integer"
         }
       ]
     }
     ```

5. Implement API endpoint for creating locations:
   - **Endpoint**: `POST /api/master/locations`
   - **Request Schema**:
     ```json
     {
       "siteId": "uuid",
       "name": "string",
       "locationType": "string",
       "description": "string",
       "parentLocationId": "uuid",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "locationId": "uuid",
       "site": {
         "siteId": "uuid",
         "name": "string"
       },
       "name": "string",
       "locationType": "string",
       "description": "string",
       "parentLocation": {
         "locationId": "uuid",
         "name": "string",
         "locationType": "string"
       },
       "isActive": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

6. Implement API endpoint for updating locations:
   - **Endpoint**: `PUT /api/master/locations/{locationId}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "locationType": "string",
       "description": "string",
       "parentLocationId": "uuid",
       "isActive": "boolean",
       "changeReason": "string"
     }
     ```
   - **Response Schema**: Same as create response

7. Implement API endpoint for retrieving location details:
   - **Endpoint**: `GET /api/master/locations/{locationId}`
   - **Response Schema**: Same as create response

8. Implement API endpoint for listing locations:
   - **Endpoint**: `GET /api/master/locations`
   - **Query Parameters**:
     - `siteId`: Filter by site (required)
     - `search`: Search term for name
     - `locationType`: Filter by location type
     - `parentLocationId`: Filter by parent location (null for top-level locations)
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
           "locationId": "uuid",
           "site": {
             "siteId": "uuid",
             "name": "string"
           },
           "name": "string",
           "locationType": "string",
           "description": "string",
           "parentLocation": {
             "locationId": "uuid",
             "name": "string",
             "locationType": "string"
           },
           "isActive": "boolean",
           "childCount": "integer",
           "assetCount": "integer"
         }
       ]
     }
     ```

9. Implement API endpoint for retrieving location hierarchy:
   - **Endpoint**: `GET /api/master/locations/hierarchy`
   - **Query Parameters**:
     - `siteId`: Site ID to get hierarchy for (required)
     - `rootLocationId`: Optional root location ID to start hierarchy from
     - `includeInactive`: Whether to include inactive locations
   - **Response Schema**:
     ```json
     {
       "locationId": "uuid",
       "name": "string",
       "locationType": "string",
       "description": "string",
       "isActive": "boolean",
       "children": [
         {
           // Recursive structure with same fields
         }
       ]
     }
     ```

10. Implement API endpoint for retrieving site and location change history:
    - **Endpoint**: `GET /api/master/sites/{siteId}/history`
    - **Response Schema**:
      ```json
      {
        "siteId": "uuid",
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
    
    - **Endpoint**: `GET /api/master/locations/{locationId}/history`
    - **Response Schema**:
      ```json
      {
        "locationId": "uuid",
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
     changeReason TEXT
   );
   
   CREATE INDEX idx_location_history ON LocationChangeHistory(locationId);
### Business Logic

1. Implement site creation service:
   ```python
   def create_site(site_data, current_user):
       # Validate required fields
       required_fields = ['companyId', 'name', 'addressLine1', 'city', 'zipCode', 'stateId', 'countryId']
       for field in required_fields:
           if not site_data.get(field):
               raise ValidationError(f"{field} is required")
       
       # Validate company exists
       company_id = site_data['companyId']
       company = db.get('Company', {'companyId': company_id})
       if not company:
           raise ValidationError("Company not found")
       
       # Validate country exists
       country_id = site_data['countryId']
       country = db.get('Country', {'countryId': country_id})
       if not country:
           raise ValidationError("Country not found")
       
       # Validate state exists and belongs to the country
       state_id = site_data['stateId']
       state = db.get('State', {'stateId': state_id})
       if not state:
           raise ValidationError("State not found")
       if state['countryId'] != country_id:
           raise ValidationError("State does not belong to the selected country")
       
       # Check for duplicate name within company
       name = site_data['name']
       if db.exists('Site', {'companyId': company_id, 'name__iexact': name}):
           raise ValidationError(f"Site with name '{name}' already exists in this company")
       
       # Generate unique ID
       site_id = generate_uuid()
       
       # Set audit fields
       site_data['siteId'] = site_id
       site_data['createdBy'] = current_user.id
       site_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('Site', site_data)
       
       # Return complete site record
       return get_site_by_id(site_id)
   ```

2. Implement site update service with history tracking:
   ```python
   def update_site(site_id, update_data, current_user, change_reason=None):
       # Retrieve current site data
       current_site = get_site_by_id(site_id)
       if not current_site:
           raise NotFoundError("Site not found")
       
       company_id = current_site['companyId']
       
       # Check for duplicate name within company if name is being changed
       if 'name' in update_data and update_data['name'] != current_site['name']:
           name = update_data['name']
           if db.exists('Site', {
               'companyId': company_id, 
               'name__iexact': name, 
               'siteId__ne': site_id
           }):
               raise ValidationError(f"Site with name '{name}' already exists in this company")
       
       # Validate country and state if being changed
       if 'countryId' in update_data and update_data['countryId'] != current_site['countryId']:
           country_id = update_data['countryId']
           country = db.get('Country', {'countryId': country_id})
           if not country:
               raise ValidationError("Country not found")
           
           # If country changes, state must also change
           if 'stateId' not in update_data:
               raise ValidationError("State must be updated when country is changed")
       
       if 'stateId' in update_data and update_data['stateId'] != current_site['stateId']:
           state_id = update_data['stateId']
           state = db.get('State', {'stateId': state_id})
           if not state:
               raise ValidationError("State not found")
           
           # Ensure state belongs to the country
           country_id = update_data.get('countryId', current_site['countryId'])
           if state['countryId'] != country_id:
               raise ValidationError("State does not belong to the selected country")
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           if field in current_site and current_site[field] != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'siteId': site_id,
                   'fieldName': field,
                   'oldValue': current_site[field],
                   'newValue': new_value,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update site record
           db.update('Site', {'siteId': site_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('SiteChangeHistory', change)
       
       # Return updated site
       return get_site_by_id(site_id)
   ```

3. Implement location creation service:
   ```python
   def create_location(location_data, current_user):
       # Validate required fields
       required_fields = ['siteId', 'name', 'locationType']
       for field in required_fields:
           if not location_data.get(field):
               raise ValidationError(f"{field} is required")
       
       # Validate site exists
       site_id = location_data['siteId']
       site = db.get('Site', {'siteId': site_id})
       if not site:
           raise ValidationError("Site not found")
       
       # Validate parent location if provided
       parent_location_id = location_data.get('parentLocationId')
       if parent_location_id:
           parent_location = db.get('Location', {'locationId': parent_location_id})
           if not parent_location:
               raise ValidationError("Parent location not found")
           
           # Parent location must be in the same site
           if parent_location['siteId'] != site_id:
               raise ValidationError("Parent location must be in the same site")
           
           # Check for circular reference
           if is_circular_reference(None, parent_location_id, []):
               raise ValidationError("Circular reference detected in location hierarchy")
       
       # Check for duplicate name within site and parent
       name = location_data['name']
       if db.exists('Location', {
           'siteId': site_id, 
           'name__iexact': name, 
           'parentLocationId': parent_location_id
       }):
           parent_desc = "at top level" if parent_location_id is None else f"under the specified parent"
           raise ValidationError(f"Location with name '{name}' already exists {parent_desc} in this site")
       
       # Generate unique ID
       location_id = generate_uuid()
       
       # Set audit fields
       location_data['locationId'] = location_id
       location_data['createdBy'] = current_user.id
       location_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('Location', location_data)
       
       # Return complete location record
       return get_location_by_id(location_id)
   ```

4. Implement location update service with history tracking:
   ```python
   def update_location(location_id, update_data, current_user, change_reason=None):
       # Retrieve current location data
       current_location = get_location_by_id(location_id)
       if not current_location:
           raise NotFoundError("Location not found")
       
       site_id = current_location['siteId']
       
       # Check for duplicate name within site and parent if name or parent is being changed
       name_changed = 'name' in update_data and update_data['name'] != current_location['name']
       parent_changed = 'parentLocationId' in update_data and update_data['parentLocationId'] != current_location.get('parentLocationId')
       
       if name_changed or parent_changed:
           name = update_data.get('name', current_location['name'])
           parent_location_id = update_data.get('parentLocationId', current_location.get('parentLocationId'))
           
           if db.exists('Location', {
               'siteId': site_id, 
               'name__iexact': name, 
               'parentLocationId': parent_location_id,
               'locationId__ne': location_id
           }):
               parent_desc = "at top level" if parent_location_id is None else f"under the specified parent"
               raise ValidationError(f"Location with name '{name}' already exists {parent_desc} in this site")
       
       # Validate parent location if being changed
       if parent_changed:
           parent_location_id = update_data['parentLocationId']
           
           # Cannot set self as parent
           if parent_location_id == location_id:
               raise ValidationError("Location cannot be its own parent")
           
           if parent_location_id:
               parent_location = db.get('Location', {'locationId': parent_location_id})
               if not parent_location:
                   raise ValidationError("Parent location not found")
               
               # Parent location must be in the same site
               if parent_location['siteId'] != site_id:
                   raise ValidationError("Parent location must be in the same site")
               
               # Check for circular reference
               if is_circular_reference(location_id, parent_location_id, []):
                   raise ValidationError("Circular reference detected in location hierarchy")
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           if field in current_location and current_location[field] != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'locationId': location_id,
                   'fieldName': field,
                   'oldValue': current_location[field],
                   'newValue': new_value,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update location record
           db.update('Location', {'locationId': location_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('LocationChangeHistory', change)
       
       # Return updated location
       return get_location_by_id(location_id)
   ```

5. Implement function to check for circular references in location hierarchy:
   ```python
   def is_circular_reference(location_id, parent_id, visited):
       # If we're checking a new parent for an existing location
       if location_id:
           # If the proposed parent is the location itself, it's circular
           if location_id == parent_id:
               return True
           
           # Get all child locations of the location being updated
           children = db.query('Location', {'parentLocationId': location_id})
           child_ids = [child['locationId'] for child in children]
           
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
       
       # If we're checking a new location or no circular reference found
       return False
   ```

6. Implement location hierarchy retrieval service:
   ```python
   def get_location_hierarchy(site_id, root_location_id=None, include_inactive=False):
       # Validate site exists
       site = db.get('Site', {'siteId': site_id})
       if not site:
           raise NotFoundError("Site not found")
       
       # Build query filters
       filters = {'siteId': site_id}
       
       if not include_inactive:
           filters['isActive'] = True
       
       if root_location_id:
           # Start from specific location
           root_location = db.get('Location', {'locationId': root_location_id, 'siteId': site_id})
           if not root_location:
               raise NotFoundError("Root location not found")
           return build_location_tree(root_location_id, filters)
       else:
           # Start from top-level locations
           top_locations = db.query('Location', {**filters, 'parentLocationId': None})
           return [build_location_tree(location['locationId'], filters) for location in top_locations]
   
   def build_location_tree(location_id, filters):
       location = get_location_by_id(location_id)
       
       # Get children
       child_filters = {**filters, 'parentLocationId': location_id}
       children = db.query('Location', child_filters)
       
       # Build tree recursively
       location['children'] = [build_location_tree(child['locationId'], filters) for child in children]
       
       return location
   ```
## Frontend Tasks

### UI Components

1. Create Site List component:
   - Implement search and filter functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view details, and activate/deactivate
   - Include "Add Site" button
   - Add filters for company, country, and state

2. Create Site Form component:
   - Implement form with all site fields
   - Add validation for required fields
   - Include company dropdown selector
   - Include country dropdown selector
   - Include state dropdown selector (filtered by selected country)
   - Add form submission and cancel buttons
   - Add change reason field for updates

3. Create Site Detail component:
   - Display all site information
   - Show locations in this site in a sub-grid
   - Include tabs for details, locations, and history
   - Add edit button and activate/deactivate toggle

4. Create Location List component:
   - Implement search and filter functionality
   - Create sortable and paginated data grid
   - Add action buttons for edit, view details, and activate/deactivate
   - Include "Add Location" button
   - Add filters for location type and parent location

5. Create Location Form component:
   - Implement form with all location fields
   - Add validation for required fields
   - Include site dropdown selector
   - Include location type dropdown or input
   - Include parent location dropdown selector (filtered by selected site)
   - Add form submission and cancel buttons
   - Add change reason field for updates

6. Create Location Detail component:
   - Display all location information
   - Show child locations in a sub-grid
   - Show assets at this location in a sub-grid
   - Include tabs for details, child locations, assets, and history
   - Add edit button and activate/deactivate toggle

7. Create Location Hierarchy component:
   - Implement tree view of location hierarchy for a site
   - Allow expanding/collapsing of branches
   - Highlight the selected location
   - Include options to filter by active status
   - Add context menu for quick actions

8. Create Location History component:
   - Display timeline of changes
   - Show before/after values for each change
   - Include user who made the change and reason

### API Integration

1. Implement service for creating sites:
   ```typescript
   async function createSite(siteData) {
     try {
       const response = await api.post('/api/master/sites', siteData);
       return response.data;
     } catch (error) {
       console.error('Error creating site:', error);
       throw error;
     }
   }
   ```

2. Implement service for updating sites:
   ```typescript
   async function updateSite(siteId, siteData) {
     try {
       const response = await api.put(`/api/master/sites/${siteId}`, siteData);
       return response.data;
     } catch (error) {
       console.error('Error updating site:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching site details:
   ```typescript
   async function getSite(siteId) {
     try {
       const response = await api.get(`/api/master/sites/${siteId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching site:', error);
       throw error;
     }
   }
   ```

4. Implement service for listing sites:
   ```typescript
   async function listSites(params = {}) {
     try {
       const response = await api.get('/api/master/sites', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing sites:', error);
       throw error;
     }
   }
   ```

5. Implement service for creating locations:
   ```typescript
   async function createLocation(locationData) {
     try {
       const response = await api.post('/api/master/locations', locationData);
       return response.data;
     } catch (error) {
       console.error('Error creating location:', error);
       throw error;
     }
   }
   ```

6. Implement service for updating locations:
   ```typescript
   async function updateLocation(locationId, locationData) {
     try {
       const response = await api.put(`/api/master/locations/${locationId}`, locationData);
       return response.data;
     } catch (error) {
       console.error('Error updating location:', error);
       throw error;
     }
   }
   ```

7. Implement service for fetching location details:
   ```typescript
   async function getLocation(locationId) {
     try {
       const response = await api.get(`/api/master/locations/${locationId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching location:', error);
       throw error;
     }
   }
   ```

8. Implement service for listing locations:
   ```typescript
   async function listLocations(params = {}) {
     try {
       const response = await api.get('/api/master/locations', { params });
       return response.data;
     } catch (error) {
       console.error('Error listing locations:', error);
       throw error;
     }
   }
   ```

9. Implement service for fetching location hierarchy:
   ```typescript
   async function getLocationHierarchy(siteId, rootLocationId = null, includeInactive = false) {
     try {
       const params = {
         siteId,
         rootLocationId,
         includeInactive
       };
       const response = await api.get('/api/master/locations/hierarchy', { params });
       return response.data;
     } catch (error) {
       console.error('Error fetching location hierarchy:', error);
       throw error;
     }
   }
   ```

10. Implement services for fetching history:
    ```typescript
    async function getSiteHistory(siteId) {
      try {
        const response = await api.get(`/api/master/sites/${siteId}/history`);
        return response.data;
      } catch (error) {
        console.error('Error fetching site history:', error);
        throw error;
      }
    }
    
    async function getLocationHistory(locationId) {
      try {
        const response = await api.get(`/api/master/locations/${locationId}/history`);
        return response.data;
      } catch (error) {
        console.error('Error fetching location history:', error);
        throw error;
      }
    }
    ```

### User Flows

1. Implement site listing flow:
   ```typescript
   async function loadSites(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listSites({
         companyId: companyFilter,
         search: searchTerm,
         countryId: countryFilter,
         stateId: stateFilter,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setSites(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load sites', error.message);
     }
   }
   
   function handleSearchChange(value) {
     setSearchTerm(value);
     setCurrentPage(1); // Reset to first page
     loadSites({ search: value, page: 1 });
   }
   
   function handleCompanyFilterChange(value) {
     setCompanyFilter(value);
     setCurrentPage(1); // Reset to first page
     loadSites({ companyId: value, page: 1 });
   }
   
   function handleCountryFilterChange(value) {
     setCountryFilter(value);
     setStateFilter(null); // Reset state filter when country changes
     setCurrentPage(1); // Reset to first page
     loadSites({ countryId: value, stateId: null, page: 1 });
   }
   
   function handleStateFilterChange(value) {
     setStateFilter(value);
     setCurrentPage(1); // Reset to first page
     loadSites({ stateId: value, page: 1 });
   }
   ```

2. Implement site creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createSite(formData);
       setSubmitting(false);
       showSuccessNotification('Site created successfully');
       navigateToSiteList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create site', error.message);
     }
   }
   
   // Load states based on selected country
   async function loadStates(countryId) {
     try {
       setLoadingStates(true);
       const states = await listStates({ countryId });
       setStateOptions(states.map(state => ({
         value: state.stateId,
         label: state.name
       })));
       setLoadingStates(false);
     } catch (error) {
       setLoadingStates(false);
       showErrorNotification('Failed to load states', error.message);
     }
   }
   ```

3. Implement location listing flow:
   ```typescript
   async function loadLocations(searchParams = {}) {
     try {
       setLoading(true);
       const result = await listLocations({
         siteId: selectedSiteId, // Required
         search: searchTerm,
         locationType: locationTypeFilter,
         parentLocationId: parentLocationFilter,
         isActive: activeFilter,
         page: currentPage,
         pageSize,
         sortBy,
         sortOrder,
         ...searchParams
       });
       setLocations(result.results);
       setPagination({
         totalCount: result.totalCount,
         page: result.page,
         pageSize: result.pageSize,
         totalPages: result.totalPages
       });
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load locations', error.message);
     }
   }
   
   function handleSiteChange(siteId) {
     setSelectedSiteId(siteId);
     setParentLocationFilter(null); // Reset parent filter when site changes
     setCurrentPage(1); // Reset to first page
     loadLocations({ siteId, page: 1 });
   }
   ```

4. Implement location creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       await createLocation(formData);
       setSubmitting(false);
       showSuccessNotification('Location created successfully');
       navigateToLocationList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create location', error.message);
     }
   }
   
   // Load parent location options based on selected site
   async function loadParentLocationOptions(siteId) {
     try {
       setLoadingParents(true);
       const result = await listLocations({
         siteId,
         isActive: true,
         pageSize: 100 // Get a large number of locations
       });
       setParentOptions(result.results.map(loc => ({
         value: loc.locationId,
         label: `${loc.name} (${loc.locationType})`
       })));
       setLoadingParents(false);
     } catch (error) {
       setLoadingParents(false);
       showErrorNotification('Failed to load parent locations', error.message);
     }
   }
   ```

5. Implement location hierarchy navigation flow:
   ```typescript
   async function loadLocationHierarchy(siteId, rootId = null) {
     try {
       setLoading(true);
       const hierarchy = await getLocationHierarchy(siteId, rootId, includeInactive);
       setHierarchyData(hierarchy);
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load location hierarchy', error.message);
     }
   }
   
   function handleNodeSelect(locationId) {
     setSelectedLocationId(locationId);
     loadLocationDetails(locationId);
   }
   
   function handleNodeExpand(locationId) {
     setExpandedNodes(prev => [...prev, locationId]);
   }
   
   function handleNodeCollapse(locationId) {
     setExpandedNodes(prev => prev.filter(id => id !== locationId));
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- Database must support case-insensitive uniqueness constraints
- Database must support transactions for atomic updates and history tracking
- Company master data must be available for site-company association
- Country and State master data must be available for site address information

### Cross-team Dependencies
- UI/UX team must provide design mockups for the location management interfaces
- Integration team must ensure that location data is properly synchronized with any integrated systems
- Asset management functionality depends on location implementation for asset location tracking