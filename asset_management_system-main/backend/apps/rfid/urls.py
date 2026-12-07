"""
URL patterns for the RFID app.

This module defines URL patterns for RFID reader configuration and management.
"""

from django.urls import path

# Import directly from views.py file, not from the views package
from .views import (
    ReaderViewSet,
    VehicleViewSet,
    VehicleAvailabilityView,
    ReaderDropdownListView,
    VehicleDropdownListView,
)
from .edge_app_views import (
    authenticate_edge_app,
    get_reader_configs,
)
# Auth0 device flow endpoints are not used by rfid-edge-app
# as it communicates directly with Auth0

urlpatterns = [
    # Reader Management Endpoints
    path('readers/', ReaderViewSet.as_view({'get': 'list', 'post': 'create'}), name='reader-list-create'),
    path('readers/dropdown/', ReaderDropdownListView.as_view(), name='reader-dropdown'),
    path('readers/<uuid:pk>/', ReaderViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='reader-detail'),
    path('readers/<uuid:pk>/mqtt-credentials/', ReaderViewSet.as_view({'post': 'mqtt_credentials'}), name='reader-mqtt-credentials'),

    # Vehicle Management Endpoints
    path('vehicles/', VehicleViewSet.as_view({'get': 'list', 'post': 'create'}), name='vehicle-list-create'),
    path('vehicles/dropdown/', VehicleDropdownListView.as_view(), name='vehicle-dropdown'),
    path('vehicles/<uuid:pk>/', VehicleViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='vehicle-detail'),
    # Vehicle Movement History (MovementSession-based replacement for movements/vehicles/vehicle/<id>/)
    path('vehicles/<uuid:pk>/movement-sessions/', VehicleViewSet.as_view({'get': 'movement_sessions'}), name='vehicle-movement-sessions'),

    # TODO(rfid-cleanup): Movement History + Activity Movement endpoints removed along with the
    # AssetMovement / VehicleMovement models they served (see apps/rfid/views.py for details).
    # Frontend callers (movementHistoryApi.ts, MovementHistory.tsx, TransferDetail.tsx,
    # activityMovementService.ts) will 404 against these paths until a MovementSession-based
    # replacement API is built.

    # Vehicle Availability Endpoint
    path('vehicles/<uuid:vehicle_id>/availability/', VehicleAvailabilityView.as_view(), name='vehicle-availability'),

    # Edge Application API endpoints
    path('edge-app/authenticate/', authenticate_edge_app, name='edge-app-authenticate'),
    
]