# US-DEP-APM-04: Import Depreciation Parameters

## User Story
**As a** System Administrator,  
**I want to** import depreciation parameters for multiple assets from a CSV file,  
**So that** I can efficiently set up depreciation for newly acquired assets.

## Acceptance Criteria
- **Given** I am on the asset management page
- **When** I select the import depreciation parameters option
- **Then** I should be able to upload a CSV file with depreciation parameters
- **And** The system should validate the file format and data
- **And** The system should provide a summary of the import results
- **And** The system should allow me to review and confirm the changes

## Backend Tasks

### API Endpoints

1. **Upload CSV File API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/depreciation-parameters/import/upload`
   - **Request**: Multipart form data with CSV file
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "importId": "string",
         "totalRecords": "number",
         "validRecords": "number",
         "invalidRecords": "number",
         "validationErrors": [
           {
             "row": "number",
             "assetId": "string",
             "field": "string",
             "error": "string"
           }
         ]
       }
     }
     ```

2. **Get Import Preview API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/depreciation-parameters/import/{importId}/preview`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "importId": "string",
         "assets": [
           {
             "assetId": "string",
             "assetName": "string",
             "currentParameters": {
               "depreciationRate": "number",
               "depreciationStartDate": "date",
               "expectedEndDate": "date",
               "residualValue": "number",
               "accumulatedDepreciationOpeningBalance": "number"
             },
             "newParameters": {
               "depreciationRate": "number",
               "depreciationStartDate": "date",
               "expectedEndDate": "date",
               "residualValue": "number",
               "accumulatedDepreciationOpeningBalance": "number"
             },
             "validationIssues": ["string array of validation issues"]
           }
         ]
       }
     }
     ```

3. **Confirm Import API**
   - **Method**: POST
   - **Endpoint**: `/api/assets/depreciation-parameters/import/{importId}/confirm`
   - **Request Schema**:
     ```json
     {
       "excludedAssetIds": ["string array of asset IDs to exclude from import"]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string",
       "data": {
         "importId": "string",
         "totalProcessed": "number",
         "successCount": "number",
         "failedCount": "number",
         "failedAssets": [
           {
             "assetId": "string",
             "reason": "string"
           }
         ]
       }
     }
     ```

4. **Get CSV Template API**
   - **Method**: GET
   - **Endpoint**: `/api/assets/depreciation-parameters/import/template`
   - **Response**: CSV file download

### Database Changes

1. **Create Import History Table**
   - Create a new table to track import operations:
     ```sql
     CREATE TABLE depreciation_parameters_import_history (
       id SERIAL PRIMARY KEY,
       import_id VARCHAR(50),
       file_name VARCHAR(255),
       total_records INT,
       success_count INT,
       failed_count INT,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       created_by VARCHAR(50),
       status VARCHAR(20)
     );
     ```

2. **Create Import Detail Table**
   - Create a new table to track import details:
     ```sql
     CREATE TABLE depreciation_parameters_import_details (
       id SERIAL PRIMARY KEY,
       import_id VARCHAR(50),
       asset_id VARCHAR(50) REFERENCES assets(id),
       depreciation_rate DECIMAL(5,2),
       depreciation_start_date DATE,
       expected_end_date DATE,
       residual_value DECIMAL(15,2),
       accumulated_depreciation_opening_balance DECIMAL(15,2),
       status VARCHAR(20),
       error_message TEXT,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
     );
     ```

### Business Logic

1. **CSV Parsing and Validation Logic**
   - Parse the uploaded CSV file
   - Validate the file structure (headers, required columns)
   - Validate each row for data format and business rules
   - Store the parsed data temporarily for preview

2. **Import Preview Logic**
   - Retrieve the parsed data for the given import ID
   - Fetch current parameter values for each asset
   - Compare current and new values
   - Validate the new values for each asset
   - Return the comparison results

3. **Import Confirmation Logic**
   - Retrieve the parsed data for the given import ID
   - Exclude assets specified in the request
   - Update depreciation parameters for each asset
   - Record changes in the history table
   - Update import history with results

4. **CSV Template Generation Logic**
   - Generate a CSV file with the required columns
   - Include header row with column names
   - Include example data row
   - Include instructions in comments

## Frontend Tasks

### UI Components

1. **Import Depreciation Parameters Button**
   - Add a button to the asset management page for importing depreciation parameters
   - Display a dropdown with options for "Download Template" and "Upload CSV"

2. **CSV Upload Component**
   - Create a modal for uploading CSV files
   - Include a file input control with drag-and-drop support
   - Add validation for file type (CSV only)
   - Include "Upload" and "Cancel" buttons
   - Display loading indicator during upload

3. **Import Preview Component**
   - Create a modal to display the preview of changes
   - Show a table with columns for:
     - Asset ID/Name
     - Current Values
     - New Values
     - Validation Issues
   - Include options to exclude specific assets from the import
   - Add "Confirm", "Cancel", and "Back" buttons
   - Display summary statistics (total records, valid records, invalid records)

4. **Import Results Component**
   - Create a modal to display the import results
   - Show summary statistics (total processed, success count, failed count)
   - Display a list of failed assets with reasons
   - Include a "Close" button

### API Calls

1. **Download CSV Template**
   - Call GET `/api/assets/depreciation-parameters/import/template` when the user selects "Download Template"
   - Handle the file download
   - Show appropriate notifications for success or failure

2. **Upload CSV File**
   - Call POST `/api/assets/depreciation-parameters/import/upload` when the user submits the upload form
   - Send the CSV file as multipart form data
   - Handle loading states and error scenarios
   - Display the import preview on successful upload

3. **Get Import Preview**
   - Call GET `/api/assets/depreciation-parameters/import/{importId}/preview` if needed to refresh the preview
   - Handle loading states and error scenarios
   - Update the preview component with the fetched data

4. **Confirm Import**
   - Call POST `/api/assets/depreciation-parameters/import/{importId}/confirm` when the user confirms the import
   - Send the list of excluded asset IDs
   - Handle loading states and error scenarios
   - Display the import results on completion

### User Flows

1. **Download CSV Template**
   - User navigates to asset management page
   - User clicks the "Import Depreciation Parameters" button
   - User selects "Download Template" from the dropdown
   - System initiates the template download
   - User receives the CSV template file

2. **Upload CSV File**
   - User navigates to asset management page
   - User clicks the "Import Depreciation Parameters" button
   - User selects "Upload CSV" from the dropdown
   - System displays the CSV upload modal
   - User selects or drags a CSV file
   - User clicks "Upload" button
   - System validates the file format
   - System uploads the file and processes it
   - System displays the import preview

3. **Review and Confirm Import**
   - User reviews the preview of changes
   - User can exclude specific assets from the import
   - User clicks "Confirm" button to proceed or "Back" to select a different file
   - If confirmed, system processes the import
   - System displays the import results
   - User reviews the results and clicks "Close"
   - System refreshes the asset list to show updated parameters

## Dependencies & Assumptions

### Prerequisites
- US-DEP-APM-01 (Configure Depreciation Parameters) must be implemented first
- Asset management page must be available
- User authentication and authorization system must be in place
- User must have appropriate permissions to import depreciation parameters

### Cross-team Dependencies
- Finance team needs to provide the CSV template format and validation rules
- UI/UX team should provide design mockups for the import workflow
- QA team needs to develop test cases for CSV import scenarios