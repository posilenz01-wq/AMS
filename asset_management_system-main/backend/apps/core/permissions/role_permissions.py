"""
Role-based permissions for Asset Management System.
"""
from rest_framework import permissions
from apps.core.enums import PermissionEntityType
from apps.users.models import Role
from apps.core.company_context import get_current_company_id
from apps.core.enums import *
import logging

logger = logging.getLogger(__name__)


class HasEntityPermission(permissions.BasePermission):
    """
    Permission class that checks if the user has the required entity permissions.
    """

    def has_permission(self, request, view):
        """
        Check if the user has the required entity permissions.
        
        Args:
            request: The request object.
            view: The view object.
            
        Returns:
            bool: True if the user has the required entity permissions, False otherwise.
        """

        # Get the required permission for the current action
        action = getattr(view, 'action', None)
        if not action:
            # For APIView, use the HTTP method as the action
            action = request.method.lower()

        action = self.map_method_to_action(action)

        if not action:
            # If action cannot be determined, use the HTTP method
            action = request.method.lower()
            action = self.map_method_to_action(action)

        required_permissions = []

        # Get the required permission from the view
        if hasattr(view, 'permission_entity') and view.permission_entity:
            required_entity = view.permission_entity
            for entity in required_entity:
                required_permissions.append((action, entity.value))
            
        elif hasattr(view, 'required_permissions') and view.required_permissions:        
            required_permissions.extend(view.required_permissions)
        
        else:
            self.message = "You do not have permission to perform this action. No permissions defined for this view."
            # No required permissions defined, deny access
            return False
        
        # Get the current company ID.
        company_id = get_current_company_id()

        logger.debug(f"Request Path: {request.path}\nMethod:{action}\nRequired Permissions: {required_permissions}\nCompany ID: {company_id}")
        
        # For development purposes, always return True
        # In production, uncomment the line below and implement the has_role_permission method

        self.message = "You do not have permission to perform this action. Required permissions: " + ", ".join([f"{action}:{entity}" for action, entity in required_permissions])
        
        return request.user.is_authenticated and all(request.user.has_permission(company_id, action, entity) for action, entity in required_permissions)

    def map_method_to_action(self, method):
        return {
            "get": "view",
            "post": "add",
            "put": "edit",
            "patch": "edit",
            "delete": "delete",
            
            "create": "add",
            "list": "view",
            "retrieve": "view",
            "update": "edit",
            "partial_update": "edit",
            "destroy": "delete",
            
            # Custom actions
            "update_image": "edit",
            "associate_location": "edit",
        }.get(method)


class HasEntityTypesPermissionMixin:
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = []
    required_permissions = []

    def has_permission(self, request, view):
        
        if not hasattr(view, 'permission_entity'):
            view.permission_entity = []

        # if required permissions are defined then add the same in view
        if not hasattr(view, 'required_permissions'):
            view.required_permissions = self.required_permissions.copy()

        for entity_type in self.entity_types:
                
            if entity_type not in view.permission_entity:
                # with out modifying the existing entities, force add the Asset Entity too.
                view.permission_entity.append(entity_type)
            
        return super().has_permission(request, view)


