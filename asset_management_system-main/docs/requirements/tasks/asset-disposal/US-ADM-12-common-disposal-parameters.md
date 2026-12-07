# US-ADM-12: Apply Common Disposal Parameters

**User Story**: As an asset manager, I want to apply common disposal parameters to multiple assets in a batch, so that I can efficiently process similar disposals without repetitive data entry.

## Backend Tasks

### API Endpoints

1. **Create Common Parameters Application Endpoint**
   - Create `PUT /api/asset-disposal/batch/{batchId}/common-parameters` endpoint
   - Accept common parameters: reason, comments, disposal_date, etc.
   - Accept list of asset IDs to apply parameters to
   - Return summary of updated assets

2. **Create Parameter Templates Endpoint**
   - Create `GET /api/asset-disposal/parameter-templates` endpoint
   - Return list of saved parameter templates
   - Support filtering by template type, creator, etc.
   - Include template details and usage statistics

3. **Create Save Template Endpoint**
   - Create `POST /api/asset-disposal/parameter-templates` endpoint
   - Accept template name, description, and parameter values
   - Validate template data
   - Return created template details

### Database Changes

1. **Create Parameter Templates Table**
   - Create table to store reusable parameter templates
   - Fields: id, name, description, parameters (JSON), created_by, created_at, updated_at, usage_count
   - Create migration script for the new table

2. **Create Batch Parameter Application Log Table**
   - Create table to track parameter applications
   - Fields: id, batch_id, parameter_type, parameter_value, applied_to (array of asset IDs), applied_by, applied_at
   - Create migration script for the new table

3. **Add Template Fields to Batch Table**
   - Add template_id field to batch_disposal table
   - Add template_applied_at and template_applied_by fields
   - Create migration script for the new fields

### Business Logic

1. **Implement Common Parameters Application Logic**
   ```
   function applyCommonParameters(batchId, parameters, assetIds) {
     // Validate batch exists
     const batch = getBatchById(batchId);
     if (!batch) {
       throw new NotFoundError('Batch not found');
     }
     
     // Validate parameters
     validateDisposalParameters(parameters);
     
     // Get assets to update
     let assetsToUpdate = [];
     if (assetIds && assetIds.length > 0) {
       // Update specific assets
       assetsToUpdate = getBatchAssetsByIds(batchId, assetIds);
     } else {
       // Update all assets in batch
       assetsToUpdate = getAllBatchAssets(batchId);
     }
     
     if (assetsToUpdate.length === 0) {
       throw new ValidationError('No assets found to update');
     }
     
     // Apply parameters to each asset
     const updatedAssets = [];
     const errors = [];
     
     assetsToUpdate.forEach(asset => {
       try {
         const updatedAsset = updateBatchAsset(batchId, asset.id, {
           ...parameters,
           updated_at: getCurrentTimestamp(),
           updated_by: getCurrentUser().id
         });
         updatedAssets.push(updatedAsset);
       } catch (error) {
         errors.push({
           asset_id: asset.id,
           error: error.message
         });
       }
     });
     
     // Log the parameter application
     logParameterApplication(batchId, parameters, assetIds || 'all', updatedAssets.length);
     
     return {
       success: true,
       updated_count: updatedAssets.length,
       error_count: errors.length,
       errors: errors
     };
   }
   ```

2. **Implement Parameter Template Management Logic**
   ```
   function saveParameterTemplate(templateData) {
     // Validate template data
     validateTemplateData(templateData);
     
     // Check for duplicate name
     const existingTemplate = getTemplateByName(templateData.name);
     if (existingTemplate) {
       throw new ValidationError('Template with this name already exists');
     }
     
     // Create template
     const template = createTemplate({
       name: templateData.name,
       description: templateData.description,
       parameters: templateData.parameters,
       created_by: getCurrentUser().id,
       created_at: getCurrentTimestamp(),
       updated_at: getCurrentTimestamp(),
       usage_count: 0
     });
     
     return template;
   }
   ```

