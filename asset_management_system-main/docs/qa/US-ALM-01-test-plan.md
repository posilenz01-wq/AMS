# Test Plan for US-ALM-01: Create New Asset Record

## Overview
This test plan covers the testing of the "Create New Asset Record" feature, which allows Asset Managers to create new asset records in the system to track assets throughout their lifecycle.

## Test Environment
- **Frontend URL**: http://localhost:3000
- **Backend API URL**: http://localhost:8000
- **Browser**: Chrome (latest version)
- **Test User**: Asset Manager role

## Test Cases

### 1. Authentication and Access Control

#### TC-1.1: Verify access to asset creation form for authorized users
**Priority**: High  
**Steps**:
1. Navigate to the login page
2. Log in with valid Asset Manager credentials
3. Navigate to the asset management section
4. Attempt to access the asset acquisition form

**Expected Result**: 
- Asset Manager should be able to access the asset acquisition form

#### TC-1.2: Verify access restriction for unauthorized users
**Priority**: High  
**Steps**:
1. Navigate to the login page
2. Log in with valid credentials for a non-Asset Manager role
3. Navigate to the asset management section
4. Attempt to access the asset acquisition form

**Expected Result**: 
- Non-Asset Manager users should not be able to access the asset acquisition form
- System should display an appropriate error message or redirect

### 2. UI Form Validation

#### TC-2.1: Verify all required fields are present in the form
**Priority**: High  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Verify the presence of all required fields:
   - Asset identification details (name, description, type)
   - Procurement information (purchase date, cost, vendor)
   - Technical specifications (manufacturer, model, serial number)
   - Document upload section

**Expected Result**: 
- All required fields should be present in the form

#### TC-2.2: Verify form validation for required fields
**Priority**: High  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Leave all fields empty
4. Click the Submit button

**Expected Result**: 
- Form should not submit
- Validation errors should be displayed for all required fields

#### TC-2.3: Verify date field validation
**Priority**: Medium  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Enter an invalid date format in the purchase date field
4. Click the Submit button

**Expected Result**: 
- Form should not submit
- Validation error should be displayed for the date field

#### TC-2.4: Verify cost field validation
**Priority**: Medium  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Enter non-numeric characters in the cost field
4. Click the Submit button

**Expected Result**: 
- Form should not submit
- Validation error should be displayed for the cost field

#### TC-2.5: Verify file upload functionality
**Priority**: Medium  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Attempt to upload a valid document (PDF, DOCX, etc.)

**Expected Result**: 
- File should be successfully uploaded
- File name should be displayed in the form

#### TC-2.6: Verify file type validation
**Priority**: Medium  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Attempt to upload an invalid file type (e.g., .exe)

**Expected Result**: 
- System should reject the invalid file type
- Error message should be displayed

#### TC-2.7: Verify file size validation
**Priority**: Low  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Attempt to upload a file exceeding the maximum allowed size

**Expected Result**: 
- System should reject the oversized file
- Error message should be displayed

### 3. Asset Creation Functionality

#### TC-3.1: Verify successful asset creation with minimum required fields
**Priority**: High  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Fill in only the required fields with valid data
4. Click the Submit button

**Expected Result**: 
- New asset should be created with "New" status
- Confirmation message should be displayed
- User should be redirected to the appropriate page (asset list or asset details)

#### TC-3.2: Verify successful asset creation with all fields
**Priority**: High  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Fill in all fields with valid data
4. Upload a valid document
5. Click the Submit button

**Expected Result**: 
- New asset should be created with "New" status
- Confirmation message should be displayed
- User should be redirected to the appropriate page (asset list or asset details)

#### TC-3.3: Verify asset creation with duplicate serial number
**Priority**: Medium  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Fill in all fields with valid data
4. Enter a serial number that already exists in the system
5. Click the Submit button

**Expected Result**: 
- System should detect the duplicate serial number
- Error message should be displayed
- Asset should not be created

