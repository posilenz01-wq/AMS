# US-MDM-02: Update Asset Information - Task Breakdown

## User Story
**As a** Asset Data Steward,  
**I want to** update existing asset master information,  
**So that** asset data remains current and accurate throughout the asset lifecycle.

## Acceptance Criteria
- User can search and select an existing asset record
- User can modify any asset attribute
- System validates all changes in real-time
- System maintains history of all changes
- System confirms successful update of the asset record
- Updated information is immediately available across the system

## Backend Tasks

### Database Changes
1. Create an `AssetChangeHistory` table to track all changes to asset records:
   ```sql
   CREATE TABLE IF NOT EXISTS AssetChangeHistory (
     historyId UUID PRIMARY KEY,
     assetId UUID REFERENCES AssetMaster(assetId),
     fieldName VARCHAR(100) NOT NULL,
     oldValue TEXT,
     newValue TEXT,
     changedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     changedBy UUID REFERENCES User(userId),
     changeReason TEXT
   );
   ```

2. Create indexes for efficient history retrieval:
   ```sql
   CREATE INDEX idx_history_asset ON AssetChangeHistory(assetId);
   CREATE INDEX idx_history_changed_at ON AssetChangeHistory(changedAt);
   ```

### API Endpoints

1. Implement API endpoint for updating asset information:
   - **Endpoint**: `PUT /api/master/assets/{assetId}`
   - **Request Schema**:
     ```json
     {
       "assetTag": "string",
       "assetName": "string",
       "description": "string",
       "assetType": "string",
       "assetCategory": "string",
       "assetStatus": "string",
       "manufacturerId": "uuid",
       "modelId": "uuid",
       "serialNumber": "string",
       "currentLocationId": "uuid",
       "departmentId": "uuid",
       "custodianId": "uuid",
       "financialType": "string",
       "farReference": "string",
       "eamReference": "string",
       "changeReason": "string"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "assetId": "uuid",
       "assetTag": "string",
       "assetName": "string",
       "description": "string",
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
       "serialNumber": "string",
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
       },
       "financialType": "string",
       "farReference": "string",
       "eamReference": "string",
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for retrieving asset change history:
   - **Endpoint**: `GET /api/master/assets/{assetId}/history`
   - **Query Parameters**:
     - `startDate`: Filter changes from this date (optional)
     - `endDate`: Filter changes until this date (optional)
     - `fields`: Comma-separated list of fields to include (optional)
   - **Response Schema**:
     ```json
     {
       "assetId": "uuid",
       "assetTag": "string",
       "assetName": "string",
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

1. Implement asset update service with history tracking:
   ```python
   def update_asset_master(asset_id, update_data, current_user, change_reason=None):
       # Retrieve current asset data
       current_asset = get_asset_by_id(asset_id)
       if not current_asset:
           raise NotFoundError("Asset not found")
       
       # Validate update data
       validate_update_data(update_data, current_asset)
       
       # Track changes for history
       changes = []
       for field, new_value in update_data.items():
           if field in current_asset and current_asset[field] != new_value:
               changes.append({
                   'historyId': generate_uuid(),
                   'assetId': asset_id,
                   'fieldName': field,
                   'oldValue': current_asset[field],
                   'newValue': new_value,
                   'changedBy': current_user.id,
                   'changeReason': change_reason
               })
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Begin transaction
       with db.transaction():
           # Update asset record
           db.update('AssetMaster', {'assetId': asset_id}, update_data)
           
           # Insert change history records
           for change in changes:
               db.insert('AssetChangeHistory', change)
       
       # Return updated asset
       return get_asset_by_id(asset_id)
   ```

2. Implement validation logic for updates:
   ```python
   def validate_update_data(update_data, current_asset):
       # Validate asset tag uniqueness if changed
       if 'assetTag' in update_data and update_data['assetTag'] != current_asset['assetTag']:
           if db.exists('AssetMaster', {'assetTag': update_data['assetTag']}):
               raise ValidationError("Asset tag must be unique")
       
       # Validate references to other entities
       if 'manufacturerId' in update_data and update_data['manufacturerId']:
           if not db.exists('Manufacturer', {'manufacturerId': update_data['manufacturerId']}):
               raise ValidationError("Referenced manufacturer does not exist")
       
       # Similar validations for model, location, department, custodian
       # ...
   ```

3. Implement history retrieval service:
   ```python
   def get_asset_history(asset_id, start_date=None, end_date=None, fields=None):
       # Validate asset exists
       asset = get_asset_by_id(asset_id)
       if not asset:
           raise NotFoundError("Asset not found")
       
       # Build query filters
       filters = {'assetId': asset_id}
       if start_date:
           filters['changedAt__gte'] = start_date
       if end_date:
           filters['changedAt__lte'] = end_date
       if fields:
           filters['fieldName__in'] = fields
       
       # Retrieve history records
       history_records = db.query('AssetChangeHistory', filters, 
                                  order_by='changedAt DESC')
       
       # Enrich with user information
       for record in history_records:
           record['changedBy'] = get_user_basic_info(record['changedBy'])
       
       return {
           'assetId': asset['assetId'],
           'assetTag': asset['assetTag'],
           'assetName': asset['assetName'],
           'changes': history_records
       }
   ```

## Frontend Tasks

### UI Components

1. Create Asset Search and Selection component:
   - Implement search input with autocomplete
   - Display search results in a table/grid
   - Allow selection of an asset for editing

2. Create Asset Edit Form component:
   - Reuse components from the asset creation form
   - Pre-populate form with existing asset data
   - Highlight fields that have been changed
   - Add field for change reason

3. Create Asset History component:
   - Display timeline of changes
   - Allow filtering by date range and fields
   - Show before/after values for each change
   - Display user who made the change and reason

### API Integration

1. Implement service for updating asset:
   ```typescript
   async function updateAsset(assetId, assetData) {
     try {
       const response = await api.put(`/api/master/assets/${assetId}`, assetData);
       return response.data;
     } catch (error) {
       console.error('Error updating asset:', error);
       throw error;
     }
   }
   ```

2. Implement service for fetching asset history:
   ```typescript
   async function fetchAssetHistory(assetId, filters = {}) {
     try {
       const response = await api.get(`/api/master/assets/${assetId}/history`, {
         params: filters
       });
       return response.data;
     } catch (error) {
       console.error('Error fetching asset history:', error);
       throw error;
     }
   }
   ```

3. Implement service for searching assets:
   ```typescript
   async function searchAssets(query, filters = {}) {
     try {
       const response = await api.get('/api/master/assets', {
         params: {
           search: query,
           ...filters
         }
       });
       return response.data;
     } catch (error) {
       console.error('Error searching assets:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement asset search and selection flow:
   ```typescript
   async function handleSearch(searchQuery) {
     try {
       setSearching(true);
       const results = await searchAssets(searchQuery);
       setSearchResults(results);
       setSearching(false);
     } catch (error) {
       setSearching(false);
       showErrorNotification('Search failed', error.message);
     }
   }
   
   function handleAssetSelect(assetId) {
     navigateToAssetEdit(assetId);
   }
   ```

2. Implement asset update flow:
   ```typescript
   async function handleAssetLoad(assetId) {
     try {
       setLoading(true);
       const asset = await fetchAsset(assetId);
       setFormData(asset);
       setOriginalData(asset);
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load asset', error.message);
     }
   }
   
   async function handleSubmit(formData) {
     try {
       setSubmitting(true);
       
       // Identify changed fields for change reason prompt
       const changedFields = getChangedFields(originalData, formData);
       if (changedFields.length > 0 && !formData.changeReason) {
         setShowChangeReasonPrompt(true);
         setSubmitting(false);
         return;
       }
       
       const result = await updateAsset(formData.assetId, formData);
       setSubmitting(false);
       showSuccessNotification('Asset updated successfully');
       setOriginalData(result);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update asset', error.message);
     }
   }
   ```

3. Implement history viewing flow:
   ```typescript
   async function handleViewHistory(assetId) {
     try {
       setLoadingHistory(true);
       const history = await fetchAssetHistory(assetId, historyFilters);
       setAssetHistory(history);
       setLoadingHistory(false);
     } catch (error) {
       setLoadingHistory(false);
       showErrorNotification('Failed to load history', error.message);
     }
   }
   
   function handleHistoryFilterChange(newFilters) {
     setHistoryFilters(newFilters);
     handleViewHistory(assetId);
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Asset Master entity must be fully implemented
- User authentication and authorization system must be in place
- Database must support transactions for atomic updates and history tracking

### Cross-team Dependencies
- UI/UX team must provide design mockups for the asset edit form and history view
- Database team must create the necessary history tracking tables
- Integration team must ensure that asset updates are propagated to integrated systems