3. **Implement Parameter Validation Logic**
   ```
   function validateDisposalParameters(parameters) {
     const errors = [];
     
     // Validate reason
     if (parameters.reason) {
       const validReasons = getValidDisposalReasons();
       if (!validReasons.includes(parameters.reason)) {
         errors.push('Invalid disposal reason');
       }
     }
     
     // Validate disposal date
     if (parameters.disposal_date) {
       const date = new Date(parameters.disposal_date);
       const now = new Date();
       
       if (isNaN(date.getTime())) {
         errors.push('Invalid disposal date format');
       } else if (date > now) {
         errors.push('Disposal date cannot be in the future');
       }
     }
     
     // Validate comments length
     if (parameters.comments && parameters.comments.length > 1000) {
       errors.push('Comments cannot exceed 1000 characters');
     }
     
     if (errors.length > 0) {
       throw new ValidationError('Parameter validation failed', errors);
     }
     
     return true;
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Common Parameters Panel Component**
   - Create component for selecting and applying common parameters
   - Implement form with fields for reason, comments, disposal date
   - Add asset selection mechanism (all/selected/filtered)
   - Include apply button with confirmation dialog

2. **Create Parameter Templates Component**
   - Create component for managing parameter templates
   - Implement template list with search and filter
   - Add template creation and editing functionality
   - Include template application mechanism

3. **Create Batch Parameters Summary Component**
   - Create component to display summary of applied parameters
   - Implement visual grouping of assets by parameter values
   - Add quick edit functionality for parameter groups
   - Include parameter coverage statistics

4. **Create Parameter Application History Component**
   - Create component to display history of parameter applications
   - Implement timeline view of parameter changes
   - Add filtering by parameter type, user, time
   - Include ability to revert to previous parameter sets

### API Calls

1. **Implement Common Parameters Application**
   - Create service function to call `PUT /api/asset-disposal/batch/{batchId}/common-parameters`
   - Handle validation errors with appropriate user feedback
   - Implement progress tracking for large batches
   - Provide detailed success/error reporting

2. **Implement Parameter Templates Management**
   - Create service functions to retrieve, create, update, and delete templates
   - Implement caching for frequently used templates
   - Handle template validation errors
   - Add usage tracking for templates

3. **Implement Parameter Application History**
   - Create service function to retrieve parameter application history
   - Implement filtering and sorting options
   - Handle loading states with appropriate UI indicators
   - Add functionality to compare different parameter applications

### User Flows

1. **Implement Parameter Selection Flow**
   - Create intuitive parameter selection interface
   - Implement quick-select options for common parameter combinations
   - Add validation with immediate feedback
   - Include parameter preview before application

2. **Implement Asset Selection Flow**
   - Create clear mechanism for selecting assets to apply parameters to
   - Implement filtering options for targeted selection
   - Add selection preview with count and summary
   - Include select all/none and invert selection options

3. **Implement Template Management Flow**
   - Create intuitive template creation and selection process
   - Implement template preview before application
   - Add template sharing and permissions
   - Include template versioning and history

4. **Implement Parameter Application Flow**
   - Create clear application process with confirmation
   - Implement progress indication for large batches
   - Add success/error summary with actionable feedback
   - Include undo functionality for accidental applications

## Dependencies & Assumptions

### Prerequisites

- Batch selection and consolidated view must be implemented
- Disposal reason management system must be in place
- User permission system must support parameter management
- Asset data model must support common disposal parameters

### Cross-team Dependencies

- Business team must provide valid disposal reason list
- UI/UX team must provide mockups for parameter application interfaces
- Data governance team must approve parameter templates structure
- Compliance team must review parameter validation rules

## Implementation Notes

1. The common parameters functionality should focus on efficiency for bulk operations.
2. The UI should make it clear which assets will be affected by parameter application.
3. The system should maintain a detailed history of parameter applications for audit purposes.
4. Parameter templates should be reusable across different disposal batches.
5. The implementation should handle partial success scenarios gracefully.
6. The UI should provide clear feedback on validation issues before parameters are applied.
7. Performance considerations are important, especially for large batches with many assets.
8. The system should prevent conflicting parameter applications by different users simultaneously.
9. Parameter application should be reversible within a certain time window.
10. The implementation should focus on the parameter management aspects, as workflow integration will be handled separately by the existing system.