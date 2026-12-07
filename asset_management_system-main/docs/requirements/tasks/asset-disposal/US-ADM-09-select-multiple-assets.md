# US-ADM-09: Select Multiple Assets for Disposal

**User Story**: As an asset manager, I want to select multiple assets for disposal, so that I can process them as a batch.

## Backend Tasks

### API Endpoints

1. **Enhance Asset Search Endpoint for Multi-Selection**
   - Update `GET /api/asset-disposal/search` endpoint to support multi-selection parameters
   - Add pagination with higher limits for batch processing
   - Include selection state persistence across pagination

2. **Create Batch Selection Storage Endpoint**
   - Create `POST /api/asset-disposal/batch/selection` endpoint to save selected assets
   - Create `GET /api/asset-disposal/batch/selection` endpoint to retrieve current selection
   - Create `DELETE /api/asset-disposal/batch/selection` endpoint to clear selection

3. **Create Batch Validation Endpoint**
   - Create `POST /api/asset-disposal/batch/validate` endpoint to validate selected assets
   - Check eligibility of all selected assets for disposal
   - Return validation results with any issues identified

### Database Changes

1. **Create Batch Selection Table**
   - Create table to store temporary batch selections
   - Fields: id, user_id, session_id, asset_id, selected_at, batch_id
   - Create migration script for the new table

2. **Create Batch Processing Table**
   - Create table to track batch disposal processes
   - Fields: id, user_id, name, description, asset_count, status, created_at, updated_at
   - Create migration script for the new table

3. **Update Asset Table with Batch Reference**
   - Add `batch_disposal_id` (foreign key) field to the asset disposal table
   - Create migration script for the table update

### Business Logic

1. **Implement Batch Selection Logic**
   ```
   function saveAssetBatchSelection(userId, assetIds, batchId = null) {
     // Create a new batch if none exists
     if (!batchId) {
       batchId = createBatchProcess({
         user_id: userId,
         name: `Batch Disposal ${new Date().toISOString()}`,
         asset_count: assetIds.length,
         status: 'SELECTION'
       });
     }
     
     // Clear existing selections for this batch
     clearBatchSelections(userId, batchId);
     
     // Save new selections
     assetIds.forEach(assetId => {
       createBatchSelection({
         user_id: userId,
         session_id: getSessionId(),
         asset_id: assetId,
         selected_at: new Date(),
         batch_id: batchId
       });
     });
     
     return {
       batch_id: batchId,
       asset_count: assetIds.length
     };
   }
   ```

2. **Implement Batch Validation Logic**
   ```
   function validateBatchSelection(batchId) {
     const selections = getBatchSelections(batchId);
     const assetIds = selections.map(s => s.asset_id);
     
     const validationResults = {
       valid: [],
       invalid: [],
       warnings: []
     };
     
     assetIds.forEach(assetId => {
       try {
         const eligibility = checkAssetDisposalEligibility(assetId);
         
         if (eligibility.eligible) {
           validationResults.valid.push({
             asset_id: assetId,
             asset: getAssetBasicInfo(assetId)
           });
         } else {
           validationResults.invalid.push({
             asset_id: assetId,
             asset: getAssetBasicInfo(assetId),
             reasons: eligibility.blockers
           });
         }
       } catch (error) {
         validationResults.invalid.push({
           asset_id: assetId,
           asset: getAssetBasicInfo(assetId),
           reasons: ['Error validating asset: ' + error.message]
         });
       }
     });
     
     // Update batch status based on validation
     updateBatchProcess(batchId, {
       status: validationResults.invalid.length > 0 ? 'VALIDATION_FAILED' : 'VALIDATED'
     });
     
     return validationResults;
   }
   ```

3. **Implement Selection Management Logic**
   ```
   function getBatchSelectionSummary(userId, batchId = null) {
     const query = {
       user_id: userId
     };
     
     if (batchId) {
       query.batch_id = batchId;
     }
     
     const selections = getBatchSelectionsByQuery(query);
     const assetIds = selections.map(s => s.asset_id);
     
     const assets = getAssetsByIds(assetIds);
     const assetTypes = groupAssetsByType(assets);
     const assetLocations = groupAssetsByLocation(assets);
     
     return {
       count: selections.length,
       batch_id: batchId,
       asset_types: assetTypes,
       asset_locations: assetLocations,
       selections: selections.map(s => ({
         ...s,
         asset: assets.find(a => a.id === s.asset_id)
       }))
     };
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Multi-Select Asset Search Component**
   - Enhance existing search component with multi-selection capability
   - Add checkboxes for selection in search results
   - Implement "Select All" and "Clear Selection" functionality
   - Add selection counter with visual feedback

2. **Create Batch Selection Management Component**
   - Create component to display and manage selected assets
   - Implement remove functionality for individual assets
   - Add batch actions (validate, proceed, clear all)
   - Include summary statistics of selected assets

3. **Create Batch Validation Results Component**
   - Create component to display validation results
   - Implement grouping of valid and invalid assets
   - Add detailed error messages for invalid assets
   - Include actions to resolve validation issues

4. **Create Batch Process Navigation Component**
   - Create step indicator for the batch process
   - Implement navigation between batch process steps
   - Add progress tracking and completion status

### API Calls

1. **Implement Enhanced Search with Selection**
   - Update service function for `GET /api/asset-disposal/search`
   - Add selection state management
   - Handle pagination with selection persistence

2. **Implement Batch Selection Management**
   - Create service functions for batch selection endpoints
   - Implement selection state synchronization with server
   - Handle session management for selections

3. **Implement Batch Validation**
   - Create service function to call `POST /api/asset-disposal/batch/validate`
   - Handle validation results processing
   - Implement error handling and user feedback

### User Flows

1. **Implement Multi-Selection Search Flow**
   - Create intuitive search interface with clear selection indicators
   - Implement keyboard shortcuts for efficient selection
   - Add filters specifically useful for batch selection
   - Provide real-time feedback on selection count

2. **Implement Batch Review Flow**
   - Create review screen for selected assets before proceeding
   - Implement sorting and filtering of selected assets
   - Add ability to remove assets from selection
   - Include summary statistics and grouping options

3. **Implement Validation Flow**
   - Create validation step with clear feedback
   - Implement handling of validation failures
   - Add options to resolve or skip invalid assets
   - Provide guidance on fixing validation issues

4. **Implement Batch Process Navigation**
   - Create intuitive navigation between batch process steps
   - Implement state persistence across steps
   - Add confirmation when abandoning a batch process
   - Include progress tracking and completion indicators

## Dependencies & Assumptions

### Prerequisites

- Single asset disposal process must be implemented
- Asset search functionality must be in place
- Asset eligibility checking must be implemented

### Cross-team Dependencies

- UI/UX team must provide mockups for multi-selection interface
- Performance team must review batch processing capabilities
- Database team must approve batch selection storage approach

## Implementation Notes

1. The batch selection should persist across user sessions for convenience.
2. The UI should clearly indicate which assets are selected and the total count.
3. Validation should be performed before proceeding to ensure all assets can be disposed.
4. The system should handle large selections efficiently (pagination, lazy loading).
5. Users should be able to save and name batch selections for future use.
6. The batch process should be cancelable at any point without affecting the assets.
7. The system should provide clear feedback on the status of the batch process.
8. Selection should be maintained even if the user navigates away and returns.
9. The system should prevent duplicate selection of the same asset in multiple batches.
10. Performance considerations are important for large batch operations.