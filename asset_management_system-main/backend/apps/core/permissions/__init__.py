"""
Custom permissions for Asset Management System.
"""

from .role_permissions import (
    IsAssetManager,
    IsAssetOwnerOrManager,
    IsMaintenanceManager,
    IsAuditor,
    IsAdminUser,
    IsStaffUser,
)
from .company_permissions import IsCompanyUser

__all__ = [
    "IsAssetManager",
    "IsAssetOwnerOrManager",
    "IsMaintenanceManager",
    "IsAuditor",
    "IsAdminUser",
    "IsStaffUser",
    "IsCompanyUser",
]
