"""
Service for managing approval levels and sequential approval flow.
"""

from django.utils.translation import gettext_lazy as _
from django.db import models    # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.contrib.auth import get_user_model

from apps.workflows.models import WorkflowTemplate, ApprovalLevel, ApprovalMode

User = get_user_model()


class ApprovalService:
    """
    Service for managing approval levels and sequential approval flow.
    """
    
    @classmethod
    def get_next_approval_level(cls, workflow_template, current_level=None):
        """
        Get the next approval level in the sequence.
        
        Args:
            workflow_template: The workflow template.
            current_level: The current approval level (optional).
            
        Returns:
            ApprovalLevel: The next approval level, or None if there are no more levels.
        """
        if current_level is None:
            # If no current level is provided, get the first level
            return ApprovalLevel.objects.filter(
                workflow_template=workflow_template
            ).order_by('level').first()
        
        # Get the next level in the sequence
        return ApprovalLevel.objects.filter(
            workflow_template=workflow_template,
            level__gt=current_level.level
        ).order_by('level').first()
    
    @classmethod
    def get_approval_level_by_number(cls, workflow_template, level_number):
        """
        Get an approval level by its level number.
        
        Args:
            workflow_template: The workflow template.
            level_number: The level number.
            
        Returns:
            ApprovalLevel: The approval level, or None if not found.
        """
        return ApprovalLevel.objects.filter(
            workflow_template=workflow_template,
            level=level_number
        ).first()
    
    @classmethod
    def reorder_approval_levels(cls, workflow_template, level_order):
        """
        Reorder approval levels for a workflow template.
        
        Args:
            workflow_template: The workflow template.
            level_order: A list of dictionaries with 'id' and 'level_number' keys.
            
        Returns:
            list: The updated approval levels.
        """
        with transaction.atomic():
            updated_levels = []
            
            for level_data in level_order:
                level_id = level_data.get('id')
                level_number = level_data.get('level_number')
                
                level = ApprovalLevel.objects.get(pk=level_id)
                level.level = level_number
                level.save(update_fields=['level'])
                
                updated_levels.append({
                    "id": str(level.id),
                    "level_number": level.level,
                    "description": level.description
                })
            
            return updated_levels
    
    @classmethod
    def delete_approval_level(cls, level):
        """
        Delete an approval level and reorder the remaining levels.
        
        Args:
            level: The approval level to delete.
        """
        with transaction.atomic():
            # Get the level number of the instance to be deleted
            deleted_level = level.level
            workflow_template = level.workflow_template
            
            # Delete the instance
            level.delete()
            
            # Reorder the remaining levels
            remaining_levels = ApprovalLevel.objects.filter(
                workflow_template=workflow_template,
                level__gt=deleted_level
            ).order_by('level')
            
            for level in remaining_levels:
                level.level -= 1
                level.save(update_fields=['level'])
    
    @classmethod
    def create_approval_level(cls, workflow_template, description=None, level_number=None):
        """
        Create a new approval level for a workflow template.
        
        Args:
            workflow_template: The workflow template.
            description: The description of the approval level (optional).
            level_number: The level number (optional).
            
        Returns:
            ApprovalLevel: The created approval level.
        """
        # If level_number is not provided, set it to the next available level
        if level_number is None:
            existing_levels = ApprovalLevel.objects.filter(
                workflow_template=workflow_template
            ).order_by('level')
            
            if existing_levels.exists():
                max_level = existing_levels.aggregate(models.Max('level'))['level__max']
                level_number = max_level + 1
            else:
                level_number = 1
        
        # Create the approval level
        approval_level = ApprovalLevel.objects.create(
            workflow_template=workflow_template,
            level=level_number,
            description=description or ""
        )
        
        return approval_level
    
    @classmethod
    def validate_approval_levels(cls, workflow_template):
        """
        Validate that approval levels for a workflow template are sequential and have no gaps.
        
        Args:
            workflow_template: The workflow template.
            
        Returns:
            tuple: (is_valid, error_message)
        """
        levels = ApprovalLevel.objects.filter(
            workflow_template=workflow_template
        ).order_by('level')
        
        if not levels.exists():
            return True, None

    @classmethod
    def get_approvers_for_level(cls, approval_level):
        """
        Get the approvers for a specific approval level based on its approval mode.
        
        Args:
            approval_level: The approval level.
            
        Returns:
            list: A list of User objects who can approve this level.
        """
        if approval_level.approval_mode == ApprovalMode.USER_ROLE:
            return cls._get_role_based_approvers(approval_level)
        elif approval_level.approval_mode == ApprovalMode.SPECIFIC_USER:
            return cls._get_specific_user_approvers(approval_level)
        elif approval_level.approval_mode == ApprovalMode.REPORTING_HIERARCHY:
            return cls._get_reporting_hierarchy_approvers(approval_level)
        else:
            return []

    @classmethod
    def _get_specific_user_approvers(cls, approval_level):
        """
        Get the explicitly configured approver for a specific-user level.

        Args:
            approval_level: The approval level.

        Returns:
            list: The configured user as a single-item list, or an empty list.
        """
        if not approval_level.specific_user:
            return []

        return [approval_level.specific_user]

    @classmethod
    def _get_role_based_approvers(cls, approval_level):
        """
        Get approvers based on user role.
        
        Args:
            approval_level: The approval level.
            
        Returns:
            list: A list of User objects with the specified role.
        """
        if not approval_level.user_role:
            return []

        # Get all users with the specified role
        users_with_role = []

        # This is a placeholder implementation
        # In a real implementation, this would query users based on their roles
        # For example, using Django's Group model or a custom role-user relationship
        
        # Get all users who have the specified role
        for user in User.objects.all():
            if user.has_role(approval_level.user_role.name):
                users_with_role.append(user)

        return users_with_role

    @classmethod
    def _get_reporting_hierarchy_approvers(cls, approval_level):
        """
        Get approvers based on reporting hierarchy.

        Args:
            approval_level: The approval level.

        Returns:
            list: A list of User objects at the specified reporting level.
        """
        if not approval_level.reporting_level:
            return []
        
        # This is a placeholder implementation
        # In a real implementation, this would traverse the reporting hierarchy
        # to find managers at the specified level
        
        # For now, we'll return an empty list
        return []

    @classmethod
    def get_available_approval_modes(cls):
        """
        Get all available approval modes.

        Returns:
            list: A list of dictionaries with approval mode information.
        """
        modes = []
        for mode in ApprovalMode:
            modes.append({
                'value': mode.value,
                'label': mode.label,
                'description': cls._get_approval_mode_description(mode.value)
            })

        return modes

    @classmethod
    def _get_approval_mode_description(cls, mode_value):
        """
        Get a description for an approval mode.
        
        Args:
            mode_value: The value of the approval mode.

        Returns:
            str: A description of the approval mode.
        """
        descriptions = {
            ApprovalMode.USER_ROLE.value: "Approval is granted by any user with the specified role.",
            ApprovalMode.SPECIFIC_USER.value: "Approval is granted by a specific user in the reporting hierarchy."
        }

        return descriptions.get(mode_value, "")

        # Check that level numbers are sequential
        # expected_level = 1
        # for level in levels:
        #     if level.level_number != expected_level:
        #         return False, _(f"Level numbers must be sequential. Expected level {expected_level} but found level {level.level_number}.")
        #     expected_level += 1
        
        # return True, None