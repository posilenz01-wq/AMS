"""
URL patterns for approval tasks.
"""

from django.urls import path

from apps.workflows.api.views.approval_tasks import (
    ApprovalTaskListView,
    ApprovalTaskDetailView,
    ApprovalTaskApproveView,
    ApprovalTaskBulkApproveView,
    ApprovalTaskBulkRejectView,
    ApprovalTaskRejectView,
    ApprovalTaskReassignView,
    ApprovalTaskCancelView,
    ApprovalTaskOverrideUserListView,
    ApprovalTaskCountView
)

urlpatterns = [
    path('', ApprovalTaskListView.as_view(), name='approval-task-list'),
    path('count/', ApprovalTaskCountView.as_view(), name='approval-task-count'),
    path('override-users/', ApprovalTaskOverrideUserListView.as_view(), name='approval-task-override-users'),
    path('bulk-approve/', ApprovalTaskBulkApproveView.as_view(), name='approval-task-bulk-approve'),
    path('bulk-reject/', ApprovalTaskBulkRejectView.as_view(), name='approval-task-bulk-reject'),
    path('<uuid:pk>/', ApprovalTaskDetailView.as_view(), name='approval-task-detail'),
    path('<uuid:pk>/approve/', ApprovalTaskApproveView.as_view(), name='approval-task-approve'),
    path('<uuid:pk>/reject/', ApprovalTaskRejectView.as_view(), name='approval-task-reject'),
    path('<uuid:pk>/reassign/', ApprovalTaskReassignView.as_view(), name='approval-task-reassign'),
    path('<uuid:pk>/cancel/', ApprovalTaskCancelView.as_view(), name='approval-task-cancel'),
]