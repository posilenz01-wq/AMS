"""
URL patterns for the maintenance API.
"""

from django.urls import path
from .views import (
    MaintenanceScheduleListCreateView,
    MaintenanceScheduleDetailView,
    MaintenanceTaskListCreateView,
    MaintenanceTaskDetailView,
    MaintenanceTaskCompleteView,
)

urlpatterns = [
    # Maintenance schedule endpoints
    # path('schedules/', MaintenanceScheduleListCreateView.as_view(), name='maintenance-schedule-list'),
    # path('schedules/<int:pk>/', MaintenanceScheduleDetailView.as_view(), name='maintenance-schedule-detail'),
    
    # # Maintenance task endpoints
    # path('tasks/', MaintenanceTaskListCreateView.as_view(), name='maintenance-task-list'),
    # path('tasks/<int:pk>/', MaintenanceTaskDetailView.as_view(), name='maintenance-task-detail'),
    # path('tasks/<int:pk>/complete/', MaintenanceTaskCompleteView.as_view(), name='maintenance-task-complete'),
]