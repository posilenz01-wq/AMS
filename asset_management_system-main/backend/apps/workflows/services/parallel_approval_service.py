"""
Service for managing parallel approvals.
"""

import logging
from django.utils.translation import gettext_lazy as _

from apps.workflows.models import ApprovalLevel, ApprovalType

logger = logging.getLogger(__name__)


class ParallelApprovalService:
    """
    Service for managing parallel approvals.
    """
    
    # Cache timeout in seconds (1 hour)
    CACHE_TIMEOUT = 3600
    
    @classmethod
    def get_required_approvers_count(cls, approval_level):
        """
        Get the number of approvers required for a parallel approval level.
        
        Args:
            approval_level: The ApprovalLevel instance.
            
        Returns:
            int: The number of approvers required, or None if all approvers are required.
        """
        if approval_level.approval_type != ApprovalType.PARALLEL:
            return None
            
        return approval_level.parallel_approvers_required
    
    @classmethod
    def is_approval_complete(cls, approval_level, approved_count, total_approvers):
        """
        Check if a parallel approval is complete based on the number of approvals received.
        
        Args:
            approval_level: The ApprovalLevel instance.
            approved_count: The number of approvals received.
            total_approvers: The total number of approvers.
            
        Returns:
            bool: True if the approval is complete, False otherwise.
        """
        if approval_level.approval_type != ApprovalType.PARALLEL:
            return False
            
        required_count = cls.get_required_approvers_count(approval_level)
        
        # If required_count is None, all approvers are required
        if required_count is None:
            return approved_count >= total_approvers
            
        return approved_count >= required_count
    
    @classmethod
    def get_approval_progress(cls, approval_level, approved_count, total_approvers):
        """
        Get the progress of a parallel approval.
        
        Args:
            approval_level: The ApprovalLevel instance.
            approved_count: The number of approvals received.
            total_approvers: The total number of approvers.
            
        Returns:
            dict: A dictionary containing progress information.
        """
        if approval_level.approval_type != ApprovalType.PARALLEL:
            return {
                'is_parallel': False,
                'message': _("Not a parallel approval level.")
            }
            
        required_count = cls.get_required_approvers_count(approval_level)
        
        # If required_count is None, all approvers are required
        if required_count is None:
            required_count = total_approvers
            
        is_complete = cls.is_approval_complete(approval_level, approved_count, total_approvers)
        
        return {
            'is_parallel': True,
            'approved_count': approved_count,
            'required_count': required_count,
            'total_approvers': total_approvers,
            'is_complete': is_complete,
            'percentage': (approved_count / required_count) * 100 if required_count > 0 else 0,
            'message': _("Approval complete.") if is_complete else _(
                f"Waiting for {required_count - approved_count} more approvals."
            )
        }
    
    @classmethod
    def validate_parallel_configuration(cls, approval_level):
        """
        Validate the parallel approval configuration for an approval level.
        
        Args:
            approval_level: The ApprovalLevel instance to validate.
            
        Returns:
            tuple: (is_valid, error_message)
        """
        if approval_level.approval_type != ApprovalType.PARALLEL:
            return True, None
            
        if approval_level.parallel_approvers_required is None:
            return True, None
            
        if approval_level.parallel_approvers_required < 1:
            return False, _("Number of required approvers must be at least 1.")
            
        return True, None
    
    @classmethod
    def get_parallel_approvers(cls, approval_level, workflow_instance):
        """
        Get the list of approvers for a parallel approval level.
        
        Args:
            approval_level: The ApprovalLevel instance.
            workflow_instance: The workflow instance being approved.
            
        Returns:
            list: A list of approvers.
        """
        # This is a placeholder implementation
        # In a real implementation, this would get the list of approvers based on the approval mode
        # and the workflow instance
        return []