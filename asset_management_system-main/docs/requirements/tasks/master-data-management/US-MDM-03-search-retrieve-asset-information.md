# US-MDM-03: Search and Retrieve Asset Information - Task Breakdown

## User Story
**As a** System User,  
**I want to** search for assets using various criteria and filters,  
**So that** I can quickly find specific assets or groups of assets.

## Acceptance Criteria
- User can search by asset ID, tag, name, type, category, location, custodian, etc.
- User can apply multiple filters simultaneously
- System provides typeahead/autocomplete functionality
- Search results display in a sortable and filterable grid
- User can save frequent searches for future use
- System returns results efficiently even with large datasets

## Backend Tasks

### Database Changes
1. Create indexes to optimize search performance:
   ```sql
   CREATE INDEX idx_asset_name_trgm ON AssetMaster USING gin (assetName gin_trgm_ops);
   CREATE INDEX idx_asset_description_trgm ON AssetMaster USING gin (description gin_trgm_ops);
   CREATE INDEX idx_asset_serial_number ON AssetMaster(serialNumber);
   ```

2. Create a `SavedSearch` table to store user-specific saved searches:
   ```sql
   CREATE TABLE IF NOT EXISTS SavedSearch (
     searchId UUID PRIMARY KEY,
     userId UUID REFERENCES User(userId),
     searchName VARCHAR(100) NOT NULL,
     searchCriteria JSONB NOT NULL,
     isDefault BOOLEAN DEFAULT FALSE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   
   CREATE INDEX idx_saved_search_user ON SavedSearch(userId);
   ```

### API Endpoints

