"""
Role-based permissions for workflow-related views in the Asset Management System.
"""
from apps.core.company_context import get_current_company_id
from apps.core.enums import PermissionEntityType, PermissionAction
from apps.core.permissions.role_permissions import HasEntityPermission, HasEntityTypesPermissionMixin


def has_override_task_permission(user):
    """
    Check if the user holds the "Override task" entitlement, which allows acting on
    (view, reassign, approve, reject, cancel) any open approval task.
    """
    if not user or not user.is_authenticated:
        return False
    return user.has_permission(
        get_current_company_id(),
        PermissionAction.OVERRIDE.value,
        PermissionEntityType.WORKFLOW.value,
    )


class HasWorkflowViewPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required workflow view permissions.
    The "Override task" permission includes viewing workflows, even without View Workflow.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.WORKFLOW.value),
    ]

    def has_permission(self, request, view):
        if has_override_task_permission(request.user):
            return True
        return super().has_permission(request, view)


class HasWorkflowOverridePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the "Override task" workflow permission.
    """
    required_permissions = [
        (PermissionAction.OVERRIDE.value, PermissionEntityType.WORKFLOW.value),
    ]


class HasWorkflowTemplateViewPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required workflow template view permissions.
    """
    required_permissions = [
        (PermissionAction.VIEW, PermissionEntityType.WORKFLOW_TEMPLATE.value),
    ]


class HasWorkflowTemplateAddPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required workflow template add permissions.
    """
    required_permissions = [
        (PermissionAction.ADD, PermissionEntityType.WORKFLOW_TEMPLATE.value),
    ]


class HasWorkflowTemplateDeletePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class that checks if the user has the required workflow template delete permissions.
    """
    required_permissions = [
        (PermissionAction.DELETE, PermissionEntityType.WORKFLOW_TEMPLATE.value),
    ]