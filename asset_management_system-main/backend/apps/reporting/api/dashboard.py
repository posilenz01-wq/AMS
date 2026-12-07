"""
API views for the dashboard functionality.
"""
import json
import logging

from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from django.db.models import Q
from django.db.models import Sum, Count, Q, Case, When, IntegerField, UUIDField, F
from django.db.models.functions import Cast

from rest_framework import status, views
from rest_framework.response import Response

from apps.core.permissions.role_permissions import IsAuthenticated

from apps.assets.models import Asset  
from apps.assets.transfers.models import (
    AssetTransferRequest, 
    AssetTransferHistory, 
    AssetTransferRequestDetail, 
    TransferStatus
    )
from apps.assets.disposals.models import (
    AssetDisposalRequestDetail, 
    AssetDisposalRequest,
    DisposalStatus
)

from apps.audits.models import AuditRequest, AuditAsset, AuditStatus

from apps.reporting.serializers import (
    DashboardConfigSerializer,
    ChartDataSerializer,
    # UserDashboardPreferencesSerializer,
)

from apps.schedule.models import Activity, ActivityCost

from apps.users.models import User, Role

from apps.workflows.models_transaction import WorkflowTransaction, WorkflowStatus, ApprovalTask, ApprovalStatus
from apps.workflows.models import WorkflowTemplate
from apps.reporting.models import DashboardChartTypes
from apps.reporting.permissions import *
from apps.core.permissions.role_access import has_admin_role_access 

logger = logging.getLogger(__name__)

rainbow_colors = [
    "#ff0000", # Red
    "#ff9900", # Orange
    "#ccff00", # Yellow-Green
    "#33ff00", # Green
    "#00ff66", # Spring Green
    "#00ffff", # Cyan
    "#0066ff", # Azure
    "#3300ff", # Blue
    "#cc00ff", # Violet
    "#ff0099"  # Rose/Magenta
]

rainbow_colors_20 = [
    "#ff0000", "#ff4d00", "#ff9900", "#ffe500", "#ccff00", 
    "#80ff00", "#33ff00", "#00ff1a", "#00ff66", "#00ffb2", 
    "#00ffff", "#00b3ff", "#0066ff", "#001aff", "#3300ff", 
    "#8000ff", "#cc00ff", "#ff00e6", "#ff0099", "#ff004d"
]


DASHBOARD_PERMISSION_MAP = {
    DashboardChartTypes.ASSET : HasAssetReportPermission,
    DashboardChartTypes.TRANSFER : HasAssetTransferReportPermission,
    DashboardChartTypes.WORKFLOW : HasWorkflowReportPermission,
    DashboardChartTypes.DISPOSAL : HasAssetDisposalReportPermission,
    DashboardChartTypes.AUDIT : HasAuditReportPermission,
    DashboardChartTypes.ACTIVITY : HasActivityReportPermission,    
    DashboardChartTypes.TOTAL_COST_BREAKDOWN : HasActivityReportPermission,
}

METRICS_PERMISSION_MAP = {
    "asset_summary" : HasAssetDashboardPermission,
    "transfer_summary" : HasAssetTransferDashboardPermission,
    "disposal_summary" : HasAssetDisposalDashboardPermission,
    "workflow_summary" : HasWorkflowDashboardPermission,
    "audit_summary" : HasAuditDashboardPermission,
    "activity_summary" : HasActivityDashboardPermission,
}

class DashboardConfigAPIView(views.APIView):
    """
    API view for retrieving dashboard configuration.
    """

    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """
        Get dashboard configuration based on user permissions.

        Returns:
            Response: Dashboard configuration data.
        """
        
        # Get visible charts based on user permissions
        visible_charts = self.allowed_charts(request.user)
        
        allowed_metrics = self.allowed_metrics(request.user)

        # Prepare response data
        config_data = {
            "allowed_charts": visible_charts,
            "refresh_interval": 300,
            "default_layout": "grid",
            "allowed_metrics" : allowed_metrics
        }
        
        serializer = DashboardConfigSerializer(data=config_data)
        serializer.is_valid(raise_exception=True)
        
        return Response(serializer.validated_data)
    
    def allowed_charts(self, user):
        """
        Get list of charts visible to the user based on permissions.
        
        Args:
            user_id: The user ID.
            
        Returns:
            list: List of visible charts with their metadata.
        """

        visible_charts = []

        for slug, description in DashboardChartTypes.choices:

            if slug not in DASHBOARD_PERMISSION_MAP:
                continue

            permission_class = DASHBOARD_PERMISSION_MAP[slug]
            if check_user_permissions(user, permission_class.required_permissions):
                visible_charts.append({
                    'chart': slug,
                    'display_name': description,
                })    
                
        return visible_charts

    def allowed_metrics(self, user):

        allowed_metrics = []
        for metric, permission_class in METRICS_PERMISSION_MAP.items():

            if check_user_permissions(user, permission_class.required_permissions):
                allowed_metrics.append(metric)

        return allowed_metrics
    
