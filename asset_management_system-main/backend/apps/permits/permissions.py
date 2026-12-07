"""
Permissions for the bulk_uploads app.
"""

from apps.core.enums import PermissionEntityType, PermissionAction
from apps.core.permissions.role_permissions import (
    HasEntityPermission,
    HasEntityTypesPermissionMixin,
    )


class HasAssetTransferPermitPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset transfer permit download permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.PERMIT.value)
        (PermissionAction.VIEW, PermissionEntityType.ASSET_TRANSFER.value)
        ]
    

class HasAssetDisposalPermitPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset disposal permit download permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.PERMIT.value)
        (PermissionAction.VIEW, PermissionEntityType.ASSET_DISPOSAL.value)
        ]


class HasActivityPermitPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has activity permit download permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.PERMIT.value)
        (PermissionAction.VIEW, PermissionEntityType.ACTIVITY.value)
        ]
    
