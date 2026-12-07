"""
URL patterns for the approval-related endpoints in the workflows app API.
"""

from django.urls import path

from apps.workflows.api.views.approval_modes import ApprovalModesListView
from apps.workflows.api.views.roles import (
    RolesListView,
    RoleDetailView,
    AssignmentStrategiesView
)

urlpatterns = [
    # Approval Modes endpoints
    path(
        "approval-modes/",
        ApprovalModesListView.as_view(),
        name="approval-modes-list",
    ),
    
    # Roles endpoints
    path(
        "roles/",
        RolesListView.as_view(),
        name="roles-list",
    ),
    path(
        "roles/<uuid:role_id>/",
        RoleDetailView.as_view(),
        name="role-detail",
    ),
    
    # Assignment Strategies endpoints
    path(
        "assignment-strategies/",
        AssignmentStrategiesView.as_view(),
        name="assignment-strategies-list",
    ),
    
]