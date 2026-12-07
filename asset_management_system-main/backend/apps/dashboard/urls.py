"""
URL patterns for the dashboard app.

All patterns are prefixed with /api/v1/dashboard/ by asset_management_system/urls.py.
"""

from django.urls import path

from apps.dashboard.views import (
    ChartSchemaView,
    UserDashboardListCreateView,
    UserDashboardDetailView,
    DashboardWidgetListCreateView,
    DashboardWidgetDetailView,
    DashboardWidgetDataView,
)

urlpatterns = [
    # Schema
    path("chart-schema/", ChartSchemaView.as_view(), name="dashboard-chart-schema"),

    # Dashboards
    path("dashboards/", UserDashboardListCreateView.as_view(), name="dashboard-list-create"),
    path("dashboards/<uuid:dashboard_id>/", UserDashboardDetailView.as_view(), name="dashboard-detail"),

    # Widgets
    path("dashboards/<uuid:dashboard_id>/widgets/", DashboardWidgetListCreateView.as_view(), name="dashboard-widget-list-create"),
    path("dashboards/<uuid:dashboard_id>/widgets/<uuid:widget_id>/", DashboardWidgetDetailView.as_view(), name="dashboard-widget-detail"),
    path("dashboards/<uuid:dashboard_id>/widgets/<uuid:widget_id>/data/", DashboardWidgetDataView.as_view(), name="dashboard-widget-data"),
]
