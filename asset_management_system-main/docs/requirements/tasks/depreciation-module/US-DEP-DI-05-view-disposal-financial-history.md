# US-DEP-DI-05: View Disposal Financial History

## User Story
**As a** Finance Auditor,  
**I want to** view the complete financial history of disposed assets,  
**So that** I can audit disposal transactions and verify compliance with accounting policies.

## Acceptance Criteria
- **Given** I am reviewing disposed assets
- **When** I select a disposed asset
- **Then** the system should display:
  - Original asset cost
  - Accumulated depreciation at disposal
  - Net Book Value at disposal
  - Disposal proceeds
  - Gain or loss on disposal
  - All financial entries generated for the disposal
  - Date and user who processed the disposal

## Backend Tasks

### API Endpoints

1. **Get Disposal Financial History API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/disposal/history`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "assetId": "string",
         "assetName": "string",
         "disposals": [
           {
             "disposalId": "string",
             "disposalDate": "date",
             "disposalType": "string",
             "isPartial": "boolean",
             "disposalPercentage": "number",
             "originalAssetCost": "number",
             "disposedAssetCost": "number",
             "accumulatedDepreciation": "number",
             "netBookValue": "number",
             "disposalProceeds": "number",
             "gainLoss": "number",
             "isGain": "boolean",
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
             "processedBy": {
               "userId": "string",
               "userName": "string"
             },
             "processedAt": "datetime"
           }
         ]
       }
     }
     ```

2. **Get Disposed Assets List API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/disposed`
   - **Query Parameters**:
     - `page`: Page number for pagination (default: 1)
     - `pageSize`: Number of records per page (default: 10)
     - `sortBy`: Field to sort by (default: 'disposalDate')
     - `sortOrder`: Sort order ('asc' or 'desc', default: 'desc')
     - `startDate`: Filter by disposal date from (optional)
     - `endDate`: Filter by disposal date to (optional)
     - `disposalType`: Filter by disposal type (optional)
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "totalRecords": "number",
         "totalPages": "number",
         "currentPage": "number",
         "records": [
           {
             "assetId": "string",
             "assetName": "string",
             "disposalId": "string",
             "disposalDate": "date",
             "disposalType": "string",
             "isPartial": "boolean",
             "disposalProceeds": "number",
             "gainLoss": "number",
             "isGain": "boolean"
           }
         ]
       }
     }
     ```

3. **Export Disposal Financial History API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/disposal/history/export`
   - **Query Parameters**:
     - `format`: Export format ('excel', 'pdf', 'csv', default: 'excel')
   - **Response**: File download (Excel, PDF, or CSV)

### Database Changes

1. **Use Existing Tables**
   - Utilize the existing tables created for previous user stories:
     - `asset_disposals` table for disposal records
     - `disposal_financial_entries` table for financial entries

2. **Add Audit Fields to Disposal Table**
   - Ensure the disposal table has audit fields:
     ```sql
     ALTER TABLE asset_disposals 
     ADD COLUMN IF NOT EXISTS created_by VARCHAR(50),
     ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     ADD COLUMN IF NOT EXISTS updated_by VARCHAR(50),
     ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP;
     ```

### Business Logic

1. **Disposal History Retrieval Logic**
   - Implement a function to retrieve disposal history for an asset:
     ```
     function getDisposalHistory(assetId) {
       // Get all disposals for the asset
       const disposals = getDisposalsForAsset(assetId);
       
       // For each disposal, get the financial entries
       const disposalsWithEntries = disposals.map(disposal => {
         const financialEntries = getFinancialEntriesForDisposal(disposal.id);
         const processedBy = getUserById(disposal.created_by);
         
         return {
           ...disposal,
           financialEntries,
           processedBy: {
             userId: processedBy.id,
             userName: processedBy.name
           },
           processedAt: disposal.created_at
         };
       });
       
       return disposalsWithEntries;
     }
     ```

2. **Disposed Assets List Logic**
   - Implement logic to retrieve a paginated list of disposed assets
   - Support filtering by date range and disposal type
   - Support sorting by different fields

3. **Export Formatting Logic**
   - Implement Excel export with proper formatting and styling
   - Implement PDF export with proper formatting and styling
   - Implement CSV export with proper formatting

## Frontend Tasks

### UI Components

1. **Disposed Assets List Component**
   - Create a table component to display disposed assets
   - Include columns for:
     - Asset ID/Name
     - Disposal Date
     - Disposal Type
     - Partial/Full indicator
     - Disposal Proceeds
     - Gain/Loss
   - Add filtering options for date range and disposal type
   - Add sorting options for columns
   - Add pagination controls
   - Include a "View Details" button for each asset

2. **Disposal Financial History Component**
   - Create a component to display detailed disposal history
   - Include sections for:
     - Asset Information
     - Disposal Details
     - Financial Summary
     - Financial Entries
     - Audit Information
   - Use tabs or accordions to organize the information
   - Include export buttons for different formats

3. **Financial Entries Table Component**
   - Create a table component to display financial entries
   - Include columns for:
     - Account Code/Name
     - Description
     - Debit
     - Credit
   - Add a summary row showing totals
   - Use styling to distinguish different entry types

### API Calls

1. **Fetch Disposed Assets List**
   - Call GET `/api/assets/disposed` with pagination and filtering parameters
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

2. **Fetch Disposal Financial History**
   - Call GET `/api/assets/{assetId}/disposal/history` when viewing a specific disposal
   - Handle loading states and error scenarios
   - Update the UI with the fetched data

3. **Export Disposal Financial History**
   - Call GET `/api/assets/{assetId}/disposal/history/export` with the selected format
   - Handle the file download
   - Show appropriate notifications for success or failure

### User Flows

1. **View Disposed Assets List**
   - User navigates to disposed assets list page
   - User can filter the list by date range and disposal type
   - User can sort the list by different columns
   - User can navigate between pages of results
   - User can see summary information for each disposal

2. **View Disposal Financial History**
   - User selects a disposed asset from the list
   - System displays detailed disposal history
   - User can view all financial information related to the disposal
   - User can expand sections to see more details
   - User can see who processed the disposal and when

3. **Export Disposal Financial History**
   - User views the disposal financial history
   - User selects an export format
   - User clicks "Export" button
   - System generates and downloads the export file
   - User can open the file to view the exported history

## Dependencies & Assumptions

### Prerequisites
- US-DEP-DI-01 through US-DEP-DI-04 must be implemented first
- Asset disposal functionality must be available
- Financial entries generation must be implemented

### Cross-team Dependencies
- Finance team needs to specify the required information for audit purposes
- Finance team needs to confirm export format requirements
- UI/UX team should provide design for the disposal history interface
- QA team needs to develop test cases for disposal history scenarios