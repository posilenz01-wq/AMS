from rest_framework.filters import BaseFilterBackend
from django.core.exceptions import FieldDoesNotExist
import logging

logger = logging.getLogger(__name__)

def has_admin_role_access(user):
    """
    Check if the user has admin role access.
    """
    userroles = user.role_assignments.all()
    
    for userrole in userroles:
        if userrole.role.role_type in ["admin", "owner"] or userrole.role.name.lower() in ["admin", "owner"]:
            return True
    
    return False

    

class RoleLocationAccessFilterBackend(BaseFilterBackend):
    """
    Filter backend that restricts queryset by user's allowed locations based on their assigned roles.
    """

    def filter_queryset(self, request, queryset, view):
        
        user = request.user

        if not user or not user.is_authenticated:
            return queryset.none()

        if has_admin_role_access(user):
            return queryset

        model = queryset.model

        location_ids = set()
        for role_assignment in user.role_assignments.all():
            for location_access in role_assignment.role.location_access.all():  # Uses prefetched data
                location_ids.add(location_access.location_id)

        location_ids = list(location_ids)

        if not location_ids:
            return queryset.none()                        

        from apps.master.models import Location
        # Step 3: Model has direct known relation to Company            
        if issubclass(model, Location):
            logger.debug(f"Applying the global location filter [{location_ids}] on id for Location model")
            return queryset.filter(id__in=location_ids)
        
        elif hasattr(model, 'location_id'):
            logger.debug(f"Applying the global location filter [{location_ids}] on location_id")
            return queryset.filter(location_id__in=location_ids)

        # Step 4: Model has known relation to Asset (which has location_id)
        related_field_candidates = ['asset']  # Extend if needed

        for field_name in related_field_candidates:
            try:
                field = model._meta.get_field(field_name)
                # Only proceed if it’s a ForeignKey or OneToOne to something
                if field.is_relation:
                    logger.debug(f"Applying the global location filter [{location_ids}] on {field_name}__location_id")
                    return queryset.filter(**{f"{field_name}__location_id__in": location_ids})
            except FieldDoesNotExist:
                continue  # Field not found; skip

        logger.warning(f"Model {model.__name__} has no location filterable fields.")
        return queryset.none()


class RoleCategoryAccessFilterBackend(BaseFilterBackend):
    """
    Filter backend that restricts queryset based on user's category access through role assignments.
    """

    def filter_queryset(self, request, queryset, view):
        
        user = request.user

        if not user or not user.is_authenticated:
            return queryset.none()

        if has_admin_role_access(user):
            return queryset

        model = queryset.model

        category_ids = set()
        for role_assignment in user.role_assignments.all():
            for category_access in role_assignment.role.category_access.all():  # Uses prefetched data
                category_ids.add(category_access.category_id)
        
        category_ids = list(category_ids)

        if not category_ids:
            return queryset.none()
        
        from apps.assets.categories.models import AssetCategory

        # Step 3: Direct `asset_category_id` field on model
        if issubclass(model, AssetCategory):
            logger.debug(f"Applying category filter [{category_ids}] on id for AssetCategory model")
            return queryset.filter(id__in=category_ids)
        
        elif hasattr(model, 'category_id'):
            logger.debug(f"Applying category filter [{category_ids}] on category_id")
            return queryset.filter(category_id__in=category_ids)

        elif hasattr(model, 'asset_category_id'):
            logger.debug(f"Applying category filter [{category_ids}] on asset_category_id")
            return queryset.filter(asset_category_id__in=category_ids)

        # Need Implementation
        # Try common related field names that might lead to AssetCategory.

        logger.warning(f"Model {model.__name__} has no category filterable fields.")
        return queryset.none()


