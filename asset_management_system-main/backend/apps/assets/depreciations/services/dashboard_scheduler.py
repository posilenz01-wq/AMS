"""Dashboard scheduler service.

Provides functions to create daily depreciation dashboard snapshots per company.
"""
from decimal import Decimal
import logging
from typing import Dict, Any, List
from django.utils import timezone

from apps.assets.depreciations.services.report_service import DepreciationReportService
from apps.assets.depreciations.models import DepreciationDashboardAnalytics

logger = logging.getLogger(__name__)

# This functionality is on hold. It may be re-visited in the future.
def create_daily_snapshot_for_company(
    company,
    time_period: Dict[str, Any] = None,
    filters: Dict[str, Any] = None,
    metrics: List[str] = None,
    user=None,
    ):
    """
    Create or update today's depreciation dashboard snapshot for a company.

    Rules:

    * Read ALL assets for this company.
    * Calculate:
        - total_assets
        - active_assets
        - depreciated_assets
        - total_nbv
        - total_accumulated_depreciation
        - monthly_depreciation_trend
        - depreciation_by_category
        - depreciation_by_location
        - nbv_distribution
    * Save a snapshot for TODAY with reported_datetime = now.

    """
    filters = filters or {}
    filters = {**filters}
    now_dt = timezone.now()

    # Helper to persist a dashboard-like structure into DepreciationDashboard
    def _persist_snapshot(dashboard_data: Dict[str, Any]):
        summary = dashboard_data.get("summary", {}) or {}

        payload = {
            "company": company,
            "reported_datetime": now_dt,
            "total_assets": int(summary.get("total_assets", 0)),
            "active_assets": int(summary.get("total_assets", 0)),  # adjust if you later store separate active count
            "depreciated_assets": int(summary.get("fullyDepreciatedAssets", 0)),
            "total_nbv": Decimal(str(summary.get("totalNetBookValue", Decimal("0.00")))),
            "total_accumulated_depreciation": Decimal(
                str(summary.get("totalAccumulatedDepreciation", Decimal("0.00")))
            ),
            "monthly_depreciation_trend": dashboard_data.get("monthlyExpenseTrend") or {},
            "depreciation_by_category": {
                item["label"]: item["value"] for item in (dashboard_data.get("byCategory") or [])
            },
            "depreciation_by_location": {
                item["label"]: item["value"] for item in (dashboard_data.get("byLocation") or [])
            },
            "nbv_distribution": dashboard_data.get("nbvPercentageDistribution") or {},
        }

        existing_today = DepreciationDashboardAnalytics.objects.filter(
            reported_datetime__date=now_dt.date(),
        ).first()

        if existing_today:
            for k, v in payload.items():
                setattr(existing_today, k, v)
            if user:
                existing_today.created_by = user
            existing_today.save()
            return existing_today

        return DepreciationDashboardAnalytics.objects.create(**payload, created_by=user)

    # 1) Always full compute
    dashboard = DepreciationReportService.pd_generate_depreciation_analytics_dashboard(
        time_period=time_period,
        filters={**filters},
        metrics=metrics,
    )

    dashboard_data = {
        "dashboardId": str(timezone.now().timestamp()),
        "dashboardName": "Depreciation Analytics Dashboard",
        "timePeriod": {
            "startDate": time_period["startDate"] if time_period else None,
            "endDate": time_period["endDate"] if time_period else None,
        },
        "generatedAt": timezone.now(),
        **dashboard,  # includes summary, monthlyExpenseTrend, byCategory, byLocation, nbvPercentageDistribution
    }
    
    return _persist_snapshot(dashboard_data)
