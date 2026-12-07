from rest_framework.filters import BaseFilterBackend
from django.core.exceptions import FieldDoesNotExist
import logging

from apps.assets.models import Asset

logger = logging.getLogger(__name__)
    

class DisposedAssetFilterBackend(BaseFilterBackend):
    """
    Filter backend that filters querysets by disposed attr in the asset.

    Additional Exclusion Logic:
    - Exclude assets that are marked as disposed from the queryset [default].
    - Include the disposed asset based on the query param `include_disposed`
    """
    
    def filter_queryset(self, request, queryset, view):
        """
        Filter the queryset by disposed status.
        
        Args:
            request: The request object.
            queryset: The queryset to filter.
            view: [Optional] The view object.

        Returns:
            QuerySet: The filtered queryset.
        """

        
        model = queryset.model

        # Skip filter if request flagged from view 
        if getattr(request, "_skip_disposed_filter", False):
            return queryset

        # if the given model is not Asset then
        if not issubclass(model, Asset):
            print(f"Model is not Asset, skipping disposed filter", model)
            return queryset

        # Case 1: If request has the include_disposed query param
        include_disposed = request.query_params.get('include_disposed')
        if include_disposed and include_disposed.lower() == 'true':
            print(f"Including disposed assets in the filter")
            return queryset

        # Case 2: Model has direct known relation to Company            
        if hasattr(model, 'is_disposed'):
            print(f"Applying the global disposed filter on assets")
            return queryset.filter(is_disposed=False)

        # Case 3: Model has known relation to Asset (which has disposed)
        related_field_candidates = ['asset', 'parent_asset']  # Extend if needed

        for field_name in related_field_candidates:
            try:
                field = model._meta.get_field(field_name)
                # Only proceed if it’s a ForeignKey or OneToOne to something
                if field.is_relation:
                    print(f"Applying the global disposed filter on {field_name}__is_disposed")
                    return queryset.filter(**{f"{field_name}__is_disposed": False})
            except FieldDoesNotExist:
                continue  # Field not found; skip
        
        # Fallback: no match found, return full queryset
        return queryset
    

class IsActiveFilterBackend(BaseFilterBackend):
    """
    A custom filter backend to filter querysets by the `is_active` field.

    Behavior:
    - If the `is_active` query parameter is provided:
        * `is_active=true` → returns only active records.
        * `is_active=false` → returns only inactive records.
        * `is_active=all` → returns all records, ignoring the filter.
        * Any other value → returns only active records.
    - If the model does not define an `is_active` field, this filter is skipped.

    Args:
        request: The current HTTP request.
        queryset: The queryset to filter.
        view: [Optional] The view in which the filter is applied.

    Returns:
        QuerySet: The filtered queryset if applicable, otherwise the original queryset.
    """
    
    def filter_queryset(self, request, queryset, view):
        """
        Filter the queryset by disposed status.
        
        Args:
            request: The request object.
            queryset: The queryset to filter.
            view: [Optional] The view object.

        Returns:
            QuerySet: The filtered queryset.
        """
        
        model = queryset.model

        # Case 1: If request has the is_active query param
        is_active = request.query_params.get('is_active')
        if is_active and is_active.lower() == 'true':
            is_active = True
        elif is_active and is_active.lower() == 'false':
            is_active = False
        elif is_active and is_active.lower() == 'all':
            is_active = None  # Invalid value, ignore filter
        else:
            is_active = True

        # Case 2: Model has direct known relation            
        if hasattr(model, 'is_active') and is_active is not None:
            print(f"Applying the global active filter on {model.__name__}")
            return queryset.filter(is_active=is_active)

        # Fallback: no match found, return full queryset
        return queryset
    

