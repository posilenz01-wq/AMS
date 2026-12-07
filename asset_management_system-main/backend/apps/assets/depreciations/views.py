"""
Views for the depreciation module.
"""

import logging
from datetime import datetime, date
import humanize
from apps.assets.depreciations.models import DepreciationDashboardAnalytics
from apps.core.company_context import get_current_company_id
from rest_framework import viewsets, status, filters, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils.translation import gettext_lazy as _
from apps.assets.depreciations.serializers import (
    DepreciationDashboardAnalyticsSerializer
)
from django_filters.rest_framework import DjangoFilterBackend
from apps.core.filters import DisposedAssetFilterBackend
from apps.core.permissions.role_access import (
    RoleLocationAccessFilterBackend,
    RoleCategoryAccessFilterBackend,
    RoleStatusVisibilityFilterBackend,
    RoleDepartmentAccessFilterBackend,
)
from apps.core.pagination import StandardResultsSetPagination
from apps.assets.filters import AssetFilter
from apps.assets.depreciations.serializers import AssetDepreciationListSerializer
from apps.assets.models import Asset
from decimal import Decimal
from apps.assets.depreciations.tasks import _generate_depreciation_dashboard_for_tenant
logger = logging.getLogger(__name__)


class DepreciationReportViewSet(viewsets.ViewSet):
    """
    ViewSet for depreciation reports.
    """
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['post'], url_path='analytics-dashboard')
    def analytics_dashboard(self, request):
        """
        Get the latest depreciation dashboard analytics snapshot.
        Returns only required fields, with numeric values rounded to 2 decimals
        and totalValue fields expressed in thousands with a 'k' suffix.
        """
        latest = DepreciationDashboardAnalytics.objects.order_by("-reported_datetime", "-created_at").first()
        if not latest:
            # No snapshot generated yet (new tenant / scheduler not run): empty dashboard, not a 404
            return Response({
                "success": True,
                "message": _("No snapshot found"),
                "data": {
                    "has_snapshot": False,
                    "id": None,
                    "company": None,
                    "reported_datetime": None,
                    "total_assets": 0,
                    "active_assets": 0,
                    "depreciated_assets": 0,
                    "total_nbv": "0.00",
                    "total_accumulated_depreciation": "0.00",
                    "summary_formatted": {
                        "total_assets": "0 assets",
                        "active_assets": "0 active",
                        "depreciated_assets": "0 fully depreciated",
                        "total_nbv": "0",
                        "total_accumulated_depreciation": "0",
                    },
                    "monthly_depreciation_trend": [],
                    "depreciation_by_category": [],
                    "depreciation_by_location": [],
                    "nbv_distribution": [],
                    "created_at": None,
                    "updated_at": None,
                }
            }, status=status.HTTP_200_OK)
        serializer = DepreciationDashboardAnalyticsSerializer(latest)
        data = serializer.data

        def add_commas_to_int(n):
            """Pure Python comma formatting for integers (locale-safe)."""
            s = str(int(n))
            result = []
            for i, char in enumerate(reversed(s)):
                if i % 3 == 0 and i > 0:
                    result.append(',')
                result.append(char)
            return ''.join(reversed(result))

        def format_in_thousands_fixed(value):
            """Format number in thousands with proper US commas + 'k' suffix."""
            if value is None:
                return None
            try:
                # num_value = float(value)
                # thousands_value = round(num_value / 1000, 2)
                
                # if thousands_value == int(thousands_value):
                #     # Integer: 124 → 124k
                #     return f"{int(thousands_value)}k"
                # else:
                #     # Decimal: 124.65k → 124.65k (no commas needed for small numbers)
                #     # For large numbers: 1718224.65k → 1,718,224.65k
                #     formatted = f"{thousands_value:.2f}"
                #     int_part, dec_part = formatted.split('.')
                    
                #     # Only add commas to integer part if it's 4+ digits
                #     if len(int_part) >= 4:
                #         int_part = add_commas_to_int(int_part)
                    
                #     result = f"{int_part}.{dec_part.rstrip('0')}"
                #     if result.endswith('.'):
                #         result = result[:-1]
                    
                #     return f"{result}k"

                return humanize.intword(value,"%0.3f")
            except (ValueError, TypeError):
                return None

        def format_two_decimals(val):
            try:
                return round(float(val), 2)
            except (ValueError, TypeError):
                return val

        def format_json_fields(obj):
            """
            For list/dict:
            - value, percentage -> 2 decimals
            - totalValue -> thousands with commas (k)
            - count -> int
            """
            if obj is None:
                return None

            if isinstance(obj, list):
                formatted = []
                for item in obj:
                    if isinstance(item, dict):
                        f_item = {}
                        for k, v in item.items():
                            if k == "totalValue":
                                f_item[k] = format_in_thousands_fixed(v)  # FIXED
                            elif k in ["value", "percentage"]:
                                f_item[k] = format_two_decimals(v)
                            elif k == "count":
                                try:
                                    f_item[k] = int(float(v))
                                except (ValueError, TypeError):
                                    f_item[k] = v
                            else:
                                f_item[k] = format_json_fields(v)
                        formatted.append(f_item)
                    else:
                        formatted.append(format_json_fields(item))
                return formatted

            if isinstance(obj, dict):
                f_obj = {}
                for k, v in obj.items():
                    if k == "totalValue":
                        f_obj[k] = format_in_thousands_fixed(v)
                    elif isinstance(v, (int, float, Decimal)):
                        f_obj[k] = format_two_decimals(v)
                    elif isinstance(v, (list, dict)):
                        f_obj[k] = format_json_fields(v)
                    else:
                        f_obj[k] = v
                return f_obj

            return obj

        if data.get('monthly_depreciation_trend'):
            data['monthly_depreciation_trend'] = format_json_fields(data['monthly_depreciation_trend'])

        if data.get('depreciation_by_category'):
            data['depreciation_by_category'] = format_json_fields(data['depreciation_by_category'])

        if data.get('depreciation_by_location'):
            data['depreciation_by_location'] = format_json_fields(data['depreciation_by_location'])

        if data.get('nbv_distribution'):
            data['nbv_distribution'] = format_json_fields(data['nbv_distribution'])

        data['summary_formatted'] = {
            'total_assets': f"{latest.total_assets or 0:,} assets",
            'active_assets': f"{latest.active_assets or 0:,} active",
            'depreciated_assets': f"{latest.depreciated_assets or 0:,} fully depreciated",
            'total_nbv': format_in_thousands_fixed(latest.total_nbv) if latest.total_nbv else "0",
            'total_accumulated_depreciation': format_in_thousands_fixed(latest.total_accumulated_depreciation) if latest.total_accumulated_depreciation else "0",
        }

        response_data = {
            "success": True,
            "data": {
                "has_snapshot": True,
                "id": data.get("id"),
                "company": data.get("company"),
                "reported_datetime": data.get("reported_datetime"),
                "total_assets": data.get("total_assets"),
                "active_assets": data.get("active_assets"),
                "depreciated_assets": data.get("depreciated_assets"),
                "total_nbv": data.get("total_nbv"),
                "total_accumulated_depreciation": data.get("total_accumulated_depreciation"),
                "summary_formatted": data.get("summary_formatted"),
                "monthly_depreciation_trend": data.get("monthly_depreciation_trend"),
                "depreciation_by_category": data.get("depreciation_by_category"),
                "depreciation_by_location": data.get("depreciation_by_location"),
                "nbv_distribution": data.get("nbv_distribution"),
                "created_at": data.get("created_at"),
                "updated_at": data.get("updated_at"),
            }
        }

        return Response(response_data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='refresh/analytics-dashboard')
    def trigger_analytics_dashboard(self, request):
        target_date = request.data.get('target_date', None)
        client_org_id = get_current_company_id()

        if client_org_id is None or target_date is None:
            return Response({
                "success": False, 
                "message": "Missing required fields",
                "errors": {
                    "client_org_id": "Required" if client_org_id is None else None,
                    "target_date": "Required" if target_date is None else None
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Convert target_date to date object if it's a string or datetime
        if isinstance(target_date, str):
            try:
                target_date = datetime.strptime(target_date, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                target_date = date.today()
        elif isinstance(target_date, datetime):
            target_date = target_date.date()
        
        task = _generate_depreciation_dashboard_for_tenant.delay(client_org_id, target_date)
        
        return Response({
            'task_id': task.id,
            'status': 'triggered',
            'message': 'job started. Page will reload in some time.'
        }, status=202)


class DepreciationDashboardAnalyticsViewSet(viewsets.ViewSet):
    """
    ViewSet to create DepreciationDashboardAnalytics snapshots and retrieve the latest snapshot.

    - POST: create a new snapshot
    - GET:  return the single most recent snapshot (optionally scoped to company via ?company=<id>)
    """
    permission_classes = [IsAuthenticated]

    def create(self, request):
        serializer = DepreciationDashboardAnalyticsSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response({"success": False, "message": _("Invalid data"), "errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        instance = serializer.save()
        resp_serializer = DepreciationDashboardAnalyticsSerializer(instance)
        return Response({"success": True, "message": _("Snapshot created"), "data": resp_serializer.data}, status=status.HTTP_201_CREATED)


class AssetDepreciationListView(generics.ListAPIView):
    """
    Read-only asset listing for depreciation module (compact fields).
    """
    permission_classes = [IsAuthenticated]
    serializer_class = AssetDepreciationListSerializer
    queryset = Asset.objects.select_related(
        "asset_category",
        "location",
        "department",
        "assigned_to",
        "financial_info",
    ).all()
    filter_backends = [
        RoleLocationAccessFilterBackend,
        RoleCategoryAccessFilterBackend,
        RoleStatusVisibilityFilterBackend,
        RoleDepartmentAccessFilterBackend,
        DisposedAssetFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    search_fields = ["asset_name", "asset_tag", "serial_number", "description"]
    ordering_fields = [
        "asset_name",
        "asset_tag",
        "asset_status",
        "created_at",
    ]
    filterset_class = AssetFilter
