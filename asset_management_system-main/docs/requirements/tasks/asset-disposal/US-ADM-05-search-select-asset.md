# US-ADM-05: Search and Select Asset for Disposal

**User Story**: As an asset manager, I want to search for and select a specific asset for disposal, so that I can initiate its retirement process.

## Backend Tasks

### API Endpoints

1. **Create Asset Search Endpoint for Disposal**
   - Create `GET /api/asset-disposal/search` endpoint with comprehensive search capabilities
   - Implement filtering by asset ID, name, type, location, status, etc.
   - Include pagination, sorting, and fuzzy search capabilities
   - Return only assets eligible for disposal (not already disposed or in disposal process)

2. **Create Asset Details Endpoint for Disposal**
   - Create `GET /api/asset-disposal/assets/{id}` endpoint to retrieve complete asset details
   - Include all relevant information needed for disposal decision
   - Implement permission checking for asset manager access

3. **Create Asset Eligibility Check Endpoint**
   - Create `GET /api/asset-disposal/assets/{id}/eligibility` endpoint
   - Verify if asset can be disposed (check dependencies, active assignments, etc.)
   - Return eligibility status and any blocking factors

### Database Changes

1. **Update Asset Table with Disposal Eligibility Field**
   - Add `disposal_eligible` (boolean) field to the asset table
   - Create migration script for the table update

2. **Create Asset Search History Table**
   - Create table to track asset searches for disposal
   - Fields: id, user_id, search_criteria, timestamp, results_count
   - Create migration script for the new table

3. **Create Asset Selection Log Table**
   - Create table to track asset selections for disposal
   - Fields: id, user_id, asset_id, timestamp, action_type
   - Create migration script for the new table

### Business Logic

1. **Implement Asset Search Logic**
   ```
   function searchAssetsForDisposal(criteria) {
     validateSearchCriteria(criteria);
     const query = buildAssetSearchQuery(criteria);
     query.where('status', '!=', 'DISPOSED');
     query.where('disposal_eligible', '=', true);
     
     const assets = executeQuery(query);
     logSearchActivity(getCurrentUser().id, criteria, assets.length);
     
     return assets;
   }
   ```

2. **Implement Asset Eligibility Check Logic**
   ```
   function checkAssetDisposalEligibility(assetId) {
     const asset = getAssetById(assetId);
     if (!asset) {
       throw new NotFoundError('Asset not found');
     }
     
     const activeAssignments = getActiveAssignments(assetId);
     const dependencies = getAssetDependencies(assetId);
     const maintenanceSchedules = getActiveMaintenanceSchedules(assetId);
     
     const eligible = activeAssignments.length === 0 && 
                      dependencies.length === 0 && 
                      maintenanceSchedules.length === 0;
     
     return {
       eligible,
       blockers: {
         activeAssignments,
         dependencies,
         maintenanceSchedules
       }
     };
   }
   ```

3. **Implement Asset Selection Logic**
   ```
   function selectAssetForDisposal(assetId) {
     const eligibility = checkAssetDisposalEligibility(assetId);
     if (!eligibility.eligible) {
       throw new ValidationError('Asset is not eligible for disposal', eligibility.blockers);
     }
     
     const asset = getAssetById(assetId);
     logSelectionActivity(getCurrentUser().id, assetId, 'SELECT_FOR_DISPOSAL');
     
     return {
       asset,
       eligibility
     };
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Asset Search Component for Disposal**
   - Create search form with fields for asset ID, name, type, location, etc.
   - Implement advanced search toggle for additional criteria
   - Add search history functionality for quick access to previous searches

2. **Create Search Results Component**
   - Create table/grid component to display search results
   - Include columns for key asset information (ID, name, type, location, status)
   - Implement row selection for disposal initiation

3. **Create Asset Details View Component**
   - Create component to display complete asset details before disposal
   - Include sections for general info, financial data, assignment history, etc.
   - Add visual indicators for disposal eligibility

4. **Create Eligibility Check Component**
   - Create component to display asset eligibility for disposal
   - Implement visual indicators for eligible/ineligible status
   - Add detailed explanation for ineligibility reasons

### API Calls

1. **Implement Asset Search**
   - Create service function to call `GET /api/asset-disposal/search`
   - Implement query parameter handling for search criteria
   - Handle pagination, sorting, and empty results

2. **Implement Asset Details Retrieval**
   - Create service function to call `GET /api/asset-disposal/assets/{id}`
   - Handle loading states and error states
   - Implement data transformation for UI display

3. **Implement Eligibility Check**
   - Create service function to call `GET /api/asset-disposal/assets/{id}/eligibility`
   - Handle success and error responses
   - Implement UI updates based on eligibility status

### User Flows

1. **Implement Search Flow**
   - Create intuitive search form with typeahead suggestions
   - Implement search history for quick access to previous searches
   - Add saved searches functionality for frequent queries

2. **Implement Results Navigation**
   - Create paginated results view with sorting and filtering
   - Implement quick preview of asset details on hover/click
   - Add ability to select asset for disposal process

3. **Implement Asset Selection Flow**
   - Create confirmation dialog for disposal initiation
   - Implement eligibility check before proceeding
   - Add clear error messages for ineligible assets

4. **Implement Error Handling**
   - Create error state components for search failures
   - Implement retry mechanisms for failed API calls
   - Add user-friendly error messages

## Dependencies & Assumptions

### Prerequisites

- Asset data model must be established with appropriate status fields
- User permission system must support asset manager role
- Asset assignment and dependency tracking must be implemented

### Cross-team Dependencies

- UI/UX team must provide mockups for the search and selection screens
- Data team must provide asset eligibility criteria
- Business analysts must define search criteria requirements

## Implementation Notes

1. The search functionality should be optimized for performance, even with large asset databases.
2. The UI should clearly indicate which assets are eligible for disposal and which are not.
3. The system should prevent selection of ineligible assets for disposal.
4. Search criteria should be saved for audit purposes.
5. The asset selection process should be intuitive and efficient for asset managers.
6. The system should provide clear explanations for why an asset is ineligible for disposal.