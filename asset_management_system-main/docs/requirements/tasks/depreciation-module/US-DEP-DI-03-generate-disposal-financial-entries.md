# US-DEP-DI-03: Generate Disposal Financial Entries

## User Story
**As a** Finance Manager,  
**I want to** have the system generate the necessary financial entries for asset disposal,  
**So that** I can ensure accurate accounting for the disposal transaction.

## Acceptance Criteria
- **Given** I have completed the asset disposal process
- **When** I confirm the disposal
- **Then** the system should:
  - Generate entries to remove the asset from the books
  - Generate entries to remove accumulated depreciation
  - Generate entries to record the disposal proceeds
  - Generate entries to record the gain or loss
  - Provide a summary of all generated entries

## Backend Tasks

### API Endpoints

1. **Generate Disposal Financial Entries API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/{assetId}/disposal/financial-entries`
   - **Request Schema**:
     ```json
     {
       "disposalId": "string",
       "disposalDate": "date",
       "disposalProceeds": "number",
       "notes": "string (optional)"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "disposalId": "string",
         "assetId": "string",
         "assetName": "string",
         "financialEntries": [
           {
             "entryId": "string",
             "entryType": "string",
             "accountCode": "string",
             "accountName": "string",
             "debit": "number",
             "credit": "number",
             "description": "string"
           }
         ],
         "summary": {
           "totalDebit": "number",
           "totalCredit": "number",
           "balanced": "boolean"
         },
         "generatedAt": "datetime"
       }
     }
     ```

2. **Preview Disposal Financial Entries API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/disposal/financial-entries/preview`
   - **Query Parameters**:
     - `disposalDate`: The date of disposal (required, format: YYYY-MM-DD)
     - `disposalProceeds`: The amount received from disposal (required, number)
   - **Response Schema**: Same as Generate Disposal Financial Entries API

