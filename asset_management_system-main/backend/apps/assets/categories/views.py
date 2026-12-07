"""
API views for the assets app.
"""

from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from simple_history.utils import update_change_reason
# from django.db import transaction   # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.core.permissions.role_permissions import (
    HasAssetCategoryPermission,
    IsAuthenticated
)

from apps.assets.categories.models import AssetCategory
from apps.custom_forms.utils import wrap_mobile_schema_response
from apps.assets.categories.serializers import (
    AssetCategorySerializer,
    AssetCategoryMobileDropDownSerializer,
    AssetCategoryWebDropDownSerializer,
    AssetCategoryMobileListSerializer
)
from apps.company.models import Company
from apps.core.permissions.role_access import (
        RoleCategoryAccessFilterBackend,
        )
from apps.core.company_context import get_current_company_id
from apps.core.utils.mixins import DeleteModelMixin
from apps.core.serializers.history import ModelHistorySerializer
from apps.assets.filters import AssetCategoryFilter
from apps.core.pagination import StandardResultsSetPagination
from apps.core.utils.helper import parse_data_object
from apps.workflows.services.workflow_template_service import WorkflowTemplateService
from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService
from apps.assets.models import Asset
from apps.suppliers.models import SupplierAssetCategory
from apps.workflows.models import WorkflowCondition
from apps.audits.models import AuditAsset, DetailedAuditConfig
from apps.users.models import RoleCategoryAccess
from apps.workflows.enums import EntityType, EventType 
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
    CustomFieldFilterBackend,
    CustomFieldOrderingBackend,
)

