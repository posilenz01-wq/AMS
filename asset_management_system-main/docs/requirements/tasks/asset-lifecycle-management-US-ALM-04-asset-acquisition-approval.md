# Tasks for US-ALM-04: Asset Acquisition Approval

**User Story:**  
As a Department Head, I want to review and approve asset acquisitions above a certain value, so that I can ensure compliance with budget constraints and procurement policies.

**Acceptance Criteria:**  
- Given I am logged in as a Department Head  
- When an asset acquisition above the threshold value is submitted  
- Then I should receive a notification for approval  
- And I should be able to view all details of the acquisition  
- And I should be able to approve or reject with comments  
- When I approve the acquisition  
- Then the asset should proceed to the next stage in the workflow  
- When I reject the acquisition  
- Then the submitter should be notified with my comments  

---

## Backend Tasks

- **API Endpoints**
  - `GET /api/assets/pending-approvals`
    - Returns list of assets pending approval for the Department Head.
  - `GET /api/assets/{asset_id}`
    - Returns full details of a specific asset acquisition.
  - `POST /api/assets/{asset_id}/approve`
    - Approves the asset acquisition, accepts optional comments.
  - `POST /api/assets/{asset_id}/reject`
    - Rejects the asset acquisition, accepts rejection comments.

- **Database Changes**
  - Add approval status, approval comments, and approval workflow fields to `assets` table/model.
  - Add notification tracking for pending approvals.

- **Business Logic**
  - Trigger approval workflow for assets above threshold value.
  - Notify Department Head of pending approval.
  - Update asset status and workflow stage on approval/rejection.
  - Notify submitter with comments on rejection.

- **Dependencies & Assumptions**
  - Requires authentication (Department Head role)
  - Notification system in place (email/in-app)

- **Prerequisites**
  - User must be authenticated and authorized as Department Head

- **Cross-team Needs**
  - UI/UX team for approval workflow screens
  - Notification/DevOps for email/in-app notifications

---

## Frontend Tasks

- **UI Components**
  - Pending Approvals List Page
  - Asset Acquisition Detail View
  - Approval/Reject Modal with comments input

- **API Calls**
  - Call `GET /api/assets/pending-approvals` to list pending items
  - Call `GET /api/assets/{asset_id}` for details
  - Call `POST /api/assets/{asset_id}/approve` or `/reject` with comments

- **User Flows**
  - Department Head receives notification and reviews details
  - Approves or rejects with comments
  - Submitter receives notification of decision

- **Events, Validation, Error States**
  - Validate comments on rejection
  - Show confirmation and error messages
  - Handle empty states (no pending approvals)

---