class RoleStatusVisibilityFilterBackend(BaseFilterBackend):
    """
    Filter backend that restricts queryset based on status visibility
    assigned to the user's roles within the current company context.
    """

    def filter_queryset(self, request, queryset, view):
        user = request.user

        if not user or not user.is_authenticated:
            return queryset.none()

        if has_admin_role_access(user):
            return queryset

        model = queryset.model

        allowed_status_ids = set()
        for role_assignment in user.role_assignments.all():
            for status_visibility in role_assignment.role.status_visibility.all():  # Uses prefetched data
                allowed_status_ids.add(status_visibility.status_id)

        allowed_status_ids = list(allowed_status_ids)

        if not allowed_status_ids:
            return queryset.none()

        from apps.master.models import AssetStatus
        # Step 4: Filter the queryset by status
        if issubclass(model, AssetStatus):
            logger.debug(f"Applying the global asset status filter [{allowed_status_ids}] on id for AssetStatus model")
            return queryset.filter(id__in=allowed_status_ids)                     
        elif hasattr(model, 'status_id'):
            logger.debug(f"Applying status filter [{allowed_status_ids}] on status_id")
            return queryset.filter(status_id__in=allowed_status_ids)
        elif hasattr(model, 'asset_status_id'):
            logger.debug(f"Applying status filter [{allowed_status_ids}] on asset_status_id")
            return queryset.filter(asset_status_id__in=allowed_status_ids)

        # Step 4: Model has known relation to Asset (which has status_id)
        related_field_candidates = ['asset']  # Extend if needed

        for field_name in related_field_candidates:
            try:
                field = model._meta.get_field(field_name)
                # Only proceed if it’s a ForeignKey or OneToOne to something
                if field.is_relation:
                    return queryset.filter(**{f"{field_name}__asset_status_id__in": allowed_status_ids})
            except FieldDoesNotExist:
                continue  # Field not found; skip

        # Need Implementation
        # Try common related field names that might lead to AssetStatus.

        logger.warning(f"Model {model.__name__} has no status filterable fields.")
        return queryset.none()


class RoleDepartmentAccessFilterBackend(BaseFilterBackend):
    """
    Filter backend that restricts queryset by user's allowed departments based on their assigned roles.
    """

    def filter_queryset(self, request, queryset, view):
        user = request.user

        if not user or not user.is_authenticated:
            return queryset.none()

        if has_admin_role_access(user):
            return queryset

        model = queryset.model

        department_ids = set()
        for role_assignment in user.role_assignments.all():
            for dept_access in role_assignment.role.department_access.all():
                department_ids.add(dept_access.department_id)

        department_ids = list(department_ids)

        if not department_ids:
            return queryset.none()

        from apps.company.models import Department

        if issubclass(model, Department):
            logger.debug(f"Applying department filter [{department_ids}] on id for Department model")
            return queryset.filter(id__in=department_ids)

        elif hasattr(model, 'department_id'):
            logger.debug(f"Applying department filter [{department_ids}] on department_id")
            return queryset.filter(department_id__in=department_ids)

        related_field_candidates = ['asset']  # Extend if needed
        for field_name in related_field_candidates:
            try:
                field = model._meta.get_field(field_name)
                if field.is_relation:
                    logger.debug(f"Applying department filter [{department_ids}] on {field_name}__department_id")
                    return queryset.filter(**{f"{field_name}__department_id__in": department_ids})
            except FieldDoesNotExist:
                continue    # Field not found; skip

        logger.warning(f"Model {model.__name__} has no department filterable fields.")
        return queryset.none()


