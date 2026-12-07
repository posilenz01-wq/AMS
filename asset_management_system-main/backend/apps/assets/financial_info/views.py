from rest_framework import generics, filters
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.permissions import AllowAny

from apps.core.permissions.role_permissions import (
    IsAssetManager,
    IsAssetOwnerOrManager,
    HasAssetPermission
)

from apps.assets.financial_info.models import AssetFinancialInfo
from apps.assets.financial_info.serializers import AssetFinancialInfoSerializer
from apps.core.permissions.role_access import (
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        RoleDepartmentAccessFilterBackend,
        )
from apps.core.pagination import StandardResultsSetPagination

class AssetFinancialInfoListCreateView(generics.ListCreateAPIView):
    queryset = AssetFinancialInfo.objects.all()
    serializer_class = AssetFinancialInfoSerializer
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


class AssetFinancialInfoRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    queryset = AssetFinancialInfo.objects.all()
    serializer_class = AssetFinancialInfoSerializer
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