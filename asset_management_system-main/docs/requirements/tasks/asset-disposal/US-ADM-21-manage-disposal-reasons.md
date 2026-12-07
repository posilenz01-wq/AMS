# US-ADM-21: Manage Disposal Reasons

**User Story**: As a system administrator, I want to manage the list of disposal reasons, so that users can select appropriate reasons when disposing of assets.

## Backend Tasks

### API Endpoints

1. **Create Disposal Reasons List Endpoint**
   - Create `GET /api/asset-disposal/reasons` endpoint
   - Return list of all disposal reasons
   - Support filtering by status (active/inactive)
   - Include usage statistics for each reason

2. **Create Disposal Reason Details Endpoint**
   - Create `GET /api/asset-disposal/reasons/{id}` endpoint
   - Return detailed information about a specific reason
   - Include usage history and associated metadata
   - Support version history if applicable

3. **Create Disposal Reason Creation Endpoint**
   - Create `POST /api/asset-disposal/reasons` endpoint
   - Accept reason name, description, and category
   - Validate input data (uniqueness, format, etc.)
   - Return created reason details

4. **Create Disposal Reason Update Endpoint**
   - Create `PUT /api/asset-disposal/reasons/{id}` endpoint
   - Accept updated reason properties
   - Validate input data
   - Return updated reason details

5. **Create Disposal Reason Deletion Endpoint**
   - Create `DELETE /api/asset-disposal/reasons/{id}` endpoint
   - Support soft deletion (marking as inactive)
   - Prevent deletion of reasons in use
   - Return deletion status

### Database Changes

1. **Create Disposal Reasons Table**
   - Create table to store disposal reasons
   - Fields: id, name, description, category, is_active, created_by, created_at, updated_at, deleted_at
   - Create migration script for the new table

2. **Create Reason Categories Table**
   - Create table to store reason categories
   - Fields: id, name, description, is_active, created_at, updated_at
   - Create migration script for the new table

3. **Create Reason Audit Log Table**
   - Create table to track changes to reasons
   - Fields: id, reason_id, action_type, previous_value, new_value, changed_by, changed_at
   - Create migration script for the new table

4. **Add Foreign Key to Asset Disposal Table**
   - Add foreign key constraint from asset_disposal.reason_id to disposal_reasons.id
   - Update existing data to match new schema
   - Create migration script for the changes

### Business Logic

1. **Implement Reason Management Logic**
   ```
   function createDisposalReason(reasonData) {
     // Validate reason data
     validateReasonData(reasonData);
     
     // Check for duplicate name
     const existingReason = getReasonByName(reasonData.name);
     if (existingReason) {
       throw new ValidationError('Reason with this name already exists');
     }
     
     // Create reason
     const reason = createReason({
       name: reasonData.name,
       description: reasonData.description,
       category: reasonData.category,
       is_active: true,
       created_by: getCurrentUser().id,
       created_at: getCurrentTimestamp(),
       updated_at: getCurrentTimestamp()
     });
     
     // Log creation for audit
     logReasonChange(reason.id, 'create', null, reason);
     
     return reason;
   }
   ```

2. **Implement Reason Update Logic**
   ```
   function updateDisposalReason(reasonId, reasonData) {
     // Get existing reason
     const existingReason = getReasonById(reasonId);
     if (!existingReason) {
       throw new NotFoundError('Disposal reason not found');
     }
     
     // Validate reason data
     validateReasonData(reasonData);
     
     // Check for duplicate name if name is changing
     if (reasonData.name !== existingReason.name) {
       const duplicateReason = getReasonByName(reasonData.name);
       if (duplicateReason) {
         throw new ValidationError('Reason with this name already exists');
       }
     }
     
     // Create copy of existing reason for audit
     const previousReason = { ...existingReason };
     
     // Update reason
     const updatedReason = updateReason(reasonId, {
       ...reasonData,
       updated_at: getCurrentTimestamp()
     });
     
     // Log update for audit
     logReasonChange(reasonId, 'update', previousReason, updatedReason);
     
     return updatedReason;
   }
   ```

