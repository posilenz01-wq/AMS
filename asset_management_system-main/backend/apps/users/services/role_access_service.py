"""
Service for handling role-based access control.
"""

import logging
from django.db.models import Q
from apps.users.models import RoleCategoryAccess, RoleLocationAccess, RoleStatusVisibility, UserRoleAssignment

logger = logging.getLogger(__name__)


class RoleAccessService:
    """
    Service for handling role-based access control.
    """
    
    @staticmethod
    def get_user_roles(user, company_id):
        """
        Get all roles for a user in a company.
        
        Args:
            user: The user to get roles for.
            company_id: The ID of the company.
            
        Returns:
            QuerySet: A queryset of roles.
        """
        return UserRoleAssignment.objects.filter(
            user=user,
            role__company_id=company_id
        ).select_related('role')
    
    @staticmethod
    def filter_assets_by_role_access(queryset, user, company_id):
        """
        Filter assets based on the user's role access.
        
        Args:
            queryset: The asset queryset to filter.
            user: The user to filter for.
            company_id: The ID of the company.
            
        Returns:
            QuerySet: A filtered queryset of assets.
        """
        # Get all roles for the user in this company
        user_roles = RoleAccessService.get_user_roles(user, company_id)
        
        # If no roles, return empty queryset
        if not user_roles.exists():
            return queryset.none()
        
        # Check if user has any system roles with type 'owner'
        has_owner_role = user_roles.filter(
            role__is_system_role=True,
            role__role_type='owner'
        ).exists()
        
        # If user has owner role, return all assets
        if has_owner_role:
            return queryset
        
        # Get all role IDs
        role_ids = user_roles.values_list('role_id', flat=True)
        
        # Filter by category access
        category_access = RoleCategoryAccess.objects.filter(
            role_id__in=role_ids,
            company_id=company_id
        ).values_list('category_id', flat=True)
        
        # Filter by location access
        location_access = RoleLocationAccess.objects.filter(
            role_id__in=role_ids,
            company_id=company_id
        ).values_list('location_id', flat=True)
        
        # Filter by status visibility
        status_visibility = RoleStatusVisibility.objects.filter(
            role_id__in=role_ids,
            company_id=company_id
        ).values_list('status_id', flat=True)
        
        # Build the filter query
        filter_query = Q()
        
        # Add category filter if there are categories
        if category_access.exists():
            filter_query |= Q(category_id__in=category_access)
        
        # Add location filter if there are locations
        if location_access.exists():
            filter_query |= Q(location_id__in=location_access)
        
        # Add status filter if there are statuses
        if status_visibility.exists():
            filter_query |= Q(status_id__in=status_visibility)
        
        # Apply the filter
        return queryset.filter(filter_query)
    
    @staticmethod
    def has_permission(user, company_id, action, entity_type):
        """
        Check if a user has a specific permission.
        
        Args:
            user: The user to check permissions for.
            company_id: The ID of the company.
            action: The action to check (add, edit, delete, view).
            entity_type: The entity type to check (asset, location, etc.).
            
        Returns:
            bool: True if the user has the permission, False otherwise.
        """
        return user.has_permission(company_id, action, entity_type)
    

class RoleService:
    """
    Service for handling role-related operations.
    """
    
    @staticmethod
    def migrate_user_to_role(company_id:str, user_id:str, role_name: str, force: bool = True):
        """
        Migrate the user of the organization to a specific role if not already assigned.

        Args:
            company_id: The ID of the company.
            user_id: The ID of the user.
            role_name: The name of the role to assign.
            force: If True, will reassign the role even if the user already has it.
        Returns:
            None
        """
        from apps.company.models import Company
        from apps.users.models import User, Role, UserRoleAssignment

        try:
            
            company = Company.objects.get(id=company_id)
            user = User.objects.prefetch_related('role_assignments').get(id=user_id)

            role = Role.objects.filter(company=company, name=role_name).first()

            if not role:
                raise ValueError(f"Role '{role_name}' does not exist in company '{company.name}'")
            
            # Check if the user already has the role and delete existing assignments
            existing_assignment = user.role_assignments.all()
            if force:
                if existing_assignment.exists():
                    existing_assignment.delete()
            else:
                raise ValueError(f"User '{user.email}' already has role '{role_name}' in company '{company.name}'")

            # Assign the role to the user
            UserRoleAssignment.objects.create(
                user=user, 
                role=role,
                created_by=user,
                )
                
            logger.info(f"Assigned role '{role_name}' to user '{user.email}' in company '{company.name}'")
            
        except Company.DoesNotExist:
            logger.error(f"Company with id '{company_id}' does not exist.")
            raise 
        except User.DoesNotExist:
            logger.error(f"User with id '{user_id}' does not exist.")
            raise
        except Exception as e:
            logger.error(f"Error migrating user to role: {str(e)}")
            raise