# Workflow Transaction Tasks

## User Story
As a user, I want to view workflow transaction details and have the ability to delete workflow transactions so that I can manage workflow transactions effectively.

## Acceptance Criteria
1. When clicking "View" in the workflow transaction list, the detail page should load correctly without 404 error
2. The workflow transaction list should include a delete option for each transaction
3. The delete functionality should remove the transaction after confirmation
4. Appropriate permissions should be enforced for the delete operation

## Task Overview

The workflow transaction functionality currently has two issues:
1. The detail page returns a 404 error when clicked from the list view
2. The list view is missing a delete option for workflow transactions

## Backend Tasks

### 1. Fix Workflow Transaction Detail API Endpoint

#### Issue Analysis
The 404 error when accessing workflow transaction details suggests that either:
1. The URL routing is incorrect
2. The view is not handling the request properly
3. The transaction ID is not being found in the database

#### Implementation Steps

1. **Verify URL Configuration**
   - Check `backend/apps/workflows/api/urls_transactions.py` to ensure the detail endpoint is correctly configured:
   ```python
   path('<uuid:pk>/', WorkflowTransactionDetailView.as_view(), name='workflow-transaction-detail')
   ```

2. **Debug WorkflowTransactionDetailView**
   - Add logging to `retrieve()` method in `WorkflowTransactionDetailView` to track:
     - The requested transaction ID
     - Whether the object is found
     - The response from `WorkflowStatusService.get_workflow_transaction_details()`

3. **Fix WorkflowStatusService**
   - Review `get_workflow_transaction_details()` method in `WorkflowStatusService` to ensure it:
     - Properly handles the case when a transaction is not found
     - Returns the expected data structure
     - Includes all necessary related data (tasks, history, etc.)

4. **Add Error Handling**
   - Update the view to handle exceptions gracefully:
   ```python
   def retrieve(self, request, *args, **kwargs):
       try:
           instance = self.get_object()
           transaction_details = WorkflowStatusService.get_workflow_transaction_details(instance.id)
           return Response(transaction_details)
       except WorkflowTransaction.DoesNotExist:
           return Response(
               {"error": "Workflow transaction not found"},
               status=status.HTTP_404_NOT_FOUND
           )
       except Exception as e:
           return Response(
               {"error": str(e)},
               status=status.HTTP_500_INTERNAL_SERVER_ERROR
           )
   ```

### 2. Add Workflow Transaction Delete API Endpoint

#### Implementation Steps

1. **Update WorkflowTransactionDetailView**
   - Add `destroy()` method to handle DELETE requests:
   ```python
   def destroy(self, request, *args, **kwargs):
       instance = self.get_object()
       
       # Check if transaction can be deleted
       if instance.status not in ['pending', 'rejected']:
           return Response(
               {"error": "Only pending or rejected transactions can be deleted"},
               status=status.HTTP_400_BAD_REQUEST
           )
       
       # Store transaction ID for logging
       transaction_id = instance.transaction_id
       
       # Delete the transaction
       instance.delete()
       
       # Log the deletion
       logger.info(f"Workflow transaction {transaction_id} deleted by user {request.user.id}")
       
       return Response(status=status.HTTP_204_NO_CONTENT)
   ```

2. **Add Permission Check**
   - Create a custom permission class in `apps/core/permissions/workflow_permissions.py`:
   ```python
   class CanDeleteWorkflowTransaction(permissions.BasePermission):
       """
       Permission to check if user can delete a workflow transaction.
       """
       def has_object_permission(self, request, view, obj):
           # Only allow deletion for:
           # 1. Admin users
           # 2. The initiator of the transaction
           # 3. Users with explicit delete permission
           
           if request.user.is_superuser:
               return True
               
           if obj.initiator == request.user:
               return True
               
           if request.user.has_perm('workflows.delete_workflowtransaction'):
               return True
               
           return False
   ```

3. **Update View Permissions**
   - Add the permission to `WorkflowTransactionDetailView`:
   ```python
   from apps.core.permissions.workflow_permissions import CanDeleteWorkflowTransaction
   
   class WorkflowTransactionDetailView(generics.RetrieveDestroyAPIView):
       permission_classes = [IsAuthenticated]
       serializer_class = WorkflowTransactionDetailSerializer
       queryset = WorkflowTransaction.objects.all()
       
       def get_permissions(self):
           if self.request.method == 'DELETE':
               return [IsAuthenticated(), CanDeleteWorkflowTransaction()]
           return [IsAuthenticated()]
   ```

