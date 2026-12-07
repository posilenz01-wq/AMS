# US-ADM-10: View Consolidated Batch Disposal Screen

**User Story**: As an asset manager, I want to view all selected assets in a consolidated screen, so that I can review them before disposal.

## Backend Tasks

### API Endpoints

1. **Create Batch Details Endpoint**
   - Create `GET /api/asset-disposal/batch/{id}` endpoint to retrieve batch details
   - Include comprehensive information about the batch and all selected assets
   - Support filtering, sorting, and pagination of assets within the batch

2. **Create Batch Assets Endpoint**
   - Create `GET /api/asset-disposal/batch/{id}/assets` endpoint to retrieve assets in the batch
   - Include detailed information for each asset
   - Support filtering by asset properties (type, location, status)

3. **Create Batch Summary Endpoint**
   - Create `GET /api/asset-disposal/batch/{id}/summary` endpoint to retrieve batch statistics
   - Include counts by asset type, location, value ranges, etc.
   - Return aggregated financial information

### Database Changes

1. **Create Batch View Preferences Table**
   - Create table to store user preferences for batch view
   - Fields: id, user_id, batch_id, view_type, columns, sort_order, filters, created_at, updated_at
   - Create migration script for the new table

2. **Create Batch Asset Group Table**
   - Create table to store user-defined groupings within a batch
   - Fields: id, batch_id, name, description, criteria, created_by, created_at
   - Create migration script for the new table

3. **Create Batch View Activity Log Table**
   - Create table to track user interactions with the batch view
   - Fields: id, user_id, batch_id, action_type, timestamp, details
   - Create migration script for the new table

### Business Logic

1. **Implement Batch Details Retrieval Logic**
   ```
   function getBatchDetails(batchId, options = {}) {
     const batch = getBatchById(batchId);
     if (!batch) {
       throw new NotFoundError('Batch not found');
     }
     
     const assetIds = getBatchAssetIds(batchId);
     
     // Apply pagination, sorting, filtering
     const paginationOptions = buildPaginationOptions(options);
     const sortOptions = buildSortOptions(options);
     const filterOptions = buildFilterOptions(options);
     
     const assets = getAssetsByIdsWithOptions(assetIds, {
       pagination: paginationOptions,
       sort: sortOptions,
       filter: filterOptions
     });
     
     const summary = calculateBatchSummary(batchId, assetIds);
     
     logBatchViewActivity(getCurrentUser().id, batchId, 'VIEW_BATCH_DETAILS');
     
     return {
       batch,
       assets,
       summary,
       pagination: paginationOptions
     };
   }
   ```

2. **Implement Batch Summary Calculation Logic**
   ```
   function calculateBatchSummary(batchId, assetIds) {
     const assets = getAssetsByIds(assetIds);
     
     // Group by type
     const typeGroups = {};
     assets.forEach(asset => {
       const type = asset.asset_type;
       typeGroups[type] = typeGroups[type] || { count: 0, value: 0 };
       typeGroups[type].count++;
       typeGroups[type].value += asset.current_value || 0;
     });
     
     // Group by location
     const locationGroups = {};
     assets.forEach(asset => {
       const location = asset.location;
       locationGroups[location] = locationGroups[location] || { count: 0, value: 0 };
       locationGroups[location].count++;
       locationGroups[location].value += asset.current_value || 0;
     });
     
     // Calculate financial summary
     const financialSummary = {
       totalPurchaseValue: assets.reduce((sum, asset) => sum + (asset.purchase_value || 0), 0),
       totalCurrentValue: assets.reduce((sum, asset) => sum + (asset.current_value || 0), 0),
       totalDepreciation: assets.reduce((sum, asset) => sum + ((asset.purchase_value || 0) - (asset.current_value || 0)), 0)
     };
     
     return {
       total_count: assets.length,
       by_type: typeGroups,
       by_location: locationGroups,
       financial: financialSummary
     };
   }
   ```

