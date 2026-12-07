"""
Custom DRF permission classes for the custom_forms app.

Entitlement rules (from requirements):
  - VIEW config/fields  : VIEW custom_form + VIEW target feature
  - ADD config/fields   : ADD custom_form  + ADD target feature
  - EDIT config/fields  : EDIT custom_form + ADD target feature  (spec: Edit CF + Add target)
  - DELETE config/fields: DELETE custom_form + ADD target feature (spec: Delete CF + Add target)

HasCustomFormConfigPermission is the shared class for the 3 config viewsets
(CustomSection, CustomFieldDefinition, SystemFieldVisibility). It resolves the
correct action pair from the HTTP method and checks both custom_form + target entity.
HasListMasterPermission is a simple static check (ListMaster is shared, not entity-scoped).
"""

import logging

from rest_framework import permissions
from django.contrib.contenttypes.models import ContentType

from apps.core.company_context import get_current_company_id
from apps.core.enums import PermissionAction, PermissionEntityType
from apps.core.permissions.role_permissions import (
    HasEntityPermission,
    HasEntityTypesPermissionMixin,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# CF action mapping
#
# Maps DRF view.action → (cf_action, target_entity_action)
# For unknown actions the HTTP method is used as fallback.
# ---------------------------------------------------------------------------
_CF_ACTION_MAP: dict[str, tuple[str, str]] = {
    "list":           (PermissionAction.VIEW.value,   PermissionAction.VIEW.value),
    "retrieve":       (PermissionAction.VIEW.value,   PermissionAction.VIEW.value),
    "create":         (PermissionAction.ADD.value,    PermissionAction.ADD.value),
    "update":         (PermissionAction.EDIT.value,   PermissionAction.ADD.value),
    "partial_update": (PermissionAction.EDIT.value,   PermissionAction.ADD.value),
    "destroy":        (PermissionAction.DELETE.value, PermissionAction.ADD.value),
    # Custom ViewSet actions
    "reorder":        (PermissionAction.EDIT.value,   PermissionAction.ADD.value),
    "fields":         (PermissionAction.VIEW.value,   PermissionAction.VIEW.value),
    "options":        (PermissionAction.VIEW.value,   PermissionAction.VIEW.value),
}

_METHOD_TO_CF_ACTION: dict[str, tuple[str, str]] = {
    "get":    (PermissionAction.VIEW.value,   PermissionAction.VIEW.value),
    "post":   (PermissionAction.ADD.value,    PermissionAction.ADD.value),
    "put":    (PermissionAction.EDIT.value,   PermissionAction.ADD.value),
    "patch":  (PermissionAction.EDIT.value,   PermissionAction.ADD.value),
    "delete": (PermissionAction.DELETE.value, PermissionAction.ADD.value),
}


def _resolve_cf_target_actions(view, request) -> tuple[str, str]:
    """Return (cf_action, target_entity_action) for the current request."""
    drf_action = getattr(view, "action", None)
    if drf_action and drf_action in _CF_ACTION_MAP:
        return _CF_ACTION_MAP[drf_action]
    method = request.method.lower()
    return _METHOD_TO_CF_ACTION.get(method, (PermissionAction.VIEW.value, PermissionAction.VIEW.value))


def _get_entity_type_for_content_type_id(content_type_id: int) -> str | None:
    """
    Reverse-map a Django ContentType id to a PermissionEntityType value string.

    Uses ContentType's built-in in-memory cache so this does not add extra
    DB queries after the first call.
    """
    from apps.custom_forms.models import CUSTOMFORMS_ENTITY_MAPPING

    for entity_type, model_class in CUSTOMFORMS_ENTITY_MAPPING.items():
        ct = ContentType.objects.get_for_model(model_class)
        if ct.id == content_type_id:
            return entity_type.value
    return None


def _resolve_content_type_id(request, view) -> int | None:
    """
    Attempt to extract the target content_type_id from the current request.

    Resolution order:
      1. ``content_type`` query parameter
      2. ``content_type`` key in request body
      3. ``section`` FK in request body → DB lookup for CustomSection.content_type_id
    """
    # 1. Query param (used by SystemFieldVisibility + CustomSection list)
    ct_id = request.query_params.get("content_type")
    if ct_id:
        try:
            return int(ct_id)
        except (TypeError, ValueError):
            pass

    # 2. Request body field (used on create for CustomSection / CustomFieldDefinition)
    ct_id = request.data.get("content_type")
    if ct_id:
        try:
            return int(ct_id)
        except (TypeError, ValueError):
            pass

    # 3. section FK in body (CustomFieldDefinition create — section carries content_type)
    section_id = request.data.get("section")
    if section_id:
        try:
            from apps.custom_forms.models import CustomSection
            section = CustomSection.objects.get(id=section_id)
            return section.content_type_id
        except Exception:
            pass

    return None


class HasCustomFormConfigPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Common permission class for CustomSection, CustomFieldDefinition, and
    SystemFieldVisibility viewsets.

    Checks two permissions per request, resolved from the HTTP method / DRF action:
      - custom_form action  : handled by HasEntityTypesPermissionMixin → HasEntityPermission
      - target entity action: asymmetric (EDIT/DELETE → ADD on target, per spec); resolved
                              from content_type in query params, request body, or section FK

    At has_permission time the target entity is optional (bare list calls may omit it).
    At has_object_permission time it is always read from obj.content_type_id.
    """

    entity_types = [PermissionEntityType.CUSTOM_FORM]

    def has_permission(self, request, view) -> bool:
        # Delegate the custom_form permission check to the mixin/base chain.
        if not super().has_permission(request, view):
            return False

        # Second pass: check the target entity with the asymmetric action.
        _, target_action = _resolve_cf_target_actions(view, request)
        content_type_id = _resolve_content_type_id(request, view)
        if content_type_id is not None:
            entity_type_value = _get_entity_type_for_content_type_id(content_type_id)
            company_id = get_current_company_id()
            if entity_type_value and not request.user.has_permission(company_id, target_action, entity_type_value):
                self.message = (
                    f"You do not have '{target_action}' permission for '{entity_type_value}'."
                )
                return False

        return True

    def has_object_permission(self, request, view, obj) -> bool:
        company_id = get_current_company_id()
        cf_action, target_action = _resolve_cf_target_actions(view, request)

        if not request.user.has_permission(company_id, cf_action, PermissionEntityType.CUSTOM_FORM.value):
            return False

        content_type_id = getattr(obj, "content_type_id", None)
        if content_type_id is not None:
            entity_type_value = _get_entity_type_for_content_type_id(content_type_id)
            if entity_type_value and not request.user.has_permission(company_id, target_action, entity_type_value):
                
                self.message = (
                    f"You do not have '{target_action}' object permission for '{entity_type_value}'."
                )
                return False

        return True


class HasListMasterPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    """
    Permission class for ListMaster and ListMasterOption resources.

    ListMaster/Option are shared across all entities (not entity-scoped), so
    only the custom_form action check is required — no compound target entity check.
    """
    entity_types = [PermissionEntityType.CUSTOM_FORM]


class HasCustomFormConfigReorderPermission(HasEntityTypesPermissionMixin, HasEntityPermission):

    required_permissions = [
        (PermissionAction.EDIT.value, PermissionEntityType.CUSTOM_FORM.value),
    ]


class hasCFEditPermission(HasEntityTypesPermissionMixin, HasEntityPermission):

    required_permissions = [
        (PermissionAction.EDIT.value, PermissionEntityType.CUSTOM_FORM.value),
    ]

class hasCFDeletePermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.DELETE.value, PermissionEntityType.CUSTOM_FORM.value),
    ]

class hasCFAddPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.ADD.value, PermissionEntityType.CUSTOM_FORM.value),
    ]

class hasCFViewPermission(HasEntityTypesPermissionMixin, HasEntityPermission):
    required_permissions = [
        (PermissionAction.VIEW.value, PermissionEntityType.CUSTOM_FORM.value),
    ]