4. **Handle Related Records**
   - Update the model to use `on_delete=models.CASCADE` for related records, or implement custom deletion logic:
   ```python
   # In models_transaction.py, ensure related models have:
   workflow_transaction = models.ForeignKey(
       WorkflowTransaction,
       on_delete=models.CASCADE,
       ...
   )
   ```

5. **Add Transaction Deletion Service**
   - Create a service method in `WorkflowStatusService`:
   ```python
   @classmethod
   def delete_workflow_transaction(cls, transaction_id, user):
       """
       Delete a workflow transaction and all related records.
       
       Args:
           transaction_id: ID of the transaction to delete
           user: User performing the deletion
           
       Returns:
           dict: Result of the operation
       """
       try:
           transaction = WorkflowTransaction.objects.get(id=transaction_id)
           
           # Check if transaction can be deleted
           if transaction.status not in ['pending', 'rejected']:
               return {
                   'success': False,
                   'message': 'Only pending or rejected transactions can be deleted'
               }
           
           # Store transaction ID for logging
           transaction_id_str = transaction.transaction_id
           
           # Delete the transaction (will cascade to related records)
           transaction.delete()
           
           logger.info(f"Workflow transaction {transaction_id_str} deleted by user {user.id}")
           
           return {
               'success': True,
               'message': f"Workflow transaction {transaction_id_str} deleted successfully"
           }
       except WorkflowTransaction.DoesNotExist:
           return {
               'success': False,
               'message': f"Workflow transaction {transaction_id} not found"
           }
       except Exception as e:
           logger.error(f"Error deleting workflow transaction {transaction_id}: {str(e)}")
           return {
               'success': False,
               'message': f"Error deleting workflow transaction: {str(e)}"
           }
   ```

### 3. Update API Documentation

1. **Add Swagger Documentation**
   - Update the `WorkflowTransactionDetailView` with proper docstrings:
   ```python
   class WorkflowTransactionDetailView(generics.RetrieveDestroyAPIView):
       """
       API view for retrieving and deleting workflow transaction details.
       
       retrieve:
           Get detailed information about a workflow transaction.
           
       destroy:
           Delete a workflow transaction.
           Only pending or rejected transactions can be deleted.
           Only admins, the transaction initiator, or users with explicit permission can delete transactions.
       """
   ```

2. **Update API Schema**
   - If using drf-yasg, add decorators for the delete operation:
   ```python
   @swagger_auto_schema(
       operation_description="Delete a workflow transaction",
       responses={
           204: "No Content - Transaction deleted successfully",
           400: "Bad Request - Transaction cannot be deleted",
           403: "Forbidden - User does not have permission",
           404: "Not Found - Transaction not found"
       }
   )
   def destroy(self, request, *args, **kwargs):
       # Implementation as above
   ```

### Backend Testing Guidelines

1. **Unit Tests**
   - Test the `WorkflowTransactionDetailView.retrieve` method
   - Test the `WorkflowTransactionDetailView.destroy` method
   - Test the `CanDeleteWorkflowTransaction` permission class
   - Test the `WorkflowStatusService.delete_workflow_transaction` method

2. **Test Cases**
   - Retrieving an existing transaction returns 200 and correct data
   - Retrieving a non-existent transaction returns 404
   - Deleting a pending transaction as admin returns 204
   - Deleting a pending transaction as initiator returns 204
   - Deleting a pending transaction as unauthorized user returns 403
   - Deleting an approved transaction returns 400
   - Deleting a non-existent transaction returns 404

## Frontend Tasks

### 1. Fix Workflow Transaction Detail Page

#### Issue Analysis
The 404 error when accessing workflow transaction details could be caused by:
1. Incorrect routing in the frontend
2. Improper parameter passing to the API
3. Error in the component rendering

#### Implementation Steps

1. **Verify Route Configuration**
   - Check `frontend/src/routes.tsx` to ensure the workflow transaction detail route is correctly defined:
   ```tsx
   <Route path="/workflow-transactions/:id" element={<WorkflowTransactionDetail />} />
   ```

