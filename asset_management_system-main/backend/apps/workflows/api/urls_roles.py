"""
URL patterns for the workflow roles API.
"""

from django.urls import path
from apps.workflows.api.views.roles import RolesListView
from apps.workflows.api.views import WorkflowRoleAssignmentListCreateView, WorkflowRoleAssignmentDetailView

urlpatterns = [
    # Roles endpoint
    path('', RolesListView.as_view(), name='roles-list'),
    
    # Workflow role assignments
    path('workflow-templates/<uuid:workflow_template_id>/assignments/', WorkflowRoleAssignmentListCreateView.as_view(), name='workflow-role-assignment-list'),
    path('workflow-templates/<uuid:workflow_template_id>/assignments/<uuid:role_assignment_id>/', WorkflowRoleAssignmentDetailView.as_view(), name='workflow-role-assignment-detail'),
]