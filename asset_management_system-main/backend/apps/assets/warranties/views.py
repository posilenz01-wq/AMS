from rest_framework import generics, filters
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.permissions import AllowAny

from apps.core.permissions.role_permissions import (
    IsAssetManager,
    IsAssetOwnerOrManager,
    HasAssetPermission
)

from apps.assets.warranties.models import AssetWarranty
from apps.assets.warranties.serializers import AssetWarrantySerializer
from apps.core.permissions.role_access import (
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        RoleDepartmentAccessFilterBackend,
        )
from apps.core.pagination import StandardResultsSetPagination

class AssetWarrantyListCreateView(generics.ListCreateAPIView):
    queryset = AssetWarranty.objects.all().order_by('-created_at')
    serializer_class = AssetWarrantySerializer
    permission_classes = [HasAssetPermission]
    filter_backends = [
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        RoleDepartmentAccessFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class AssetWarrantyRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    queryset = AssetWarranty.objects.all().order_by('-created_at')
    serializer_class = AssetWarrantySerializer
    permission_classes = [HasAssetPermission]
    filter_backends = [
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        RoleDepartmentAccessFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