class RoleTransferAccessFilterBackend(BaseFilterBackend):
    """
    Filter backend for AssetTransferRequest and AssetTransferRequestDetail querysets.

    Rules:
    - Admin/owner users see all transfers.
    - For all other users, a transfer is visible only if the user has access to
      ALL assets in that transfer (checked via location, category, and status
      role assignments).
    - If the user has no location IDs, category IDs, or status IDs assigned,
      they have access to zero assets, so the entire queryset is hidden.
    - For bulk transfers: if even one asset in the transfer is inaccessible,
      the whole transfer is excluded.
    """

    def filter_queryset(self, request, queryset, view):
        from apps.assets.models import Asset
        from apps.assets.transfers.models import AssetTransferRequestDetail

        user = request.user

        if not user or not user.is_authenticated:
            return queryset.none()

        if has_admin_role_access(user):
            return queryset

        # Collect all allowed IDs in a single pass over role assignments
        location_ids = set()
        category_ids = set()
        status_ids = set()
        department_ids = set()

        for role_assignment in user.role_assignments.all():
            role = role_assignment.role
            for la in role.location_access.all():
                location_ids.add(la.location_id)
            for ca in role.category_access.all():
                category_ids.add(ca.category_id)
            for sv in role.status_visibility.all():
                status_ids.add(sv.status_id)
            for da in role.department_access.all():
                department_ids.add(da.department_id)

        # If any dimension is empty the user has access to zero assets
        if not location_ids or not category_ids or not status_ids or not department_ids:
            return queryset.none()

        # Subquery: asset IDs the user can access
        accessible_asset_ids = Asset.objects.filter(
            location_id__in=location_ids,
            asset_category_id__in=category_ids,
            asset_status_id__in=status_ids,
            department_id__in=department_ids,
        ).values('id')

        # Transfer request IDs that contain at least one inaccessible asset
        tainted_transfer_ids = AssetTransferRequestDetail.objects.exclude(
            asset_id__in=accessible_asset_ids
        ).values('transfer_request_id').distinct()

        model = queryset.model

        if model.__name__ == 'AssetTransferRequest':
            logger.debug(
                f"RoleTransferAccessFilterBackend: excluding transfers with inaccessible assets"
            )
            return queryset.exclude(id__in=tainted_transfer_ids)

        if model.__name__ == 'AssetTransferRequestDetail':
            logger.debug(
                f"RoleTransferAccessFilterBackend: excluding transfer details belonging to inaccessible transfers"
            )
            return queryset.exclude(transfer_request_id__in=tainted_transfer_ids)

        logger.warning(
            f"RoleTransferAccessFilterBackend applied to unexpected model {model.__name__}"
        )
        return queryset


class RoleDisposalAccessFilterBackend(BaseFilterBackend):
    """
    Filter backend for AssetDisposalRequest and AssetDisposalRequestDetail querysets.

    Rules:
    - Admin/owner users see all disposals.
    - For all other users, a disposal is visible only if the user has access to
      ALL assets in that disposal (checked via location, category, and status
      role assignments).
    - If the user has no location IDs, category IDs, or status IDs assigned,
      they have access to zero assets, so the entire queryset is hidden.
    - For bulk disposals: if even one asset in the disposal is inaccessible,
      the whole disposal is excluded.
    """

    def filter_queryset(self, request, queryset, view):
        from apps.assets.models import Asset
        from apps.assets.disposals.models import AssetDisposalRequestDetail

        user = request.user

        if not user or not user.is_authenticated:
            return queryset.none()

        if has_admin_role_access(user):
            return queryset

        # Collect all allowed IDs in a single pass over role assignments
        location_ids = set()
        category_ids = set()
        status_ids = set()
        department_ids = set()

        for role_assignment in user.role_assignments.all():
            role = role_assignment.role
            for la in role.location_access.all():
                location_ids.add(la.location_id)
            for ca in role.category_access.all():
                category_ids.add(ca.category_id)
            for sv in role.status_visibility.all():
                status_ids.add(sv.status_id)
            for da in role.department_access.all():
                department_ids.add(da.department_id)

        # If any dimension is empty the user has access to zero assets
        if not location_ids or not category_ids or not status_ids or not department_ids:
            return queryset.none()

        # Subquery: asset IDs the user can access
        accessible_asset_ids = Asset.objects.filter(
            location_id__in=location_ids,
            asset_category_id__in=category_ids,
            asset_status_id__in=status_ids,
            department_id__in=department_ids,
        ).values('id')

        # Disposal request IDs that contain at least one inaccessible asset
        tainted_disposal_ids = AssetDisposalRequestDetail.objects.exclude(
            asset_id__in=accessible_asset_ids
        ).values('asset_disposal_request_id').distinct()

        model = queryset.model

        if model.__name__ == 'AssetDisposalRequest':
            logger.debug(
                "RoleDisposalAccessFilterBackend: excluding disposals with inaccessible assets"
            )
            return queryset.exclude(id__in=tainted_disposal_ids)

        if model.__name__ == 'AssetDisposalRequestDetail':
            logger.debug(
                "RoleDisposalAccessFilterBackend: excluding disposal details belonging to inaccessible disposals"
            )
            return queryset.exclude(asset_disposal_request_id__in=tainted_disposal_ids)

        logger.warning(
            f"RoleDisposalAccessFilterBackend applied to unexpected model {model.__name__}"
        )
        return queryset
