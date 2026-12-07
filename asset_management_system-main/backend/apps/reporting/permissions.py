"""
Permissions for the reporting app.
"""

from apps.core.enums import PermissionEntityType, PermissionAction
from apps.core.permissions.role_permissions import (
    HasEntityPermission,
    HasEntityTypesPermissionMixin,
    HasReportPermission
    )


class HasAssetTransferReportPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset transfer report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.REPORT.value),
        (PermissionAction.VIEW, PermissionEntityType.ASSET_TRANSFER.value),
        ]


class HasAssetDisposalReportPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks
    if the user has asset disposal report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.REPORT.value),
        (PermissionAction.VIEW, PermissionEntityType.ASSET_DISPOSAL.value),
        ]


class HasAssetReportPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.REPORT.value),
        (PermissionAction.VIEW, PermissionEntityType.ASSET.value),
        ]
    

class HasAuditReportPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has audit report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.REPORT.value),
        (PermissionAction.VIEW, PermissionEntityType.AUDIT.value),
        ]
    

class HasActivityReportPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has activity report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.REPORT.value),
        (PermissionAction.VIEW, PermissionEntityType.ACTIVITY.value),
        ]
    

class HasWorkflowReportPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has workflow report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.REPORT.value),
        (PermissionAction.VIEW, PermissionEntityType.WORKFLOW.value),
        ]
    

class HasAssetTransferDashboardPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset transfer report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.ASSET_TRANSFER.value),
        ]


class HasAssetDisposalDashboardPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks
    if the user has asset disposal report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.ASSET_DISPOSAL.value),
        ]


class HasAssetDashboardPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has asset report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.ASSET.value),
        ]
    

class HasAuditDashboardPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has audit report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.AUDIT.value),
        ]
    

class HasActivityDashboardPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has activity report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.ACTIVITY.value),
        ]
    

class HasWorkflowDashboardPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has workflow report permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.WORKFLOW.value),
        ]
    



def check_user_permissions(user, required_permissions):
    """
    Utility function to check if a user has all required permissions.

    Args:
        user (User): The user to check permissions for.
        required_permissions (list): List of (action, entity_type) tuples.
    Returns:
        bool: True if the user has all required permissions, False otherwise.
    """
    company_id = None  # Adjust as necessary to get the relevant company context

    return all(user.has_permission(company_id, action, entity) for action, entity in required_permissions)


"""
Permission map for generic report endpoints.

Maps each ``report_<name>`` table_name to the DRF permission class that should
guard both the data and export endpoints.
"""

REPORT_PERMISSION_MAP: dict[str, type] = {
    "report_asset_live": HasAssetReportPermission,
    "report_asset_valuation": HasAssetReportPermission,
    "report_asset_tagging": HasAssetReportPermission,
    "report_asset_utilization": HasAssetReportPermission,
    "report_asset_transfer": HasAssetTransferReportPermission,
    "report_asset_disposal": HasAssetDisposalReportPermission,
    "report_audit_asset_v1": HasAuditReportPermission,
    "report_audit_request": HasAuditReportPermission,
    "report_activity_cost": HasActivityReportPermission,
    "report_activity_sla": HasActivityReportPermission,
    "report_asset_location_mismatch": HasAssetReportPermission,
    "report_reader_wise_asset": HasAssetReportPermission,
    "report_unregistered_asset_movement": HasAssetReportPermission,
}

DEFAULT_REPORT_PERMISSION = HasReportPermission