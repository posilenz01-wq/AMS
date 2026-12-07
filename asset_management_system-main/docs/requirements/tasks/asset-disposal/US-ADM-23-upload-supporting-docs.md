# US-ADM-23: Upload Supporting Documentation

**User Story**: As an asset manager, I want to upload supporting documentation for asset disposals, so that I can maintain complete records and ensure compliance with documentation requirements.

## Backend Tasks

### API Endpoints

1. **Create Document Upload Endpoint**
   - Create `POST /api/asset-disposal/assets/{assetId}/documents` endpoint
   - Support multipart/form-data for file uploads
   - Accept document metadata (type, description, etc.)
   - Return uploaded document details with status

2. **Create Batch Document Upload Endpoint**
   - Create `POST /api/asset-disposal/batch/{batchId}/documents` endpoint
   - Support multiple file uploads in a single request
   - Accept mapping of documents to specific assets in the batch
   - Return batch upload results with status for each document

3. **Create Document Types Endpoint**
   - Create `GET /api/asset-disposal/document-types` endpoint
   - Return list of valid document types for disposal
   - Include description and requirements for each type
   - Support filtering by asset category, value range, etc.

4. **Create Document Validation Endpoint**
   - Create `POST /api/asset-disposal/documents/validate` endpoint
   - Accept document file for pre-upload validation
   - Validate format, size, content, etc.
   - Return validation results with any issues found

### Database Changes

1. **Create Asset Documents Table**
   - Create table to store document metadata
   - Fields: id, asset_id, document_type, file_name, file_path, file_size, mime_type, description, uploaded_by, uploaded_at, status
   - Create migration script for the new table

2. **Create Document Types Table**
   - Create table to store document type definitions
   - Fields: id, name, description, required, allowed_formats, max_size, category, created_at, updated_at
   - Create migration script for the new table

3. **Create Document Validation Rules Table**
   - Create table to store validation rules for documents
   - Fields: id, document_type_id, rule_type, rule_parameters, error_message, created_at, updated_at
   - Create migration script for the new table

### Business Logic

1. **Implement Document Upload Logic**
   ```
   function uploadDocument(assetId, file, metadata) {
     // Validate asset exists
     const asset = getAssetById(assetId);
     if (!asset) {
       throw new NotFoundError('Asset not found');
     }
     
     // Validate document type
     const documentType = getDocumentTypeById(metadata.document_type_id);
     if (!documentType) {
       throw new ValidationError('Invalid document type');
     }
     
     // Validate file format
     if (!isAllowedFormat(file.mimetype, documentType.allowed_formats)) {
       throw new ValidationError(`Invalid file format. Allowed formats: ${documentType.allowed_formats.join(', ')}`);
     }
     
     // Validate file size
     if (file.size > documentType.max_size) {
       throw new ValidationError(`File size exceeds maximum allowed size (${formatFileSize(documentType.max_size)})`);
     }
     
     // Generate file path
     const filePath = generateDocumentPath(assetId, file.originalname);
     
     // Save file to storage
     const savedFile = saveFile(file.buffer, filePath);
     
     // Create document record
     const document = createDocumentRecord({
       asset_id: assetId,
       document_type: documentType.id,
       file_name: file.originalname,
       file_path: savedFile.path,
       file_size: file.size,
       mime_type: file.mimetype,
       description: metadata.description || '',
       uploaded_by: getCurrentUser().id,
       uploaded_at: getCurrentTimestamp(),
       status: 'active'
     });
     
     // Run additional validations if needed
     const validationResults = validateDocumentContent(savedFile.path, documentType);
     
     // Update document status based on validation
     if (validationResults.issues.length > 0) {
       updateDocumentStatus(document.id, 'needs_review', validationResults.issues);
     }
     
     // Log upload for audit
     logDocumentActivity(document.id, 'upload', getCurrentUser().id);
     
     return {
       document: document,
       validation: validationResults
     };
   }
   ```

2. **Implement Batch Document Upload Logic**
   ```
   function uploadBatchDocuments(batchId, files, mappings) {
     // Validate batch exists
     const batch = getBatchById(batchId);
     if (!batch) {
       throw new NotFoundError('Batch not found');
     }
     
     // Get assets in batch
     const batchAssets = getBatchAssets(batchId);
     const assetIds = batchAssets.map(asset => asset.id);
     
     // Validate mappings
     validateDocumentMappings(mappings, assetIds, files);
     
     // Process each file
     const results = [];
     
     for (const mapping of mappings) {
       const file = files.find(f => f.fieldname === mapping.file_field);
       
       if (!file) {
         results.push({
           asset_id: mapping.asset_id,
           success: false,
           error: 'File not found in request'
         });
         continue;
       }
       
       try {
         // Upload document for this asset
         const uploadResult = uploadDocument(mapping.asset_id, file, mapping.metadata);
         
         results.push({
           asset_id: mapping.asset_id,
           document_id: uploadResult.document.id,
           success: true,
           validation: uploadResult.validation
         });
       } catch (error) {
         results.push({
           asset_id: mapping.asset_id,
           success: false,
           error: error.message
         });
       }
     }
     
     return {
       batch_id: batchId,
       total: mappings.length,
       successful: results.filter(r => r.success).length,
       failed: results.filter(r => !r.success).length,
       results: results
     };
   }
   ```