class AssetCategoryView(DeleteModelMixin, ModelViewSet):
    """
    List all asset categories or create a new one.
    """

    table_config_name = "asset_category"
    permission_classes = [HasAssetCategoryPermission]
    serializer_class = AssetCategorySerializer
    queryset = AssetCategory.objects.select_related(
        'parent_category',
        'created_by',
        'updated_by'
    ).prefetch_related(
        'child_categories',
    ).filter(is_deleted=False).order_by('-created_at')
    filter_backends = [
        # RoleCategoryAccessFilterBackend,  # As per RBAC implementation, this is not required
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = AssetCategoryFilter
    ordering_fields = ["name", "description", "parent_category__name", "created_at", "tree_id", \
                       "lft", "rght", "level"]
    search_fields = ['name', 'description', 'parent_category__name']
    lookup_url_kwarg = "category_id"
    pagination_class = StandardResultsSetPagination

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend, CustomFieldFilterBackend, CustomFieldOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset


    def create(self, request):
        """
        Create a new asset_category or trigger a workflow if a matching template exists.
        """
        data = request.data
        company_id = get_current_company_id()
        data['company'] = company_id

        serializer = AssetCategorySerializer(
            data=request.data,
            context={'request': request, 'company_id': company_id}
        )
        
        if serializer.is_valid():
            category_data = parse_data_object(serializer.validated_data.copy())

            # Check if there's a matching workflow template
            matching_template = WorkflowTemplateService.find_matching_templates(
                entity_type='asset_category',
                event_type=EventType.CREATE,
                user=request.user,
                form_data=category_data
            )

            if matching_template:
                if not request.user.is_authenticated:
                    return Response(
                        {
                            'success': False,
                            'message': 'Authentication required to create an asset category with workflow approval.'
                        },
                        status=status.HTTP_401_UNAUTHORIZED
                    )

                result = WorkflowTriggerService.trigger_asset_category_workflow(
                    event_type=EventType.CREATE,
                    category_data=category_data,
                    user=request.user,
                    ref_obj_class=AssetCategory
                )

                if result.get('success'):
                    return Response(result, status=status.HTTP_202_ACCEPTED)
                else:
                    return Response(result, status=status.HTTP_400_BAD_REQUEST)
            else:
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, category_id):
        """
        Update a asset_category.
        """
        # get company id
        company_id = get_current_company_id()

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        asset_category = get_object_or_404(filter_queryset, id=category_id)

        serializer = AssetCategorySerializer(
            asset_category,
            data=request.data,
            context={'request': request, 'company_id': company_id}
        )

        if serializer.is_valid():
            # Get the change reason from request data
            change_reason = self.request.data.get("change_reason")

            with transaction.atomic():
                serializer.save()

                if change_reason:
                    update_change_reason(asset_category, change_reason)

                return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, category_id):
        """
        Update an asset_category or trigger a workflow if a matching template exists.
        """
        company_id = get_current_company_id()
        filter_queryset = self.filter_queryset(self.get_queryset())
        asset_category = get_object_or_404(filter_queryset, id=category_id)

        serializer = AssetCategorySerializer(
            asset_category,
            data=request.data,
            partial=True,
            context={'request': request, 'company_id': company_id}
        )

        if serializer.is_valid():
            category_data = parse_data_object(serializer.validated_data.copy())

            # Get the change reason from request data
            change_reason = self.request.data.get("change_reason")
            category_data['change_reason'] = change_reason

            # Check if there's a matching workflow template
            matching_template = WorkflowTemplateService.find_matching_templates(
                entity_type='asset_category',
                event_type=EventType.UPDATE,
                user=request.user,
                form_data=category_data
            )

            if matching_template:
                if not request.user.is_authenticated:
                    return Response(
                        {
                            'success': False,
                            'message': 'Authentication required to update an asset category with workflow approval.'
                        },
                        status=status.HTTP_401_UNAUTHORIZED
                    )

                result = WorkflowTriggerService.trigger_asset_category_workflow(
                    event_type=EventType.UPDATE,
                    category_data=category_data,
                    user=request.user,
                    reference_object=asset_category,
                    ref_obj_class=AssetCategory
                )

                if result.get('success'):
                    return Response(result, status=status.HTTP_202_ACCEPTED)
                else:
                    return Response(result, status=status.HTTP_400_BAD_REQUEST)
            else:
                with transaction.atomic():
                    serializer.save()

                    if change_reason:
                        update_change_reason(asset_category, change_reason)

                    return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, category_id, *args, **kwargs):
        """
        Delete an asset category after checking and removing all references.
        """
        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        asset_category = get_object_or_404(filter_queryset, id=category_id)

        try:
            with transaction.atomic():
                # Check if asset_category has child categories
                if asset_category.child_categories.exists():
                    return Response(
                        {'error': 'Cannot delete asset category as it has child categories.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_category is referenced by Asset
                if Asset.objects.filter(asset_category=asset_category).exists():
                    return Response(
                        {'error': 'Cannot delete asset category as it is referenced by assets.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_category is referenced by SupplierAssetCategory
                if SupplierAssetCategory.objects.filter(asset_category=asset_category).exists():
                    return Response(
                        {'error': 'Cannot delete asset category as it is referenced by supplier asset categories.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_category is referenced by WorkflowCondition
                if WorkflowCondition.is_referenced(asset_category.id, field_name_icontains='category'):
                    return Response(
                        {'error': 'Cannot delete asset category as it is referenced by workflow conditions.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_category is referenced through AuditAsset
                if AuditAsset.objects.filter(asset__asset_category=asset_category).exists():
                    return Response(
                        {'error': 'Cannot delete asset category as it is referenced by audit assets.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Check if asset_category is referenced in DetailedAuditConfig categories JSON field
                if DetailedAuditConfig.objects.filter(categories__contains=[str(asset_category.id)]).exists():
                    return Response(
                        {'error': 'Cannot delete asset category as it is referenced by detailed audit configurations.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Remove RoleCategoryAccess references to this asset_category
                role_category_accesses = RoleCategoryAccess.objects.filter(category=asset_category)
                if role_category_accesses.exists():
                    role_category_accesses.delete()

                # Proceed with deletion
                return super().destroy(request, *args, **kwargs)

        except Exception as e:
            return Response(
                {'error': f'Failed to delete asset category: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve an asset category. For mobile clients the response is
        wrapped as {data, schema}.
        """
        client = request.headers.get('requesting-client', None)
        if client == 'mobile':
            instance = self.get_object()
            serializer = AssetCategoryMobileListSerializer(instance)
            return Response(wrap_mobile_schema_response(serializer.data, AssetCategory))
        return super().retrieve(request, *args, **kwargs)

    def list(self, request, *args, **kwargs):

        client = request.headers.get('requesting-client', None)
        view = request.headers.get('view', None)

        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'

        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            if view == 'short':
                serializer = AssetCategoryMobileDropDownSerializer(data_to_serialize, many=True)
            else:
                serializer = AssetCategoryMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = AssetCategoryWebDropDownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

class AssetCategoryHistoryView(generics.RetrieveAPIView):
    """
    Get the change history of an asset category.
    """

    permission_classes = [HasAssetCategoryPermission]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve the asset category change history.
        """

        asset_category_id = request.query_params.get('id')

        if asset_category_id:
            asset_category = get_object_or_404(AssetCategory, id=asset_category_id)
            history_records = asset_category.history.all()
        else:
            history_records = AssetCategory.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=AssetCategorySerializer)
        return Response(serializer.data)


class AssetCategoryHierarchyView(APIView):
    """
    Get the asset category hierarchy.
    """

    permission_classes = [HasAssetCategoryPermission]
    pagination_class = StandardResultsSetPagination

    def get(self, request):
        """
        Get the asset category hierarchy.
        """
        # Get query parameters
        company_id = request.query_params.get("companyId")
        if not company_id:
            return Response(
                {"error": "companyId is required"}, status=status.HTTP_400_BAD_REQUEST
            )

        root_category_id = request.query_params.get("rootCategoryId")

        # Validate company exists
        company = get_object_or_404(Company, id=company_id)

        # Build filter for active/inactive categories
        filters = {"company_id": company_id}

        # Get the hierarchy
        if root_category_id:
            # Start from specific category
            root_category = get_object_or_404(
                AssetCategory, id=root_category_id, company_id=company_id
            )
            hierarchy = self._build_category_tree(root_category, filters)
            return Response(hierarchy)
        else:
            # Start from top-level categories
            top_categories = AssetCategory.objects.filter(
                parent_category__isnull=True, **filters
            )
            hierarchy = [
                self._build_category_tree(category, filters)
                for category in top_categories
            ]
            return Response(hierarchy)

    def _build_category_tree(self, category, filters):
        """
        Recursively build the category tree.

        Args:
            category: The category to build the tree for.
            filters: Filters to apply to child categories.

        Returns:
            dict: The category tree.
        """
        # Get category details
        result = {
            "id": str(category.id),
            "name": category.name,
            "children": [],
        }

        # Add description if available
        if category.description:
            result["description"] = category.description

        # Get child categories
        children = category.child_categories.filter(**filters)

        # Add children recursively
        for child in children:
            result["children"].append(self._build_category_tree(child, filters))

        return result


# ============================================================================
# NEW: DROPDOWN ENDPOINTS FOR FRONTEND
# ============================================================================

class AssetCategoryDropdownListView(generics.ListAPIView):
    """
    List all asset categories or create a new one.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = AssetCategorySerializer
    queryset = AssetCategory.objects.select_related(
        'parent_category',
        'created_by',
        'updated_by'
    ).filter(is_deleted=False).order_by('-created_at')
    filter_backends = [
        RoleCategoryAccessFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = AssetCategoryFilter
    ordering_fields = ["name", "description", "parent_category__name", "created_at", "tree_id", \
                       "lft", "rght", "level"]
    search_fields = ['name', 'description', 'parent_category__name']
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)
        
        if client == 'mobile'and view == 'short':
                return AssetCategoryMobileDropDownSerializer
        else:
                return AssetCategoryWebDropDownSerializer
    