1. Implement a flexible asset search API:
   - **Endpoint**: `GET /api/master/assets`
   - **Query Parameters**:
     - `search`: General search term (searches across multiple fields)
     - `assetTag`: Filter by asset tag
     - `assetType`: Filter by asset type
     - `assetCategory`: Filter by asset category
     - `assetStatus`: Filter by asset status
     - `manufacturerId`: Filter by manufacturer
     - `modelId`: Filter by model
     - `locationId`: Filter by location
     - `departmentId`: Filter by department
     - `custodianId`: Filter by custodian
     - `financialType`: Filter by financial type
     - `createdAfter`: Filter by creation date
     - `createdBefore`: Filter by creation date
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
           "assetId": "uuid",
           "assetTag": "string",
           "assetName": "string",
           "assetType": "string",
           "assetCategory": "string",
           "assetStatus": "string",
           "manufacturer": {
             "manufacturerId": "uuid",
             "name": "string"
           },
           "model": {
             "modelId": "uuid",
             "name": "string"
           },
           "currentLocation": {
             "locationId": "uuid",
             "name": "string"
           },
           "department": {
             "departmentId": "uuid",
             "name": "string"
           },
           "custodian": {
             "userId": "uuid",
             "name": "string"
           }
         }
       ]
     }
     ```

2. Implement API for typeahead suggestions:
   - **Endpoint**: `GET /api/master/assets/typeahead`
   - **Query Parameters**:
     - `query`: Search term
     - `field`: Field to search in (assetTag, assetName, etc.)
     - `limit`: Maximum number of suggestions
   - **Response Schema**:
     ```json
     {
       "suggestions": [
         {
           "value": "string",
           "label": "string",
           "assetId": "uuid"
         }
       ]
     }
     ```

3. Implement API for saved searches:
   - **Endpoint**: `POST /api/master/saved-searches`
   - **Request Schema**:
     ```json
     {
       "searchName": "string",
       "searchCriteria": "object",
       "isDefault": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "searchId": "uuid",
       "searchName": "string",
       "searchCriteria": "object",
       "isDefault": "boolean",
       "createdAt": "datetime"
     }
     ```

4. Implement API to retrieve saved searches:
   - **Endpoint**: `GET /api/master/saved-searches`
   - **Response Schema**:
     ```json
     {
       "savedSearches": [
         {
           "searchId": "uuid",
           "searchName": "string",
           "searchCriteria": "object",
           "isDefault": "boolean",
           "createdAt": "datetime",
           "updatedAt": "datetime"
         }
       ]
     }
     ```

### Business Logic

1. Implement efficient search service with pagination:
   ```python
   def search_assets(search_params, page=1, page_size=20, sort_by='assetName', sort_order='asc'):
       # Build query filters
       filters = {}
       
       # Handle text search across multiple fields
       if 'search' in search_params and search_params['search']:
           search_term = search_params['search']
           # Use full-text search if available, otherwise use LIKE
           filters['$text_search'] = {
               'fields': ['assetTag', 'assetName', 'description', 'serialNumber'],
               'term': search_term
           }
       
       # Add exact match filters
       exact_match_fields = ['assetType', 'assetCategory', 'assetStatus', 
                            'manufacturerId', 'modelId', 'locationId', 
                            'departmentId', 'custodianId', 'financialType']
       
       for field in exact_match_fields:
           if field in search_params and search_params[field]:
               filters[field] = search_params[field]
       
       # Add date range filters
       if 'createdAfter' in search_params and search_params['createdAfter']:
           filters['createdAt__gte'] = search_params['createdAfter']
       
       if 'createdBefore' in search_params and search_params['createdBefore']:
           filters['createdAt__lte'] = search_params['createdBefore']
       
       # Calculate pagination
       offset = (page - 1) * page_size
       
       # Execute count query
       total_count = db.count('AssetMaster', filters)
       total_pages = math.ceil(total_count / page_size)
       
       # Execute search query with pagination and sorting
       results = db.query('AssetMaster', filters, 
                         limit=page_size, 
                         offset=offset,
                         order_by=f"{sort_by} {sort_order}")
       
       # Enrich results with related entity information
       enrich_search_results(results)
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'totalPages': total_pages,
           'results': results
       }
   ```

2. Implement typeahead suggestion service:
   ```python
   def get_typeahead_suggestions(query, field, limit=10):
       if not query or len(query) < 2:
           return {'suggestions': []}
       
       # Define searchable fields and their display format
       field_config = {
           'assetTag': {'display': '{value}'},
           'assetName': {'display': '{value}'},
           'serialNumber': {'display': '{value}'},
           # Add more fields as needed
       }
       
       if field not in field_config:
           raise ValidationError(f"Field '{field}' is not supported for typeahead")
       
       # Build query for the specific field
       filters = {
           f"{field}__ilike": f"%{query}%"
       }
       
       # Execute query
       results = db.query('AssetMaster', filters, 
                         fields=[field, 'assetId'],
                         limit=limit)
       
       # Format suggestions
       suggestions = []
       for result in results:
           display_format = field_config[field]['display']
           suggestions.append({
               'value': result[field],
               'label': display_format.format(value=result[field]),
               'assetId': result['assetId']
           })
       
       return {'suggestions': suggestions}
   ```

3. Implement saved search service:
   ```python
   def save_search(user_id, search_name, search_criteria, is_default=False):
       # Validate search name
       if not search_name:
           raise ValidationError("Search name is required")
       
       # Check if name already exists for this user
       existing = db.query_one('SavedSearch', {
           'userId': user_id,
           'searchName': search_name
       })
       
       if existing:
           raise ValidationError(f"Search name '{search_name}' already exists")
       
       # If setting as default, clear other defaults
       if is_default:
           db.update('SavedSearch', 
                    {'userId': user_id, 'isDefault': True},
                    {'isDefault': False})
       
       # Create new saved search
       search_id = generate_uuid()
       saved_search = {
           'searchId': search_id,
           'userId': user_id,
           'searchName': search_name,
           'searchCriteria': search_criteria,
           'isDefault': is_default,
           'createdAt': datetime.now(),
           'updatedAt': datetime.now()
       }
       
       db.insert('SavedSearch', saved_search)
       
       return saved_search
   ```

## Frontend Tasks

### UI Components

1. Create Advanced Search Form component:
   - Implement search input with typeahead
   - Create filter sections for different criteria
   - Add date range pickers
   - Implement collapsible/expandable filter sections
   - Add clear filters and save search buttons

2. Create Search Results Grid component:
   - Implement sortable column headers
   - Add pagination controls
   - Create row selection functionality
   - Implement row action menu
   - Add export functionality

3. Create Saved Searches component:
   - Display list of saved searches
   - Allow selection of saved search
   - Provide options to edit or delete saved searches
   - Add ability to set default search

### API Integration

1. Implement service for asset search:
   ```typescript
   async function searchAssets(searchParams, page = 1, pageSize = 20, sortBy = 'assetName', sortOrder = 'asc') {
     try {
       const response = await api.get('/api/master/assets', {
         params: {
           ...searchParams,
           page,
           pageSize,
           sortBy,
           sortOrder
         }
       });
       return response.data;
     } catch (error) {
       console.error('Error searching assets:', error);
       throw error;
     }
   }
   ```

2. Implement service for typeahead suggestions:
   ```typescript
   async function getTypeaheadSuggestions(query, field, limit = 10) {
     if (!query || query.length < 2) {
       return { suggestions: [] };
     }
     
     try {
       const response = await api.get('/api/master/assets/typeahead', {
         params: {
           query,
           field,
           limit
         }
       });
       return response.data;
     } catch (error) {
       console.error('Error getting suggestions:', error);
       return { suggestions: [] };
     }
   }
   ```

3. Implement service for saved searches:
   ```typescript
   async function saveSearch(searchName, searchCriteria, isDefault = false) {
     try {
       const response = await api.post('/api/master/saved-searches', {
         searchName,
         searchCriteria,
         isDefault
       });
       return response.data;
     } catch (error) {
       console.error('Error saving search:', error);
       throw error;
     }
   }
   
   async function getSavedSearches() {
     try {
       const response = await api.get('/api/master/saved-searches');
       return response.data.savedSearches;
     } catch (error) {
       console.error('Error getting saved searches:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement search execution flow:
   ```typescript
   async function handleSearch(searchParams) {
     try {
       setSearching(true);
       setCurrentSearchParams(searchParams);
       
       const results = await searchAssets(
         searchParams,
         currentPage,
         pageSize,
         sortField,
         sortDirection
       );
       
       setSearchResults(results);
       setSearching(false);
     } catch (error) {
       setSearching(false);
       showErrorNotification('Search failed', error.message);
     }
   }
   ```

2. Implement pagination and sorting flow:
   ```typescript
   function handlePageChange(newPage) {
     setCurrentPage(newPage);
     handleSearch(currentSearchParams);
   }
   
   function handlePageSizeChange(newPageSize) {
     setPageSize(newPageSize);
     setCurrentPage(1); // Reset to first page
     handleSearch(currentSearchParams);
   }
   
   function handleSortChange(field, direction) {
     setSortField(field);
     setSortDirection(direction);
     handleSearch(currentSearchParams);
   }
   ```

3. Implement typeahead functionality:
   ```typescript
   async function handleTypeahead(query, field) {
     if (!query || query.length < 2) {
       setSuggestions([]);
       return;
     }
     
     try {
       const result = await getTypeaheadSuggestions(query, field);
       setSuggestions(result.suggestions);
     } catch (error) {
       console.error('Error getting suggestions:', error);
       setSuggestions([]);
     }
   }
   ```

4. Implement saved search flow:
   ```typescript
   async function handleSaveSearch() {
     setShowSaveSearchModal(true);
   }
   
   async function confirmSaveSearch(searchName, makeDefault) {
     try {
       await saveSearch(searchName, currentSearchParams, makeDefault);
       setShowSaveSearchModal(false);
       showSuccessNotification('Search saved successfully');
       loadSavedSearches();
     } catch (error) {
       showErrorNotification('Failed to save search', error.message);
     }
   }
   
   async function loadSavedSearches() {
     try {
       const searches = await getSavedSearches();
       setSavedSearches(searches);
     } catch (error) {
       console.error('Error loading saved searches:', error);
     }
   }
   
   function applySavedSearch(search) {
     setCurrentSearchParams(search.searchCriteria);
     handleSearch(search.searchCriteria);
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Asset Master entity must be fully implemented
- Database must support efficient text search and indexing
- Authentication and authorization system must be in place

### Cross-team Dependencies
- UI/UX team must provide design mockups for the search interface and results grid
- Database team must implement appropriate indexes for search performance
- Performance testing team must validate search efficiency with large datasets