3. **Implement Document Validation Logic**
   ```
   function validateDocumentContent(filePath, documentType) {
     const issues = [];
     
     // Get validation rules for document type
     const validationRules = getDocumentValidationRules(documentType.id);
     
     // Apply each validation rule
     for (const rule of validationRules) {
       try {
         const validationResult = applyValidationRule(filePath, rule);
         
         if (!validationResult.valid) {
           issues.push({
             rule: rule.rule_type,
             message: rule.error_message,
             details: validationResult.details
           });
         }
       } catch (error) {
         issues.push({
           rule: rule.rule_type,
           message: 'Validation error',
           details: error.message
         });
       }
     }
     
     return {
       valid: issues.length === 0,
       issues: issues
     };
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Document Upload Component**
   - Create component for uploading documents
   - Implement file selection with drag-and-drop support
   - Add document type selection and metadata input
   - Include upload progress indicator and status feedback

2. **Create Batch Document Upload Component**
   - Create component for uploading multiple documents
   - Implement file mapping to specific assets
   - Add bulk metadata application
   - Include batch upload progress and summary

3. **Create Document Preview Component**
   - Create component for previewing documents before upload
   - Implement preview for different file types (PDF, images, etc.)
   - Add file information display
   - Include validation feedback

4. **Create Document Type Selection Component**
   - Create component for selecting document types
   - Implement filtering by category
   - Add information tooltips for each type
   - Include required document indicators

### API Calls

1. **Implement Document Upload**
   - Create service function to call `POST /api/asset-disposal/assets/{assetId}/documents`
   - Handle file preparation and multipart form data
   - Implement upload progress tracking
   - Add error handling with appropriate user feedback

2. **Implement Batch Document Upload**
   - Create service function to call `POST /api/asset-disposal/batch/{batchId}/documents`
   - Handle multiple file preparation and mapping
   - Implement batch progress tracking
   - Add detailed error reporting for failed uploads

3. **Implement Document Types Retrieval**
   - Create service function to call `GET /api/asset-disposal/document-types`
   - Implement filtering by asset properties
   - Handle loading states with appropriate UI indicators
   - Add caching for performance optimization

4. **Implement Document Validation**
   - Create service function to call `POST /api/asset-disposal/documents/validate`
   - Handle pre-upload validation requests
   - Implement validation feedback display
   - Add guidance for resolving validation issues

### User Flows

1. **Implement Single Document Upload Flow**
   - Create intuitive document upload process
   - Implement document type selection with guidance
   - Add metadata input with validation
   - Include success confirmation and next steps

2. **Implement Batch Document Upload Flow**
   - Create clear batch upload process
   - Implement document-to-asset mapping interface
   - Add bulk operations for common metadata
   - Include batch summary and error resolution

3. **Implement Document Validation Flow**
   - Create real-time validation feedback
   - Implement issue highlighting and explanations
   - Add guidance for resolving common issues
   - Include override options for warnings (with notes)

4. **Implement Upload Management Flow**
   - Create upload history and status tracking
   - Implement retry functionality for failed uploads
   - Add document replacement workflow
   - Include upload cancellation handling

## Dependencies & Assumptions

### Prerequisites

- File storage system must be configured and accessible
- Asset data model must support document references
- Document type definitions must be established
- User permission system must support document management

### Cross-team Dependencies

- Compliance team must provide document type requirements
- UI/UX team must provide mockups for upload interfaces
- Infrastructure team must ensure adequate storage capacity
- Security team must review file handling procedures

## Implementation Notes

1. The document upload system should support a wide range of file formats, with appropriate validation for each.
2. The UI should provide clear feedback on upload progress and validation issues.
3. The system should handle large files efficiently, with chunked uploads if necessary.
4. Document storage should follow security best practices, with appropriate access controls.
5. The implementation should consider integration with document management systems if applicable.
6. The batch upload functionality should be optimized for efficiency when handling multiple files.
7. The system should maintain metadata about uploaded documents for search and compliance purposes.
8. Document validation should balance thoroughness with user experience.
9. The UI should guide users to upload the correct documents based on asset properties and disposal context.
10. The implementation should focus on the document upload functionality, as workflow integration will be handled separately by the existing system.