2. **Debug API Call**
   - Update the `WorkflowTransactionDetail` component to better handle API errors:
   ```tsx
   // In WorkflowTransactionDetail.tsx
   const { 
     data: transaction, 
     isLoading: isLoadingTransaction, 
     error: transactionError 
   } = useGetWorkflowTransactionByIdQuery(
     transactionId || '', 
     { skip: !transactionId }
   );
   
   // Add more detailed error handling
   if (transactionError) {
     console.error('Error fetching transaction:', transactionError);
     return (
       <Alert severity="error" sx={{ mt: 2 }}>
         {isErrorWithMessage(transactionError) 
           ? transactionError.data?.error || 'Error loading transaction details'
           : 'Error loading transaction details. The transaction may not exist or you may not have permission to view it.'}
       </Alert>
     );
   }
   ```

3. **Add Error Type Checking**
   - Create a utility function to check error types:
   ```tsx
   // In a utils file
   export const isErrorWithMessage = (error: unknown): error is { data: { error: string } } => {
     return (
       typeof error === 'object' &&
       error !== null &&
       'data' in error &&
       typeof error.data === 'object' &&
       error.data !== null &&
       'error' in error.data &&
       typeof error.data.error === 'string'
     );
   };
   ```

4. **Fix Component Rendering**
   - Ensure the component handles all possible data states:
   ```tsx
   // In WorkflowTransactionDetail.tsx
   
   // Handle undefined transactionId
   if (!transactionId) {
     return (
       <Alert severity="warning" sx={{ mt: 2 }}>
         No transaction ID provided.
       </Alert>
     );
   }
   
   // Loading state
   if (isLoadingTransaction) {
     return (
       <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
         <CircularProgress />
       </Box>
     );
   }
   
   // Error state
   if (transactionError || !transaction) {
     // Error handling as above
   }
   
   // Render component with data
   return (
     // Component JSX
   );
   ```

5. **Add Console Logging**
   - Add temporary logging to help debug the issue:
   ```tsx
   useEffect(() => {
     console.log('Transaction ID:', transactionId);
     console.log('Transaction data:', transaction);
     console.log('Transaction error:', transactionError);
   }, [transactionId, transaction, transactionError]);
   ```

### 2. Add Delete Button to Workflow Transaction List

#### Implementation Steps

1. **Add Delete Mutation to API**
   - Update `workflowTransactionApi.ts` to include a delete mutation:
   ```tsx
   // In workflowTransactionApi.ts
   deleteWorkflowTransaction: builder.mutation<void, string>({
     query: (id) => ({
       url: `workflow-transactions/${id}/`,
       method: 'DELETE',
     }),
     invalidatesTags: (result, error, id) => [
       { type: 'WorkflowTransaction', id },
       { type: 'WorkflowTransaction', id: 'LIST' },
     ],
   }),
   
   // Export the hook
   export const {
     // ... existing exports
     useDeleteWorkflowTransactionMutation,
   } = workflowTransactionApi;
   ```

2. **Create Confirmation Dialog Component**
   - Create a reusable confirmation dialog:
   ```tsx
   // In components/common/ConfirmationDialog.tsx
   import {
     Button,
     Dialog,
     DialogActions,
     DialogContent,
     DialogContentText,
     DialogTitle,
   } from '@mui/material';
   import React from 'react';
   
   interface ConfirmationDialogProps {
     open: boolean;
     title: string;
     message: string;
     confirmText?: string;
     cancelText?: string;
     onConfirm: () => void;
     onCancel: () => void;
   }
   
   const ConfirmationDialog: React.FC<ConfirmationDialogProps> = ({
     open,
     title,
     message,
     confirmText = 'Confirm',
     cancelText = 'Cancel',
     onConfirm,
     onCancel,
   }) => {
     return (
       <Dialog open={open} onClose={onCancel}>
         <DialogTitle>{title}</DialogTitle>
         <DialogContent>
           <DialogContentText>{message}</DialogContentText>
         </DialogContent>
         <DialogActions>
           <Button onClick={onCancel} color="primary">
             {cancelText}
           </Button>
           <Button onClick={onConfirm} color="error" variant="contained">
             {confirmText}
           </Button>
         </DialogActions>
       </Dialog>
     );
   };
   
   export default ConfirmationDialog;
   ```

