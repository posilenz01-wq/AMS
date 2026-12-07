# =============================================================================
# DEPRECATED (PARTIAL)
# The old per-report-type URL patterns in this file have been superseded by the
# generic table-config-based report endpoints (kept active at the bottom).
#
# New implementation references:
#   - apps/table_config/configs/reports.py      (Table Config definitions)
#   - apps/reporting/api/generic_views.py        (GenericReportDataView, GenericReportExportView)
#   - apps/reporting/generic_tasks.py            (generic_report_export_task)
#   - apps/reporting/report_registry.py          (ReportConfig registry)
#   - apps/reporting/services/data_mapper.py     (Generic data mapping)
#
# =============================================================================
"""
URL patterns for the reporting API.
"""

from django.urls import path
from apps.reporting.api.generic_views import (
    GenericReportDataView,
    GenericReportExportView,
)
from apps.reporting.api.views import (
    ReportCategoriesView,
)
urlpatterns = [
    # Report categories endpoint
    path('categories/', ReportCategoriesView.as_view(), name='report-categories'),

    # Generic table_config-driven report endpoints
    path('generic/<str:table_name>/data/', GenericReportDataView.as_view(), name='generic-report-data'),
    path('generic/<str:table_name>/export/', GenericReportExportView.as_view(), name='generic-report-export'),
    # Export-task polling uses the generic CeleryTaskStatusAPIView at
    # /runner/tasks/<task_id>/ instead of a reporting-specific endpoint.
]
