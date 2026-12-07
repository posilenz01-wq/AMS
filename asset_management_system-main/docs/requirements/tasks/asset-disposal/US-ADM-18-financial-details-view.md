# US-ADM-18: View Financial Details of Disposed Assets

**User Story**: As a financial analyst, I want to view detailed financial information about disposed assets, so that I can analyze the financial impact of asset disposals.

## Backend Tasks

### API Endpoints

1. **Create Financial Details Endpoint**
   - Create `GET /api/asset-disposal/disposed-assets/{assetId}/financial` endpoint
   - Return comprehensive financial information for a specific disposed asset
   - Include historical financial data (purchase value, depreciation over time)
   - Include disposal financial data (sold value, price difference)

2. **Create Financial Summary Endpoint**
   - Create `GET /api/asset-disposal/disposed-assets/financial-summary` endpoint
   - Support filtering by disposal date range, asset category, location, etc.
   - Return aggregated financial statistics for filtered disposed assets
   - Include totals, averages, min/max values, and variance metrics

3. **Create Financial Comparison Endpoint**
   - Create `GET /api/asset-disposal/financial-comparison` endpoint
   - Accept parameters for comparison criteria (time periods, categories, etc.)
   - Return comparative financial data for analysis
   - Include percentage changes and trend indicators

### Database Changes

1. **Create Financial Details View**
   - Create database view optimized for financial analysis
   - Include all financial fields from asset and disposal tables
   - Add calculated fields for financial ratios and metrics
   - Create migration script for the view

2. **Create Financial Aggregation Tables**
   - Create tables for pre-calculated financial aggregations
   - Include daily, monthly, quarterly, and yearly summaries
   - Implement update triggers for real-time aggregation
   - Create migration scripts for the tables

3. **Add Financial Metadata Fields**
   - Add fields to track financial data quality and sources
   - Fields: data_source, confidence_level, verification_status, last_verified_at, verified_by
   - Create migration script for the new fields

### Business Logic

1. **Implement Financial Details Retrieval Logic**
   ```
   function getAssetFinancialDetails(assetId) {
     // Get basic asset data
     const asset = getDisposedAssetById(assetId);
     if (!asset) {
       throw new NotFoundError('Disposed asset not found');
     }
     
     // Get purchase financial data
     const purchaseData = getAssetPurchaseData(assetId);
     
     // Get depreciation history
     const depreciationHistory = getAssetDepreciationHistory(assetId);
     
     // Get disposal financial data
     const disposalData = getAssetDisposalData(assetId);
     
     // Calculate financial metrics
     const financialMetrics = calculateFinancialMetrics(
       purchaseData,
       depreciationHistory,
       disposalData
     );
     
     // Log access for audit
     logFinancialDataAccess(getCurrentUser().id, assetId);
     
     return {
       asset_info: {
         id: asset.id,
         name: asset.name,
         category: asset.category,
         acquisition_date: asset.acquisition_date,
         disposal_date: asset.disposal_date
       },
       purchase: purchaseData,
       depreciation: depreciationHistory,
       disposal: disposalData,
       metrics: financialMetrics
     };
   }
   ```

2. **Implement Financial Summary Calculation Logic**
   ```
   function calculateFinancialSummary(filters = {}) {
     // Get filtered disposed assets
     const assets = getFilteredDisposedAssets(filters);
     
     // Initialize summary object
     const summary = {
       total_count: assets.length,
       purchase_value: {
         total: 0,
         average: 0,
         min: null,
         max: null
       },
       sold_value: {
         total: 0,
         average: 0,
         min: null,
         max: null
       },
       depreciation: {
         total: 0,
         average: 0,
         min: null,
         max: null
       },
       price_difference: {
         total: 0,
         average: 0,
         min: null,
         max: null,
         positive_count: 0,
         negative_count: 0
       }
     };
     
     // Calculate summary statistics
     assets.forEach(asset => {
       // Purchase value statistics
       summary.purchase_value.total += asset.purchase_value || 0;
       summary.purchase_value.min = summary.purchase_value.min === null ? 
         asset.purchase_value : 
         Math.min(summary.purchase_value.min, asset.purchase_value || 0);
       summary.purchase_value.max = summary.purchase_value.max === null ? 
         asset.purchase_value : 
         Math.max(summary.purchase_value.max, asset.purchase_value || 0);
       
       // Sold value statistics
       summary.sold_value.total += asset.sold_value || 0;
       summary.sold_value.min = summary.sold_value.min === null ? 
         asset.sold_value : 
         Math.min(summary.sold_value.min, asset.sold_value || 0);
       summary.sold_value.max = summary.sold_value.max === null ? 
         asset.sold_value : 
         Math.max(summary.sold_value.max, asset.sold_value || 0);
       
       // Depreciation statistics
       const depreciation = asset.accumulated_depreciation || 0;
       summary.depreciation.total += depreciation;
       summary.depreciation.min = summary.depreciation.min === null ? 
         depreciation : 
         Math.min(summary.depreciation.min, depreciation);
       summary.depreciation.max = summary.depreciation.max === null ? 
         depreciation : 
         Math.max(summary.depreciation.max, depreciation);
       
       // Price difference statistics
       const priceDiff = asset.price_difference || 0;
       summary.price_difference.total += priceDiff;
       summary.price_difference.min = summary.price_difference.min === null ? 
         priceDiff : 
         Math.min(summary.price_difference.min, priceDiff);
       summary.price_difference.max = summary.price_difference.max === null ? 
         priceDiff : 
         Math.max(summary.price_difference.max, priceDiff);
       
       if (priceDiff > 0) {
         summary.price_difference.positive_count++;
       } else if (priceDiff < 0) {
         summary.price_difference.negative_count++;
       }
     });
     
     // Calculate averages
     if (assets.length > 0) {
       summary.purchase_value.average = summary.purchase_value.total / assets.length;
       summary.sold_value.average = summary.sold_value.total / assets.length;
       summary.depreciation.average = summary.depreciation.total / assets.length;
       summary.price_difference.average = summary.price_difference.total / assets.length;
     }
     
     return summary;
   }
   ```

