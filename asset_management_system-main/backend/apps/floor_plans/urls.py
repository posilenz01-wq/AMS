"""
URL configuration for floor plans app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

# Import all views from the consolidated views.py file
from .views import (
    # Core floor plan views
    FloorPlanUploadView,
    FloorPlanViewSet,
    LocationFloorPlansView,
    # RFID views
    FloorPlanPolygonViewSet,
    FloorPlanAssetPositionViewSet,
    AssetMislocationEventViewSet,
    MislocationHighlightingRuleViewSet,
    RFIDDetectionRuleViewSet,
    FloorPlanRFIDIntegrationViewSet,
     FloorPlanDropdownListView
)

# Main router for core floor plan management
router = DefaultRouter()
router.register(r'list', FloorPlanViewSet, basename='floor-plans')

# RFID and mislocation management routers (separate namespace)
rfid_router = DefaultRouter()
rfid_router.register(r'mislocation-events', AssetMislocationEventViewSet, basename='mislocation-events')
# rfid_router.register(r'highlighting-rules', MislocationHighlightingRuleViewSet, basename='highlighting-rules')
# rfid_router.register(r'rfid-detection-rules', RFIDDetectionRuleViewSet, basename='rfid-detection-rules')
# rfid_router.register(r'rfid-integration', FloorPlanRFIDIntegrationViewSet, basename='rfid-integration')

urlpatterns = [

     
    # File upload endpoints
    path('upload/', FloorPlanUploadView.as_view(), name='floor-plan-upload'),
    path('dropdown/', FloorPlanDropdownListView.as_view(), name='floor-plan-dropdown'),

    # Core floor plan management endpoints
    path('', include(router.urls)),
        
    # Polygon and asset position management (nested under floor plans)
    path('<uuid:floor_plan_pk>/polygons/',
         FloorPlanPolygonViewSet.as_view({'get': 'list', 'post': 'create'}),
         name='floorplan-polygons-list'),
    path('<uuid:floor_plan_pk>/polygons/<uuid:pk>/',
         FloorPlanPolygonViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}),
         name='floorplan-polygons-detail'),
    path('<uuid:floor_plan_pk>/polygons/validate-polygon/',
         FloorPlanPolygonViewSet.as_view({'post': 'validate_polygon'}),
         name='floorplan-polygons-validate'),
    path('<uuid:floor_plan_pk>/polygons/<uuid:pk>/duplicate/',
         FloorPlanPolygonViewSet.as_view({'post': 'duplicate'}),
         name='floorplan-polygons-duplicate'),
    path('<uuid:floor_plan_pk>/polygons/available-locations/',
         FloorPlanPolygonViewSet.as_view({'get': 'available_locations'}),
         name='floorplan-polygons-available-locations'),
    
    path('<uuid:floor_plan_pk>/asset-positions/',
         FloorPlanAssetPositionViewSet.as_view({'get': 'list', 'post': 'create'}),
         name='floorplan-asset-positions-list'),
    path('<uuid:floor_plan_pk>/asset-positions/<uuid:pk>/',
         FloorPlanAssetPositionViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}),
         name='floorplan-asset-positions-detail'),
    path('<uuid:floor_plan_pk>/asset-positions/bulk-update/',
         FloorPlanAssetPositionViewSet.as_view({'post': 'bulk_update'}),
         name='floorplan-asset-positions-bulk-update'),
    path('<uuid:floor_plan_pk>/asset-positions/auto-position/',
         FloorPlanAssetPositionViewSet.as_view({'post': 'auto_position'}),
         name='floorplan-asset-positions-auto-position'),
    path('<uuid:floor_plan_pk>/asset-positions/unassigned-assets/',
         FloorPlanAssetPositionViewSet.as_view({'get': 'unassigned_assets'}),
         name='floorplan-asset-positions-unassigned'),
    path('<uuid:floor_plan_pk>/asset-positions/<uuid:pk>/validate-position/',
         FloorPlanAssetPositionViewSet.as_view({'post': 'validate_position'}),
         name='floorplan-asset-positions-validate'),
    
    # RFID and advanced features (separate namespace)
    path('rfid/', include(rfid_router.urls)),
    
    # Location integration endpoints (consolidated under floor-plans namespace)
    path('locations/<uuid:location_id>/floor-plans/',
         LocationFloorPlansView.as_view(),
         name='floor-plans-location-floor-plans'),
]