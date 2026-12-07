# US-ADM-03: Track Financial Aspects of Disposal

**User Story**: As a finance officer, I want to track the financial aspects of disposed assets, so that I can reconcile accounts properly and calculate financial impact.

## Backend Tasks

### API Endpoints

1. **Create Disposed Asset Financial Details Endpoint**
   - Create `GET /api/asset-disposal/financial/{assetId}` endpoint to retrieve financial details
   - Implement permission checking for finance officer access
   - Return purchase value, accumulated depreciation, sold value, and price difference

2. **Create Financial Reports Endpoint**
   - Create `GET /api/asset-disposal/financial/reports` endpoint with filtering options
   - Support parameters for date range, asset type, department, etc.
   - Implement pagination and sorting capabilities

3. **Create Financial Data Export Endpoint**
   - Create `GET /api/asset-disposal/financial/export` endpoint for data export
   - Support different export formats (CSV, Excel, PDF)
   - Include comprehensive financial data in the export

### Database Changes

1. **Update Asset Disposal Table with Financial Fields**
   - Add financial fields to the asset disposal table:
     - `sold_value` (decimal)
     - `price_difference` (decimal)
     - `financial_notes` (text)
     - `accounting_reference` (string)
   - Create migration script for the table updates

2. **Create Financial Impact Log Table**
   - Create table to track financial impact of disposals
   - Fields: id, asset_id, disposal_id, account_code, impact_type, amount, recorded_by, recorded_at
   - Create migration script for the new table

3. **Create Financial Reports Configuration Table**
   - Create table to store saved report configurations
   - Fields: id, name, user_id, filters, columns, sort_order, created_at, updated_at
   - Create migration script for the new table

### Business Logic

1. **Implement Financial Calculation Logic**
   ```
   function calculateFinancialImpact(assetId, soldValue) {
     const asset = getAssetById(assetId);
     const purchaseValue = asset.purchase_value;
     const accumulatedDepreciation = calculateAccumulatedDepreciation(asset);
     const bookValue = purchaseValue - accumulatedDepreciation;
     const priceDifference = soldValue - bookValue;
     
     return {
       purchaseValue,
       accumulatedDepreciation,
       bookValue,
       soldValue,
       priceDifference
     };
   }
   ```

2. **Implement Financial Reporting Logic**
   ```
   function generateFinancialReport(filters) {
     const disposals = getDisposalsByFilters(filters);
     let totalPurchaseValue = 0;
     let totalAccumulatedDepreciation = 0;
     let totalSoldValue = 0;
     let totalPriceDifference = 0;
     
     const reportData = disposals.map(disposal => {
       const financial = calculateFinancialImpact(disposal.asset_id, disposal.sold_value);
       totalPurchaseValue += financial.purchaseValue;
       totalAccumulatedDepreciation += financial.accumulatedDepreciation;
       totalSoldValue += financial.soldValue;
       totalPriceDifference += financial.priceDifference;
       
       return {
         assetId: disposal.asset_id,
         assetName: disposal.asset_name,
         disposalDate: disposal.disposal_date,
         ...financial
       };
     });
     
     return {
       data: reportData,
       totals: {
         totalPurchaseValue,
         totalAccumulatedDepreciation,
         totalSoldValue,
         totalPriceDifference
       }
     };
   }
   ```

3. **Implement Export Formatting Logic**
   ```
   function formatExportData(reportData, format) {
     switch (format) {
       case 'csv':
         return convertToCSV(reportData);
       case 'excel':
         return convertToExcel(reportData);
       case 'pdf':
         return convertToPDF(reportData);
       default:
         return convertToJSON(reportData);
     }
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Financial Details View Component**
   - Create component to display financial details of a disposed asset
   - Include fields for purchase value, accumulated depreciation, sold value, and price difference
   - Implement visual indicators for profit/loss (green/red)

2. **Create Financial Reports Component**
   - Create component for generating financial reports
   - Implement filter controls for date range, asset type, department, etc.
   - Create tabular and chart views for report data

3. **Create Export Options Component**
   - Create component for selecting export format and options
   - Support different export formats (CSV, Excel, PDF)
   - Include options for selecting columns and data to export

### API Calls

1. **Implement Financial Details Retrieval**
   - Create service function to call `GET /api/asset-disposal/financial/{assetId}`
   - Handle loading states and error states
   - Implement data transformation for UI display

2. **Implement Financial Reports Generation**
   - Create service function to call `GET /api/asset-disposal/financial/reports`
   - Implement query parameter handling for filters
   - Handle pagination and sorting

3. **Implement Export Functionality**
   - Create service function to call `GET /api/asset-disposal/financial/export`
   - Handle different export formats
   - Implement file download functionality

### User Flows

1. **Implement Financial Details Navigation**
   - Add financial details tab to the disposed asset view
   - Implement permission-based access control
   - Add breadcrumb navigation for easy access

2. **Implement Report Generation Flow**
   - Create step-by-step flow for report generation
   - Implement filter selection and validation
   - Add preview capability before final report generation

3. **Implement Export Flow**
   - Create export wizard with format selection
   - Implement column selection for customized exports
   - Add progress indicator for large exports

## Dependencies & Assumptions

### Prerequisites

- Asset data model must include purchase value and acquisition date
- Depreciation calculation logic must be implemented
- User permission system must support finance officer role

### Cross-team Dependencies

- Accounting team must provide account codes for financial impact tracking
- UI/UX team must provide mockups for financial reports
- Data export team must provide export format specifications

## Implementation Notes

1. Financial calculations should be consistent with accounting principles.
2. The system should handle different currencies if applicable.
3. Historical financial data should be preserved even if asset details are updated.
4. Financial reports should be exportable in formats compatible with accounting systems.
5. The system should maintain an audit trail of all financial calculations and changes.