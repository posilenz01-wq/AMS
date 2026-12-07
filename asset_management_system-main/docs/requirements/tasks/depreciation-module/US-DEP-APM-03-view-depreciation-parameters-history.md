# US-DEP-APM-03: View Depreciation Parameters History

## User Story
**As a** Finance Auditor,  
**I want to** view the history of changes to depreciation parameters for an asset,  
**So that** I can audit changes and ensure compliance with financial policies.

## Acceptance Criteria
- **Given** I am on the asset details page
- **When** I navigate to the depreciation parameters history section
- **Then** I should see a chronological list of all changes to depreciation parameters
- **And** Each entry should show:
  - Date and time of change
  - User who made the change
  - Previous values
  - New values
  - Reason for change (if provided)

## Backend Tasks

### API Endpoints

1. **Get Depreciation Parameters History API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/depreciation-parameters/history`
   - **Query Parameters**:
     - `page`: Page number for pagination (default: 1)
     - `pageSize`: Number of records per page (default: 10)
     - `sortBy`: Field to sort by (default: 'created_at')
     - `sortOrder`: Sort order ('asc' or 'desc', default: 'desc')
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
             "id": "string",
             "assetId": "string",
             "previousValues": {
               "depreciationRate": "number",
               "depreciationStartDate": "date",
               "expectedEndDate": "date",
               "residualValue": "number",
               "accumulatedDepreciationOpeningBalance": "number"
             },
             "newValues": {
               "depreciationRate": "number",
               "depreciationStartDate": "date",
               "expectedEndDate": "date",
               "residualValue": "number",
               "accumulatedDepreciationOpeningBalance": "number"
             },
             "changeReason": "string",
             "createdAt": "datetime",
             "createdBy": {
               "id": "string",
               "name": "string"
             }
           }
         ]
       }
     }
     ```

2. **Export Depreciation Parameters History API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/{assetId}/depreciation-parameters/history/export`
   - **Query Parameters**:
     - `format`: Export format ('csv' or 'pdf', default: 'csv')
     - `dateFrom`: Filter by date from (optional)
     - `dateTo`: Filter by date to (optional)
   - **Response**: File download (CSV or PDF)

### Database Changes

1. **Utilize Existing Tables**
   - Use the `depreciation_parameters_history` table created for US-DEP-APM-01
   - Ensure the table includes a `change_reason` column

2. **Add Previous Values to History Table**
   - Modify the `depreciation_parameters_history` table to store previous values:
     ```sql
     ALTER TABLE depreciation_parameters_history 
     ADD COLUMN previous_depreciation_rate DECIMAL(5,2),
     ADD COLUMN previous_depreciation_start_date DATE,
     ADD COLUMN previous_expected_end_date DATE,
     ADD COLUMN previous_residual_value DECIMAL(15,2),
     ADD COLUMN previous_accumulated_depreciation_opening_balance DECIMAL(15,2);
     ```

### Business Logic

1. **History Tracking Logic**
   - When updating depreciation parameters, capture both previous and new values
   - Store the complete record in the history table
   - Include user information, timestamp, and reason for change

2. **Export Logic**
   - Implement CSV export functionality with proper formatting
   - Implement PDF export functionality with proper formatting and styling
   - Apply date filters if provided

## Frontend Tasks

### UI Components

1. **Depreciation Parameters History Section**
   - Add a new section or tab to the asset details page for depreciation parameters history
   - Create a table component to display the history records with columns for:
     - Date/Time
     - User
     - Parameter
     - Previous Value
     - New Value
     - Reason for Change
   - Implement pagination controls
   - Add sorting functionality for columns
   - Include export buttons (CSV and PDF)

2. **History Detail Modal**
   - Create a modal component to show detailed information for a specific history record
   - Display all parameters that were changed
   - Show previous and new values side by side
   - Include user information and timestamp
   - Display the reason for change

### API Calls

1. **Fetch Depreciation Parameters History**
   - Call GET `/api/assets/{assetId}/depreciation-parameters/history` when loading the history section
   - Handle pagination, sorting, and filtering
   - Handle loading states and error scenarios
   - Update the table with the fetched data

2. **Export History**
   - Call GET `/api/assets/{assetId}/depreciation-parameters/history/export` when the user clicks an export button
   - Set the appropriate format parameter
   - Handle the file download
   - Show appropriate notifications for success or failure

### User Flows

1. **View Depreciation Parameters History**
   - User navigates to asset details page
   - User selects the depreciation parameters history section/tab
   - System loads and displays the history records
   - User can sort by different columns
   - User can navigate between pages of history records

2. **View History Record Details**
   - User clicks on a history record in the table
   - System displays the history detail modal
   - User can view all details of the change
   - User closes the modal to return to the history list

3. **Export History Records**
   - User clicks the CSV or PDF export button
   - System initiates the export request
   - System downloads the file to the user's device
   - System shows a success notification
   - User can open the downloaded file to view the exported data

## Dependencies & Assumptions

### Prerequisites
- US-DEP-APM-01 (Configure Depreciation Parameters) must be implemented first
- Asset details page must be available
- User authentication and authorization system must be in place
- User must have appropriate permissions to view asset history

### Cross-team Dependencies
- Finance team needs to specify the format and content requirements for history exports
- UI/UX team should provide design mockups for the history view
- QA team needs to develop test cases for history tracking and export functionality