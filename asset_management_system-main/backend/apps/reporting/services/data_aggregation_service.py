# =============================================================================
# DEPRECATED
# This file contains old per-report-type data aggregation service that has been superseded by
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
# Service for data aggregation.
# """
#
# import logging
# from typing import Dict, List, Any, Optional, Tuple
# from datetime import datetime, date, timedelta
# from django.db import connection
# from django.utils import timezone
# from django.db.models import Count, Sum, Avg, F, Q
# from apps.assets.transfers.models import AssetTransferRequest, AssetTransferHistory, TransferStatus
# from apps.core.company_context import get_current_company_id
#
# logger = logging.getLogger(__name__)
#
#
# class DataAggregationService:
#     """
#     Service for aggregating data for reports.
#     """
#
#     @staticmethod
#     def calculate_kpis(
#         start_date: date,
#         end_date: date,
#         location_id: Optional[str] = None,
#         department_id: Optional[str] = None,
#     ) -> Dict[str, Any]:
#         """
#         Calculate KPIs for asset transfers.
#
#         Args:
#             start_date: The start date for the KPIs.
#             end_date: The end date for the KPIs.
#             location_id: Optional location ID to filter by.
#             department_id: Optional department ID to filter by.
#
#         Returns:
#             Dict[str, Any]: The calculated KPIs.
#         """
#         # Base queryset for transfer requests
#         transfer_requests = AssetTransferRequest.objects.filter(
#             created_at__gte=start_date,
#             created_at__lte=end_date,
#         )
#
#         # Filter by company ID from the current context
#         company_id = get_current_company_id()
#         if company_id:
#             transfer_requests = transfer_requests.filter(asset__company_id=company_id)
#
#         # Log the company ID being used
#         logger.info(f"Calculating KPIs with company_id: {company_id}")
#
#         # Apply filters if provided
#         if location_id:
#             transfer_requests = transfer_requests.filter(from_location_id=location_id)
#         if department_id:
#             transfer_requests = transfer_requests.filter(current_department_id=department_id)
#
#         # Calculate KPIs
#         total_requests = transfer_requests.count()
#         completed_requests = transfer_requests.filter(status=TransferStatus.COMPLETED).count()
#         pending_requests = transfer_requests.filter(status=TransferStatus.PENDING).count()
#         rejected_requests = transfer_requests.filter(status=TransferStatus.REJECTED).count()
#
#         # Calculate completion rate
#         completion_rate = 0
#         if total_requests > 0:
#             completion_rate = (completed_requests / total_requests) * 100
#
#         # Calculate average time to complete
#         avg_time_to_complete = None
#         completed_with_dates = transfer_requests.filter(
#             status=TransferStatus.COMPLETED,
#             completed_at__isnull=False,
#         )
#         if completed_with_dates.exists():
#             # Calculate the average time to complete in days
#             total_days = 0
#             count = 0
#             for request in completed_with_dates:
#                 if request.completed_at and request.created_at:
#                     days = (request.completed_at - request.created_at).days
#                     total_days += days
#                     count += 1
#             if count > 0:
#                 avg_time_to_complete = total_days / count
#
#         # Calculate total transfer cost
#         total_cost = transfer_requests.filter(
#             transfer_cost__isnull=False,
#         ).aggregate(total=Sum('transfer_cost'))['total'] or 0
#
#         # Base queryset for transfer history
#         transfer_history = AssetTransferHistory.objects.filter(
#             transfer_date__gte=start_date,
#             transfer_date__lte=end_date,
#         )
#
#         # Filter by company ID from the current context
#         if company_id:
#             transfer_history = transfer_history.filter(asset__company_id=company_id)
#
#         # Apply filters if provided
#         if location_id:
#             transfer_history = transfer_history.filter(from_location_id=location_id)
#         if department_id:
#             transfer_history = transfer_history.filter(department_id=department_id)
#
#         # Calculate total assets transferred
#         total_assets_transferred = transfer_history.count()
#
#         return {
#             "total_requests": total_requests,
#             "completed_requests": completed_requests,
#             "pending_requests": pending_requests,
#             "rejected_requests": rejected_requests,
#             "completion_rate": completion_rate,
#             "avg_time_to_complete": avg_time_to_complete,
#             "total_cost": total_cost,
#             "total_assets_transferred": total_assets_transferred,
#         }
#
#     @staticmethod
#     def get_trend_data(
#         start_date: date,
#         end_date: date,
#         time_period: str = "month",
#         location_id: Optional[str] = None,
#         department_id: Optional[str] = None,
#     ) -> List[Dict[str, Any]]:
#         """
#         Get trend data for asset transfers.
#
#         Args:
#             start_date: The start date for the trend data.
#             end_date: The end date for the trend data.
#             time_period: The time period to group by (day, week, month, year).
#             location_id: Optional location ID to filter by.
#             department_id: Optional department ID to filter by.
#
#         Returns:
#             List[Dict[str, Any]]: The trend data.
#         """
#         # Validate time period
#         valid_time_periods = ["day", "week", "month", "year"]
#         if time_period not in valid_time_periods:
#             raise ValueError(f"Invalid time period: {time_period}. Must be one of {valid_time_periods}")
#
#         # Generate date ranges based on the time period
#         date_ranges = DataAggregationService._generate_date_ranges(start_date, end_date, time_period)
#
#         # Initialize result data
#         trend_data = []
#
#         # Calculate data for each date range
#         for period_start, period_end, period_label in date_ranges:
#             # Calculate KPIs for the period
#             kpis = DataAggregationService.calculate_kpis(
#                 period_start,
#                 period_end,
#                 location_id,
#                 department_id,
#             )
#
#             # Add period label to the KPIs
#             kpis["period"] = period_label
#             kpis["start_date"] = period_start.isoformat()
#             kpis["end_date"] = period_end.isoformat()
#
#             trend_data.append(kpis)
#
#         return trend_data
#
#     @staticmethod
#     def _generate_date_ranges(
#         start_date: date,
#         end_date: date,
#         time_period: str,
#     ) -> List[Tuple[date, date, str]]:
#         """
#         Generate date ranges for trend data.
#
#         Args:
#             start_date: The start date.
#             end_date: The end date.
#             time_period: The time period to group by (day, week, month, year).
#
#         Returns:
#             List[Tuple[date, date, str]]: A list of tuples containing the start date, end date, and label for each period.
#         """
#         date_ranges = []
#         current_date = start_date
#
#         if time_period == "day":
#             while current_date <= end_date:
#                 period_end = current_date
#                 label = current_date.strftime("%Y-%m-%d")
#                 date_ranges.append((current_date, period_end, label))
#                 current_date = current_date + timedelta(days=1)
#
#         elif time_period == "week":
#             # Start from the beginning of the week
#             current_date = start_date - timedelta(days=start_date.weekday())
#             while current_date <= end_date:
#                 period_end = min(current_date + timedelta(days=6), end_date)
#                 label = f"{current_date.strftime('%Y-%m-%d')} to {period_end.strftime('%Y-%m-%d')}"
#                 date_ranges.append((current_date, period_end, label))
#                 current_date = current_date + timedelta(days=7)
#
#         elif time_period == "month":
#             # Start from the beginning of the month
#             current_date = start_date.replace(day=1)
#             while current_date <= end_date:
#                 # Get the last day of the month
#                 if current_date.month == 12:
#                     period_end = current_date.replace(day=31)
#                 else:
#                     next_month = current_date.replace(month=current_date.month + 1)
#                     period_end = next_month.replace(day=1) - timedelta(days=1)
#
#                 period_end = min(period_end, end_date)
#                 label = current_date.strftime("%Y-%m")
#                 date_ranges.append((current_date, period_end, label))
#
#                 # Move to the next month
#                 if current_date.month == 12:
#                     current_date = current_date.replace(year=current_date.year + 1, month=1)
#                 else:
#                     current_date = current_date.replace(month=current_date.month + 1)
#
#         elif time_period == "year":
#             # Start from the beginning of the year
#             current_date = start_date.replace(month=1, day=1)
#             while current_date <= end_date:
#                 period_end = min(current_date.replace(month=12, day=31), end_date)
#                 label = current_date.strftime("%Y")
#                 date_ranges.append((current_date, period_end, label))
#                 current_date = current_date.replace(year=current_date.year + 1)
#
#         return date_ranges