class OpenTransferAssetFilterBackend(BaseFilterBackend):
    """
    Global filter backend that excludes assets already part of an open
    (non-terminal) transfer request from an Asset queryset.

    Mirrors TransferValidationService.assets_with_open_transfer, but
    applied up front at the queryset level - assets mid-transfer never
    show up as selectable for a NEW transfer in the first place
    ("prevention") instead of only being rejected at submission time
    ("cure").
    """

    def filter_queryset(self, request, queryset, view):
        model = queryset.model
        if not issubclass(model, Asset):
            return queryset

        from apps.assets.concurrency_service import AssetConcurrencyService
        open_transfer_asset_ids = AssetConcurrencyService.open_transfer_asset_ids(
            queryset.values_list('id', flat=True)
        )
        return queryset.exclude(id__in=open_transfer_asset_ids)


class OpenDisposalAssetFilterBackend(BaseFilterBackend):
    """
    Global filter backend that excludes assets with an open (draft,
    pending, or approved) disposal request from an Asset queryset.

    Mirrors TransferValidationService.assets_with_open_disposal.
    """

    def filter_queryset(self, request, queryset, view):
        model = queryset.model
        if not issubclass(model, Asset):
            return queryset

        from apps.assets.concurrency_service import AssetConcurrencyService
        open_disposal_asset_ids = AssetConcurrencyService.open_disposal_asset_ids(
            queryset.values_list('id', flat=True)
        )
        return queryset.exclude(id__in=open_disposal_asset_ids)


class ActiveMovementActivityAssetFilterBackend(BaseFilterBackend):
    """
    Global filter backend that excludes assets tied to an open, recurring
    (non-one-off), movement-tracked Activity from an Asset queryset.

    Mirrors TransferValidationService.assets_with_movement_schedule.
    """

    def filter_queryset(self, request, queryset, view):
        model = queryset.model
        if not issubclass(model, Asset):
            return queryset

        from apps.assets.concurrency_service import AssetConcurrencyService
        from apps.schedule.models import ActivityStatus
        active_activity_asset_ids = AssetConcurrencyService.open_activity_asset_ids(
            queryset.values_list('id', flat=True),
            statuses=[ActivityStatus.PENDING, ActivityStatus.IN_PROGRESS],
            movement_only=True,
        )
        return queryset.exclude(id__in=active_activity_asset_ids)


class HasAppAccessFilterBackend(BaseFilterBackend):
    """
    A custom filter backend to filter querysets by the `has_app_access` field.

    Behavior:
    - If the model does not define a `has_app_access` field, this filter is skipped.

    Args:
        request: The current HTTP request.
        queryset: The queryset to filter.
        view: [Optional] The view in which the filter is applied.

    Returns:
        QuerySet: The filtered queryset if applicable, otherwise the original queryset.
    """

    def filter_queryset(self, request, queryset, view):
        """
        Filter the queryset by application-access status.

        Args:
            request: The request object.
            queryset: The queryset to filter.
            view: [Optional] The view object.

        Returns:
            QuerySet: The filtered queryset.
        """

        model = queryset.model

        # Case 2: Model has direct known relation
        if hasattr(model, 'has_app_access'):
            print(f"Applying the global app-access filter on {model.__name__}")
            return queryset.filter(has_app_access=True)

        # Fallback: no match found, return full queryset
        return queryset


class DeletedFilterBackend(BaseFilterBackend):
    """
    A custom filter backend to filter querysets by the `is_deleted` field.
    
    Behavior:
        - If the model does not define an `is_deleted` field, this filter is skipped.

    Args:
        request: The current HTTP request.
        queryset: The queryset to filter.
        view: [Optional] The view in which the filter is applied.

    Returns:
        QuerySet: The filtered queryset if applicable, otherwise the original queryset.
    """
    
    def filter_queryset(self, request, queryset, view):
        """
        Filter the queryset by deleted status.
        
        Args:
            request: The request object.
            queryset: The queryset to filter.
            view: [Optional] The view object.

        Returns:
            QuerySet: The filtered queryset.
        """
        
        model = queryset.model

        # Case 2: Model has direct known relation            
        if hasattr(model, 'is_deleted'):
            print(f"Applying the global deleted filter on {model.__name__}")
            return queryset.filter(is_deleted=False)

        # Fallback: no match found, return full queryset
        return queryset