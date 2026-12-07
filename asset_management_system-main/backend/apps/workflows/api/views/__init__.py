"""
API views for the workflows app.
"""

# Import views from main views.py file
from apps.workflows.api.views.workflow_views import (
    WorkflowTemplateListCreateView,
    WorkflowTemplateDetailView,
    RoleListView,
    WorkflowRoleAssignmentListCreateView,
    WorkflowRoleAssignmentDetailView,
    WorkflowEventsListView,
    DropdownFieldValuesView,
    DropdownFieldsView,
    TextFieldsView,
    NumericFieldsView,
    DateFieldsView,
    ConditionEvaluationView,
    WorkflowConditionViewSet,
    OperatorsForFieldView,
)

# Import views from approval_levels.py
from apps.workflows.api.views.approval_levels import (
    ApprovalLevelListCreateView,
    ApprovalLevelDetailView,
    ApprovalLevelReorderView,
)


__all__ = [
    # Workflow template views
    'WorkflowTemplateListCreateView',
    'WorkflowTemplateDetailView',
    'RoleListView',
    'WorkflowRoleAssignmentListCreateView',
    'WorkflowRoleAssignmentDetailView',
    'WorkflowEventsListView',
    'DropdownFieldValuesView',
    'DropdownFieldsView',
    'TextFieldsView',
    'NumericFieldsView',
    'DateFieldsView',
    'ConditionEvaluationView',
    'WorkflowConditionViewSet',
    'OperatorsForFieldView',
    
    # Approval level views
    'ApprovalLevelListCreateView',
    'ApprovalLevelDetailView',
    'ApprovalLevelReorderView',
    
]