3. **Implement Reason Deletion Logic**
   ```
   function deleteDisposalReason(reasonId) {
     // Get existing reason
     const existingReason = getReasonById(reasonId);
     if (!existingReason) {
       throw new NotFoundError('Disposal reason not found');
     }
     
     // Check if reason is in use
     const usageCount = getReasonUsageCount(reasonId);
     if (usageCount > 0) {
       throw new ValidationError(`Cannot delete reason that is in use (${usageCount} assets)`);
     }
     
     // Create copy of existing reason for audit
     const previousReason = { ...existingReason };
     
     // Soft delete reason
     const deletedReason = updateReason(reasonId, {
       is_active: false,
       deleted_at: getCurrentTimestamp()
     });
     
     // Log deletion for audit
     logReasonChange(reasonId, 'delete', previousReason, deletedReason);
     
     return {
       success: true,
       id: reasonId
     };
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Disposal Reasons Management Screen**
   - Create main component for managing disposal reasons
   - Implement layout with list view and detail/edit panel
   - Add responsive design for different screen sizes
   - Include screen title and description

2. **Create Reasons List Component**
   - Create table component to display disposal reasons
   - Implement sorting, filtering, and pagination
   - Add row actions (edit, delete, view usage)
   - Include status indicators for active/inactive reasons

3. **Create Reason Form Component**
   - Create form component for adding/editing reasons
   - Implement input fields for name, description, category
   - Add validation with error messages
   - Include save and cancel actions

4. **Create Reason Usage Component**
   - Create component to display reason usage statistics
   - Implement charts for usage distribution
   - Add detailed list of assets using each reason
   - Include export functionality for usage data

### API Calls

1. **Implement Reasons Retrieval**
   - Create service function to call `GET /api/asset-disposal/reasons`
   - Implement query parameter handling for filtering
   - Handle loading states and error states
   - Add caching for performance optimization

2. **Implement Reason Creation**
   - Create service function to call `POST /api/asset-disposal/reasons`
   - Handle validation errors with appropriate user feedback
   - Implement optimistic updates for better user experience
   - Add success notification with created reason details

3. **Implement Reason Update**
   - Create service function to call `PUT /api/asset-disposal/reasons/{id}`
   - Handle validation errors with appropriate user feedback
   - Implement optimistic updates for better user experience
   - Add success notification with updated reason details

4. **Implement Reason Deletion**
   - Create service function to call `DELETE /api/asset-disposal/reasons/{id}`
   - Handle validation errors (e.g., reason in use)
   - Implement confirmation dialog before deletion
   - Add success notification after deletion

### User Flows

1. **Implement Reason Management Navigation Flow**
   - Create intuitive navigation to reason management screen
   - Implement breadcrumbs for navigation context
   - Add keyboard shortcuts for common actions
   - Include help tooltips for new users

2. **Implement Reason Creation Flow**
   - Create intuitive reason creation process
   - Implement form validation with immediate feedback
   - Add category selection with option to create new categories
   - Include template suggestions for common reasons

3. **Implement Reason Editing Flow**
   - Create intuitive reason editing process
   - Implement form with pre-filled current values
   - Add validation with immediate feedback
   - Include history of previous changes

4. **Implement Reason Deletion Flow**
   - Create clear deletion process with confirmation
   - Implement usage check before deletion
   - Add option to deactivate instead of delete
   - Include undo functionality for accidental deletions

## Dependencies & Assumptions

### Prerequisites

- User permission system must support administrative roles
- Audit logging system must be in place
- Asset disposal functionality must reference reasons by ID

### Cross-team Dependencies

- Business team must provide initial list of disposal reasons
- UI/UX team must provide mockups for reason management interfaces
- Data governance team must approve reason categorization
- Compliance team must review reason management process

## Implementation Notes

1. The reason management system should be flexible to accommodate different organizational needs.
2. The UI should make it clear which reasons are in active use and cannot be deleted.
3. The system should maintain a detailed history of reason changes for audit purposes.
4. Reason names should be unique to avoid confusion during asset disposal.
5. The implementation should consider internationalization for organizations operating in multiple countries.
6. The system should support categorization of reasons for easier selection during disposal.
7. Performance considerations are important, especially for organizations with many disposal reasons.
8. The UI should provide clear feedback on validation issues when creating or editing reasons.
9. The system should prevent deletion of reasons that are in use by disposed assets.
10. The implementation should focus on the reason management functionality, as workflow integration will be handled separately by the existing system.