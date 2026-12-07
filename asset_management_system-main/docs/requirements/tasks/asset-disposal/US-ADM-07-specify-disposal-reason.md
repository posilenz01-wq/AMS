# US-ADM-07: Specify Disposal Reason

**User Story**: As an asset manager, I want to specify the reason for disposal from a standardized list, so that disposal trends can be analyzed.

## Backend Tasks

### API Endpoints

1. **Create Disposal Reasons List Endpoint**
   - Create `GET /api/asset-disposal/reasons` endpoint to retrieve standardized list of disposal reasons
   - Implement filtering for active/inactive reasons
   - Return reason ID, name, description, and status

2. **Create Disposal Reason Assignment Endpoint**
   - Create `POST /api/asset-disposal/{id}/reason` endpoint to assign reason to disposal
   - Validate that the reason exists and is active
   - Allow for additional comments to be added

3. **Create Disposal Reason Update Endpoint**
   - Create `PUT /api/asset-disposal/{id}/reason` endpoint to update assigned reason
   - Implement validation and permission checking
   - Track changes for audit purposes

### Database Changes

1. **Create Disposal Reasons Master Table**
   - Create table to store standardized disposal reasons
   - Fields: id, name, description, is_active, created_by, created_at, updated_by, updated_at
   - Create migration script for the new table
   - Populate with initial set of standard reasons

2. **Update Asset Disposal Table with Reason Fields**
   - Add or ensure the following reason fields exist in the asset disposal table:
     - `reason_id` (foreign key to disposal reasons table)
     - `reason_comments` (text)
     - `reason_assigned_by` (user_id)
     - `reason_assigned_at` (timestamp)
   - Create migration script for the table updates if needed

3. **Create Reason Change History Table**
   - Create table to track changes to disposal reasons
   - Fields: id, disposal_id, old_reason_id, new_reason_id, old_comments, new_comments, changed_by, changed_at
   - Create migration script for the new table

### Business Logic

1. **Implement Reason Assignment Logic**
   ```
   function assignDisposalReason(disposalId, reasonData) {
     validateReasonData(reasonData);
     
     const disposal = getDisposalById(disposalId);
     if (!disposal) {
       throw new NotFoundError('Disposal record not found');
     }
     
     const reason = getReasonById(reasonData.reason_id);
     if (!reason) {
       throw new ValidationError('Invalid disposal reason');
     }
     
     if (!reason.is_active) {
       throw new ValidationError('Disposal reason is inactive');
     }
     
     // If updating, store old values for history
     if (disposal.reason_id) {
       logReasonChange(
         disposalId, 
         disposal.reason_id, 
         reasonData.reason_id,
         disposal.reason_comments,
         reasonData.comments
       );
     }
     
     updateDisposalReason(disposalId, {
       reason_id: reasonData.reason_id,
       reason_comments: reasonData.comments,
       reason_assigned_by: getCurrentUser().id,
       reason_assigned_at: new Date()
     });
     
     return {
       reason,
       comments: reasonData.comments
     };
   }
   ```

2. **Implement Reason Validation Logic**
   ```
   function validateReasonData(reasonData) {
     if (!reasonData.reason_id) {
       throw new ValidationError('Disposal reason is required');
     }
     
     const reason = getReasonById(reasonData.reason_id);
     if (!reason) {
       throw new ValidationError('Invalid disposal reason');
     }
     
     if (!reason.is_active) {
       throw new ValidationError('Disposal reason is inactive');
     }
     
     return true;
   }
   ```

3. **Implement Reason Trend Analysis Logic**
   ```
   function analyzeDisposalReasons(filters) {
     const disposals = getDisposalsByFilters(filters);
     
     const reasonCounts = {};
     const reasonTrends = {};
     
     disposals.forEach(disposal => {
       const reasonId = disposal.reason_id;
       const disposalDate = new Date(disposal.disposal_date);
       const month = disposalDate.getMonth() + 1;
       const year = disposalDate.getFullYear();
       const period = `${year}-${month.toString().padStart(2, '0')}`;
       
       // Count by reason
       reasonCounts[reasonId] = (reasonCounts[reasonId] || 0) + 1;
       
       // Track trends by month
       if (!reasonTrends[reasonId]) {
         reasonTrends[reasonId] = {};
       }
       
       reasonTrends[reasonId][period] = (reasonTrends[reasonId][period] || 0) + 1;
     });
     
     return {
       counts: reasonCounts,
       trends: reasonTrends
     };
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Disposal Reason Selection Component**
   - Create dropdown/select component for choosing disposal reason
   - Implement search functionality for large reason lists
   - Add tooltips with reason descriptions

2. **Create Comments Input Component**
   - Create text area for additional context/comments
   - Implement character counter and validation
   - Add placeholder text with guidance

3. **Create Reason History Component**
   - Create component to display history of reason changes
   - Implement timeline view with user and timestamp
   - Add ability to view previous values

### API Calls

1. **Implement Reasons List Retrieval**
   - Create service function to call `GET /api/asset-disposal/reasons`
   - Handle loading states and error states
   - Implement caching for performance optimization

2. **Implement Reason Assignment**
   - Create service function to call `POST /api/asset-disposal/{id}/reason`
   - Implement validation before submission
   - Handle success and error responses with appropriate user feedback

3. **Implement Reason Update**
   - Create service function to call `PUT /api/asset-disposal/{id}/reason`
   - Implement validation before submission
   - Handle optimistic updates for better user experience

### User Flows

1. **Implement Reason Selection Flow**
   - Create intuitive reason selection with search and filtering
   - Implement auto-complete for quick selection
   - Add recently used reasons for quick access

2. **Implement Comments Entry Flow**
   - Create expandable comments field with formatting options
   - Implement character limit with visual indicator
   - Add suggestion for common comments based on selected reason

3. **Implement Validation and Submission Flow**
   - Create validation checks for required fields
   - Implement clear error messages for validation failures
   - Add confirmation before final submission

## Dependencies & Assumptions

### Prerequisites

- Asset disposal process must be implemented
- User permission system must support asset manager role
- Standardized list of disposal reasons must be defined

### Cross-team Dependencies

- Business analysts must provide initial list of standard disposal reasons
- Data analytics team must provide requirements for trend analysis
- UI/UX team must provide mockups for reason selection interface

## Implementation Notes

1. The system should maintain a standardized list of disposal reasons for consistency.
2. Reasons should have an active/inactive status rather than being deleted.
3. The UI should make it easy to select from common reasons while allowing for less common ones.
4. Comments should be encouraged but optional for additional context.
5. All reason changes should be tracked for audit and analysis purposes.
6. The system should support analysis of disposal reasons over time.
7. The initial list of standard reasons should be configurable by administrators.