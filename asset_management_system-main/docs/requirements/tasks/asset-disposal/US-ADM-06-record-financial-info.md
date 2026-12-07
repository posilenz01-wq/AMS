# US-ADM-06: Record Disposal Financial Information

**User Story**: As a finance officer, I want to record the sold value of a disposed asset, so that I can calculate profit/loss and update financial records.

## Backend Tasks

### API Endpoints

1. **Create Financial Information Recording Endpoint**
   - Create `POST /api/asset-disposal/{id}/financial` endpoint to save financial information
   - Implement validation for required fields (sold value)
   - Return calculated financial impact (price difference)
   - Implement permission checking for finance officer access

2. **Create Financial Information Retrieval Endpoint**
   - Create `GET /api/asset-disposal/{id}/financial` endpoint to retrieve financial information
   - Return purchase value, accumulated depreciation, sold value, and price difference
   - Include asset acquisition details for reference

3. **Create Financial Records Update Endpoint**
   - Create `PUT /api/asset-disposal/{id}/financial` endpoint to update financial information
   - Implement validation for data consistency
   - Track changes for audit purposes

### Database Changes

1. **Update Asset Disposal Table with Financial Fields**
   - Add or ensure the following financial fields exist in the asset disposal table:
     - `sold_value` (decimal)
     - `price_difference` (decimal)
     - `financial_notes` (text)
     - `financial_recorded_by` (user_id)
     - `financial_recorded_at` (timestamp)
   - Create migration script for the table updates if needed

2. **Create Financial Transaction Log Table**
   - Create table to track financial transactions related to disposals
   - Fields: id, disposal_id, asset_id, transaction_type, amount, recorded_by, recorded_at, notes
   - Create migration script for the new table

3. **Create Financial Calculation History Table**
   - Create table to track changes to financial calculations
   - Fields: id, disposal_id, field_name, old_value, new_value, changed_by, changed_at
   - Create migration script for the new table

### Business Logic

1. **Implement Financial Data Recording Logic**
   ```
   function recordFinancialInformation(disposalId, financialData) {
     validateFinancialData(financialData);
     
     const disposal = getDisposalById(disposalId);
     const asset = getAssetById(disposal.asset_id);
     
     const purchaseValue = asset.purchase_value;
     const accumulatedDepreciation = calculateAccumulatedDepreciation(asset);
     const bookValue = purchaseValue - accumulatedDepreciation;
     const soldValue = financialData.sold_value;
     const priceDifference = soldValue - bookValue;
     
     updateDisposalFinancials(disposalId, {
       sold_value: soldValue,
       price_difference: priceDifference,
       financial_notes: financialData.notes,
       financial_recorded_by: getCurrentUser().id,
       financial_recorded_at: new Date()
     });
     
     logFinancialTransaction(disposalId, asset.id, 'DISPOSAL_SALE', soldValue);
     
     return {
       purchase_value: purchaseValue,
       accumulated_depreciation: accumulatedDepreciation,
       book_value: bookValue,
       sold_value: soldValue,
       price_difference: priceDifference
     };
   }
   ```

2. **Implement Financial Calculation Logic**
   ```
   function calculateAccumulatedDepreciation(asset) {
     const acquisitionDate = new Date(asset.acquisition_date);
     const disposalDate = new Date(); // Or use actual disposal date if available
     
     const assetLifeMonths = asset.expected_life_months;
     const assetAgeMonths = monthsDifference(acquisitionDate, disposalDate);
     
     const depreciationMethod = asset.depreciation_method || 'STRAIGHT_LINE';
     
     switch (depreciationMethod) {
       case 'STRAIGHT_LINE':
         return calculateStraightLineDepreciation(asset.purchase_value, assetAgeMonths, assetLifeMonths);
       case 'DECLINING_BALANCE':
         return calculateDecliningBalanceDepreciation(asset.purchase_value, assetAgeMonths, assetLifeMonths);
       default:
         return calculateStraightLineDepreciation(asset.purchase_value, assetAgeMonths, assetLifeMonths);
     }
   }
   ```

3. **Implement Financial Validation Logic**
   ```
   function validateFinancialData(financialData) {
     if (!financialData.sold_value && financialData.sold_value !== 0) {
       throw new ValidationError('Sold value is required');
     }
     
     if (isNaN(financialData.sold_value) || financialData.sold_value < 0) {
       throw new ValidationError('Sold value must be a non-negative number');
     }
     
     // Additional validations as needed
     
     return true;
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Financial Information Form Component**
   - Create form for entering sold value and financial notes
   - Implement validation for required fields and data types
   - Add help text explaining financial implications

2. **Create Financial Summary Component**
   - Create component to display financial summary
   - Include fields for purchase value, accumulated depreciation, book value, sold value, and price difference
   - Implement visual indicators for profit/loss (green/red)

3. **Create Financial History Component**
   - Create component to display history of financial changes
   - Implement timeline view of changes with user and timestamp
   - Add ability to view previous values

### API Calls

1. **Implement Financial Information Submission**
   - Create service function to call `POST /api/asset-disposal/{id}/financial`
   - Implement validation before submission
   - Handle success and error responses with appropriate user feedback

2. **Implement Financial Information Retrieval**
   - Create service function to call `GET /api/asset-disposal/{id}/financial`
   - Handle loading states and error states
   - Implement data transformation for UI display

3. **Implement Financial Information Update**
   - Create service function to call `PUT /api/asset-disposal/{id}/financial`
   - Implement validation before submission
   - Handle optimistic updates for better user experience

### User Flows

1. **Implement Financial Recording Flow**
   - Create step-by-step flow for recording financial information
   - Implement validation at each step
   - Add confirmation before final submission

2. **Implement Auto-calculation Flow**
   - Create real-time calculation of price difference as sold value is entered
   - Implement clear visual feedback for financial impact
   - Add tooltips explaining calculation methodology

3. **Implement Review and Approval Flow**
   - Create review screen for financial information before submission
   - Implement approval workflow for significant financial impacts
   - Add notification system for approvals

## Dependencies & Assumptions

### Prerequisites

- Asset data model must include purchase value and acquisition date
- Depreciation calculation logic must be implemented
- User permission system must support finance officer role

### Cross-team Dependencies

- Accounting team must provide depreciation calculation requirements
- Finance team must approve financial data model
- UI/UX team must provide mockups for financial forms

## Implementation Notes

1. Financial calculations should be consistent with accounting principles.
2. The system should handle different currencies if applicable.
3. The UI should provide clear feedback on the financial impact of the disposal.
4. All financial calculations should be logged for audit purposes.
5. The system should prevent submission of invalid financial data.
6. Financial information should be secured with appropriate access controls.
7. The system should support different depreciation methods based on asset type.