3. **Update WorkflowTransactionList Component**
   - Add delete button and confirmation dialog:
   ```tsx
   // In WorkflowTransactionList.tsx
   import { Delete as DeleteIcon } from '@mui/icons-material';
   import { useDeleteWorkflowTransactionMutation } from '../../../store/api/workflowTransactionApi';
   import ConfirmationDialog from '../../common/ConfirmationDialog';
   import { useSnackbar } from 'notistack';
   
   const WorkflowTransactionList = ({ onViewTransaction }: WorkflowTransactionListProps): React.ReactElement => {
     // Existing code...
     
     // Add state for delete confirmation
     const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
     const [transactionToDelete, setTransactionToDelete] = useState<string | null>(null);
     
     // Add delete mutation
     const [deleteTransaction, { isLoading: isDeleting }] = useDeleteWorkflowTransactionMutation();
     
     // Add snackbar for notifications
     const { enqueueSnackbar } = useSnackbar();
     
     // Handle delete button click
     const handleDeleteClick = (transactionId: string) => {
       setTransactionToDelete(transactionId);
       setDeleteDialogOpen(true);
     };
     
     // Handle delete confirmation
     const handleDeleteConfirm = async () => {
       if (!transactionToDelete) return;
       
       try {
         await deleteTransaction(transactionToDelete).unwrap();
         enqueueSnackbar('Workflow transaction deleted successfully', { variant: 'success' });
         refetch(); // Refresh the list
       } catch (error) {
         console.error('Error deleting transaction:', error);
         enqueueSnackbar(
           isErrorWithMessage(error) 
             ? error.data?.error || 'Failed to delete transaction'
             : 'Failed to delete transaction',
           { variant: 'error' }
         );
       } finally {
         setDeleteDialogOpen(false);
         setTransactionToDelete(null);
       }
     };
     
     // Handle delete cancellation
     const handleDeleteCancel = () => {
       setDeleteDialogOpen(false);
       setTransactionToDelete(null);
     };
     
     // In the table row, add delete button
     <TableCell align="right">
       <Stack direction="row" spacing={1} justifyContent="flex-end">
         <Tooltip title="View Details">
           <Button
             size="small"
             variant="outlined"
             startIcon={<VisibilityIcon />}
             onClick={() => handleViewTransaction(transaction.id)}
           >
             View
           </Button>
         </Tooltip>
         
         <Tooltip title="Delete Transaction">
           <Button
             size="small"
             variant="outlined"
             color="error"
             startIcon={<DeleteIcon />}
             onClick={() => handleDeleteClick(transaction.id)}
             disabled={transaction.status !== 'pending' && transaction.status !== 'rejected'}
           >
             Delete
           </Button>
         </Tooltip>
       </Stack>
     </TableCell>
     
     // Add confirmation dialog
     <ConfirmationDialog
       open={deleteDialogOpen}
       title="Delete Workflow Transaction"
       message="Are you sure you want to delete this workflow transaction? This action cannot be undone."
       confirmText="Delete"
       cancelText="Cancel"
       onConfirm={handleDeleteConfirm}
       onCancel={handleDeleteCancel}
     />
   };
   ```

4. **Add Loading State for Delete Action**
   - Update the delete button to show loading state:
   ```tsx
   <Button
     size="small"
     variant="outlined"
     color="error"
     startIcon={isDeleting && transactionToDelete === transaction.id ? <CircularProgress size={16} /> : <DeleteIcon />}
     onClick={() => handleDeleteClick(transaction.id)}
     disabled={(isDeleting && transactionToDelete === transaction.id) || (transaction.status !== 'pending' && transaction.status !== 'rejected')}
   >
     {isDeleting && transactionToDelete === transaction.id ? 'Deleting...' : 'Delete'}
   </Button>
   ```