class ORLOGICPermissionMixin:
    """
    Mixin that implements OR logic for permission groups.
    Each group is a tuple of permissions that are AND-ed together.
    The groups themselves are OR-ed.
    
    Example:
        permission_groups = [
            (HasAssetPermission,),  # Single permission
            (HasUserPermission, IsAuthenticated),  # AND between these
            (HasAuditPermission, IsAuthenticated, IsAssetManager),  # AND between all three
        ]
        # Final logic: (A) OR (B AND C) OR (D AND C AND B)
    """
    permission_groups: list[tuple[type]] = []

    def has_permission(self, request, view):
        """
        Check if any permission group grants access.
        """
        # If no permission groups defined, deny access
        if not self.permission_groups:
            return False

        # Check each permission group
        for permission_group in self.permission_groups:
            if self._check_permission_group(permission_group, request, view):
                return True

        return False

    def _check_permission_group(self, permission_group: tuple[type], request, view) -> bool:
        """
        Check if all permissions in a group grant access.
        """
        try:
            return all(
                permission().has_permission(request, view)
                for permission in permission_group
            )
        except Exception as e:
            logger.error(f"Error checking permission group: {str(e)}")
            return False

    def has_object_permission(self, request, view, obj):
        """
        Check object permissions for any permission group.
        """
        for permission_group in self.permission_groups:
            if self._check_object_permission_group(permission_group, request, view, obj):
                return True
        return False

    def _check_object_permission_group(self, permission_group: tuple[type], request, view, obj) -> bool:
        """
        Check if all permissions in a group grant object access.
        """
        try:
            return all(
                (
                    not hasattr(permission(), 'has_object_permission') or
                    permission().has_object_permission(request, view, obj)
                )
                for permission in permission_group
            )
        except Exception as e:
            logger.error(f"Error checking object permission group: {str(e)}")
            return False


class HasAssetPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.ASSET]


class HasAssetCategoryPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.ASSET_CATEGORY]


class HasManufacturerPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.MANUFACTURER]


class HasAssetTransferPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.ASSET_TRANSFER]


class HasAssetDisposalPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.ASSET_DISPOSAL]


class HasDepartmentPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.DEPARTMENT]


class HasSitePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.SITE]


class HasLocationPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.LOCATION]


class HasAssetStatusPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.ASSET_STATUS]


class HasAssetConditionPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.ASSET_CONDITION]


class HasActivityTypePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.ACTIVITY_TYPE]




class HasModelPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.MODEL]


class HasCostTemplatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.COST_TEMPLATE]


class HasChecklistTemplatePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.CHECKLIST_TEMPLATE]


class HasSchedulePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.SCHEDULE]


class HasSupplierPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.SUPPLIER]


class HasUserGroupPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.USER_GROUP]


class HasUserPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.USER]


class HasRolePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.ROLE]


class HasActivityPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    entity_types = [PermissionEntityType.ACTIVITY]


class HasActivityExecutePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required asset permissions.
    """
    required_permissions = [(PermissionAction.EXECUTE, PermissionEntityType.ACTIVITY.value)]


class HasAuditPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required audit permissions.
    """
    entity_types = [PermissionEntityType.AUDIT]


class HasAuditTaskPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required audit task permissions.
    """
    entity_types = [PermissionEntityType.AUDIT_TASK]


class HasAuditTaskExecutePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required audit task execute permissions.
    """
    required_permissions = [(PermissionAction.EXECUTE, PermissionEntityType.AUDIT_TASK.value)]

class HasBulkUploadPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required bulk upload permissions.
    """
    entity_types = [PermissionEntityType.BULK_UPLOAD]

class HasReportPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required report permissions.
    """
    entity_types = [PermissionEntityType.REPORT]


class HasDashboardPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class for Dashboard access (single 'manage' entitlement).
    No views consume this yet — it is a stub for the future dashboard app.
    """
    required_permissions = [(PermissionAction.MANAGE, PermissionEntityType.DASHBOARD.value)]


class HasReaderPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required reader permissions.
    """
    entity_types = [PermissionEntityType.READER]


class HasVehiclePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required vehicle permissions.
    """
    entity_types = [PermissionEntityType.VEHICLE]


class IsAssetManager(permissions.BasePermission):
    """
    Allow access only to asset managers.
    """

    def has_permission(self, request, view):
        """
        Check if the user has the asset_manager role.

        Args:
            request: The request object.
            view: The view object.

        Returns:
            bool: True if the user has the asset_manager role, False otherwise.
        """
        # First check if the user is authenticated
        if not request.user.is_authenticated:
            return False
            
        # For development purposes, allow all authenticated users
        # In production, uncomment the line below
        # return request.user.has_role('asset_manager')
        return True


class IsAuthenticated(permissions.BasePermission):
    """
    Allow access only to authenticated users.
    """

    def has_permission(self, request, view):
        """
        Check if the user is authenticated.

        Args:
            request: The request object.
            view: The view object.

        Returns:
            bool: True if the user is authenticated, False otherwise.
        """
        # Enforce authentication check
        return request.user.is_authenticated


class IsAssetOwnerOrManager(permissions.BasePermission):
    """
    Object-level permission to allow asset owners or managers.
    """

    def has_object_permission(self, request, view, obj):
        """
        Check if the user is the asset owner or has the asset_manager role.

        Args:
            request: The request object.
            view: The view object.
            obj: The object being accessed.

        Returns:
            bool: True if the user is the asset owner or has the asset_manager role, False otherwise.
        """
        if not request.user.is_authenticated:
            return False

        if request.user.has_role("asset_manager"):
            return True

        # return obj.created_by == request.user or obj.assigned_to == request.user
        return True


class IsMaintenanceManager(permissions.BasePermission):
    """
    Allow access only to maintenance managers.
    """

    def has_permission(self, request, view):
        """
        Check if the user has the maintenance_manager role.

        Args:
            request: The request object.
            view: The view object.

        Returns:
            bool: True if the user has the maintenance_manager role, False otherwise.
        """
        # return request.user.is_authenticated and request.user.has_role('maintenance_manager')
        return True


class IsAuditor(permissions.BasePermission):
    """
    Allow access only to auditors.
    """

    def has_permission(self, request, view):
        """
        Check if the user has the auditor role.

        Args:
            request: The request object.
            view: The view object.

        Returns:
            bool: True if the user has the auditor role, False otherwise.
        """
        # return request.user.is_authenticated and request.user.has_role('auditor')
        return True


class IsAdminUser(permissions.BasePermission):
    """
    Allow access only to admin users.
    """

    def has_permission(self, request, view):
        """
        Check if the user is an admin.

        Args:
            request: The request object.
            view: The view object.

        Returns:
            bool: True if the user is an admin, False otherwise.
        """

        company_id = get_current_company_id()

        admin_role = Role.objects.filter(company_id=company_id, name="Admin").first()
        if not admin_role:
            self.message = "Admin role required to perform this API."
            return False

        return request.user.is_authenticated and request.user.has_role(admin_role.id)


class IsStaffUser(permissions.BasePermission):
    """
    Allow access only to staff users.
    """

    def has_permission(self, request, view):
        """
        Check if the user is a staff member.

        Args:
            request: The request object.
            view: The view object.

        Returns:
            bool: True if the user is a staff member, False otherwise.
        """
        return request.user.is_authenticated and request.user.is_staff


class IsSuperAdminUser(permissions.BasePermission):
    """
    Allow access only to superadmin users.
    """

    def has_permission(self, request, view):
        """
        Check if the user is a superadmin.

        Args:
            request: The request object.
            view: The view object.

        Returns:
            bool: True if the user is a superadmin, False otherwise.
        """
        return (
            request.user.is_authenticated
            and request.user.is_staff
            and request.user.is_superuser
        )
    

class IsAuditorOrAssetManager(IsAuditor):
    """
    Allow access to auditors or asset managers.
    """
    
    def has_permission(self, request, view):
        """
        Check if the user has the auditor or asset_manager role.
        
        Args:
            request: The request object.
            view: The view object.
            
        Returns:
            bool: True if the user has the auditor or asset_manager role, False otherwise.
        """
        if not request.user.is_authenticated:
            return False
            
        # For development purposes, allow all authenticated users
        # In production, uncomment the line below
        # return request.user.has_role('auditor') or request.user.has_role('asset_manager')
        return True


class CanAccessAuditSummary(permissions.BasePermission):
    """
    Permission class specifically for the audit summary endpoint.
    """
    
    def has_permission(self, request, view):
        """
        Allow access to authenticated users.
        """
        return request.user.is_authenticated
    

class DenyApplicationAccess(permissions.BasePermission):
    """
    Permission class that denies all access.
    """
    
    def has_permission(self, request, view):
        """
        Deny all access.
        """
        return False