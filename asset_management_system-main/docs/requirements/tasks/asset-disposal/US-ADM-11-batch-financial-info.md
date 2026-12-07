# US-ADM-11: Enter Individual Financial Information for Batch Assets

**User Story**: As an asset manager, I want to enter specific financial information for each asset in a batch disposal, so that I can accurately record the financial impact of each disposal.

## Backend Tasks

### API Endpoints

1. **Create Batch Asset Financial Update Endpoint**
   - Create `PUT /api/asset-disposal/batch/{batchId}/assets/{assetId}/financial` endpoint
   - Accept financial parameters: sold_value, purchase_value, accumulated_depreciation, price_difference
   - Validate input values and relationships between financial fields
   - Return updated asset financial information

2. **Create Batch Asset Financial Bulk Update Endpoint**
   - Create `PUT /api/asset-disposal/batch/{batchId}/assets/financial/bulk` endpoint
   - Accept array of asset IDs and their financial information
   - Process updates in a transaction to ensure data consistency
   - Return summary of updated assets

3. **Create Batch Financial Summary Endpoint**
   - Create `GET /api/asset-disposal/batch/{batchId}/financial-summary` endpoint
   - Return aggregated financial information for the entire batch
   - Include totals for sold value, purchase value, depreciation, and price difference
   - Include count of assets with complete vs. incomplete financial information

### Database Changes

1. **Extend Batch Asset Table**
   - Add financial fields to the batch_asset_disposal table:
     - sold_value (decimal)
     - purchase_value (decimal)
     - accumulated_depreciation (decimal)
     - price_difference (decimal)
     - financial_data_complete (boolean)
   - Create migration script for the new fields

2. **Create Batch Financial Validation Rules Table**
   - Create table to store validation rules for financial data
   - Fields: id, rule_type, parameter, min_value, max_value, required, error_message, created_at, updated_at
   - Create migration script for the new table

3. **Create Batch Financial Audit Log Table**
   - Create table to track changes to financial information
   - Fields: id, batch_id, asset_id, field_name, old_value, new_value, changed_by, changed_at
   - Create migration script for the new table

### Business Logic

1. **Implement Financial Data Update Logic**
   ```
   function updateAssetFinancialData(batchId, assetId, financialData) {
     const batchAsset = getBatchAssetById(batchId, assetId);
     if (!batchAsset) {
       throw new NotFoundError('Asset not found in batch');
     }
     
     // Validate financial data
     validateFinancialData(financialData);
     
     // Calculate price difference if not provided
     if (!financialData.price_difference && financialData.sold_value && financialData.purchase_value && financialData.accumulated_depreciation) {
       financialData.price_difference = calculatePriceDifference(
         financialData.sold_value,
         financialData.purchase_value,
         financialData.accumulated_depreciation
       );
     }
     
     // Check if financial data is complete
     const isComplete = checkFinancialDataComplete(financialData);
     
     // Log changes for audit
     logFinancialChanges(batchId, assetId, batchAsset, financialData);
     
     // Update the record
     const updatedAsset = updateBatchAsset(batchId, assetId, {
       ...financialData,
       financial_data_complete: isComplete,
       updated_at: getCurrentTimestamp(),
       updated_by: getCurrentUser().id
     });
     
     // Update batch financial summary
     updateBatchFinancialSummary(batchId);
     
     return updatedAsset;
   }
   ```

2. **Implement Financial Data Validation Logic**
   ```
   function validateFinancialData(financialData) {
     const validationRules = getFinancialValidationRules();
     const errors = [];
     
     // Check required fields
     validationRules.forEach(rule => {
       if (rule.required && !financialData[rule.parameter]) {
         errors.push(`${rule.parameter} is required`);
       }
     });
     
     // Check value ranges
     validationRules.forEach(rule => {
       const value = financialData[rule.parameter];
       if (value !== undefined && value !== null) {
         if (rule.min_value !== null && value < rule.min_value) {
           errors.push(`${rule.parameter} must be at least ${rule.min_value}`);
         }
         if (rule.max_value !== null && value > rule.max_value) {
           errors.push(`${rule.parameter} must not exceed ${rule.max_value}`);
         }
       }
     });
     
     // Check relationships between values
     if (financialData.sold_value && financialData.purchase_value && 
         financialData.accumulated_depreciation) {
       const bookValue = financialData.purchase_value - financialData.accumulated_depreciation;
       if (bookValue < 0) {
         errors.push('Accumulated depreciation cannot exceed purchase value');
       }
     }
     
     if (errors.length > 0) {
       throw new ValidationError('Financial data validation failed', errors);
     }
     
     return true;
   }
   ```

