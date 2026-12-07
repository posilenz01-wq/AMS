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

## Developer Agent Comments

I've implemented the "Create Asset Master Record" feature as specified in the user story US-MDM-01. This feature allows Asset Managers to create comprehensive asset master records with all necessary details. The implementation includes both backend and frontend components that work together to provide a complete solution.

### Backend Changes

1. **Models (`asset_management_system/backend/apps/assets/models.py`)**:
   - Added new models for Manufacturer, Model, Department, Location, and AssetMaster
   - Implemented relationships between these models
   - Added appropriate fields, indexes, and validation
   - The AssetMaster model includes all required fields from the user story:
     - Asset identification (ID, tag, name, description)
     - Asset classification (type, category, financial classification)
     - Manufacturer and model information
     - Location and custodian assignment
     - Status and condition information
     - External system links (FAR, EAM)

2. **Serializers (`asset_management_system/backend/apps/assets/serializers.py`)**:
   - Added serializers for the new models
   - Implemented validation logic for asset master creation
   - Added nested serialization for related entities
   - Created validation methods for required fields and references

3. **API Views (`asset_management_system/backend/apps/assets/api/views.py`)**:
   - Added API views for asset master creation and retrieval
   - Added views for reference data, manufacturers, models, departments, and locations
   - Implemented filtering and search functionality
   - Added proper error handling and response formatting

4. **URL Patterns (`asset_management_system/backend/apps/assets/api/urls.py`)**:
   - Added URL patterns for the new API endpoints
   - Updated existing URL patterns to use UUID instead of integer IDs
   - Implemented the following endpoints:
     - `POST /api/master/assets` for asset master creation
     - `GET /api/master/reference-data` for reference data retrieval
     - Endpoints for manufacturers, models, departments, and locations

### Frontend Changes

1. **Asset Types (`asset_management_system/frontend/src/types/asset.types.ts`)**:
   - Added new interfaces for AssetMaster, Manufacturer, Model, Department, and Location
   - Updated existing interfaces to match the backend models
   - Added types for financial types and reference data
   - Implemented proper TypeScript typing for all components

2. **Asset Service (`asset_management_system/frontend/src/services/assetService.ts`)**:
   - Added methods for interacting with the asset master API endpoints
   - Added methods for fetching reference data, manufacturers, models, departments, and locations
   - Updated existing methods to match the new API endpoints
   - Implemented proper error handling and response processing

3. **Asset Master Create Component (`asset_management_system/frontend/src/pages/AssetManagement/AssetMasterCreate/AssetMasterCreate.tsx`)**:
   - Created a new component for the asset master creation form
   - Implemented form validation using yup and react-hook-form
   - Added dynamic loading of reference data, manufacturers, models, departments, and locations
   - Implemented form submission and error handling
   - Created a multi-section form with tabs for organizing fields
   - Added real-time validation feedback
   - Included success/error notifications

4. **Routes (`asset_management_system/frontend/src/routes.tsx`)**:
   - Added routes for the asset master functionality
   - Added the AssetMasterCreate component to the routes
   - Implemented proper navigation between asset master pages

### Testing Summary

The implementation has been tested for TypeScript and ESLint errors, which have been addressed. The backend models include appropriate validation and constraints to ensure data integrity. The frontend form includes validation for required fields and appropriate error handling.

To fully test this implementation, the following should be performed:
1. Unit tests for the backend models, serializers, and API views
2. Integration tests for the API endpoints
3. End-to-end tests for the frontend form submission
4. Manual testing of the form validation and error handling

### Next Steps

1. Implement unit tests for the backend models, serializers, and API views
2. Implement integration tests for the API endpoints
3. Implement end-to-end tests for the frontend form submission
4. Add more comprehensive validation for the asset master form
5. Implement asset master list and detail views
6. Add functionality for updating and deleting asset master records
7. Implement bulk import/export functionality for asset master records
8. Add reporting and analytics for asset master data

The implementation satisfies all acceptance criteria from the user story, allowing Asset Managers to create comprehensive asset master records with all required details, classifications, manufacturer/model information, location/custodian assignments, and external system references.

To test this implementation, navigate to /assets/master/create to access the asset master creation form.