class DashboardSummaryMetricsAPIView(views.APIView):
    """
    API view for retrieving dashboard summary metrics.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get dashboard summary metrics based on user permissions.

        Returns:
            Response: Dashboard summary metrics data.
        """
        try:
            
            # Prepare response
            response_data = {
                "chart_data": self.get_dashboard_summary_metrics(user=request.user),
                "last_updated": datetime.now().isoformat()
            }
            
            serializer = ChartDataSerializer(data=response_data)
            serializer.is_valid(raise_exception=True)
            
            return Response(serializer.validated_data)
        
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def get_activity_sla_data(self, **kwargs):
        """
        Get activity SLA metrics data.
        
        Args:
            filters: Optional filters to apply.
            
        Returns:
            dict: Activity SLA data.
        """
        
        # Get activity breakdown by SLA information
        activity_breakdown = Activity.objects.aggregate(
            ontime_count=Count(
                Case(
                    When(due_date__gt=F('completion_date'), then=1),
                    output_field=IntegerField()
                )
            ),
            slabreached_count=Count(
                Case(
                    When(due_date__lt=F('completion_date'), then=1),
                    output_field=IntegerField()
                )
            )
        )
            
        chart_data = [
            {'label': 'On Time', 'value': activity_breakdown['ontime_count'] or 0},
            {'label': 'SLA Breached', 'value': activity_breakdown['slabreached_count'] or 0}
        ]
        
        return chart_data

    def get_disposal_metrics_data(self, **kwargs):
        """
        Get asset disposal metrics data.
        
        Args:
            filters: Optional filters to apply.
            
        Returns:
            dict: Disposal metrics data.
        """
        
        # Get disposal data
        disposals = AssetDisposalRequestDetail.objects
        
        disposal_metrics = disposals.aggregate(
            total_count=Count('id'),
            total_value=Sum('asset__purchase_value')
        )
        # Calculate disposal metrics
        total_count = disposal_metrics['total_count'] or 0
        total_value = disposal_metrics['total_value'] or 0
        
        # Get disposal reasons breakdown
        reason_counts = disposals.values(
            'reason'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:20]
        
        # Format data for chart
        chart_data = {
            'summary': {
                'total_count': total_count,
                'total_value': float(total_value)
            },
            'by_reason': [
                {'label': item['reason'] or 'Other', 'value': item['count']}
                for item in reason_counts
            ]
        }
        
        return chart_data
    
    def get_transfer_metrics_data(self, **kwargs):
        """
        Get asset transfer metrics data.
        
        Args:
            filters: Optional filters to apply.
            
        Returns:
            dict: Transfer metrics data.
        """

        # Get transfer history data
        transfers = AssetTransferHistory.objects
        # Calculate transfer metrics from history
        history_count = transfers.count()
        
        # Get transfer types breakdown from history
        type_counts_history = transfers.values(
            'reason'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:20]
        
        # Also include approved transfer requests

        # Get approved transfer requests
        approved_requests = AssetTransferRequest.objects.prefetch_related(
            'details'
        ).filter(
            status=TransferStatus.APPROVED
        )
        
        # Count approved requests
        approved_count = 0
        for request in approved_requests:
            # Count each asset in the request through the details relationship
            approved_count += request.details.count()
        
        # Get reason breakdown from approved requests
        type_counts_approved = approved_requests.values(
            'reason'
        ).annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Combine counts
        total_count = history_count + approved_count
        
        # Combine reason breakdowns
        reason_counts = {}
        
        # Add counts from history
        for item in type_counts_history:
            reason = item['reason'] or 'Other'
            reason_counts[reason] = reason_counts.get(reason, 0) + item['count']
        
        # Add counts from approved requests
        for item in type_counts_approved:
            reason = item['reason'] or 'Other'
            # For each request, count the number of assets
            # Get all requests with this reason and count their assets
            requests_with_reason = approved_requests.filter(reason=item['reason'])
            request_count = 0
            for req in requests_with_reason:
                request_count += req.details.count()
            reason_counts[reason] = reason_counts.get(reason, 0) + request_count
        
        # Format data for chart
        chart_data = {
            'summary': {
                'total_count': total_count
            },
            'by_reason': [
                {'label': reason, 'value': count}
                for reason, count in reason_counts.items()
            ]
        }
        
        return chart_data
    
    def get_dashboard_summary_metrics(self, **kwargs):
        """
        Get combined dashboard summary metrics including assets, transfers, disposals, and audits.
        
        Args:
            filters: Optional filters to apply.
            
        Returns:
            dict: Combined dashboard metrics.
        """
        
        location_ids = set()
        asset_statuses_ids = set()
        asset_category_ids = set()
        department_ids = set()

        user = kwargs.get('user')
        if user:

            for role_assignment in user.role_assignments.all():
                for location_access in role_assignment.role.location_access.all():  # Uses prefetched data
                    location_ids.add(location_access.location_id)

                for category_access in role_assignment.role.category_access.all():  # Uses prefetched data
                    asset_category_ids.add(category_access.category_id)

                for status_visibility in role_assignment.role.status_visibility.all():  # Uses prefetched data
                    asset_statuses_ids.add(status_visibility.status_id)

                for dept_access in role_assignment.role.department_access.all():
                    department_ids.add(dept_access.department_id)

        # Get current date and first day of current month
        today = datetime.now().date()
        first_day_current_month = today.replace(day=1)
        last_day_previous_month = first_day_current_month - timedelta(days=1)
        first_day_previous_month = last_day_previous_month.replace(day=1)
        
        # 1. Asset Summary Metrics
        # Start with base query

        asset_query = Asset.objects.filter(
            is_disposed=False, 
        )

        if not has_admin_role_access(user):
            asset_query = asset_query.filter(
                location__in=location_ids,
                asset_category__in=asset_category_ids,
                asset_status__in=asset_statuses_ids,
                department__in=department_ids,
            )
        
        # Use a single query with conditional aggregation instead of multiple count() calls
        asset_metrics = asset_query.aggregate(
            total_assets=Count('id'),
            assets_this_month=Count('id', filter=Q(
                created_at__date__gte=first_day_current_month,
                created_at__date__lte=today
            ))
        )

        total_assets = asset_metrics['total_assets']
        assets_this_month = asset_metrics['assets_this_month']
        
        # 2. Transfer Summary Metrics
        # Start with base query
        transfer_query = AssetTransferRequest.objects.filter(details__asset__is_disposed=False)
        
        # Get transfers created this month
        transfer_metrics = transfer_query.aggregate(
            transfers_this_month=Count('id', filter=Q(
                created_at__date__gte=first_day_current_month,
                created_at__date__lte=today,
                details__asset__is_disposed=False
            )),
            pending_transfers=Count('id', filter=Q(
                status__in=[
                    TransferStatus.PENDING,
                    TransferStatus.APPROVED,
                    TransferStatus.CHECKED_OUT,
                ],
                details__asset__is_disposed=False
            ))
        )

        transfers_this_month = transfer_metrics['transfers_this_month'] or 0
        pending_transfers = transfer_metrics['pending_transfers'] or 0
        
        # 3. Disposal Summary Metrics
        # Start with base query
        disposal_metrics = AssetDisposalRequest.objects.aggregate(
            disposals_this_month=Count('id', filter=Q(
                created_at__date__gte=first_day_current_month,
                created_at__date__lte=today
            )),
            pending_disposals=Count('id', filter=Q(
                status__in=[
                    DisposalStatus.PENDING, 
                    DisposalStatus.APPROVED, 
                    DisposalStatus.DRAFT
                ]
            ))
        )
        disposals_this_month = disposal_metrics['disposals_this_month'] or 0
        pending_disposals = disposal_metrics['pending_disposals'] or 0
        
        # 4. Workflow Summary Metrics
        # Get workflows approved this month. A fully approved transaction is
        # moved to COMPLETED by complete_workflow_transaction, so both statuses
        # count as approved. Prefer completion_date; fall back to updated_at for
        # older rows that were never stamped with a completion date.
        workflows_approved_this_month = WorkflowTransaction.objects.filter(
            Q(
                completion_date__date__gte=first_day_current_month,
                completion_date__date__lte=today
            ) | Q(
                completion_date__isnull=True,
                updated_at__date__gte=first_day_current_month,
                updated_at__date__lte=today
            ),
            status__in=[WorkflowStatus.APPROVED, WorkflowStatus.COMPLETED],
        ).count()
        
        # Get pending workflow approvals from approval tasks
        pending_workflow_approvals = ApprovalTask.objects.filter(
            status= ApprovalStatus.PENDING
        ).count()
        
        # 5. Audit Summary Metrics
        # Start with base query
        audit_metrics = AuditRequest.objects.aggregate(
            audits_this_month=Count('id', filter=Q(
                created_at__date__gte=first_day_current_month,
                created_at__date__lte=today
            )),
            pending_audits=Count('id', filter=Q(
                status__in=[
                    AuditStatus.PENDING,
                    AuditStatus.IN_PROGRESS
                ]
            ))
        )
        audits_this_month = audit_metrics['audits_this_month'] or 0
        pending_audits = audit_metrics['pending_audits'] or 0
        
        # 6. Activity Summary Metrics
        # Start with base query
        activity_query = Activity.objects.all()
        
        # Get pending activities
        pending_activities = activity_query.filter(
            status='PENDING'
        ).count()
        
        # Combine all metrics
        return {
            "asset_summary": {
                "total_assets": total_assets,
                "assets_created_this_month": assets_this_month
            },
            "transfer_summary": {
                "total_transfers_this_month": transfers_this_month,
                "pending_transfers": pending_transfers
            },
            "disposal_summary": {
                "total_disposals_this_month": disposals_this_month,
                "pending_disposals": pending_disposals
            },
            "workflow_summary": {
                "approved_this_month": workflows_approved_this_month,
                "pending_approvals": pending_workflow_approvals
            },
            "audit_summary": {
                "total_audits_this_month": audits_this_month,
                "pending_audits": pending_audits
            },
            "activity_summary": {
                "pending_activities": pending_activities
            }
        }


