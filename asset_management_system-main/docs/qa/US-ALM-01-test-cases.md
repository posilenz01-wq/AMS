# Detailed Test Cases for US-ALM-01: Create New Asset Record

## Authentication and Access Control

### TC-1.1: Verify access to asset creation form for authorized users
**Priority**: High  
**Preconditions**: 
- Test user with Asset Manager role exists in the system
- User is not logged in

**Test Steps**:
1. Navigate to the login page (http://localhost:3000/login)
2. Enter valid Asset Manager credentials:
   - Username: asset_manager
   - Password: secure_password
3. Click the "Login" button
4. Navigate to the asset management section
5. Look for and click on "Add New Asset" or similar button

**Expected Results**:
- User successfully logs in
- Asset management section is accessible
- "Add New Asset" button or option is visible
- Clicking the button navigates to the asset acquisition form
- All form fields are visible and enabled

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-1.2: Verify access restriction for unauthorized users
**Priority**: High  
**Preconditions**: 
- Test user with non-Asset Manager role exists in the system
- User is not logged in

**Test Steps**:
1. Navigate to the login page (http://localhost:3000/login)
2. Enter valid credentials for a non-Asset Manager role:
   - Username: regular_user
   - Password: secure_password
3. Click the "Login" button
4. Navigate to the asset management section (if accessible)
5. Look for "Add New Asset" button or try to access the asset creation form directly via URL

**Expected Results**:
- User successfully logs in
- Either:
  - Asset management section does not show "Add New Asset" button, OR
  - Attempting to access the asset creation form directly results in access denied message or redirect

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

## UI Form Validation

### TC-2.1: Verify all required fields are present in the form
**Priority**: High  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form

**Test Steps**:
1. Observe the asset acquisition form
2. Check for the presence of the following fields:
   - Asset identification details:
     - Name
     - Description
     - Type
   - Procurement information:
     - Purchase date
     - Cost
     - Vendor
   - Technical specifications:
     - Manufacturer
     - Model
     - Serial number
   - Document upload section
3. Check for the presence of Submit and Cancel buttons

**Expected Results**:
- All required fields are present in the form
- Fields are properly labeled
- Required fields are marked with an asterisk (*) or similar indicator
- Submit and Cancel buttons are present

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-2.2: Verify form validation for required fields
**Priority**: High  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form

**Test Steps**:
1. Leave all fields empty
2. Click the Submit button
3. Observe validation messages

**Expected Results**:
- Form does not submit
- Validation error messages appear for all required fields
- Error messages are clear and indicate what information is required

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-2.3: Verify date field validation
**Priority**: Medium  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form

**Test Steps**:
1. Fill in all required fields with valid data except the purchase date
2. Enter the following invalid date formats in the purchase date field:
   a. "abcd" (text instead of date)
   b. "13/13/2023" (invalid month and day)
   c. "2023/02/30" (invalid day for month)
   d. Future date (e.g., one year from current date)
3. For each invalid date, click the Submit button and observe validation

**Expected Results**:
- Form does not submit for any invalid date
- Validation error message appears for the date field
- Error message clearly indicates the expected date format
- System prevents selection or entry of invalid dates

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-2.4: Verify cost field validation
**Priority**: Medium  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form

**Test Steps**:
1. Fill in all required fields with valid data except the cost field
2. Enter the following invalid values in the cost field:
   a. "abcd" (text instead of number)
   b. "-1000" (negative value)
   c. "1,000,000,000,000" (extremely large value)
   d. "100.abc" (partial numeric)
3. For each invalid value, click the Submit button and observe validation

**Expected Results**:
- Form does not submit for any invalid cost value
- Validation error message appears for the cost field
- Error message clearly indicates that a valid numeric value is required
- System may format the entered value according to currency standards

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-2.5: Verify file upload functionality
**Priority**: Medium  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form
- Test document files are available (PDF, DOCX, etc.)

**Test Steps**:
1. Fill in all required fields with valid data
2. Click on the file upload button or area
3. Select a valid document file (e.g., PDF invoice)
4. Observe the upload process and indication

**Expected Results**:
- File selection dialog opens when clicking the upload button/area
- Selected file name is displayed after selection
- Upload progress indicator is shown (if applicable)
- Upon successful upload, file name and possibly size are displayed
- No error messages are shown

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-2.6: Verify file type validation
**Priority**: Medium  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form
- Test files of various types are available (PDF, DOCX, EXE, etc.)

**Test Steps**:
1. Fill in all required fields with valid data
2. Click on the file upload button or area
3. Attempt to select an invalid file type (e.g., .exe, .bat, .sh)
4. Observe the system's response

**Expected Results**:
- System either prevents selection of invalid file types in the file dialog, OR
- System shows an error message after selection of an invalid file type
- Error message clearly indicates which file types are allowed
- Invalid file is not uploaded

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-2.7: Verify file size validation
**Priority**: Low  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form
- A test file exceeding the maximum allowed size is available

**Test Steps**:
1. Fill in all required fields with valid data
2. Click on the file upload button or area
3. Select a file that exceeds the maximum allowed size
4. Observe the system's response

**Expected Results**:
- System shows an error message indicating the file size limit
- Error message clearly states the maximum allowed file size
- Oversized file is not uploaded

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

## Asset Creation Functionality

### TC-3.1: Verify successful asset creation with minimum required fields
**Priority**: High  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form

**Test Steps**:
1. Fill in only the required fields with valid data:
   - Name: "Test Laptop Minimum"
   - Type: "Electronic/Computer"
   - Purchase date: [Current date - 1 day]
   - Cost: "1000.00"
   - Serial Number: "MIN12345"
2. Leave all optional fields empty
3. Click the Submit button
4. Observe the system's response

**Expected Results**:
- Form submits successfully
- Confirmation message is displayed
- User is redirected to the appropriate page (asset list or asset details)
- New asset is created with "New" status
- All entered data is correctly saved

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-3.2: Verify successful asset creation with all fields
**Priority**: High  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form
- Test document file is available

**Test Steps**:
1. Fill in all fields with valid data:
   - Name: "Test Laptop Complete"
   - Description: "Complete test laptop with all fields"
   - Type: "Electronic/Computer"
   - Purchase date: [Current date - 1 day]
   - Cost: "1200.00"
   - Vendor: "Test Vendor Inc."
   - Manufacturer: "Test Manufacturer"
   - Model: "Test Model X1"
   - Serial Number: "COMP12345"
2. Upload a valid document file
3. Click the Submit button
4. Observe the system's response

**Expected Results**:
- Form submits successfully
- Confirmation message is displayed
- User is redirected to the appropriate page (asset list or asset details)
- New asset is created with "New" status
- All entered data is correctly saved
- Uploaded document is associated with the asset

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-3.3: Verify asset creation with duplicate serial number
**Priority**: Medium  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form
- An asset with serial number "DUP12345" already exists in the system

**Test Steps**:
1. Fill in all required fields with valid data
2. Enter "DUP12345" as the serial number
3. Click the Submit button
4. Observe the system's response

**Expected Results**:
- Form does not submit
- Error message is displayed indicating that the serial number already exists
- User remains on the asset acquisition form
- No new asset is created

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-3.4: Verify cancel button functionality
**Priority**: Low  
**Preconditions**: 
- User is logged in as Asset Manager
- User has navigated to the asset acquisition form

**Test Steps**:
1. Fill in some fields with valid data
2. Click the Cancel button
3. Observe the system's response

**Expected Results**:
- Form is cleared or user is redirected away from the form
- No asset is created
- No confirmation prompt is shown (or if shown, canceling the prompt returns to the form)

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

## API Testing

### TC-4.1: Verify POST /api/assets endpoint with valid data
**Priority**: High  
**Preconditions**: 
- API testing tool is available (Postman, curl, etc.)
- Valid authentication token for Asset Manager role is available

**Test Steps**:
1. Prepare a POST request to http://localhost:8000/api/assets
2. Add authentication header with valid token
3. Add the following JSON payload:
   ```json
   {
     "name": "API Test Laptop",
     "description": "Laptop created via API",
     "type": "Electronic/Computer",
     "purchase_date": "2023-04-15",
     "cost": 1300.00,
     "vendor": "API Vendor",
     "manufacturer": "API Manufacturer",
     "model": "API Model X1",
     "serial_number": "API12345"
   }
   ```
4. Send the request
5. Observe the response

**Expected Results**:
- API returns a 201 Created status code
- Response includes the asset ID, status ("New"), and confirmation message
- Response data matches the submitted data
- Asset is created in the system

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-4.2: Verify POST /api/assets endpoint with missing required fields
**Priority**: High  
**Preconditions**: 
- API testing tool is available
- Valid authentication token for Asset Manager role is available

**Test Steps**:
1. Prepare a POST request to http://localhost:8000/api/assets
2. Add authentication header with valid token
3. Add the following JSON payload with missing required fields:
   ```json
   {
     "description": "Laptop with missing required fields",
     "vendor": "API Vendor",
     "manufacturer": "API Manufacturer"
   }
   ```
4. Send the request
5. Observe the response

**Expected Results**:
- API returns a 400 Bad Request status code
- Response includes error details specifying the missing required fields
- No asset is created in the system

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-4.3: Verify POST /api/assets endpoint with invalid data types
**Priority**: Medium  
**Preconditions**: 
- API testing tool is available
- Valid authentication token for Asset Manager role is available

**Test Steps**:
1. Prepare a POST request to http://localhost:8000/api/assets
2. Add authentication header with valid token
3. Add the following JSON payload with invalid data types:
   ```json
   {
     "name": "Invalid Data Types",
     "description": "Asset with invalid data types",
     "type": "Electronic/Computer",
     "purchase_date": "not-a-date",
     "cost": "not-a-number",
     "vendor": 12345,
     "manufacturer": "API Manufacturer",
     "model": "API Model X1",
     "serial_number": "API12345"
   }
   ```
4. Send the request
5. Observe the response

**Expected Results**:
- API returns a 400 Bad Request status code
- Response includes error details specifying the fields with invalid data types
- No asset is created in the system

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-4.4: Verify POST /api/assets endpoint with invalid authentication
**Priority**: High  
**Preconditions**: 
- API testing tool is available

**Test Steps**:
1. Prepare a POST request to http://localhost:8000/api/assets
2. Either:
   a. Omit the authentication header, OR
   b. Add an invalid/expired authentication token
3. Add a valid JSON payload
4. Send the request
5. Observe the response

**Expected Results**:
- API returns a 401 Unauthorized or 403 Forbidden status code
- Response includes an error message about authentication/authorization
- No asset is created in the system

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

## Database Verification

### TC-5.1: Verify database record creation
**Priority**: High  
**Preconditions**: 
- Access to the database is available
- A new asset has been created through the UI or API

**Test Steps**:
1. Connect to the database
2. Query the assets table for the newly created asset
3. Verify all fields in the database record

**Expected Results**:
- Database record exists for the newly created asset
- All fields contain the correct values as entered during creation
- Status field is set to "New"
- Created_at and updated_at timestamps are present and accurate

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-5.2: Verify document storage
**Priority**: Medium  
**Preconditions**: 
- Access to the file storage system is available
- A new asset has been created with document upload

**Test Steps**:
1. Connect to the file storage system (file system or cloud storage)
2. Locate the uploaded document using the path stored in the database
3. Verify the document content

**Expected Results**:
- Document is stored in the designated location
- Document path in the database correctly points to the stored file
- Document content matches the originally uploaded file

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

## Integration Testing

### TC-6.1: Verify asset appears in asset list after creation
**Priority**: High  
**Preconditions**: 
- User is logged in as Asset Manager
- A new asset has been created

**Test Steps**:
1. Navigate to the asset list page
2. Look for the newly created asset in the list
3. Verify the displayed information

**Expected Results**:
- Newly created asset appears in the asset list
- Asset information is correctly displayed in the list
- Status is shown as "New"

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]

### TC-6.2: Verify asset details page after creation
**Priority**: Medium  
**Preconditions**: 
- User is logged in as Asset Manager
- A new asset has been created with all fields and document upload

**Test Steps**:
1. Navigate to the asset details page for the newly created asset
2. Verify all displayed information
3. Check for the uploaded document link or preview

**Expected Results**:
- Asset details page displays all information correctly
- All fields show the values entered during creation
- Status is shown as "New"
- Uploaded document is accessible via link or preview
- Document can be downloaded or viewed

**Actual Results**: [To be filled during testing]
**Status**: Not Executed
**Comments**: [Any additional observations]