# Tasks for US-ALM-03: Assign RFID Tags

**User Story:**  
As an Asset Manager, I want to assign RFID tags to assets during the intake process, so that assets can be tracked electronically throughout their lifecycle.

**Acceptance Criteria:**  
- Given I am logged in as an Asset Manager  
- When I am processing a new asset  
- Then I should be able to assign an RFID tag to the asset  
- And I should be able to verify the RFID tag is working  
- When I complete the assignment  
- Then the asset record should be updated with the RFID tag information  
- And the system should recognize the tag in future scans  

---

## Backend Tasks

- **API Endpoints**
  - `POST /api/assets/{asset_id}/assign-rfid`
    - Accepts RFID tag ID and verification status.
    - Request schema:  
      - asset_id (path), rfid_tag_id (body), verification_status (body)
    - Response: updated asset record, confirmation message

- **Database Changes**
  - Add/ensure fields in `assets` table/model:
    - rfid_tag_id, rfid_verified (boolean), rfid_assignment_date

- **Business Logic**
  - Validate RFID tag is unique and not already assigned
  - Optionally, integrate with RFID reader for live verification
  - Update asset record with RFID info and verification status

- **Dependencies & Assumptions**
  - Requires authentication (Asset Manager role)
  - RFID reader integration available (hardware/software)
  - RFID tag inventory managed

- **Prerequisites**
  - User must be authenticated and authorized as Asset Manager

- **Cross-team Needs**
  - Hardware team for RFID reader integration
  - UI/UX team for RFID assignment flow

---

## Frontend Tasks

- **UI Components**
  - RFID Assignment Modal/Page
    - Input for RFID tag ID (manual or scan)
    - Verification status display
    - Assign/confirm button

- **API Calls**
  - Call `POST /api/assets/{asset_id}/assign-rfid` with tag info
  - Handle response: show confirmation or error

- **User Flows**
  - Scan or enter RFID tag
  - Verify tag (live or simulated)
  - Assign tag and show confirmation

- **Events, Validation, Error States**
  - Validate RFID tag format and uniqueness
  - Show error if tag is already assigned
  - Display verification status and errors

---