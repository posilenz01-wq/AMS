"""
URLs for asset disposals.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.assets.disposals.views import (
    AssetDisposalRequestViewSet,
    AssetDisposalListView,
    DisposalReasonsDropdownView,
    DisposalStatusesDropdownView,
    DisposableAssetView,
)

router = DefaultRouter()
router.register(r'requests', AssetDisposalRequestViewSet, basename='asset-disposal-request')

urlpatterns = [
    path('disposable-assets/', DisposableAssetView.as_view(), name='disposable-assets'),
    path('requests/detail/', AssetDisposalListView.as_view(), name='asset-disposal-request-detail-list'),
    path('', include(router.urls)),
    # Dropdown endpoints for filters
    path('reasons/dropdown/', DisposalReasonsDropdownView.as_view(), name='disposal-reasons-dropdown'),
    path('statuses/dropdown/', DisposalStatusesDropdownView.as_view(), name='disposal-statuses-dropdown'),
    # path('bulk/', BulkAssetDisposalView.as_view({'post': 'post'}), name='bulk-asset-disposal'),
]