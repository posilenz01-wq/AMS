"""
URL patterns for asset transfer API endpoints.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.assets.transfers.views import (
    AssetTransferRequestViewSet,
    AssetTransferHistoryViewSet,
    TransferableAssetView,
    VehicleAvailabilityView,
#     AssetTransferDocumentViewSet
     AssetTransferListView,
     ATTargetCustodianDropdownView
)
from apps.assets.transfers.views_validation import (
    AssetRfidCompatibilityView,
    LocationReaderAvailabilityView,
)
from apps.assets.transfers.views_status import (
    TransferStatusFlowView,
)

# Create a router for viewsets
router = DefaultRouter()
router.register(r'requests', AssetTransferRequestViewSet, basename='asset-transfer-request')
router.register(r'history', AssetTransferHistoryViewSet, basename='asset-transfer-history')

# URL patterns
urlpatterns = [
    # Include router URLs
    path('requests/detail/', AssetTransferListView.as_view(), name='asset-transfer-list'),
    path('requests/target-custodians/', ATTargetCustodianDropdownView.as_view(), name='at-target-custodian-dropdown'),
    
    path('', include(router.urls)),
    
    # Transferable asset selection endpoint
    path('transferable-assets/', TransferableAssetView.as_view(), name='transferable-assets'),
         
   # Vehicle availability endpoint
   path('vehicles/<uuid:vehicle_id>/availability/',
        VehicleAvailabilityView.as_view(),
        name='vehicle-availability'),
    # Validation endpoints
    path('validate-rfid-compatibility/',
         AssetRfidCompatibilityView.as_view(),
         name='validate-rfid-compatibility'),

    path('locations/<uuid:location_id>/readers/',
         LocationReaderAvailabilityView.as_view(),
         name='location-readers'),

    # Status automation endpoints
    path('status-flow/',
         TransferStatusFlowView.as_view(),
         name='transfer-status-flow'),
]