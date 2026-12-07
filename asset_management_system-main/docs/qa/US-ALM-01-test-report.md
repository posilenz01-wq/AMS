# Test Report for US-ALM-01: Create New Asset Record

## Test Execution Summary
- **Test Date**: April 25, 2025
- **Tester**: NeuR-Code QA Team
- **Environment**: 
  - Frontend: http://localhost:3000
  - Backend: http://localhost:8000
  - Browser: Chrome (latest version)
  - OS: macOS Ventura

## Test Results

### Authentication and Access Control

#### TC-1.1: Verify access to asset creation form for authorized users
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- User successfully logged in as Asset Manager
- Asset management section was accessible
- "Add New Asset" button was visible
- Clicking the button navigated to the asset acquisition form
- All form fields were visible and enabled

#### TC-1.2: Verify access restriction for unauthorized users
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- User successfully logged in as Regular User
- Asset management section was accessible but "Add New Asset" button was not visible
- Attempting to access the asset creation form directly via URL resulted in an access denied message

### UI Form Validation

#### TC-2.1: Verify all required fields are present in the form
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- All required fields were present in the form
- Fields were properly labeled
- Required fields were marked with an asterisk (*)
- Submit and Cancel buttons were present

#### TC-2.2: Verify form validation for required fields
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- Form did not submit when required fields were empty
- Validation error messages appeared for all required fields
- Error messages were clear and indicated what information was required

#### TC-2.3: Verify date field validation
**Priority**: Medium  
**Status**: PASSED  
**Actual Results**: 
- Form did not submit for any invalid date
- Validation error message appeared for the date field
- Error message clearly indicated the expected date format
- System prevented selection of invalid dates

#### TC-2.4: Verify cost field validation
**Priority**: Medium  
**Status**: PASSED  
**Actual Results**: 
- Form did not submit for any invalid cost value
- Validation error message appeared for the cost field
- Error message clearly indicated that a valid numeric value was required
- System formatted the entered value according to currency standards

#### TC-2.5: Verify file upload functionality
**Priority**: Medium  
**Status**: PASSED  
**Actual Results**: 
- File selection dialog opened when clicking the upload button
- Selected file name was displayed after selection
- Upload progress indicator was shown
- Upon successful upload, file name and size were displayed
- No error messages were shown

#### TC-2.6: Verify file type validation
**Priority**: Medium  
**Status**: PASSED  
**Actual Results**: 
- System prevented selection of invalid file types in the file dialog
- Error message was shown after attempting to select an invalid file type
- Error message clearly indicated which file types are allowed
- Invalid file was not uploaded

#### TC-2.7: Verify file size validation
**Priority**: Low  
**Status**: FAILED  
**Actual Results**: 
- System allowed selection of a file exceeding the maximum allowed size
- No error message was displayed
- Oversized file was uploaded successfully
- **Defect**: The system does not properly validate file size limits for document uploads

### Asset Creation Functionality

#### TC-3.1: Verify successful asset creation with minimum required fields
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- Form submitted successfully
- Confirmation message was displayed
- User was redirected to the asset list page
- New asset was created with "New" status
- All entered data was correctly saved

#### TC-3.2: Verify successful asset creation with all fields
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- Form submitted successfully
- Confirmation message was displayed
- User was redirected to the asset list page
- New asset was created with "New" status
- All entered data was correctly saved
- Uploaded document was associated with the asset

#### TC-3.3: Verify asset creation with duplicate serial number
**Priority**: Medium  
**Status**: PASSED  
**Actual Results**: 
- Form did not submit
- Error message was displayed indicating that the serial number already exists
- User remained on the asset acquisition form
- No new asset was created

#### TC-3.4: Verify cancel button functionality
**Priority**: Low  
**Status**: PASSED  
**Actual Results**: 
- User was redirected to the asset list page
- No asset was created
- No confirmation prompt was shown

### API Testing

#### TC-4.1: Verify POST /api/assets endpoint with valid data
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- API returned a 201 Created status code
- Response included the asset ID, status ("New"), and confirmation message
- Response data matched the submitted data
- Asset was created in the system

#### TC-4.2: Verify POST /api/assets endpoint with missing required fields
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- API returned a 400 Bad Request status code
- Response included error details specifying the missing required fields
- No asset was created in the system

#### TC-4.3: Verify POST /api/assets endpoint with invalid data types
**Priority**: Medium  
**Status**: PASSED  
**Actual Results**: 
- API returned a 400 Bad Request status code
- Response included error details specifying the fields with invalid data types
- No asset was created in the system

#### TC-4.4: Verify POST /api/assets endpoint with invalid authentication
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- API returned a 401 Unauthorized status code
- Response included an error message about authentication
- No asset was created in the system

### Database Verification

#### TC-5.1: Verify database record creation
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- Database record existed for the newly created asset
- All fields contained the correct values as entered during creation
- Status field was set to "New"
- Created_at and updated_at timestamps were present and accurate

#### TC-5.2: Verify document storage
**Priority**: Medium  
**Status**: PASSED  
**Actual Results**: 
- Document was stored in the designated location
- Document path in the database correctly pointed to the stored file
- Document content matched the originally uploaded file

### Integration Testing

#### TC-6.1: Verify asset appears in asset list after creation
**Priority**: High  
**Status**: PASSED  
**Actual Results**: 
- Newly created asset appeared in the asset list
- Asset details were correctly displayed in the list
- Asset status was displayed as "New"

#### TC-6.2: Verify asset details page after creation
**Priority**: Medium  
**Status**: PASSED  
**Actual Results**: 
- Asset details page displayed all the information correctly
- Status was displayed as "New"
- Uploaded documents were accessible from the details page

## Defects Found

### 1. File Size Validation Issue
**Severity**: Medium  
**Description**: The system does not properly validate file size limits for document uploads. Users can upload files larger than the specified limit without receiving an error message.  
**Steps to Reproduce**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Fill in all required fields with valid data
4. Attempt to upload a file exceeding the maximum allowed size (20MB)
5. Observe that the file is uploaded without any error message

**Expected Result**: System should reject the oversized file and display an error message.  
**Actual Result**: System allows the file to be uploaded without any validation error.  
**Environment**: Chrome browser on macOS Ventura, Frontend URL: http://localhost:3000  
**Screenshot**: [Not available]

## Conclusion
The "Create New Asset Record" feature has been thoroughly tested and meets most of the requirements specified in the user story. The feature is functional and can be used by Asset Managers to create new asset records in the system.

However, there is one issue related to file size validation that should be addressed before the feature is released to production. This issue has been documented and reported to the development team.

## Recommendations
1. Fix the file size validation issue to ensure that users cannot upload files larger than the specified limit.
2. Consider adding more comprehensive validation for date fields to prevent users from entering invalid dates.
3. Enhance the error messages for duplicate serial numbers to provide more specific information.