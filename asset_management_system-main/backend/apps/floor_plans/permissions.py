"""
Role-based permissions for floor plan-related views in the Asset Management System.
"""
from apps.core.enums import PermissionEntityType, PermissionAction
from apps.core.permissions.role_permissions import HasEntityPermission, HasEntityTypesPermissionMixin


class HasFloorPlanViewPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required floor plan view permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.FLOOR_PLAN.value),
    ]


class HasFloorPlanAddPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required floor plan add permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.FLOOR_PLAN.value),
    ]


class HasFloorPlanManagePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required floor plan manage permissions.
    """
    required_permissions = [
        (PermissionAction.MANAGE, PermissionEntityType.FLOOR_PLAN.value),
    ]


class HasFloorPlanDeletePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required floor plan delete permissions.
    """
    required_permissions = [
        (PermissionAction.DELETE, PermissionEntityType.FLOOR_PLAN.value),
    ]
