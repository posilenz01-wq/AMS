# Workflow Transaction Detail Page Fix and Delete Functionality

## User Story
As a user, I want to view workflow transaction details and have the ability to delete workflow transactions so that I can manage workflow transactions effectively.

## Acceptance Criteria
1. When clicking "View" in the workflow transaction list, the detail page should load correctly without 404 error
2. The workflow transaction list should include a delete option for each transaction
3. The delete functionality should remove the transaction after confirmation
4. Appropriate permissions should be enforced for the delete operation

## Backend Tasks

### 1. Fix Workflow Transaction Detail API Endpoint
- **API Endpoint**: Ensure the `WorkflowTransactionDetailView` in `backend/apps/workflows/api/views/workflow_transactions.py` is working correctly
- **Database Schema**: No changes needed
- **Business Logic**: Verify that `WorkflowStatusService.get_workflow_transaction_details()` returns the correct data structure
- **Prerequisites**: None

### 2. Add Workflow Transaction Delete API Endpoint
- **API Endpoint**: Add DELETE method to `WorkflowTransactionDetailView` in `backend/apps/workflows/api/views/workflow_transactions.py`
- **Database Schema**: No changes needed
- **Business Logic**: 
  - Implement transaction deletion logic
  - Add appropriate permission checks
  - Handle related records (approval tasks, history, etc.)
- **Prerequisites**: None

### 3. Update API Documentation
- **API Endpoint**: Update API documentation to include the delete endpoint
- **Database Schema**: No changes needed
- **Business Logic**: No changes needed
- **Prerequisites**: Completion of Task 2

## Frontend Tasks

### 1. Fix Workflow Transaction Detail Page
- **UI Components**: Debug and fix the `WorkflowTransactionDetail` component in `frontend/src/components/workflows/WorkflowTransactionDetail/WorkflowTransactionDetail.tsx`
- **API Calls**: Verify that `useGetWorkflowTransactionByIdQuery` is being called with the correct parameters
- **User Flows**: Ensure proper error handling and loading states
- **Prerequisites**: Backend Task 1 completion

### 2. Add Delete Button to Workflow Transaction List
- **UI Components**: Update `WorkflowTransactionList` component in `frontend/src/components/workflows/WorkflowTransactionList/WorkflowTransactionList.tsx` to include a delete button
- **API Calls**: Add a new mutation in `workflowTransactionApi.ts` for deleting transactions
- **User Flows**: 
  - Implement confirmation dialog before deletion
  - Handle success/error states
  - Refresh the list after successful deletion
- **Prerequisites**: Backend Task 2 completion

### 3. Update Navigation and Routing
- **UI Components**: Verify that all routes related to workflow transactions are correctly defined
- **API Calls**: No changes needed
- **User Flows**: Ensure proper navigation between list and detail views
- **Prerequisites**: Frontend Tasks 1 and 2 completion