3. **Implement Financial Comparison Logic**
   ```
   function compareFinancialData(comparisonParams) {
     // Get data for first period/category
     const firstDataset = getFinancialDataset(comparisonParams.first);
     
     // Get data for second period/category
     const secondDataset = getFinancialDataset(comparisonParams.second);
     
     // Calculate differences and percentages
     const comparison = {
       purchase_value: calculateComparison(
         firstDataset.purchase_value,
         secondDataset.purchase_value
       ),
       sold_value: calculateComparison(
         firstDataset.sold_value,
         secondDataset.sold_value
       ),
       depreciation: calculateComparison(
         firstDataset.depreciation,
         secondDataset.depreciation
       ),
       price_difference: calculateComparison(
         firstDataset.price_difference,
         secondDataset.price_difference
       )
     };
     
     return {
       first: firstDataset,
       second: secondDataset,
       comparison: comparison
     };
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Financial Details Panel Component**
   - Create component for displaying detailed financial information
   - Implement sections for purchase, depreciation, and disposal data
   - Add visual charts for value changes over time
   - Include financial metrics and indicators

2. **Create Financial Summary Dashboard Component**
   - Create dashboard component for financial overview
   - Implement summary cards for key financial metrics
   - Add trend charts and comparative visualizations
   - Include drill-down functionality for detailed analysis

3. **Create Financial Comparison Component**
   - Create component for comparing financial data
   - Implement side-by-side comparison views
   - Add difference highlighting and percentage changes
   - Include time period and category selection controls

4. **Create Financial Export Component**
   - Create component for exporting financial data
   - Implement format selection (CSV, Excel, PDF)
   - Add template selection for different report types
   - Include scheduling options for regular exports

### API Calls

1. **Implement Financial Details Retrieval**
   - Create service function to call `GET /api/asset-disposal/disposed-assets/{assetId}/financial`
   - Handle loading states and error states
   - Implement data transformation for charts and displays
   - Add caching for performance optimization

2. **Implement Financial Summary Retrieval**
   - Create service function to call `GET /api/asset-disposal/disposed-assets/financial-summary`
   - Implement query parameter handling for filtering
   - Handle loading states and error states
   - Add automatic refresh on filter changes

3. **Implement Financial Comparison Retrieval**
   - Create service function to call `GET /api/asset-disposal/financial-comparison`
   - Handle complex comparison parameters
   - Implement data transformation for comparison displays
   - Add error handling for invalid comparison requests

### User Flows

1. **Implement Financial Details Navigation Flow**
   - Create intuitive navigation to financial details from asset list
   - Implement breadcrumbs for navigation context
   - Add navigation between related assets
   - Include quick access to common financial views

2. **Implement Financial Analysis Flow**
   - Create guided analysis process for financial data
   - Implement step-by-step analysis wizards
   - Add bookmarking for analysis states
   - Include sharing options for analysis results

3. **Implement Financial Reporting Flow**
   - Create report generation process for financial data
   - Implement report template selection
   - Add parameter configuration for reports
   - Include preview before export

4. **Implement Data Visualization Flow**
   - Create interactive visualization controls
   - Implement different chart types for financial data
   - Add customization options for visualizations
   - Include export options for charts and graphs

## Dependencies & Assumptions

### Prerequisites

- Disposed assets screen must be implemented
- Asset financial data model must be complete
- User permission system must support financial data access
- Reporting framework must support financial exports

### Cross-team Dependencies

- Finance team must provide requirements for financial calculations
- UI/UX team must provide mockups for financial interfaces
- Data analytics team must specify visualization requirements
- Compliance team must approve financial data access controls

## Implementation Notes

1. The financial details view should provide both high-level summaries and detailed breakdowns.
2. All financial calculations should follow accounting standards and be consistent across the system.
3. The UI should clearly indicate the source and quality of financial data.
4. Performance considerations are important, especially for complex financial calculations.
5. The implementation should support different currencies and conversion if needed.
6. Financial data should be exportable in formats compatible with accounting systems.
7. The UI should provide clear visual indicators for positive/negative financial impacts.
8. Historical financial data should be preserved and viewable even after disposal.
9. The system should support different financial perspectives (book value, market value, etc.).
10. The implementation should focus on the financial analysis functionality, as workflow integration will be handled separately by the existing system.