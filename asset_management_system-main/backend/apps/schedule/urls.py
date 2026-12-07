"""
URLs for the schedule app.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.schedule.views import (
    ScheduleViewSet, AssetSearchViewSet, ActivityViewSet,
    ScheduleDropdownListView, SchedulableAssetDropdownView,
    )

router = DefaultRouter()
router.register(r'schedules', ScheduleViewSet)
router.register(r'activities', ActivityViewSet)
router.register(r'assets/search', AssetSearchViewSet, basename='asset-search')

urlpatterns = [
    # Explicit paths must come before router.urls so they are not shadowed by
    # the router's <pk> pattern (e.g. schedules/<pk>/ would swallow "dropdown").
    path('schedules/dropdown/', ScheduleDropdownListView.as_view(), name='schedule-dropdown-list'),
    path('schedulable-assets/', SchedulableAssetDropdownView.as_view(), name='schedulable-assets'),
    path('activities/pending/', ActivityViewSet.as_view({'get': 'pending'}), name='pending-activities'),
    path('', include(router.urls)),
    path('activity-types/', ScheduleViewSet.as_view({'get': 'activity_types'}), name='activity-types'),
    # path('schedules/generate-activities/', ScheduleViewSet.as_view({'post': 'generate_activities'}), name='generate-activities'),
    path('activities/<uuid:pk>/details/', ActivityViewSet.as_view({'get': 'details'}), name='activity-details'),
    path('activities/<uuid:pk>/complete/', ActivityViewSet.as_view({'post': 'complete'}), name='activity-complete'),
]