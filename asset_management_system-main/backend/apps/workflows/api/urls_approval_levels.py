"""
URL patterns for the workflow approval levels API.
"""

from django.urls import path
from rest_framework.routers import DefaultRouter
from apps.workflows.api.views.custom_approval_levels import (
    CustomApprovalLevelListCreateView,
    CustomApprovalLevelDetailView,
    CustomApprovalLevelReorderView,
)

# Create a router for viewsets
# Create a router and register our viewsets with it
router = DefaultRouter()


urlpatterns = [
    # Include router URLs
    *router.urls,
    
    # Approval level endpoints
    # path('', ApprovalLevelListCreateView.as_view(), name='approval-level-list'),
    # path('<uuid:pk>/', ApprovalLevelDetailView.as_view(), name='approval-level-detail'),
    # path('reorder/', ApprovalLevelReorderView.as_view(), name='approval-level-reorder'),
    # path('test/', ApprovalLevelTestView.as_view(), name='approval-level-test'),
    # Custom endpoints that bypass authentication
    path('custom/', CustomApprovalLevelListCreateView.as_view(), name='custom-approval-level-list'),
    path('custom/<uuid:pk>/', CustomApprovalLevelDetailView.as_view(), name='custom-approval-level-detail'),
    path('custom/reorder/', CustomApprovalLevelReorderView.as_view(), name='custom-approval-level-reorder'),
]