3. **Implement Asset Removal Logic**
   ```
   function removeAssetFromBatch(batchId, assetId) {
     const batch = getBatchById(batchId);
     if (!batch) {
       throw new NotFoundError('Batch not found');
     }
     
     const selection = getBatchSelection(batchId, assetId);
     if (!selection) {
       throw new NotFoundError('Asset not found in batch');
     }
     
     deleteBatchSelection(selection.id);
     
     // Update batch asset count
     const newCount = getBatchSelectionCount(batchId);
     updateBatchProcess(batchId, {
       asset_count: newCount
     });
     
     logBatchViewActivity(getCurrentUser().id, batchId, 'REMOVE_ASSET', { asset_id: assetId });
     
     return {
       success: true,
       new_count: newCount
     };
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Consolidated Batch View Component**
   - Create main component for displaying the batch disposal screen
   - Implement layout with summary panel, filters, and asset list
   - Add batch actions toolbar (proceed, cancel, save)

2. **Create Batch Summary Panel Component**
   - Create component to display batch summary statistics
   - Implement expandable sections for different summary categories
   - Add visual charts for key metrics (asset types, locations, values)

3. **Create Batch Asset List Component**
   - Create table/grid component to display all assets in the batch
   - Implement sorting, filtering, and pagination
   - Add row actions (remove, view details)
   - Support different view modes (table, grid, cards)

4. **Create Batch Filtering Component**
   - Create component for filtering assets within the batch
   - Implement filter controls for asset properties
   - Add saved filters functionality
   - Include quick filters for common scenarios

### API Calls

1. **Implement Batch Details Retrieval**
   - Create service function to call `GET /api/asset-disposal/batch/{id}`
   - Handle loading states and error states
   - Implement data transformation for UI display

2. **Implement Batch Assets Retrieval**
   - Create service function to call `GET /api/asset-disposal/batch/{id}/assets`
   - Implement query parameter handling for filtering and pagination
   - Handle empty results and error states

3. **Implement Batch Summary Retrieval**
   - Create service function to call `GET /api/asset-disposal/batch/{id}/summary`
   - Handle loading states and error states
   - Implement data transformation for charts and statistics

4. **Implement Asset Removal from Batch**
   - Create service function to remove assets from the batch
   - Implement optimistic updates for better user experience
   - Handle success and error responses with appropriate user feedback

### User Flows

1. **Implement Batch Review Flow**
   - Create intuitive navigation to the batch review screen
   - Implement clear visual indication of batch status
   - Add confirmation before proceeding to next steps

2. **Implement Asset Filtering and Sorting Flow**
   - Create intuitive filter controls for finding specific assets
   - Implement sorting functionality for different asset properties
   - Add saved views for frequent filtering/sorting combinations

3. **Implement Asset Removal Flow**
   - Create intuitive removal process for individual assets
   - Implement bulk removal for multiple assets
   - Add confirmation for removals with clear feedback

4. **Implement Batch Actions Flow**
   - Create action buttons for proceeding with disposal, saving batch, or canceling
   - Implement confirmation dialogs for critical actions
   - Add keyboard shortcuts for common actions

## Dependencies & Assumptions

### Prerequisites

- Batch selection functionality must be implemented
- Asset data model must include all necessary properties
- User permission system must support asset manager role

### Cross-team Dependencies

- UI/UX team must provide mockups for the consolidated view
- Performance team must review handling of large batches
- Data analytics team must provide requirements for summary statistics

## Implementation Notes

1. The consolidated view should be optimized for reviewing large numbers of assets.
2. The UI should provide clear summaries and visualizations to help understand the batch composition.
3. Users should be able to easily filter and sort assets within the batch for review.
4. The system should support saving and loading different views of the same batch.
5. Performance considerations are important, especially for large batches.
6. The UI should clearly indicate any issues or warnings with assets in the batch.
7. Users should be able to remove assets from the batch directly from the consolidated view.
8. The batch summary should update in real-time as assets are added or removed.
9. The system should support exporting the batch details for offline review.
10. The consolidated view should be responsive and work well on different screen sizes.