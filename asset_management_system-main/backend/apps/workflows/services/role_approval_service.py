"""
Service for managing role-based approvals.
"""

from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model

from apps.users.models import Role, UserRoleAssignment
from apps.workflows.models import ApprovalLevel, ApprovalMode

User = get_user_model()


class RoleApprovalService:
    """
    Service for managing role-based approvals.
    """
    
    # Assignment strategies
    STRATEGY_ROUND_ROBIN = 'round_robin'
    STRATEGY_WORKLOAD = 'workload'
    STRATEGY_RANDOM = 'random'
    
    ASSIGNMENT_STRATEGIES = [
        (STRATEGY_ROUND_ROBIN, _('Round Robin')),
        (STRATEGY_WORKLOAD, _('Workload Based')),
        (STRATEGY_RANDOM, _('Random')),
    ]
    
    @classmethod
    def get_all_roles(cls):
        """
        Get all available roles with metadata.
        
        Returns:
            list: A list of dictionaries with role information.
        """
        filters = {}

        allRoles = Role.objects.filter(**filters)

        roles = []
        for role in allRoles:
            # Count users with this role using UserRoleAssignment
            user_count = UserRoleAssignment.objects.filter(role=role).count()
            
            roles.append({
                'id': str(role.id),
                'name': role.name,
                'description': role.description or '',
                'user_count': user_count
            })
        
        return roles
    
    @classmethod
    def get_role_details(cls, role_id):
        """
        Get detailed information about a role.
        
        Args:
            role_id: The ID of the role.
            
        Returns:
            dict: A dictionary with role details.
        """
        try:
            role = Role.objects.get(pk=role_id)
            
            # Get users with this role using UserRoleAssignment
            role_assignments = UserRoleAssignment.objects.filter(role=role).select_related('user')
            users_with_role = []
            
            for assignment in role_assignments:
                user = assignment.user
                users_with_role.append({
                    'id': str(user.id),
                    'name': str(user),
                    'email': user.email
                })
            
            return {
                'id': str(role.id),
                'name': role.name,
                'description': role.description or '',
                'user_count': len(users_with_role),
                'users': users_with_role
            }
        except Role.DoesNotExist:
            return None
    
    @classmethod
    def assign_approver(cls, approval_level, strategy=STRATEGY_ROUND_ROBIN):
        """
        Assign an approver for a role-based approval level.
        
        Args:
            approval_level: The approval level.
            strategy: The assignment strategy.
            
        Returns:
            User: The assigned approver, or None if no approver could be assigned.
        """
        if approval_level.approval_mode != ApprovalMode.USER_ROLE or not approval_level.user_role:
            return None
        
        # Get all users with the specified role using UserRoleAssignment
        role_assignments = UserRoleAssignment.objects.filter(role=approval_level.user_role).select_related('user')
        users_with_role = [assignment.user for assignment in role_assignments]
        
        if not users_with_role:
            return None
        
        # Apply the assignment strategy
        if strategy == cls.STRATEGY_ROUND_ROBIN:
            return cls._assign_round_robin(users_with_role)
        elif strategy == cls.STRATEGY_WORKLOAD:
            return cls._assign_workload_based(users_with_role)
        elif strategy == cls.STRATEGY_RANDOM:
            return cls._assign_random(users_with_role)
        else:
            # Default to round robin
            return cls._assign_round_robin(users_with_role)
    
    @classmethod
    def _assign_round_robin(cls, users):
        """
        Assign an approver using round robin strategy.
        
        Args:
            users: A list of users.
            
        Returns:
            User: The assigned approver.
        """
        # This is a placeholder implementation
        # In a real implementation, this would track the last assigned user
        # and assign the next user in the list
        
        # For now, we'll just return the first user
        return users[0] if users else None
    
    @classmethod
    def _assign_workload_based(cls, users):
        """
        Assign an approver based on workload.
        
        Args:
            users: A list of users.
            
        Returns:
            User: The assigned approver.
        """
        # This is a placeholder implementation
        # In a real implementation, this would track the number of active
        # approvals for each user and assign the user with the lowest workload
        
        # For now, we'll just return the first user
        return users[0] if users else None
    
    @classmethod
    def _assign_random(cls, users):
        """
        Assign an approver randomly.
        
        Args:
            users: A list of users.
            
        Returns:
            User: The assigned approver.
        """
        import random
        
        # Return a random user from the list
        return random.choice(users) if users else None
    
    @classmethod
    def get_assignment_strategies(cls):
        """
        Get all available assignment strategies.
        
        Returns:
            list: A list of dictionaries with strategy information.
        """
        strategies = []
        for strategy_value, strategy_label in cls.ASSIGNMENT_STRATEGIES:
            strategies.append({
                'value': strategy_value,
                'label': strategy_label,
                'description': cls._get_strategy_description(strategy_value)
            })
        
        return strategies
    
    @classmethod
    def _get_strategy_description(cls, strategy_value):
        """
        Get a description for an assignment strategy.
        
        Args:
            strategy_value: The value of the assignment strategy.
            
        Returns:
            str: A description of the assignment strategy.
        """
        descriptions = {
            cls.STRATEGY_ROUND_ROBIN: "Assigns approvers in a sequential order, cycling through all available users.",
            cls.STRATEGY_WORKLOAD: "Assigns approvers based on their current workload, prioritizing users with fewer active approvals.",
            cls.STRATEGY_RANDOM: "Assigns approvers randomly from the pool of available users."
        }
        
        return descriptions.get(strategy_value, "")