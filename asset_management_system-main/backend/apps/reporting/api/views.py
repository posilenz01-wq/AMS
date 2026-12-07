# =============================================================================
# DEPRECATED
# This file contains old per-report-type report API views that has been superseded by
# the new generic table-config-based report framework.
#
# New implementation references:
#   - apps/table_config/configs/reports.py      (Table Config definitions per report type)
#   - apps/reporting/api/generic_views.py        (GenericReportDataView, GenericReportExportView)
#   - apps/reporting/generic_tasks.py            (generic_report_export_task)
#   - apps/reporting/report_registry.py          (ReportConfig registry)
#   - apps/reporting/services/data_mapper.py     (Generic data mapping for exports)
#
# This file is kept for reference only. Do NOT use in production.
# =============================================================================
# """
# API views for the reporting app.
# """
#
#
import logging
from rest_framework.response import Response
from rest_framework.views import APIView
from django.core.exceptions import BadRequest
from django.contrib.auth import get_user_model
from apps.core.permissions.role_permissions import HasReportPermission
from apps.reporting.api.serializers import (
    ReportCategorySerializer,
)
from apps.reporting.config import get_report_categories

User = get_user_model()

logger = logging.getLogger(__name__)

class ReportCategoriesView(APIView):
    """
    API view for listing report categories.
    """
    permission_classes = [HasReportPermission]

    def get(self, request):
        """
        Get a list of available report categories.

        Args:
            request: The request object.

        Returns:
            Response: A DRF Response object with the list of report categories.
        """
        categories = get_report_categories()
        serializer = ReportCategorySerializer(categories, many=True)
        return Response(serializer.data)