#### TC-3.4: Verify cancel button functionality
**Priority**: Low  
**Steps**:
1. Log in as an Asset Manager
2. Navigate to the asset acquisition form
3. Fill in some fields
4. Click the Cancel button

**Expected Result**: 
- Form should be cleared or user should be redirected away from the form
- No asset should be created

### 4. API Testing

#### TC-4.1: Verify POST /api/assets endpoint with valid data
**Priority**: High  
**Steps**:
1. Prepare a valid API request with all required fields
2. Send a POST request to /api/assets endpoint with valid authentication

**Expected Result**: 
- API should return a 201 Created status
- Response should include the asset ID, status ("New"), and confirmation message

#### TC-4.2: Verify POST /api/assets endpoint with missing required fields
**Priority**: High  
**Steps**:
1. Prepare an API request with missing required fields
2. Send a POST request to /api/assets endpoint with valid authentication

**Expected Result**: 
- API should return a 400 Bad Request status
- Response should include error details specifying the missing fields

#### TC-4.3: Verify POST /api/assets endpoint with invalid data types
**Priority**: Medium  
**Steps**:
1. Prepare an API request with invalid data types (e.g., string for cost)
2. Send a POST request to /api/assets endpoint with valid authentication

**Expected Result**: 
- API should return a 400 Bad Request status
- Response should include error details specifying the invalid fields

#### TC-4.4: Verify POST /api/assets endpoint with invalid authentication
**Priority**: High  
**Steps**:
1. Prepare a valid API request
2. Send a POST request to /api/assets endpoint with invalid or missing authentication

**Expected Result**: 
- API should return a 401 Unauthorized or 403 Forbidden status

### 5. Database Verification

#### TC-5.1: Verify database record creation
**Priority**: High  
**Steps**:
1. Create a new asset through the UI or API
2. Verify the database record in the assets table

**Expected Result**: 
- Database record should be created with all the provided information
- Status field should be set to "New"

#### TC-5.2: Verify document storage
**Priority**: Medium  
**Steps**:
1. Create a new asset with document upload through the UI or API
2. Verify the document storage (file system or cloud storage)

**Expected Result**: 
- Document should be stored in the designated location
- Document path should be correctly linked to the asset record

### 6. Integration Testing

#### TC-6.1: Verify asset appears in asset list after creation
**Priority**: High  
**Steps**:
1. Create a new asset
2. Navigate to the asset list page

**Expected Result**: 
- Newly created asset should appear in the asset list
- Asset details should be correctly displayed

#### TC-6.2: Verify asset details page after creation
**Priority**: Medium  
**Steps**:
1. Create a new asset
2. Navigate to the asset details page for the newly created asset

**Expected Result**: 
- Asset details page should display all the information correctly
- Status should be displayed as "New"
- Uploaded documents should be accessible

## Test Data

### Asset Manager User
- Username: asset_manager
- Password: secure_password
- Role: Asset Manager

### Valid Asset Data
- **Asset Identification**
  - Name: Test Laptop
  - Description: Test laptop for QA purposes
  - Type: Electronic/Computer

- **Procurement Information**
  - Purchase Date: 2023-04-15
  - Cost: 1200.00
  - Vendor: Test Vendor Inc.

- **Technical Specifications**
  - Manufacturer: Test Manufacturer
  - Model: Test Model X1
  - Serial Number: SN12345678

- **Document**
  - Purchase Invoice (PDF)

## Defect Reporting

Defects should be reported with the following information:
- Test case ID
- Steps to reproduce
- Expected result
- Actual result
- Screenshots/videos (if applicable)
- Environment details (browser, OS, etc.)
- Severity (Critical, High, Medium, Low)

## Test Execution Schedule

- Test environment setup: [Date]
- Test execution: [Date range]
- Defect reporting and verification: [Date range]
- Test closure: [Date]

## Approval

- Prepared by: [QA Engineer Name]
- Reviewed by: [QA Lead Name]
- Approved by: [Project Manager Name]