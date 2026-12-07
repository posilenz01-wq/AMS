"""
Service for managing approval delegations.
"""

import logging
from datetime import datetime
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.db.models import Q
from django.core.cache import cache

from apps.workflows.models import ApprovalDelegation, DelegationStatus

logger = logging.getLogger(__name__)


class DelegationService:
    """
    Service for managing approval delegations.
    """
    
    # Cache timeout in seconds (1 hour)
    CACHE_TIMEOUT = 3600
    
    @classmethod
    def get_active_delegations(cls, user, workflow_template=None, current_time=None):
        """
        Get active delegations for a user.
        
        Args:
            user: The user to get delegations for.
            workflow_template: Optional workflow template to filter delegations.
            current_time: The current time to check against (defaults to now).
            
        Returns:
            list: A list of active delegations.
        """
        if not current_time:
            current_time = timezone.now()
            
        # Get delegations where the user is the delegator
        delegations = ApprovalDelegation.objects.filter(
            delegator=user,
            start_date__lte=current_time,
            end_date__gte=current_time,
            status=DelegationStatus.ACTIVE
        )
        
        # Filter by workflow template if provided
        if workflow_template:
            delegations = delegations.filter(
                Q(workflow_template=workflow_template) | Q(workflow_template__isnull=True)
            )
            
        return list(delegations)
    
    @classmethod
    def get_received_delegations(cls, user, workflow_template=None, current_time=None):
        """
        Get delegations received by a user.
        
        Args:
            user: The user to get delegations for.
            workflow_template: Optional workflow template to filter delegations.
            current_time: The current time to check against (defaults to now).
            
        Returns:
            list: A list of received delegations.
        """
        if not current_time:
            current_time = timezone.now()
            
        # Get delegations where the user is the delegate
        delegations = ApprovalDelegation.objects.filter(
            delegate=user,
            start_date__lte=current_time,
            end_date__gte=current_time,
            status=DelegationStatus.ACTIVE
        )
        
        # Filter by workflow template if provided
        if workflow_template:
            delegations = delegations.filter(
                Q(workflow_template=workflow_template) | Q(workflow_template__isnull=True)
            )
            
        return list(delegations)
    
    @classmethod
    def is_delegated(cls, delegator, workflow_template=None, current_time=None):
        """
        Check if a user has active delegations for a workflow template.
        
        Args:
            delegator: The user to check delegations for.
            workflow_template: Optional workflow template to filter delegations.
            current_time: The current time to check against (defaults to now).
            
        Returns:
            bool: True if the user has active delegations, False otherwise.
        """
        delegations = cls.get_active_delegations(delegator, workflow_template, current_time)
        return len(delegations) > 0
    
    @classmethod
    def get_delegate_for_user(cls, delegator, workflow_template=None, current_time=None):
        """
        Get the delegate for a user for a workflow template.
        
        Args:
            delegator: The user to get the delegate for.
            workflow_template: Optional workflow template to filter delegations.
            current_time: The current time to check against (defaults to now).
            
        Returns:
            User: The delegate, or None if not found.
        """
        delegations = cls.get_active_delegations(delegator, workflow_template, current_time)
        
        if not delegations:
            return None
            
        # Return the first delegate
        # In a real implementation, you might want to handle multiple delegates differently
        return delegations[0].delegate
    
    @classmethod
    def get_delegators_for_user(cls, delegate, workflow_template=None, current_time=None):
        """
        Get the delegators for a user for a workflow template.
        
        Args:
            delegate: The user to get the delegators for.
            workflow_template: Optional workflow template to filter delegations.
            current_time: The current time to check against (defaults to now).
            
        Returns:
            list: A list of delegators.
        """
        delegations = cls.get_received_delegations(delegate, workflow_template, current_time)
        
        # Return the delegators
        return [delegation.delegator for delegation in delegations]
    
    @classmethod
    def create_delegation(cls, delegator, delegate, workflow_template=None, start_date=None, end_date=None, reason=None):
        """
        Create a new delegation.
        
        Args:
            delegator: The user delegating approval.
            delegate: The user receiving the delegation.
            workflow_template: Optional workflow template to delegate for.
            start_date: The start date of the delegation (defaults to now).
            end_date: The end date of the delegation (required).
            reason: Optional reason for the delegation.
            
        Returns:
            tuple: (delegation, error_message)
        """
        if not start_date:
            start_date = timezone.now()
            
        if not end_date:
            return None, _("End date is required for delegation.")
            
        if start_date >= end_date:
            return None, _("End date must be after start date.")
            
        if delegator == delegate:
            return None, _("Delegator and delegate cannot be the same user.")
            
        # Check for overlapping delegations
        overlapping_delegations = ApprovalDelegation.objects.filter(
            delegator=delegator,
            status__in=[DelegationStatus.ACTIVE, DelegationStatus.SCHEDULED]
        )
        
        if workflow_template:
            overlapping_delegations = overlapping_delegations.filter(
                Q(workflow_template=workflow_template) | Q(workflow_template__isnull=True)
            )
            
        for delegation in overlapping_delegations:
            if (
                (start_date <= delegation.end_date and end_date >= delegation.start_date) or
                (delegation.start_date <= end_date and delegation.end_date >= start_date)
            ):
                return None, _("This delegation overlaps with an existing delegation.")
                
        # Create the delegation
        delegation = ApprovalDelegation.objects.create(
            delegator=delegator,
            delegate=delegate,
            workflow_template=workflow_template,
            start_date=start_date,
            end_date=end_date,
            status=DelegationStatus.SCHEDULED if start_date > timezone.now() else DelegationStatus.ACTIVE,
            reason=reason or ""
        )
        
        return delegation, None
    
    @classmethod
    def update_delegation_status(cls, delegation, status, current_time=None):
        """
        Update the status of a delegation.
        
        Args:
            delegation: The delegation to update.
            status: The new status.
            current_time: The current time to check against (defaults to now).
            
        Returns:
            tuple: (success, error_message)
        """
        if not current_time:
            current_time = timezone.now()
            
        # Check if the status is valid
        if status not in [s[0] for s in DelegationStatus.choices]:
            return False, _("Invalid status.")
            
        # Check if the delegation can be updated to the new status
        if status == DelegationStatus.ACTIVE:
            if delegation.start_date > current_time:
                return False, _("Cannot activate a delegation before its start date.")
            if delegation.end_date < current_time:
                return False, _("Cannot activate a delegation after its end date.")
                
        # Update the status
        delegation.status = status
        delegation.save()
        
        return True, None
    
    @classmethod
    def cancel_delegation(cls, delegation):
        """
        Cancel a delegation.
        
        Args:
            delegation: The delegation to cancel.
            
        Returns:
            tuple: (success, error_message)
        """
        # Check if the delegation can be canceled
        if delegation.status == DelegationStatus.INACTIVE:
            return False, _("Delegation is already inactive.")
            
        # Update the status
        delegation.status = DelegationStatus.INACTIVE
        delegation.save()
        
        return True, None
    
    @classmethod
    def get_delegation_statistics(cls, user):
        """
        Get statistics about a user's delegations.
        
        Args:
            user: The user to get statistics for.
            
        Returns:
            dict: Statistics about the user's delegations.
        """
        current_time = timezone.now()
        
        # Get active delegations
        active_delegations = cls.get_active_delegations(user, current_time=current_time)
        
        # Get scheduled delegations
        scheduled_delegations = ApprovalDelegation.objects.filter(
            delegator=user,
            start_date__gt=current_time,
            status=DelegationStatus.SCHEDULED
        )
        
        # Get received delegations
        received_delegations = cls.get_received_delegations(user, current_time=current_time)
        
        return {
            'active_delegations_count': len(active_delegations),
            'scheduled_delegations_count': scheduled_delegations.count(),
            'received_delegations_count': len(received_delegations),
            'active_delegations': [
                {
                    'id': str(delegation.id),
                    'delegate': str(delegation.delegate),
                    'workflow_template': str(delegation.workflow_template) if delegation.workflow_template else "All workflows",
                    'start_date': delegation.start_date.isoformat(),
                    'end_date': delegation.end_date.isoformat()
                }
                for delegation in active_delegations
            ],
            'received_delegations': [
                {
                    'id': str(delegation.id),
                    'delegator': str(delegation.delegator),
                    'workflow_template': str(delegation.workflow_template) if delegation.workflow_template else "All workflows",
                    'start_date': delegation.start_date.isoformat(),
                    'end_date': delegation.end_date.isoformat()
                }
                for delegation in received_delegations
            ]
        }