3. **Export Disposal Financial Entries API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/disposal/financial-entries/{disposalId}/export`
   - **Query Parameters**:
     - `format`: Export format ('excel', 'pdf', 'csv', default: 'excel')
   - **Response**: File download (Excel, PDF, or CSV)

### Database Changes

1. **Create Financial Entries Table**
   - Create a table to store financial entries for disposals:
     ```sql
     CREATE TABLE disposal_financial_entries (
       id SERIAL PRIMARY KEY,
       disposal_id VARCHAR(50),
       asset_id VARCHAR(50) REFERENCES assets(id),
       entry_type VARCHAR(50),
       account_code VARCHAR(50),
       account_name VARCHAR(100),
       debit DECIMAL(15,2),
       credit DECIMAL(15,2),
       description TEXT,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50)
     );
     ```

2. **Add Financial Entries Status to Disposal Table**
   - Add a column to track financial entries generation status:
     ```sql
     ALTER TABLE asset_disposals ADD COLUMN financial_entries_generated BOOLEAN DEFAULT FALSE;
     ALTER TABLE asset_disposals ADD COLUMN financial_entries_generated_at TIMESTAMP;
     ```

### Business Logic

1. **Financial Entries Generation Logic**
   - Implement a function to generate financial entries for disposal:
     ```
     function generateDisposalFinancialEntries(disposalId, assetId, disposalDate, disposalProceeds) {
       // Get disposal details
       const disposal = getDisposalById(disposalId);
       
       // Get asset details
       const asset = getAssetById(assetId);
       
       // Get accounting configuration
       const accountingConfig = getAccountingConfiguration();
       
       const entries = [];
       
       // 1. Entry to remove asset from books (credit asset account)
       entries.push({
         entryType: 'ASSET_REMOVAL',
         accountCode: asset.assetAccountCode,
         accountName: 'Asset Account',
         debit: 0,
         credit: asset.assetCost,
         description: `Remove asset ${asset.assetName} from books due to disposal`
       });
       
       // 2. Entry to remove accumulated depreciation (debit accumulated depreciation account)
       entries.push({
         entryType: 'DEPRECIATION_REMOVAL',
         accountCode: asset.accumulatedDepreciationAccountCode,
         accountName: 'Accumulated Depreciation Account',
         debit: disposal.accumulatedDepreciation,
         credit: 0,
         description: `Remove accumulated depreciation for asset ${asset.assetName} due to disposal`
       });
       
       // 3. Entry to record disposal proceeds (debit cash/bank account)
       if (disposalProceeds > 0) {
         entries.push({
           entryType: 'DISPOSAL_PROCEEDS',
           accountCode: accountingConfig.disposalProceedsAccountCode,
           accountName: 'Disposal Proceeds Account',
           debit: disposalProceeds,
           credit: 0,
           description: `Record proceeds from disposal of asset ${asset.assetName}`
         });
       }
       
       // 4. Entry to record gain/loss (balance the entries)
       const netBookValue = asset.assetCost - disposal.accumulatedDepreciation;
       const gainLoss = disposalProceeds - netBookValue;
       
       if (gainLoss !== 0) {
         entries.push({
           entryType: 'GAIN_LOSS',
           accountCode: gainLoss > 0 ? accountingConfig.gainAccountCode : accountingConfig.lossAccountCode,
           accountName: gainLoss > 0 ? 'Gain on Disposal Account' : 'Loss on Disposal Account',
           debit: gainLoss < 0 ? Math.abs(gainLoss) : 0,
           credit: gainLoss > 0 ? gainLoss : 0,
           description: `Record ${gainLoss > 0 ? 'gain' : 'loss'} on disposal of asset ${asset.assetName}`
         });
       }
       
       // Calculate totals
       const totalDebit = entries.reduce((sum, entry) => sum + entry.debit, 0);
       const totalCredit = entries.reduce((sum, entry) => sum + entry.credit, 0);
       
       return {
         disposalId,
         assetId,
         assetName: asset.assetName,
         financialEntries: entries,
         summary: {
           totalDebit,
           totalCredit,
           balanced: Math.abs(totalDebit - totalCredit) < 0.01 // Allow for small rounding differences
         }
       };
     }
     ```

2. **Accounting Configuration Logic**
   - Implement logic to retrieve accounting configuration for disposals
   - Support different account codes based on asset type or category
   - Allow for customization of account codes

3. **Validation Logic**
   - Validate that all required data is available
   - Ensure that the generated entries are balanced
   - Verify that account codes are valid

## Frontend Tasks

### UI Components

1. **Financial Entries Preview Component**
   - Create a component to display a preview of financial entries
   - Show entries in a table format with columns for:
     - Account Code/Name
     - Description
     - Debit
     - Credit
   - Include a summary section showing totals
   - Add visual indicators for balanced/unbalanced entries

2. **Disposal Confirmation Enhancement**
   - Update the disposal confirmation dialog to include financial entries preview
   - Add a checkbox to confirm review of financial entries
   - Include a "Generate Financial Entries" button

3. **Financial Entries Export Component**
   - Add export options for financial entries
   - Include buttons for different export formats (Excel, PDF, CSV)
   - Show a loading indicator during export generation

### API Calls

1. **Preview Financial Entries**
   - Call GET `/api/assets/{assetId}/disposal/financial-entries/preview` when reviewing disposal
   - Send disposal date and proceeds
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Generate Financial Entries**
   - Call POST `/api/assets/{assetId}/disposal/financial-entries` when confirming disposal
   - Send disposal ID, date, and proceeds
   - Handle loading states and error scenarios
   - Display the generated entries

3. **Export Financial Entries**
   - Call GET `/api/assets/{assetId}/disposal/financial-entries/{disposalId}/export` when exporting
   - Specify the desired format
   - Handle the file download
   - Show appropriate notifications for success or failure

### User Flows

1. **Preview Financial Entries**
   - User completes the disposal form
   - User clicks "Review Financial Entries" button
   - System generates a preview of the financial entries
   - User reviews the entries and their impact

2. **Confirm Disposal with Financial Entries**
   - User reviews the financial entries preview
   - User confirms that the entries are correct
   - User clicks "Confirm Disposal" button
   - System processes the disposal and generates the financial entries
   - System displays a success message with a summary of the entries

3. **Export Financial Entries**
   - User views the generated financial entries
   - User selects an export format
   - User clicks "Export" button
   - System generates and downloads the export file
   - User can open the file to view the exported entries

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DI-01 (Display Accumulated Depreciation in Disposal Screen) must be implemented first
- US-DEP-DI-02 (Calculate Gain/Loss on Disposal) must be implemented first
- Asset disposal functionality must be available
- Accounting configuration must be available

### Cross-team Dependencies
- Finance team needs to provide the accounting rules for disposal entries
- Finance team needs to specify the required account codes
- UI/UX team should provide design for displaying financial entries
- QA team needs to develop test cases for financial entries generation