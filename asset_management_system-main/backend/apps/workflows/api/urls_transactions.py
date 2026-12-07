"""
URL patterns for workflow transactions.
"""

from django.urls import path

from apps.workflows.api.views.workflow_transactions import (
    WorkflowTransactionListCreateView,
    WorkflowTransactionDetailView,
    WorkflowTransactionFormDataView,
)
from apps.workflows.api.views.workflow_history import WorkflowTransactionHistoryView

urlpatterns = [
    path('', WorkflowTransactionListCreateView.as_view(), name='workflow-transaction-list'),
    path('<uuid:pk>/', WorkflowTransactionDetailView.as_view(), name='workflow-transaction-detail'),
    path('<uuid:pk>/form-data/', WorkflowTransactionFormDataView.as_view(), name='workflow-transaction-form-data'),
    path('<uuid:transaction_id>/history/', WorkflowTransactionHistoryView.as_view(), name='workflow-transaction-history'),
]