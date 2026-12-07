# Workflow Transaction Frontend Implementation Guide

This document provides detailed implementation guidance for the frontend tasks related to fixing the workflow transaction detail page and adding delete functionality.

## Task 1: Fix Workflow Transaction Detail Page

### Issue Analysis
The 404 error when accessing workflow transaction details could be caused by:
1. Incorrect routing in the frontend
2. Improper parameter passing to the API
3. Error in the component rendering

### Implementation Steps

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

## Task 2: Add Delete Button to Workflow Transaction List

### Implementation Steps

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

## Task 3: Update Navigation and Routing

### Implementation Steps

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

## Testing Guidelines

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