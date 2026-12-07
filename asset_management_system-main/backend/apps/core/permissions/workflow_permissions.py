"""
Workflow-specific permissions for Asset Management System.
"""

from rest_framework import permissions


class CanDeleteWorkflowTransaction(permissions.BasePermission):
    """
    Permission to check if user can delete a workflow transaction.
    """
    def has_object_permission(self, request, view, obj):
        """
        Check if the user can delete a workflow transaction.
        
        Only allow deletion for:
        1. Admin users
        2. The initiator of the transaction
        3. Users with explicit delete permission
        
        Args:
            request: The request object.
            view: The view object.
            obj: The workflow transaction object.
            
        Returns:
            bool: True if the user can delete the transaction, False otherwise.
        """
        # Allow admin users
        if request.user.is_superuser:
            return True
            
        # Allow the initiator of the transaction
        if obj.initiator == request.user:
            return True
            
        # Allow users with explicit delete permission
        if request.user.has_perm('workflows.delete_workflowtransaction'):
            return True
            
        return False