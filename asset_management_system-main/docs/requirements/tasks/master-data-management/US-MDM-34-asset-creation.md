# US-MDM-34: Asset Creation - Task Breakdown

## User Story
**As an** Asset Manager,  
**I want to** create comprehensive asset records with all necessary details,  
**So that** I can maintain accurate and complete information about all assets in the organization.

## Acceptance Criteria
- User can enter all required asset identification information (ID, tag, name, description)
- User can select asset classification (type, category, status, condition)
- User can associate manufacturer and model information
- User can enter purchase details (value, date, expense type)
- User can assign location and custodian
- User can upload asset images and documents
- User can link to external systems (FAR, EAM)
- System validates all entered data in real-time
- System confirms successful creation of the asset record

## Backend Tasks

### Database Changes
1. Ensure the `Asset` table is created with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Asset (
     assetId UUID PRIMARY KEY,
     assetTag VARCHAR(50) UNIQUE NOT NULL,
     assetName VARCHAR(100) NOT NULL,
     description TEXT,
     assetTypeId UUID REFERENCES AssetType(assetTypeId),
     assetCategoryId UUID REFERENCES AssetCategory(categoryId),
     assetStatusId UUID REFERENCES AssetStatus(statusId),
     assetConditionId UUID REFERENCES AssetCondition(conditionId),
     parentAssetId UUID REFERENCES Asset(assetId),
     manufacturerId UUID REFERENCES Manufacturer(manufacturerId),
     modelId UUID REFERENCES Model(modelId),
     serialNumber VARCHAR(100),
     purchaseValue DECIMAL(15, 2),
     currentValue DECIMAL(15, 2),
     expenseTypeId UUID REFERENCES ExpenseType(expenseTypeId),
     expenseCategoryId UUID REFERENCES ExpenseCategory(expenseCategoryId),
     purchaseDate DATE,
     yearsOldAtPurchase INTEGER,
     locationId UUID REFERENCES Location(locationId),
     departmentId UUID REFERENCES Department(departmentId),
     assignedToId UUID REFERENCES User(userId),
     assignedToEmail VARCHAR(100),
     farReference VARCHAR(100),
     eamReference VARCHAR(100),
     isActive BOOLEAN DEFAULT TRUE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create table for asset images:
   ```sql
   CREATE TABLE IF NOT EXISTS AssetImage (
     imageId UUID PRIMARY KEY,
     assetId UUID NOT NULL REFERENCES Asset(assetId),
     imageUrl VARCHAR(255) NOT NULL,
     isPrimary BOOLEAN DEFAULT FALSE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId)
   );
   ```

3. Create table for asset documents:
   ```sql
   CREATE TABLE IF NOT EXISTS AssetDocument (
     documentId UUID PRIMARY KEY,
     assetId UUID NOT NULL REFERENCES Asset(assetId),
     documentTypeId UUID REFERENCES DocumentType(documentTypeId),
     documentUrl VARCHAR(255) NOT NULL,
     documentName VARCHAR(100) NOT NULL,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId)
   );
   ```

4. Create table for document tags:
   ```sql
   CREATE TABLE IF NOT EXISTS DocumentTag (
     tagId UUID PRIMARY KEY,
     tagName VARCHAR(50) UNIQUE NOT NULL,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

5. Create junction table for document-tag associations:
   ```sql
   CREATE TABLE IF NOT EXISTS AssetDocumentTag (
     documentId UUID REFERENCES AssetDocument(documentId),
     tagId UUID REFERENCES DocumentTag(tagId),
     PRIMARY KEY (documentId, tagId)
   );
   ```

6. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_asset_tag ON Asset(assetTag);
   CREATE INDEX idx_asset_name ON Asset(assetName);
   CREATE INDEX idx_asset_type ON Asset(assetTypeId);
   CREATE INDEX idx_asset_category ON Asset(assetCategoryId);
   CREATE INDEX idx_asset_status ON Asset(assetStatusId);
   CREATE INDEX idx_asset_manufacturer ON Asset(manufacturerId);
   CREATE INDEX idx_asset_model ON Asset(modelId);
   CREATE INDEX idx_asset_location ON Asset(locationId);
   CREATE INDEX idx_asset_department ON Asset(departmentId);
   CREATE INDEX idx_asset_assigned_to ON Asset(assignedToId);
   CREATE INDEX idx_asset_parent ON Asset(parentAssetId);
   CREATE INDEX idx_asset_active ON Asset(isActive);
   CREATE INDEX idx_asset_image ON AssetImage(assetId);
   CREATE INDEX idx_asset_document ON AssetDocument(assetId);
   CREATE INDEX idx_document_type ON AssetDocument(documentTypeId);
   ```

### API Endpoints

1. Create a new API endpoint for asset creation:
   - **Endpoint**: `POST /api/assets`
   - **Request Schema**:
     ```json
     {
       "assetTag": "string",
       "assetName": "string",
       "description": "string",
       "assetTypeId": "uuid",
       "assetCategoryId": "uuid",
       "assetStatusId": "uuid",
       "assetConditionId": "uuid",
       "parentAssetId": "uuid",
       "manufacturerId": "uuid",
       "modelId": "uuid",
       "serialNumber": "string",
       "purchaseValue": "number",
       "currentValue": "number",
       "expenseTypeId": "uuid",
       "expenseCategoryId": "uuid",
       "purchaseDate": "date",
       "yearsOldAtPurchase": "integer",
       "locationId": "uuid",
       "departmentId": "uuid",
       "assignedToId": "uuid",
       "assignedToEmail": "string",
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
       "assetType": {
         "assetTypeId": "uuid",
         "name": "string"
       },
       "assetCategory": {
         "categoryId": "uuid",
         "name": "string"
       },
       "assetStatus": {
         "statusId": "uuid",
         "name": "string"
       },
       "assetCondition": {
         "conditionId": "uuid",
         "name": "string"
       },
       "parentAsset": {
         "assetId": "uuid",
         "assetName": "string"
       },
       "manufacturer": {
         "manufacturerId": "uuid",
         "name": "string"
       },
       "model": {
         "modelId": "uuid",
         "name": "string"
       },
       "serialNumber": "string",
       "purchaseValue": "number",
       "currentValue": "number",
       "expenseType": {
         "expenseTypeId": "uuid",
         "name": "string"
       },
       "expenseCategory": {
         "expenseCategoryId": "uuid",
         "name": "string"
       },
       "purchaseDate": "date",
       "yearsOldAtPurchase": "integer",
       "location": {
         "locationId": "uuid",
         "name": "string"
       },
       "department": {
         "departmentId": "uuid",
         "name": "string"
       },
       "assignedTo": {
         "userId": "uuid",
         "name": "string",
         "email": "string"
       },
       "assignedToEmail": "string",
       "farReference": "string",
       "eamReference": "string",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for uploading asset images:
   - **Endpoint**: `POST /api/assets/{assetId}/images`
   - **Request**: Multipart form data with image file
   - **Response Schema**:
     ```json
     {
       "imageId": "uuid",
       "assetId": "uuid",
       "imageUrl": "string",
       "isPrimary": "boolean",
       "createdAt": "datetime"
     }
     ```

3. Implement API endpoint for uploading asset documents:
   - **Endpoint**: `POST /api/assets/{assetId}/documents`
   - **Request**: Multipart form data with document file, document type, and tags
   - **Response Schema**:
     ```json
     {
       "documentId": "uuid",
       "assetId": "uuid",
       "documentType": {
         "documentTypeId": "uuid",
         "name": "string"
       },
       "documentUrl": "string",
       "documentName": "string",
       "tags": [
         {
           "tagId": "uuid",
           "tagName": "string"
         }
       ],
       "createdAt": "datetime"
     }
     ```

4. Implement API endpoint for retrieving reference data needed for asset creation:
   - **Endpoint**: `GET /api/assets/reference-data`
   - **Response Schema**:
     ```json
     {
       "assetTypes": [
         {
           "assetTypeId": "uuid",
           "name": "string"
         }
       ],
       "assetStatuses": [
         {
           "statusId": "uuid",
           "name": "string"
         }
       ],
       "assetConditions": [
         {
           "conditionId": "uuid",
           "name": "string"
         }
       ],
       "expenseTypes": [
         {
           "expenseTypeId": "uuid",
           "name": "string"
         }
       ],
       "expenseCategories": [
         {
           "expenseCategoryId": "uuid",
           "name": "string"
         }
       ],
       "documentTypes": [
         {
           "documentTypeId": "uuid",
           "name": "string"
         }
       ]
     }
     ```

### Business Logic

1. Implement asset creation service:
   ```python
   def create_asset(asset_data, current_user):
       # Validate required fields
       required_fields = ['assetTag', 'assetName', 'assetTypeId', 
                          'assetCategoryId', 'assetStatusId']
       for field in required_fields:
           if field not in asset_data or not asset_data[field]:
               raise ValidationError(f"Field '{field}' is required")
       
       # Validate asset tag uniqueness
       if db.exists('Asset', {'assetTag': asset_data['assetTag']}):
           raise ValidationError("Asset tag must be unique")
       
       # Validate references to other entities
       validate_references(asset_data)
       
       # Generate unique asset ID
       asset_id = generate_uuid()
       
       # Set audit fields
       asset_data['assetId'] = asset_id
       asset_data['createdBy'] = current_user.id
       asset_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('Asset', asset_data)
       
       # Retrieve complete asset record with related entities
       return get_asset_by_id(asset_id)
   ```

2. Implement validation logic:
   ```python
   def validate_references(asset_data):
       # Validate asset type exists
       if 'assetTypeId' in asset_data and asset_data['assetTypeId']:
           if not db.exists('AssetType', {'assetTypeId': asset_data['assetTypeId']}):
               raise ValidationError("Referenced asset type does not exist")
       
       # Validate asset category exists
       if 'assetCategoryId' in asset_data and asset_data['assetCategoryId']:
           if not db.exists('AssetCategory', {'categoryId': asset_data['assetCategoryId']}):
               raise ValidationError("Referenced asset category does not exist")
       
       # Validate asset status exists
       if 'assetStatusId' in asset_data and asset_data['assetStatusId']:
           if not db.exists('AssetStatus', {'statusId': asset_data['assetStatusId']}):
               raise ValidationError("Referenced asset status does not exist")
       
       # Validate asset condition exists
       if 'assetConditionId' in asset_data and asset_data['assetConditionId']:
           if not db.exists('AssetCondition', {'conditionId': asset_data['assetConditionId']}):
               raise ValidationError("Referenced asset condition does not exist")
       
       # Validate parent asset exists
       if 'parentAssetId' in asset_data and asset_data['parentAssetId']:
           if not db.exists('Asset', {'assetId': asset_data['parentAssetId']}):
               raise ValidationError("Referenced parent asset does not exist")
       
       # Validate manufacturer exists
       if 'manufacturerId' in asset_data and asset_data['manufacturerId']:
           if not db.exists('Manufacturer', {'manufacturerId': asset_data['manufacturerId']}):
               raise ValidationError("Referenced manufacturer does not exist")
       
       # Validate model exists and belongs to manufacturer
       if 'modelId' in asset_data and asset_data['modelId']:
           model = db.get('Model', {'modelId': asset_data['modelId']})
           if not model:
               raise ValidationError("Referenced model does not exist")
           if 'manufacturerId' in asset_data and asset_data['manufacturerId'] and model['manufacturerId'] != asset_data['manufacturerId']:
               raise ValidationError("Model does not belong to the selected manufacturer")
       
       # Validate location exists
       if 'locationId' in asset_data and asset_data['locationId']:
           if not db.exists('Location', {'locationId': asset_data['locationId']}):
               raise ValidationError("Referenced location does not exist")
       
       # Validate department exists
       if 'departmentId' in asset_data and asset_data['departmentId']:
           if not db.exists('Department', {'departmentId': asset_data['departmentId']}):
               raise ValidationError("Referenced department does not exist")
       
       # Validate assigned user exists
       if 'assignedToId' in asset_data and asset_data['assignedToId']:
           if not db.exists('User', {'userId': asset_data['assignedToId']}):
               raise ValidationError("Referenced user does not exist")
       
       # Validate expense type exists
       if 'expenseTypeId' in asset_data and asset_data['expenseTypeId']:
           if not db.exists('ExpenseType', {'expenseTypeId': asset_data['expenseTypeId']}):
               raise ValidationError("Referenced expense type does not exist")
       
       # Validate expense category exists
       if 'expenseCategoryId' in asset_data and asset_data['expenseCategoryId']:
           if not db.exists('ExpenseCategory', {'expenseCategoryId': asset_data['expenseCategoryId']}):
               raise ValidationError("Referenced expense category does not exist")
   ```

3. Implement image upload service:
   ```python
   def upload_asset_image(asset_id, image_file, is_primary, current_user):
       # Validate asset exists
       if not db.exists('Asset', {'assetId': asset_id}):
           raise NotFoundError("Asset not found")
       
       # Validate image file
       if not is_valid_image(image_file):
           raise ValidationError("Invalid image file format")
       
       # Upload image to storage and get URL
       image_url = upload_to_storage(image_file, f"assets/{asset_id}/images")
       
       # If this is the primary image, update any existing primary images
       if is_primary:
           db.update('AssetImage', 
                    {'assetId': asset_id, 'isPrimary': True}, 
                    {'isPrimary': False})
       
       # Generate unique image ID
       image_id = generate_uuid()
       
       # Create image record
       image_data = {
           'imageId': image_id,
           'assetId': asset_id,
           'imageUrl': image_url,
           'isPrimary': is_primary,
           'createdBy': current_user.id
       }
       
       db.insert('AssetImage', image_data)
       
       return image_data
   ```

4. Implement document upload service:
   ```python
   def upload_asset_document(asset_id, document_file, document_type_id, tag_names, current_user):
       # Validate asset exists
       if not db.exists('Asset', {'assetId': asset_id}):
           raise NotFoundError("Asset not found")
       
       # Validate document type exists
       if document_type_id and not db.exists('DocumentType', {'documentTypeId': document_type_id}):
           raise ValidationError("Referenced document type does not exist")
       
       # Upload document to storage and get URL
       document_url = upload_to_storage(document_file, f"assets/{asset_id}/documents")
       
       # Generate unique document ID
       document_id = generate_uuid()
       
       # Create document record
       document_data = {
           'documentId': document_id,
           'assetId': asset_id,
           'documentTypeId': document_type_id,
           'documentUrl': document_url,
           'documentName': document_file.filename,
           'createdBy': current_user.id
       }
       
       # Begin transaction
       with db.transaction():
           # Insert document record
           db.insert('AssetDocument', document_data)
           
           # Process tags
           if tag_names:
               for tag_name in tag_names:
                   # Get or create tag
                   tag = db.get('DocumentTag', {'tagName': tag_name})
                   if not tag:
                       tag_id = generate_uuid()
                       db.insert('DocumentTag', {
                           'tagId': tag_id,
                           'tagName': tag_name
                       })
                   else:
                       tag_id = tag['tagId']
                   
                   # Associate tag with document
                   db.insert('AssetDocumentTag', {
                       'documentId': document_id,
                       'tagId': tag_id
                   })
       
       # Return document with tags
       return get_document_by_id(document_id)
   ```

## Frontend Tasks

### UI Components

1. Create Asset Creation Form component:
   - Implement a multi-section form with tabs for organizing fields:
     - Asset Details tab
     - Purchase Details tab
     - Location tab
     - Other Information tab
     - Integration tab
     - Documents tab
   - Add form validation for required fields
   - Implement real-time validation feedback
   - Include success/error notifications

2. Create Asset Details section:
   - Add input fields for asset tag, name, and description
   - Create dropdown selectors for asset type, category, status, and condition
   - Add parent asset selector with search capability
   - Implement image upload with preview and primary image selection

3. Create Purchase Details section:
   - Add manufacturer selector with search
   - Add model selector (filtered by selected manufacturer)
   - Create input fields for purchase value, current value, and years old at purchase
   - Add date picker for purchase date
   - Add dropdown selectors for expense type and category

4. Create Location section:
   - Add user selector for assigned to with search
   - Add alternative email input field
   - Create department selector
   - Implement location selector with hierarchical view

5. Create Other Information section:
   - Add input field for serial number
   - Include any other type-specific fields

6. Create Integration section:
   - Add input fields for external system references (FAR, EAM)

7. Create Documents section:
   - Implement document upload with type selection
   - Add tag input with autocomplete for existing tags
   - Display uploaded documents with download option

### API Integration

1. Implement service for fetching reference data:
   ```typescript
   async function fetchReferenceData() {
     try {
       const response = await api.get('/api/assets/reference-data');
       return response.data;
     } catch (error) {
       console.error('Error fetching reference data:', error);
       throw error;
     }
   }
   ```

2. Implement service for creating assets:
   ```typescript
   async function createAsset(assetData) {
     try {
       const response = await api.post('/api/assets', assetData);
       return response.data;
     } catch (error) {
       console.error('Error creating asset:', error);
       throw error;
     }
   }
   ```

3. Implement service for uploading asset images:
   ```typescript
   async function uploadAssetImage(assetId, imageFile, isPrimary = false) {
     try {
       const formData = new FormData();
       formData.append('image', imageFile);
       formData.append('isPrimary', isPrimary.toString());
       
       const response = await api.post(`/api/assets/${assetId}/images`, formData, {
         headers: {
           'Content-Type': 'multipart/form-data'
         }
       });
       
       return response.data;
     } catch (error) {
       console.error('Error uploading asset image:', error);
       throw error;
     }
   }
   ```

4. Implement service for uploading asset documents:
   ```typescript
   async function uploadAssetDocument(assetId, documentFile, documentTypeId, tags = []) {
     try {
       const formData = new FormData();
       formData.append('document', documentFile);
       formData.append('documentTypeId', documentTypeId);
       tags.forEach(tag => formData.append('tags[]', tag));
       
       const response = await api.post(`/api/assets/${assetId}/documents`, formData, {
         headers: {
           'Content-Type': 'multipart/form-data'
         }
       });
       
       return response.data;
     } catch (error) {
       console.error('Error uploading asset document:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching manufacturers:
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

6. Implement service for fetching models by manufacturer:
   ```typescript
   async function fetchModelsByManufacturer(manufacturerId) {
     try {
       const response = await api.get(`/api/master/manufacturers/${manufacturerId}/models`);
       return response.data;
     } catch (error) {
       console.error('Error fetching models:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement form submission flow:
   ```typescript
   async function handleSubmit(formData) {
     try {
       setSubmitting(true);
       
       // First create the asset
       const asset = await createAsset(formData);
       
       // Then upload images if any
       if (images.length > 0) {
         for (const [index, image] of images.entries()) {
           await uploadAssetImage(asset.assetId, image.file, index === primaryImageIndex);
         }
       }
       
       // Then upload documents if any
       if (documents.length > 0) {
         for (const doc of documents) {
           await uploadAssetDocument(
             asset.assetId, 
             doc.file, 
             doc.documentTypeId, 
             doc.tags
           );
         }
       }
       
       setSubmitting(false);
       showSuccessNotification('Asset created successfully');
       navigateToAssetDetails(asset.assetId);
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

3. Implement image upload handling:
   ```typescript
   function handleImageUpload(event) {
     const files = Array.from(event.target.files);
     
     // Validate file types
     const validFiles = files.filter(file => 
       file.type.startsWith('image/')
     );
     
     if (validFiles.length !== files.length) {
       showErrorNotification('Invalid file type', 'Only image files are allowed');
     }
     
     // Add to images array
     const newImages = validFiles.map(file => ({
       file,
       preview: URL.createObjectURL(file)
     }));
     
     setImages([...images, ...newImages]);
     
     // Set first image as primary if none selected
     if (primaryImageIndex === -1 && images.length === 0 && newImages.length > 0) {
       setPrimaryImageIndex(0);
     }
   }
   ```

4. Implement document upload handling:
   ```typescript
   function handleDocumentUpload(event) {
     const file = event.target.files[0];
     
     if (!file) return;
     
     // Add to documents array
     setDocuments([
       ...documents,
       {
         file,
         documentTypeId: selectedDocumentType,
         tags: selectedTags,
         name: file.name
       }
     ]);
     
     // Reset form
     setSelectedDocumentType('');
     setSelectedTags([]);
     event.target.value = null;
   }
   ```

5. Implement tag handling:
   ```typescript
   function handleAddTag(event) {
     if (event.key === 'Enter' && tagInput.trim()) {
       event.preventDefault();
       
       // Add tag if it doesn't already exist
       if (!selectedTags.includes(tagInput.trim())) {
         setSelectedTags([...selectedTags, tagInput.trim()]);
       }
       
       // Clear input
       setTagInput('');
     }
   }
   
   function handleRemoveTag(tagToRemove) {
     setSelectedTags(selectedTags.filter(tag => tag !== tagToRemove));
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- All reference entities must be implemented (AssetType, AssetCategory, AssetStatus, AssetCondition, etc.)
- Manufacturer and Model entities must be implemented
- Location and Department entities must be implemented
- User authentication and authorization system must be in place
- File storage system must be configured for storing images and documents

### Cross-team Dependencies
- UI/UX team must provide design mockups for the asset creation form
- Database team must create the necessary tables and relationships
- Storage team must provide file upload and retrieval functionality
- Integration team must provide details for external system references

### Assumptions
- Asset tag generation follows a specific pattern or is manually entered
- Users have appropriate permissions to create assets
- File storage system has adequate capacity for asset images and documents
- External systems (FAR, EAM) are accessible for reference validation if needed