5. **Add Permission Check**
   - Only show delete button if user has permission:
   ```tsx
   import { useSelector } from 'react-redux';
   import { selectCurrentUser } from '../../../store/slices/authSlice';
   
   const WorkflowTransactionList = ({ onViewTransaction }: WorkflowTransactionListProps): React.ReactElement => {
     // Existing code...
     
     // Get current user
     const currentUser = useSelector(selectCurrentUser);
     
     // Check if user can delete transaction
     const canDeleteTransaction = (transaction) => {
       // Allow if user is admin
       if (currentUser?.is_superuser) return true;
       
       // Allow if user is the initiator
       if (transaction.initiator?.id === currentUser?.id) return true;
       
       // Allow if user has explicit permission
       if (currentUser?.permissions?.includes('workflows.delete_workflowtransaction')) return true;
       
       return false;
     };
     
     // Only show delete button if user has permission
     {canDeleteTransaction(transaction) && (
       <Tooltip title="Delete Transaction">
         <Button
           // Button props as above
         >
           Delete
         </Button>
       </Tooltip>
     )}
   };
   ```

### 3. Update Navigation and Routing

#### Implementation Steps

1. **Verify Route Definitions**
   - Check all workflow transaction related routes in `routes.tsx`:
   ```tsx
   // In routes.tsx
   <Route path="/workflow-transactions" element={<WorkflowTransactionDashboard />} />
   <Route path="/workflow-transactions/:id" element={<WorkflowTransactionDashboard />} />
   ```

2. **Update Navigation Links**
   - Ensure all links to workflow transaction details use the correct path:
   ```tsx
   // When navigating programmatically
   navigate(`/workflow-transactions/${transactionId}`);
   
   // When using Link component
   <Link to={`/workflow-transactions/${transaction.id}`}>View Details</Link>
   ```

3. **Add Breadcrumb Navigation**
   - Add breadcrumbs to improve navigation:
   ```tsx
   // In WorkflowTransactionDetail.tsx
   import { Breadcrumbs, Link as MuiLink } from '@mui/material';
   import { Link } from 'react-router-dom';
   
   // In the component
   <Breadcrumbs aria-label="breadcrumb" sx={{ mb: 2 }}>
     <MuiLink component={Link} to="/workflow-transactions" color="inherit">
       Workflow Transactions
     </MuiLink>
     <Typography color="text.primary">Transaction Details</Typography>
   </Breadcrumbs>
   ```

4. **Add Back Button**
   - Add a back button to improve navigation:
   ```tsx
   // In WorkflowTransactionDetail.tsx
   import { ArrowBack as ArrowBackIcon } from '@mui/icons-material';
   
   // In the component header
   <Box sx={{ mb: 3, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
     <Box>
       <Button
         startIcon={<ArrowBackIcon />}
         onClick={() => navigate('/workflow-transactions')}
         sx={{ mb: 1 }}
       >
         Back to Transactions
       </Button>
       <Typography variant="h5" gutterBottom>
         Transaction Details
       </Typography>
       <Typography variant="subtitle1" color="text.secondary">
         ID: {transaction.id}
       </Typography>
     </Box>
     
     <Tooltip title="Print">
       <IconButton onClick={() => window.print()}>
         <PrintIcon />
       </IconButton>
     </Tooltip>
   </Box>
   ```

### Frontend Testing Guidelines

1. **Manual Testing**
   - Test navigation from list to detail page
   - Test direct URL access to detail page
   - Test delete functionality with different user roles
   - Test delete functionality with different transaction statuses
   - Test error handling for all operations

2. **Component Testing**
   - Write tests for the `WorkflowTransactionDetail` component
   - Write tests for the `WorkflowTransactionList` component
   - Write tests for the delete functionality

3. **API Testing**
   - Test the `useGetWorkflowTransactionByIdQuery` hook
   - Test the `useDeleteWorkflowTransactionMutation` hook

## Dependencies

- Backend task 1 must be completed before frontend task 1
- Backend task 2 must be completed before frontend task 2
- Frontend tasks 1 and 2 must be completed before frontend task 3

## Estimated Effort

| Task | Estimated Hours |
|------|-----------------|
| Backend Task 1 | 2-3 hours |
| Backend Task 2 | 3-4 hours |
| Backend Task 3 | 1-2 hours |
| Frontend Task 1 | 2-3 hours |
| Frontend Task 2 | 3-4 hours |
| Frontend Task 3 | 1-2 hours |
| **Total** | **12-18 hours** |