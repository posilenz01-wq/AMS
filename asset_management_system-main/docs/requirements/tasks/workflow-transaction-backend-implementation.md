# Workflow Transaction Backend Implementation Guide

This document provides detailed implementation guidance for the backend tasks related to fixing the workflow transaction detail page and adding delete functionality.

## Task 1: Fix Workflow Transaction Detail API Endpoint

### Issue Analysis
The 404 error when accessing workflow transaction details suggests that either:
1. The URL routing is incorrect
2. The view is not handling the request properly
3. The transaction ID is not being found in the database

### Implementation Steps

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

## Task 2: Add Workflow Transaction Delete API Endpoint

### Implementation Steps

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

## Task 3: Update API Documentation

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

## Testing Guidelines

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