"""
URL patterns for the workflows app API.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.core.views import UUIDResolverView, UUIDResolverInfoView

from apps.workflows.api.views.template_import_export import TemplateImportExportViewSet
from apps.workflows.api.views.field_metadata import FieldMetadataView
from apps.workflows.api.views import (
    WorkflowEventsListView,
    DropdownFieldsView,
    TextFieldsView,
    NumericFieldsView,
    DateFieldsView,
    DropdownFieldValuesView,
    OperatorsForFieldView,
    WorkflowConditionViewSet,
    ConditionEvaluationView,
    WorkflowTemplateListCreateView,
    WorkflowTemplateDetailView,
    WorkflowRoleAssignmentListCreateView,
    WorkflowRoleAssignmentDetailView
)
from apps.workflows.api.views.workflow_views import WorkflowEntitiesListView

# Create a router and register our viewsets with it
router = DefaultRouter()
router.register(r'workflow-templates/import-export', TemplateImportExportViewSet, basename='workflow-template-import-export')
router.register(r'conditions', WorkflowConditionViewSet, basename='workflow-condition')

urlpatterns = [
    path('', include(router.urls)),
    
    # Entity and Event endpoints
    path('events/', WorkflowEventsListView.as_view(), name='workflow-events-list'),
    path('entities/', WorkflowEntitiesListView.as_view(), name='workflow-entities-list'),
    
    # Approval levels
    path('workflow-templates/<uuid:workflow_template_id>/approval-levels/', include('apps.workflows.api.urls_approval_levels')),
    
    # Workflow transactions
    path('workflow-transactions/', include('apps.workflows.api.urls_transactions')),
    
    # Approval tasks
    path('approval-tasks/', include('apps.workflows.api.urls_approval_tasks')),
    
    # Field-related endpoints
    path('fields/', FieldMetadataView.as_view(), name='field-metadata'),
    path('dropdown-fields/<str:entity_type>/<str:event_type>/', DropdownFieldsView.as_view(), name='dropdown-fields-list'),
    path('text-fields/<str:entity_type>/<str:event_type>/', TextFieldsView.as_view(), name='text-fields-list'),
    path('numeric-fields/<str:entity_type>/<str:event_type>/', NumericFieldsView.as_view(), name='numeric-fields-list'),
    path('date-fields/<str:entity_type>/<str:event_type>/', DateFieldsView.as_view(), name='date-fields-list'),
    path('dropdown-values/<str:entity_type>/<str:field_name>/', DropdownFieldValuesView.as_view(), name='dropdown-field-values'),
    path('field-operators/<str:entity_type>/<str:event_type>/<str:field_name>/', OperatorsForFieldView.as_view(), name='field-operators-list'),
    
    # Condition evaluation
    path('workflow-templates/<uuid:workflow_template_id>/evaluate-conditions/', ConditionEvaluationView.as_view(), name='evaluate-conditions'),
    
    # Workflow template endpoints
    path('workflow-templates/', WorkflowTemplateListCreateView.as_view(), name='workflow-template-list'),
    path('workflow-templates/<uuid:pk>/', WorkflowTemplateDetailView.as_view(), name='workflow-template-detail'),
    
    # Check for duplicate workflows
    path('workflow-templates/check-duplicate/', WorkflowTemplateListCreateView.as_view(), name='workflow-template-check-duplicate'),
    
    # Workflow role assignments
    path('workflow-templates/<uuid:workflow_template_id>/roles/', WorkflowRoleAssignmentListCreateView.as_view(), name='workflow-role-assignment-list'),
    path('workflow-templates/<uuid:workflow_template_id>/roles/<uuid:role_assignment_id>/', WorkflowRoleAssignmentDetailView.as_view(), name='workflow-role-assignment-detail'),

    
    # UUID Resolution endpoints
    path('uuid-resolver/', UUIDResolverView.as_view(), name='uuid-resolver'),
    path('uuid-resolver/info/', UUIDResolverInfoView.as_view(), name='uuid-resolver-info'),
]