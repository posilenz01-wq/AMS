"""
URL patterns for the workflow approval modes API.
"""

from django.urls import path
from apps.workflows.api.views.approval_modes import (
    ApprovalModesListView,
)

urlpatterns = [
    # Approval modes endpoint
    path('', ApprovalModesListView.as_view(), name='approval-modes-list'),
]