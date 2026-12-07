# US-MDM-01: Create Asset Master Record - Task Breakdown

## User Story
**As a** Asset Manager,  
**I want to** create comprehensive asset master records with all necessary details,  
**So that** I can maintain accurate and complete information about all assets in the organization.

## Acceptance Criteria
- User can enter all required asset identification information (ID, tag, name, description)
- User can select asset classification (type, category, financial classification)
- User can associate manufacturer and model information
- User can assign location and custodian
- User can add status and condition information
- User can link to external systems (FAR, EAM)
- System validates all entered data in real-time
- System confirms successful creation of the asset record

## Backend Tasks

### Database Changes
1. Ensure the `AssetMaster` table is created with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS AssetMaster (
     assetId UUID PRIMARY KEY,
     assetTag VARCHAR(50) UNIQUE NOT NULL,
     assetName VARCHAR(100) NOT NULL,
     description TEXT,
     assetType VARCHAR(50) NOT NULL,
     assetCategory VARCHAR(50) NOT NULL,
     assetStatus VARCHAR(50) NOT NULL,
     manufacturerId UUID REFERENCES Manufacturer(manufacturerId),
     modelId UUID REFERENCES Model(modelId),
     serialNumber VARCHAR(100),
     currentLocationId UUID REFERENCES Location(locationId),
     departmentId UUID REFERENCES Department(departmentId),
     custodianId UUID REFERENCES User(userId),
     financialType VARCHAR(20) CHECK (financialType IN ('OPEX', 'CAPEX')),
     farReference VARCHAR(100),
     eamReference VARCHAR(100),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_asset_tag ON AssetMaster(assetTag);
   CREATE INDEX idx_asset_status ON AssetMaster(assetStatus);
   CREATE INDEX idx_asset_location ON AssetMaster(currentLocationId);
   CREATE INDEX idx_asset_custodian ON AssetMaster(custodianId);
   ```

### API Endpoints

1. Create a new API endpoint for asset master creation:
   - **Endpoint**: `POST /api/master/assets`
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
       "eamReference": "string"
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
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for retrieving reference data needed for asset creation:
   - **Endpoint**: `GET /api/master/reference-data`
   - **Response Schema**:
     ```json
     {
       "assetTypes": ["string"],
       "assetCategories": ["string"],
       "assetStatuses": ["string"],
       "financialTypes": ["string"]
     }
     ```

### Business Logic

1. Implement asset creation service:
   ```python
   def create_asset_master(asset_data, current_user):
       # Validate required fields
       validate_required_fields(asset_data)
       
       # Validate references to other entities
       validate_references(asset_data)
       
       # Generate unique asset ID
       asset_id = generate_uuid()
       
       # Set audit fields
       asset_data['assetId'] = asset_id
       asset_data['createdBy'] = current_user.id
       asset_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('AssetMaster', asset_data)
       
       # Retrieve complete asset record with related entities
       return get_asset_by_id(asset_id)
   ```

2. Implement validation logic:
   ```python
   def validate_required_fields(asset_data):
       required_fields = ['assetTag', 'assetName', 'assetType', 
                          'assetCategory', 'assetStatus']
       
       for field in required_fields:
           if field not in asset_data or not asset_data[field]:
               raise ValidationError(f"Field '{field}' is required")
       
       # Validate asset tag uniqueness
       if db.exists('AssetMaster', {'assetTag': asset_data['assetTag']}):
           raise ValidationError("Asset tag must be unique")
   
   def validate_references(asset_data):
       # Validate manufacturer exists
       if 'manufacturerId' in asset_data and asset_data['manufacturerId']:
           if not db.exists('Manufacturer', {'manufacturerId': asset_data['manufacturerId']}):
               raise ValidationError("Referenced manufacturer does not exist")
       
       # Similar validations for model, location, department, custodian
       # ...
   ```

## Frontend Tasks

### UI Components

1. Create Asset Master Form component:
   - Create a multi-section form with tabs or accordion for organizing fields
   - Implement form validation for required fields
   - Add real-time validation feedback
   - Include success/error notifications

2. Create reference data selection components:
   - Dropdown for asset type selection
   - Dropdown for asset category selection
   - Dropdown for asset status selection
   - Dropdown for financial type selection

3. Create entity selection components with search capability:
   - Manufacturer selector with search
   - Model selector (filtered by selected manufacturer)
   - Location selector with hierarchical view
   - Department selector
   - Custodian selector with search

### API Integration

1. Implement service for fetching reference data:
   ```typescript
   async function fetchReferenceData() {
     try {
       const response = await api.get('/api/master/reference-data');
       return response.data;
     } catch (error) {
       console.error('Error fetching reference data:', error);
       throw error;
     }
   }
   ```

2. Implement service for creating asset master:
   ```typescript
   async function createAssetMaster(assetData) {
     try {
       const response = await api.post('/api/master/assets', assetData);
       return response.data;
     } catch (error) {
       console.error('Error creating asset master:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching manufacturers:
   ```typescript
   async function fetchManufacturers(searchQuery = '') {
     try {
       const response = await api.get('/api/master/manufacturers', {
         params: { search: searchQuery }
       });
       return response.data;
     } catch (error) {
       console.error('Error fetching manufacturers:', error);
       throw error;
     }
   }
   ```

4. Implement similar services for models, locations, departments, and users

### User Flows

1. Implement form submission flow:
   ```typescript
   async function handleSubmit(formData) {
     try {
       setSubmitting(true);
       const result = await createAssetMaster(formData);
       setSubmitting(false);
       showSuccessNotification('Asset created successfully');
       navigateToAssetDetails(result.assetId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create asset', error.message);
     }
   }
   ```

2. Implement dynamic model loading based on manufacturer selection:
   ```typescript
   async function handleManufacturerChange(manufacturerId) {
     setSelectedManufacturer(manufacturerId);
     setSelectedModel(null);
     
     if (manufacturerId) {
       try {
         const models = await fetchModelsByManufacturer(manufacturerId);
         setAvailableModels(models);
       } catch (error) {
         console.error('Error fetching models:', error);
         setAvailableModels([]);
       }
     } else {
       setAvailableModels([]);
     }
   }
   ```

3. Implement form validation:
   ```typescript
   function validateForm(formData) {
     const errors = {};
     
     if (!formData.assetTag) {
       errors.assetTag = 'Asset tag is required';
     }
     
     if (!formData.assetName) {
       errors.assetName = 'Asset name is required';
     }
     
     if (!formData.assetType) {
       errors.assetType = 'Asset type is required';
     }
     
     // Additional validations...
     
     return errors;
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Manufacturer, Model, Location, Department, and User entities must be implemented
- Authentication and authorization system must be in place
- API framework must support validation and error handling

### Cross-team Dependencies
- UI/UX team must provide design mockups for the asset creation form
- Database team must create the necessary tables and relationships
- Integration team must provide details for ERP and FAR system references