"""
Services for the workflows app.
"""

from abc import abstractmethod
from django.utils.translation import gettext_lazy as _
from rest_framework.exceptions import PermissionDenied

from apps.workflows.models import WorkflowTemplate, WorkflowRoleAssignment


class WorkflowHandler:

    @abstractmethod
    def handle_approval(self, workflow_instance, user):
        """
        Handle approval of a workflow instance.
        
        Args:
            workflow_instance: The workflow instance being approved.
            user: The user approving the workflow instance.
        """
        pass

    @abstractmethod
    def handle_rejection(self, workflow_instance, user):
        """
        Handle rejection of a workflow instance.
        
        Args:
            workflow_instance: The workflow instance being rejected.
            user: The user rejecting the workflow instance.
        """
        pass

    


class WorkflowRoleService:
    """
    Service for workflow role operations.
    """
    
    @staticmethod
    def check_user_can_access_workflow(user, workflow_template):
        """
        Check if a user can access a workflow template based on their roles.
        
        Args:
            user: The user to check.
            workflow_template: The workflow template to check access for.
            
        Returns:
            bool: True if the user can access the workflow template, False otherwise.
        """
        # Superusers can access all workflows
        if user.is_superuser:
            return True
        
        # Get all roles assigned to this workflow
        assigned_roles = WorkflowRoleAssignment.objects.filter(
            workflow_template=workflow_template
        ).values_list('role__name', flat=True)
        
        # Check if the user has any of the assigned roles
        for role_name in assigned_roles:
            if user.has_role(role_name):
                return True
        
        return False
    
    @staticmethod
    def enforce_workflow_role_access(user, workflow_template):
        """
        Enforce that a user has the necessary role to access a workflow template.
        
        Args:
            user: The user to check.
            workflow_template: The workflow template to check access for.
            
        Raises:
            PermissionDenied: If the user does not have the necessary role.
        """
        if not WorkflowRoleService.check_user_can_access_workflow(user, workflow_template):
            raise PermissionDenied(
                _("You do not have the necessary role to access this workflow.")
            )
    
    @staticmethod
    def get_accessible_workflows(user):
        """
        Get all workflow templates that a user can access based on their roles.
        
        Args:
            user: The user to check.
            
        Returns:
            QuerySet: A queryset of workflow templates that the user can access.
        """
        # Superusers can access all workflows
        if user.is_superuser:
            return WorkflowTemplate.objects.all()
        
        # Get all roles that the user has
        # user_roles = []
        # for group in user.groups.all():
        #     user_roles.append(group.name)
        user_roles = list(
            user.role_assignments.select_related('role').values_list('role__name', flat=True)
        )

        # Get all workflow templates that have these roles assigned
        workflow_ids = WorkflowRoleAssignment.objects.filter(
            role__name__in=user_roles
        ).values_list('workflow_template_id', flat=True)
        
        return WorkflowTemplate.objects.filter(id__in=workflow_ids)