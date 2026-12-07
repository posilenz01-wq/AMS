"""
URL patterns for the reporting API.
"""

from django.urls import path, include
from apps.reporting.api.dashboard import (
    DashboardConfigAPIView,
    DashboardSummaryMetricsAPIView,
    ChartDataAPIView,
)

urlpatterns = [
    # API endpoints
    path('api/reports/', include('apps.reporting.api.urls')),
    
    # Dashboard API endpoints
    path('dashboard/config/', DashboardConfigAPIView.as_view(), name='dashboard-config'),
    path('dashboard/metrics/summary/', DashboardSummaryMetricsAPIView.as_view(), name='dashboard-metrics'),
    path('dashboard/charts/<str:chart>/<str:chart_type>/', ChartDataAPIView.as_view(), name='chart-data'),
]