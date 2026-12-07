"""
Permissions for the bulk_uploads app.
"""

from apps.core.enums import PermissionEntityType, PermissionAction
from apps.core.permissions.role_permissions import (
    HasEntityPermission,
    HasEntityTypesPermissionMixin,
    )


class HasAssetBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.ASSET.value),
        ]
    

class HasAssetBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.ASSET.value),
        ]


class HasLocationBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has location bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.LOCATION.value),
        ]
    

class HasLocationBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has location bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.LOCATION.value),
        ]
    

class HasDepartmentBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has department bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.DEPARTMENT.value),
        ]


class HasDepartmentBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has department bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.DEPARTMENT.value),
        ]


class HasAssetCategoryBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset category bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.ASSET_CATEGORY.value),
        ]


class HasAssetCategoryBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset category bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.ASSET_CATEGORY.value),
        ]


class HasSiteBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has site bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.SITE.value),
        ]


class HasSiteBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has site bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.SITE.value),
        ]
    

class HasUserBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has user bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.USER.value),
        ]


class HasUserBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has user bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.USER.value),
        ]


class HasSupplierBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has supplier bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.SUPPLIER.value),
        ]


class HasSupplierBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has supplier bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.SUPPLIER.value),
        ]
    

class HasManufacturerBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has manufacturer bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.MANUFACTURER.value),
        ]


class HasManufacturerBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has manufacturer bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.MANUFACTURER.value),
        ]
    

class HasModelBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has model bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.MODEL.value),
        ]


class HasModelBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has model bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.MODEL.value),
        ]
    

class HasAssetStatusBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset status bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.ASSET_STATUS.value),
        ]


class HasAssetStatusBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset status bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.ASSET_STATUS.value),
        ]
    

class HasAssetConditionBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset condition bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.ASSET_CONDITION.value),
        ]


class HasAssetConditionBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset condition bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.ASSET_CONDITION.value),
        ]


class HasReaderBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has RFID reader bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.READER.value),
        ]


class HasReaderBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has RFID reader bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.READER.value),
        ]


class HasVehicleBUPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has vehicle bulk upload permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.ADD, PermissionEntityType.VEHICLE.value),
        ]


class HasVehicleBUReadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has vehicle bulk upload read permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.VIEW, PermissionEntityType.VEHICLE.value),
        ]


# ── Bulk Update Permission Classes ────────────────────────────────────────────
# Require (ADD, BULK_UPLOAD) + (EDIT, entity) — mirrors create but EDIT instead of ADD.

class HasAssetBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.ASSET.value),
    ]


class HasLocationBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.LOCATION.value),
    ]


class HasDepartmentBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.DEPARTMENT.value),
    ]


class HasAssetCategoryBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.ASSET_CATEGORY.value),
    ]


class HasSiteBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.SITE.value),
    ]


class HasUserBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.USER.value),
    ]


class HasSupplierBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.SUPPLIER.value),
    ]


class HasManufacturerBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.MANUFACTURER.value),
    ]


class HasModelBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.MODEL.value),
    ]


class HasAssetStatusBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.ASSET_STATUS.value),
    ]


class HasAssetConditionBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.ASSET_CONDITION.value),
    ]


class HasReaderBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.READER.value),
    ]


class HasVehicleBUUpdatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.BULK_UPLOAD.value),
        (PermissionAction.EDIT, PermissionEntityType.VEHICLE.value),
    ]