class ChartDataAPIView(views.APIView):
    """
    API view for retrieving chart data.
    """

    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        chart_type = self.kwargs.get('chart_type')

        if chart_type not in DASHBOARD_PERMISSION_MAP:
            self.permission_classes = [IsAuthenticated]
        else:
            self.permission_classes = [DASHBOARD_PERMISSION_MAP[chart_type]]
            
        return super().get_permissions()

    def get(self, request, chart, chart_type):
        """
        Get data for a specific chart type.
        
        Args:
            request: The request object.
            chart_type: The type of chart to retrieve data for.
            
        Returns:
            Response: Chart data.
        """
        
        try:
            # Get chart data based on chart type
            chart_data = self.get_chart_data(chart, chart_type, request.user)
            
            # Prepare response
            response_data = {
                "chart": chart,
                "chart_type": chart_type,
                "chart_data": chart_data,
                "last_updated": datetime.now().isoformat()
            }
            
            serializer = ChartDataSerializer(data=response_data)
            serializer.is_valid(raise_exception=True)
            
            return Response(serializer.validated_data)
        
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )    
    
    def get_chart_data(self, chart, chart_type, user):
        """
        Get data for the specified chart type.
        
        Args:
            chart: The chart identifier.
            chart_type: The chart type.
            user: The user object.
            
        Returns:
            list: Chart data.
            
        Raises:
            ValueError: If chart type is unknown.
        """
        #Asset Breakdown Charts start
        if chart == DashboardChartTypes.ASSET:
            if chart_type == "asset_asset_status": 
                return self.get_asset_status_data()
            elif chart_type == "asset_status_breakdown": 
                return self.get_asset_status_breakdown_data()
            elif chart_type == "asset_condition":  #need to confirm
                return self.get_asset_condition_data()
            elif chart_type == "asset_location":
                return self.get_asset_location_data()
            elif chart_type == "asset_category":
                return self.get_asset_category_data()
            elif chart_type == "department":
                return self.get_asset_department_data()
            else:
                raise ValueError(f"Unknown chart type for Asset Breakdown: {chart_type}")
        
        #End Asset Breakdown
        
        #Asset Transfer charts starts
        elif chart == DashboardChartTypes.TRANSFER:
            if chart_type == "source_location":
                return self.get_assetTransfer_sourceLocation_data()
            elif chart_type == "source_category":
                return self.get_assetTransfer_sourceCategory_data()
            elif chart_type == "source_department":
                return self.get_assetTransfer_sourceDepartment_data()
            elif chart_type == "destination_location":
                return self.get_assetTransfer_destinationLocation_data()
            #elif chart_type == "assetTransfer_destinationCategory":
            elif chart_type == "destination_department":
                return self.get_assetTransfer_destinationDepartment_data()
            elif chart_type == "at_asset_status":
                return self.get_assetTransfer_assetStatus_data()
            elif chart_type == "at_status":
                return self.get_assetTransfer_assetTransferStatus_data()
            elif chart_type == "transfer_cost_source_category":
                return self.get_assetTransfer_transferCost_sourceCategory_data()
            elif chart_type == "transfer_cost_source_department":
                return self.get_assetTransfer_transferCost_sourceDepartment_data()
            else:
                raise ValueError(f"Unknown chart type for Asset Transfer: {chart_type}")
        #End Asset Transfer charts

        #Workflow charts starts
        elif chart == DashboardChartTypes.WORKFLOW:
            if chart_type == "user_role":
                return self.get_workflowUserrole_data()
            elif chart_type == "request_type":
                return self.get_workflowRequestType_data()
            elif chart_type == "pending_and_approved":
                return self.get_pendingWorkflow_approvedworkflow_data()
            else:
                raise ValueError(f"Unknown chart type for Workflow: {chart_type}")
        #End Workflow charts

        #Asset Disposal charts starts
        elif chart == DashboardChartTypes.DISPOSAL:
            if chart_type == "disposal_location":
                return self.get_assetDisposal_location_data()
            elif chart_type == "disposal_category":
                return self.get_assetDisposal_category_data()
            elif chart_type == "disposal_department":
                return self.get_assetDisposal_department_data()
            elif chart_type == "disposal_asset_status":
                return self.get_assetDisposal_assetStatus_data()
            elif chart_type == "consolidated_category":
                return self.get_consolidated_assetDisposal_category_data()
            elif chart_type == "consolidated_location":
                return self.get_consolidated_assetDisposal_location_data()
            elif chart_type == "consolidated_department":
                return self.get_consolidated_assetDisposal_department_data()
            else:
                raise ValueError(f"Unknown chart type for Asset Disposal: {chart_type}")

        #End Asset disposal charts

        #Audit Breakdown charts start
        elif chart == DashboardChartTypes.AUDIT:
            if chart_type == "breakdown_audit_status":
                return self.get_auditBreakdown_auditStatus_data()
            elif chart_type == "breakdown_audit_request":
                return self.get_auditBreakdown_auditRequest_data()
            else:
                raise ValueError(f"Unknown chart type for Audit Breakdown: {chart_type}")
        #Audit Breakdown charts End

        #Activity Charts start
        elif chart == DashboardChartTypes.ACTIVITY:
            if chart_type == "status_activity_type":
                return self.get_activityStatus_activityType_data()
            elif chart_type == "status_user_group":
                return self.get_activityStatus_userGroup_data()
            elif chart_type == "sla":
                return self.get_activity_sla_data()
            else:
                raise ValueError(f"Unknown chart type for Activity: {chart_type}")
        #Activity Charts End

        #Total cost breakdown charts start
        elif chart == DashboardChartTypes.TOTAL_COST_BREAKDOWN:
            if chart_type == "activity_type":
                return self.get_totalCost_activityType_data()
            elif chart_type == "user_group":
                return self.get_totalCost_userGroup_data()
            else:
                raise ValueError(f"Unknown chart type for Total Cost: {chart_type}")
        #Total cost breakdown charts End
        else:
            raise ValueError(f"Unknown chart: {chart}")
        
    
    def get_asset_status_data(self, **kwargs):
        """
        Get asset status distribution data.
        
        Args:
            filters: Optional filters to apply.
            
        Returns:
            list: Asset status data.
        """
        # Start with base query
        status_counts = Asset.objects.filter().values(
            'asset_status__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Format data for chart
        chart_data = []
        for idx, item in enumerate(status_counts):
            status_name = item['asset_status__name']
            
            if not status_name:
                formatted_status = 'Unassigned'
            else:
                formatted_status = status_name
            
            # Get rainbow color for status or default 
            color = rainbow_colors[idx % len(rainbow_colors)]
            
            chart_data.append({
                'label': formatted_status,
                'value': item['count'],
                'color': color
            })
        
        return chart_data
    
    def get_asset_condition_data(self, **kwargs):
        """
        Get asset condition distribution data.
        
        Args:
            filters: Optional filters to apply.
            
        Returns:
            list: Asset condition data.
        """
        # Start with base query
        condition_counts = Asset.objects.filter().values(
            'asset_condition__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Format data for chart
        chart_data = []
        for idx, item in enumerate(condition_counts):
            condition_name = item['asset_condition__name'] or 'Unknown'

            if not condition_name:
                formatted_condition = 'Unknown'
            else:
                formatted_condition = condition_name
            
            color = rainbow_colors[idx % len(rainbow_colors)]
            
            chart_data.append({
                'label': formatted_condition,
                'value': item['count'],
                'color': color
            })
        
        return chart_data
    
    def get_asset_location_data(self, **kwargs):
        """
        Get asset location distribution data.
        
        Args:
            filters: Optional filters to apply.
            limit: Maximum number of locations to return.
            
        Returns:
            dict: Asset location data.
        """
        
        # Start with base query - single query with aggregations
        query = Asset.objects.filter()
        
        # Get all metrics in a single aggregated query
        metrics = query.aggregate(
            total_assets=Count('id'),
            total_locations=Count('location_id', distinct=True)
        )
        
        # Get asset counts by location - limit to top 10
        location_counts = query.values(
            'location__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Calculate included/excluded assets
        total_included = sum(item['count'] for item in location_counts)
        total_excluded = metrics['total_assets'] - total_included
        
        # Format data for chart
        chart_data = []
        for item in (location_counts):
            location_name = item['location__name'] or 'Unassigned'
            
            chart_data.append({
                'label': location_name,
                'value': item['count']
            })
        
        return {
            'data': chart_data,
            'totalLocations': metrics['total_locations'],
            'totalAssetsIncluded': total_included,
            'totalAssetsExcluded': total_excluded
        }
    
    def get_asset_category_data(self, **kwargs):
        """
        Get asset category distribution data.
        
        Args:
            filters: Optional filters to apply.
            
        Returns:
            dict: Asset category data.
        """
        
        # Start with base query
        query = Asset.objects.filter()
        
        #  Get all metrics in a single aggregated query
        metrics = query.aggregate(
            total_assets=Count('id'),
            total_categories=Count('asset_category_id', distinct=True)
        )
       
        # Get asset counts by category
        category_counts = query.values(
            'asset_category__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Calculate total categories and included/excluded assets
        total_included = sum(item['count'] for item in category_counts)
        total_excluded = metrics['total_assets'] - total_included
        
        # Format data for chart
        chart_data = []
        for item in category_counts:
            category_name = item['asset_category__name'] or 'Uncategorized'
            
            chart_data.append({
                'label': category_name,
                'value': item['count']
            })
        
        return {
            'data': chart_data,
            'totalCategories': metrics['total_categories'],
            'totalAssetsIncluded': total_included,
            'totalAssetsExcluded': total_excluded
        }
    
    def get_asset_department_data(self, **kwargs):
        """
        Get asset department distribution data.
        
        Args:
            filters: Optional filters to apply.
            
        Returns:
            list: Asset department data.
        """
        # Start with base query
        query = Asset.objects.filter()
        
        # Get asset counts by department
        department_counts = query.values(
            'department__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Format data for chart
        chart_data = []
        for index, item in enumerate(department_counts):
            department_name = item['department__name'] or 'Unassigned'
            
            color = rainbow_colors[index % len(rainbow_colors)]

            chart_data.append({
                'label': department_name,
                'value': item['count'],
                'color': color
            })
        
        return chart_data
    

    def get_asset_status_breakdown_data(self, **kwargs):
        """
        Get asset status breakdown distribution data.
        
        Args:
            filters: Optional filters to apply.
            
        Returns:
            list: Asset status breakdown data.
        """
        # Start with base query
        status_counts = Asset.objects.filter().values(
            'asset_status__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Format data for chart
        chart_data = []
        for index, item in enumerate(status_counts):
            status_name = item['asset_status__name'] or 'Unassigned'
            
            if not status_name:
                formatted_status = 'Unassigned'
            else:
                formatted_status = status_name

            color = rainbow_colors[index % len(rainbow_colors)]
            
            chart_data.append({
                'label': formatted_status,
                'value': item['count'],
                'color': color
            })
        
        return chart_data


    def get_assetTransfer_sourceLocation_data(self, **kwargs):
        
        # Get asset counts by location        
        location_counts = AssetTransferRequestDetail.objects.filter(
                transfer_request__status=TransferStatus.COMPLETED
            ).values(
                'from_location__name', 
                'from_location_id'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                count=Count('id')
            ).order_by('-count')[:20]

        # Format data for chart
        chart_data = []
    
        for index, item in enumerate(location_counts):
            #location_id = item['from_location_id']
            location_name = item['from_location__name']
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': location_name,
                'value': item['count'],
                'color': color
            })
        
        return chart_data


    def get_assetTransfer_sourceCategory_data(self, **kwargs):
 
        # Get asset counts by location        
        category_counts = AssetTransferRequestDetail.objects.filter(transfer_request__status=TransferStatus.COMPLETED
            ).values(
                'asset__asset_category__name', 
                'asset__asset_category_id'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                count=Count('id')
            ).order_by('-count')[:20]

        # Format data for chart
        chart_data = []

        for item in category_counts:
            #category_id = item['asset__asset_category_id']
            category_name = item['asset__asset_category__name']

            chart_data.append({
                'label': category_name,
                'value': item['count']
            })
        
        return chart_data


    def get_assetTransfer_sourceDepartment_data(self, **kwargs):

        
        # Get asset counts by location        
        department_counts = AssetTransferRequestDetail.objects.filter(transfer_request__status=TransferStatus.COMPLETED
            ).values(
                'current_department__name', 
                'current_department_id'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                count=Count('id')
            ).order_by('-count')[:20]

        # Format data for chart
        chart_data = []
    
        for index, item in enumerate(department_counts):
            #location_id = item['from_location_id']
            department_name = item['current_department__name']
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': department_name,
                'value': item['count'],
                'color': color
            })
        
        return chart_data
        

    def get_assetTransfer_transferCost_sourceCategory_data(self, **kwargs):

        
        # Get asset counts by location        
        category_counts = AssetTransferRequestDetail.objects.filter(
                transfer_request__status=TransferStatus.COMPLETED
            ).values(
                'asset__asset_category__name', 
                'asset__asset_category_id'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                total_transfer_cost=Sum('transfer_request__transfer_cost')
            ).order_by('-total_transfer_cost')[:20]
        

        # Format data for chart
        chart_data = []

        for index, item in enumerate(category_counts):
            category_name = item['asset__asset_category__name']
            total_transfer_cost = int(item['total_transfer_cost']) if item['total_transfer_cost'] is not None else 0
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': category_name,
                'value': total_transfer_cost,
                'color': color
            })
        
        return chart_data


    def get_assetTransfer_transferCost_sourceDepartment_data(self, **kwargs):
   
        # Get asset counts by location        
        department_counts = (
            AssetTransferRequestDetail.objects
            .filter(transfer_request__status=TransferStatus.COMPLETED)
            .values(
                'current_department__name', 
                'current_department_id'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                total_transfer_cost=Sum('transfer_request__transfer_cost')
            ).order_by('-total_transfer_cost')[:20]
        )


        # Format data for chart
        chart_data = []
    
        for index, item in enumerate(department_counts):
            #location_id = item['from_location_id']
            department_name = item['current_department__name']
            total_transfer_cost = int(item['total_transfer_cost']) if item['total_transfer_cost'] is not None else 0
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': department_name,
                'value': total_transfer_cost,
                'color': color
            })
        
        return chart_data
        
    
    def get_workflowUserrole_data(self, **kwargs):

        # Start with base query
        query = ApprovalTask.objects.filter(
           status=ApprovalStatus.PENDING
        )
        
        # Get asset counts by workflow user role        
        user_role_counts = (
            query.annotate(
                assigned_to_role_uuid=Cast("assigned_to_role", output_field=UUIDField())
            )
            .values('assigned_to_role_uuid')
            .annotate(total=Count('id')).order_by('-total')[:20]
        )

        # Format data for chart
        chart_data = []

        # Collect all unique role IDs
        role_ids = set(item["assigned_to_role_uuid"] for item in user_role_counts if item["assigned_to_role_uuid"] is not None)
        # Fetch all role names in a single query
        role_names = dict(Role.objects.filter(id__in=role_ids).values_list("id", "name"))
        for index, item in enumerate(user_role_counts):
            role_id = item["assigned_to_role_uuid"]
            role_name = role_names.get(role_id)

            approval_mode = role_name if role_name else "Unassigned Role"
            total = item['total']
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': approval_mode,
                'value': total,
                'color': color
            })
        
        return chart_data
    

    def get_workflowRequestType_data(self, **kwargs):
        
        # Get asset counts by workflow user role
        request_type_counts = (
            WorkflowTemplate.objects
            .annotate(
                total=Count(
                    "transactions__approval_tasks",
                    filter=Q(transactions__approval_tasks__status="pending")
                )
            )
            .values("entity_type", "total").order_by('-total')[:20]
        )


        # Format data for chart
        chart_data = []
    
        for index, item in enumerate(request_type_counts):
            approval_mode = item["entity_type"] if item["entity_type"] else "Unassigned Entity"
            total = item['total']
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': approval_mode,
                'value': total,
                'color': color
            })
        
        return chart_data
    

    def get_pendingWorkflow_approvedworkflow_data(self, **kwargs):
        
        # Pending = open approval tasks; approved = fully approved workflow
        # transactions (final approval moves them to COMPLETED). Grouped by
        # entity_type so templates sharing a type produce a single bar.
        request_type_counts = (
            WorkflowTemplate.objects
            .values("entity_type")
            .annotate(
                total_pending=Count(
                    "transactions__approval_tasks",
                    filter=Q(transactions__approval_tasks__status=ApprovalStatus.PENDING),
                    distinct=True
                ),
                total_approved=Count(
                    "transactions",
                    filter=Q(transactions__status__in=[WorkflowStatus.APPROVED, WorkflowStatus.COMPLETED]),
                    distinct=True
                ),
            )
            .annotate(total=F("total_pending") + F("total_approved"))
            .filter(total__gt=0)
            .order_by('-total')[:20]
        )

        # Format data for chart
        chart_data = []
    
        for item in request_type_counts:
            approval_mode = item["entity_type"] if item["entity_type"] else "Unassigned Entity"
            total_pending = item['total_pending'] 
            total_approved = item['total_approved']

            chart_data.append({
                'label': approval_mode,
                'total_pending': total_pending,
                'total_approved': total_approved
            })
        
        return chart_data


    def get_assetTransfer_destinationLocation_data(self, **kwargs):

        # Start with base query
        location_counts = AssetTransferRequest.objects.filter(
            status=TransferStatus.COMPLETED
        ).values(
            'to_location__name', 
            'to_location_id'  #if required per asset as well then add asset_asset__asset_name
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:20]

        # Format data for chart
        chart_data = []
    
        for index, item in enumerate(location_counts):
            #location_id = item['from_location_id']
            location_name = item['to_location__name']
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': location_name,
                'value': item['count'],
                'color': color
            })
        
        return chart_data
        

    def get_assetTransfer_destinationDepartment_data(self, **kwargs):

        # Start with base query
        department_counts = AssetTransferRequest.objects.filter(
            status=TransferStatus.COMPLETED
        ).values(
            'target_department__name', 
            'target_department_id'  #if required per asset as well then add asset_asset__asset_name
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:20]

        # Format data for chart
        chart_data = []
    
        for index, item in enumerate(department_counts):
            #department_id = item['target_department_id']
            department_name = item['target_department__name']
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': department_name,
                'value': item['count'],
                'color': color
            })
        
        return chart_data
        

    def get_assetTransfer_assetStatus_data(self, **kwargs):

        # Get asset counts by location        
        asset_status_counts = AssetTransferRequestDetail.objects.filter(transfer_request__status=TransferStatus.COMPLETED
            ).values(
                'asset__asset_status_id', 
                'asset__asset_status__name'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                count=Count('id')
            ).order_by('-count')[:20]

        # Format data for chart
        chart_data = []    
        for index, item in enumerate(asset_status_counts):
            #asset_status_id = item['asset__asset_status_id']
            asset_status = item['asset__asset_status__name']

            # Get color for status or use default
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': asset_status,
                'value': item['count'],
                'color': color
            })
        
        return chart_data
        
    
    def get_assetTransfer_assetTransferStatus_data(self, **kwargs):

        # Start with base query
        asset_Transferstatus_counts = AssetTransferRequest.objects.values(
            'status'  #if required per asset as well then add asset_asset__asset_name
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:20]
        
        # Format data for chart
        chart_data = []
    
        for index, item in enumerate(asset_Transferstatus_counts):
            asset_transfer_status = item['status']

            # Get color for status or use default
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': asset_transfer_status,
                'value': item['count'],
                'color': color
            })
        
        return chart_data
        
    
    def get_assetDisposal_location_data(self, **kwargs):

        # Get Asset Location counts by location        
        location_counts = (
            AssetDisposalRequestDetail.objects
            .filter(asset_disposal_request__status=DisposalStatus.COMPLETED)
            .values(
                'asset__location__name', 'asset__location_id'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                count=Count('id')
            ).order_by('-count')[:20]
        )

        # Format data for chart
        chart_data = []
    
        for index, item in enumerate(location_counts):
            #location_id = item['from_location_id']
            location_name = item['asset__location__name']
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': location_name,
                'value': item['count'],
                'color': color
            })
        
        return chart_data


    def get_assetDisposal_category_data(self, **kwargs):

        # Get Asset Disposal counts by Category        
        category_counts = (
            AssetDisposalRequestDetail.objects
            .filter(asset_disposal_request__status=DisposalStatus.COMPLETED)
            .values(
                'asset__asset_category__name', 'asset__asset_category_id'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                count=Count('id')
            ).order_by('-count')[:20]
        )

        # Format data for chart
        chart_data = []

        for item in category_counts:
            #category_id = item['asset__asset_category_id']
            category_name = item['asset__asset_category__name']

            chart_data.append({
                'label': category_name,
                'value': item['count']
            })
        
        return chart_data

    
    def get_assetDisposal_department_data(self, **kwargs):

        # Get Asset Disposal counts by Department        
        department_counts = (
            AssetDisposalRequestDetail.objects
            .filter(asset_disposal_request__status=DisposalStatus.COMPLETED)
            .values(
                'asset__department_id', 'asset__department__name'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                count=Count('id')
            ).order_by('-count')[:20]
        )

        # Format data for chart
        chart_data = []

        for index, item in enumerate(department_counts):
            #department_id = item['asset__department_id']
            department_name = item['asset__department__name']
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': department_name,
                'value': item['count'],
                'color': color
            })
        
        return chart_data


    def get_assetDisposal_assetStatus_data(self, **kwargs):

        # Get Asset Disposal counts by Asset Status        
        asset_status_counts = (
            AssetDisposalRequestDetail.objects
            .filter(asset_disposal_request__status=DisposalStatus.COMPLETED)
            .values(
                'asset__asset_status_id', 'asset__asset_status__name'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                count=Count('id')
            ).order_by('-count')[:10]
        )

        # Format data for chart
        chart_data = []

        for index, item in enumerate(asset_status_counts):
            #status_id = item['asset__asset_status_id']
            status = item['asset__asset_status__name']

            # Get color for status or use default
            color = rainbow_colors[index % len(rainbow_colors)]

            chart_data.append({
                'label': status,
                'value': item['count'],
                'color': color
            })
        
        return chart_data

    
    def get_consolidated_assetDisposal_category_data(self, **kwargs):
        
        # Get consolidated price difference of asse by Category
        consolidated_price_difference = (
            AssetDisposalRequestDetail.objects
            .filter(asset_disposal_request__status="completed")
            .values(
                'asset__asset_category__id','asset__asset_category__name', 'asset__asset_name'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                total_assets=Count("asset_id"),
                total_sold_value=Sum("sold_value"),
                total_depreciation_value=Sum("calculated_depreciation_value")
            ).order_by('-asset__asset_category__id')[:20]
        )

        # Format data for chart
        chart_data = []

        for index, item in enumerate(consolidated_price_difference):
            #status_id = item['asset__asset_status_id']
            category_name = item['asset__asset_category__name']
            total_sold_value = float(item['total_sold_value']) if item['total_sold_value'] is not None else 0 
            total_depreciation_value = float(item['total_depreciation_value']) if item['total_depreciation_value'] is not None else 0 
            total_price_difference = total_sold_value - total_depreciation_value
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': category_name,
                #'total_assets': item['total_assets'],
                #'total_sold_value': total_sold_value,
                #'total_depreciation_value': total_depreciation_value,
                'value': total_price_difference,
                'color': color
            })
        
        return chart_data

    
    def get_consolidated_assetDisposal_location_data(self, **kwargs):
        
        # Get consolidated price difference of asse by Category
        consolidated_price_difference = (
            AssetDisposalRequestDetail.objects
            .filter(asset_disposal_request__status="completed")
            .values(
                'asset__location__id','asset__location__name', 'asset__asset_name'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                total_assets=Count("asset_id"),
                total_sold_value=Sum("sold_value"),
                total_depreciation_value=Sum("calculated_depreciation_value")
            ).order_by('-asset__location__id')[:20]
        )

        # Format data for chart
        chart_data = []

        for index, item in enumerate(consolidated_price_difference):
            #status_id = item['asset__asset_status_id']
            category_name = item['asset__location__name']
            total_sold_value = float(item['total_sold_value']) if item['total_sold_value'] is not None else 0 
            total_depreciation_value = float(item['total_depreciation_value']) if item['total_depreciation_value'] is not None else 0 
            total_price_difference = total_sold_value - total_depreciation_value
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': category_name,
                #'total_assets': item['total_assets'],
                #'total_sold_value': total_sold_value,
                #'total_depreciation_value': total_depreciation_value,
                'value': total_price_difference,
                'color': color
            })
        
        return chart_data


    def get_consolidated_assetDisposal_department_data(self, **kwargs):

        # Get consolidated price difference of asse by Category
        consolidated_price_difference = (
            AssetDisposalRequestDetail.objects
            .filter(asset_disposal_request__status="completed")
            .values(
                'asset__department_id','asset__department__name', 'asset__asset_name'  #if required per asset as well then add asset_asset__asset_name
            ).annotate(
                total_assets=Count("asset_id"),
                total_sold_value=Sum("sold_value"),
                total_depreciation_value=Sum("calculated_depreciation_value")
            ).order_by('-asset__department_id')[:20]
        )

        # Format data for chart
        chart_data = []

        for index, item in enumerate(consolidated_price_difference):
            #status_id = item['asset__department_id']
            department_name = item['asset__department__name']
            total_sold_value = float(item['total_sold_value']) if item['total_sold_value'] is not None else 0 
            total_depreciation_value = float(item['total_depreciation_value']) if item['total_depreciation_value'] is not None else 0 
            total_price_difference = total_sold_value - total_depreciation_value
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': department_name,
                #'total_assets': item['total_assets'],
                #'total_sold_value': total_sold_value,
                #'total_depreciation_value': total_depreciation_value,
                'value': total_price_difference,
                'color': color
            })
        
        return chart_data


    def get_auditBreakdown_auditStatus_data(self, **kwargs):

        from apps.audits.models import AuditAssetStatus
        # Start with base query
        query = AuditAsset.objects.filter()        
        
        # Get Audit breakdown by Asset wise Audit status
        audit_status_counts = query.values(
            'asset__asset_name'  #if required per asset as well then add asset_asset__asset_name
        ).annotate(
            present_count=Sum(
                Case(
                    When(status=AuditAssetStatus.PRESENT, then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            not_present_count=Sum(
                Case(
                    When(status=AuditAssetStatus.NOT_PRESENT, then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            invalid_count=Sum(
                Case(
                    When(status=AuditAssetStatus.INVALID, then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            extra_asset_count=Sum(
                Case(
                    When(status=AuditAssetStatus.EXTRA, then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            no_action_count=Sum(
                Case(
                    When(status=AuditAssetStatus.NO_ACTION, then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
        ).order_by("asset__asset_name")[:20]


        # Format data for chart
        chart_data = []

        for item in audit_status_counts:
            asset_name = item['asset__asset_name']

            chart_data.append({
                'label': asset_name,
                'present_count': item['present_count'],
                'not_present_count': item['not_present_count'],
                'invalid': item['invalid_count'],
                'extra': item['extra_asset_count'],
                'no_action': item['no_action_count']
            })
        
        return chart_data

    
    def get_auditBreakdown_auditRequest_data(self, **kwargs):

        # Start with base query
        query = AuditRequest.objects.all()
        
        # Get Audit counts by Audit status
        audit_counts = query.values(
            'status'  #if required per asset as well then add asset_asset__asset_name
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10]

        # Format data for chart
        chart_data = []

        for idx, item in enumerate(audit_counts):
            #status_id = item['asset__asset_status_id']
            status = item['status']

            # Get color for status or use default
            color = rainbow_colors[idx % len(rainbow_colors)]
            
            chart_data.append({
                'label': status,
                'value': item['count'],
                'color': color
            })
        
        return chart_data

    
    def get_activityStatus_activityType_data(self, **kwargs):

        # Start with base query
        query = Activity.objects.all()

        # Get Audit breakdown by Asset wise Audit status
        activity_counts = query.values(
            'activity_type__name'  #if required per asset as well then add asset_asset__asset_name
        ).annotate(
            pending_count=Sum(
                Case(
                    When(status="PENDING", then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            in_progress_count=Sum(
                Case(
                    When(status="IN_PROGRESS", then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            paused_count=Sum(
                Case(
                    When(status="PAUSED", then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            completed_count=Sum(
                Case(
                    When(status="COMPLETED", then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            cancelled_count=Sum(
                Case(
                    When(status="CANCELLED", then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
        ).order_by("activity_type__name")[:20]


        # Format data for chart
        chart_data = []

        for item in activity_counts:
            #status_id = item['asset__asset_status_id']
            activity_type__name = item['activity_type__name']
 
            chart_data.append({
                'label': activity_type__name,
                'pending_count': item['pending_count'],
                'in_progress_count': item['in_progress_count'],
                'paused_count': item['paused_count'],
                'completed_count': item['completed_count'],
                'cancelled_count': item['cancelled_count']
            })
        
        return chart_data


    def get_activityStatus_userGroup_data(self, **kwargs):

        # Start with base query
        query = Activity.objects.all()

        # Get Audit breakdown by Asset wise Audit status
        activity_counts = query.values(
            'user_group__name'  #if required per asset as well then add asset_asset__asset_name
        ).annotate(
            pending_count=Sum(
                Case(
                    When(status="PENDING", then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            in_progress_count=Sum(
                Case(
                    When(status="IN_PROGRESS", then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            paused_count=Sum(
                Case(
                    When(status="PAUSED", then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            completed_count=Sum(
                Case(
                    When(status="COMPLETED", then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            cancelled_count=Sum(
                Case(
                    When(status="CANCELLED", then=1),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
        ).order_by("user_group__name")[:20]


        # Format data for chart
        chart_data = []

        for item in activity_counts:
            #status_id = item['asset__asset_status_id']
            activity_type__name = item['user_group__name']
 
            chart_data.append({
                'label': activity_type__name,
                'pending_count': item['pending_count'],
                'in_progress_count': item['in_progress_count'],
                'paused_count': item['paused_count'],
                'completed_count': item['completed_count'],
                'cancelled_count': item['cancelled_count']
            })
        
        return chart_data
    

    def get_totalCost_activityType_data(self, **kwargs):

        # Start with base query
        query = ActivityCost.objects.all()

        # Get Audit breakdown by Asset wise Audit status
        total_cost = query.values(
            'activity__activity_type__name'  #if required per asset as well then add asset_asset__asset_name
        ).annotate(total_cost=Sum("value")
        ).order_by("activity__activity_type__name")
        

        # Format data for chart
        chart_data = []

        for index, item in enumerate(total_cost):
            #status_id = item['asset__asset_status_id']
            activity_type__name = item['activity__activity_type__name']
            total_cost = int(item['total_cost']) if item['total_cost'] is not None else 0
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]

            chart_data.append({
                'label': activity_type__name,
                'value': total_cost,
                'color': color
            })
        
        return chart_data


    def get_totalCost_userGroup_data(self, **kwargs):

        # Start with base query

        # Get Audit breakdown by Asset wise Audit status
        activity_counts = (
            ActivityCost.objects
            .filter(activity__user_group__isnull=False)
            .values('activity__user_group__name')
            .annotate(total_cost=Sum('value'))
            .order_by('activity__user_group__name')[:20]
        )
    
        # Format data for chart
        chart_data = []

        for index, item in enumerate(activity_counts):
            #status_id = item['asset__asset_status_id']
            activity_type__name = item['activity__user_group__name']
            total_cost = int(item['total_cost']) if item['total_cost'] is not None else 0
            
            color = rainbow_colors_20[index % len(rainbow_colors_20)]
 
            chart_data.append({
                'label': activity_type__name,  
                'value': total_cost,
                'color': color
            })
        
        return chart_data
    
    def get_activity_sla_data(self, **kwargs):
        """
        Get activity SLA metrics data.
        
        Args:
            filters: Optional filters to apply.
            
        Returns:
            dict: Activity SLA data.
        """
        
        # Get activity breakdown by SLA information
        activity_breakdown = Activity.objects.aggregate(
            ontime_count=Count(
                Case(
                    When(due_date__gt=F('completion_date'), then=1),
                    output_field=IntegerField()
                )
            ),
            slabreached_count=Count(
                Case(
                    When(due_date__lt=F('completion_date'), then=1),
                    output_field=IntegerField()
                )
            )
        )
            
        chart_data = [
            {'label': 'On Time', 'value': activity_breakdown['ontime_count'] or 0},
            {'label': 'SLA Breached', 'value': activity_breakdown['slabreached_count'] or 0}
        ]
        
        return chart_data