3. **Implement Batch Financial Summary Logic**
   ```
   function updateBatchFinancialSummary(batchId) {
     const batchAssets = getAllBatchAssets(batchId);
     
     const summary = {
       total_assets: batchAssets.length,
       complete_assets: 0,
       incomplete_assets: 0,
       total_purchase_value: 0,
       total_sold_value: 0,
       total_depreciation: 0,
       total_price_difference: 0
     };
     
     batchAssets.forEach(asset => {
       if (asset.financial_data_complete) {
         summary.complete_assets++;
       } else {
         summary.incomplete_assets++;
       }
       
       summary.total_purchase_value += asset.purchase_value || 0;
       summary.total_sold_value += asset.sold_value || 0;
       summary.total_depreciation += asset.accumulated_depreciation || 0;
       summary.total_price_difference += asset.price_difference || 0;
     });
     
     // Update batch record with summary
     updateBatchDisposal(batchId, {
       financial_summary: summary,
       financial_complete: summary.incomplete_assets === 0,
       updated_at: getCurrentTimestamp()
     });
     
     return summary;
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Batch Financial Editor Component**
   - Create component for editing financial information for multiple assets
   - Implement tabular layout with editable fields for each asset
   - Add validation indicators and error messages
   - Include summary row with batch totals

2. **Create Individual Asset Financial Form**
   - Create form component for editing a single asset's financial information
   - Implement input fields for sold value, purchase value, depreciation
   - Add automatic calculation of price difference
   - Include validation and error display

3. **Create Financial Summary Panel**
   - Create component to display financial summary for the batch
   - Implement visual indicators for completion status
   - Add charts for financial distribution
   - Include comparison with expected values

4. **Create Bulk Edit Dialog**
   - Create dialog for applying the same financial values to multiple assets
   - Implement asset selection mechanism
   - Add field selection for which values to apply
   - Include confirmation and summary of changes

### API Calls

1. **Implement Asset Financial Update**
   - Create service function to call `PUT /api/asset-disposal/batch/{batchId}/assets/{assetId}/financial`
   - Handle validation errors with appropriate user feedback
   - Implement optimistic updates for better user experience
   - Add retry mechanism for network failures

2. **Implement Bulk Financial Update**
   - Create service function to call `PUT /api/asset-disposal/batch/{batchId}/assets/financial/bulk`
   - Implement progress tracking for large batches
   - Handle partial success scenarios
   - Provide detailed error reporting

3. **Implement Financial Summary Retrieval**
   - Create service function to call `GET /api/asset-disposal/batch/{batchId}/financial-summary`
   - Implement automatic refresh after updates
   - Handle loading states with appropriate UI indicators
   - Cache results for performance optimization

### User Flows

1. **Implement Individual Asset Editing Flow**
   - Create intuitive navigation between assets in the batch
   - Implement inline editing with immediate validation
   - Add keyboard shortcuts for efficient data entry
   - Include auto-save functionality with status indicators

2. **Implement Bulk Editing Flow**
   - Create clear selection mechanism for assets to edit
   - Implement preview of changes before applying
   - Add confirmation for bulk updates
   - Include undo functionality for accidental updates

3. **Implement Validation and Error Handling Flow**
   - Create clear visual indicators for validation issues
   - Implement real-time validation as user types
   - Add helpful error messages with suggestions
   - Include ability to temporarily save incomplete data

4. **Implement Completion Tracking Flow**
   - Create progress indicators for batch completion
   - Implement notifications for incomplete assets
   - Add quick navigation to incomplete assets
   - Include ability to mark batch as ready despite warnings

## Dependencies & Assumptions

### Prerequisites

- Batch selection and consolidated view must be implemented
- Asset data model must include financial properties
- Validation rules system must be in place
- User permission system must support financial data editing

### Cross-team Dependencies

- Finance team must provide validation rules for financial data
- UI/UX team must provide mockups for financial editing interfaces
- Data analytics team must specify requirements for financial summaries
- Compliance team must approve audit logging implementation

## Implementation Notes

1. The financial editor should support both individual and bulk editing for efficiency.
2. Validation should happen in real-time to provide immediate feedback to users.
3. The system should calculate derived values (like price difference) automatically when possible.
4. The UI should clearly indicate which assets have complete vs. incomplete financial information.
5. Performance considerations are important, especially for large batches with many assets.
6. The system should maintain a detailed audit log of all financial data changes.
7. Users should be able to export financial data for offline analysis or record-keeping.
8. The batch financial summary should update in real-time as individual asset data is updated.
9. The system should support saving work-in-progress even if some validation rules are not met.
10. The financial editor should be responsive and work well on different screen sizes.
11. The implementation should focus on the financial data management aspects, as workflow integration will be handled separately by the existing system.