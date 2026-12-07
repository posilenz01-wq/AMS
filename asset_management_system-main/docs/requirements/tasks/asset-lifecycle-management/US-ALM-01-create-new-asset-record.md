# Tasks for US-ALM-01: Create New Asset Record

**User Story:**  
As an Asset Manager, I want to create a new asset record in the system, so that I can track the asset throughout its lifecycle from the moment of acquisition.

**Acceptance Criteria:**  
- Given I am logged in as an Asset Manager  
- When I navigate to the asset acquisition form  
- Then I should be able to enter all asset identification details (name, description, type)  
- And I should be able to enter procurement information (purchase date, cost, vendor)  
- And I should be able to enter technical specifications (manufacturer, model, serial number)  
- And I should be able to upload purchase documents  
- When I submit the form  
- Then a new asset should be created with "New" status  
- And I should receive a confirmation message  

---

## Backend Tasks

- **API Endpoints**
  - `POST /api/assets`
    - Accepts asset identification, procurement info, technical specs, and document upload.
    - Request schema:  
      - name, description, type  
      - purchase_date, cost, vendor  
      - manufacturer, model, serial_number  
      - documents (file upload, optional)
    - Response: asset ID, status, confirmation message

- **Database Changes**
  - Add fields to `assets` table/model if not present:
    - name, description, type, purchase_date, cost, vendor, manufacturer, model, serial_number, status, document_path(s)
  - Create table/model for asset documents if supporting multiple uploads.

- **Business Logic**
  - On asset creation, set status to "New"
  - Store uploaded documents securely and link to asset record
  - Validate required fields and file types

- **Dependencies & Assumptions**
  - Requires authentication (Asset Manager role)
  - File storage system (local or cloud) must be configured

- **Prerequisites**
  - User must be authenticated and authorized as Asset Manager

- **Cross-team Needs**
  - UI/UX team to provide asset acquisition form design
  - DevOps to configure file storage

---

## Frontend Tasks

- **UI Components**
  - Asset Acquisition Form (new page/component)
    - Fields: name, description, type, purchase_date, cost, vendor, manufacturer, model, serial_number
    - File upload for purchase documents
    - Submit and cancel buttons

- **API Calls**
  - Call `POST /api/assets` with form data and files
  - Handle response: show confirmation or error

- **User Flows**
  - Validate all required fields before submission
  - Show upload progress for documents
  - Display confirmation message on success
  - Show error messages for validation or upload failures

- **Events, Validation, Error States**
  - Validate date, cost (numeric), file type/size
  - Show inline errors for invalid fields
  - Disable submit button during upload

---