from datetime import date, timedelta, datetime
from decimal import Decimal
import time
import logging

from celery import shared_task, group
from django.utils import timezone
from django.db import DatabaseError
from django.db.utils import ProgrammingError

from apps.multi_tenancy import transaction

from .models import DepreciationDashboardAnalytics
from .services.report_service import DepreciationReportService
from apps.multi_tenancy.tenant_context import tenant_context
from apps.multi_tenancy.models import ClientOrganization
from apps.multi_tenancy.service import setup_tenant_database

logger = logging.getLogger(__name__)


# =====================================================
# PER-TENANT TASK (RUNS IN PARALLEL)
# =====================================================
@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def _generate_depreciation_dashboard_for_tenant(self, client_org_id, target_date):
    tenant_start = time.perf_counter()

    
    client_org = ClientOrganization.objects.get(id=client_org_id)

    setup_tenant_database(client_org)

    with tenant_context(client_org.id):
        time_period = {
            "startDate": target_date,
            "endDate": target_date,
        }

        metrics = [
            "monthly_expense",
            "quarterly_expense",
            "yearly_expense",
            "by_category",
            "by_department",
            "by_location",
            "approaching_full_depreciation",
            "nbv_percentage",
            "actual_vs_projected",
        ]

        def _sanitize(obj):
            if isinstance(obj, Decimal):
                return float(obj)
            if isinstance(obj, dict):
                return {k: _sanitize(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [_sanitize(v) for v in obj]
            if isinstance(obj, (date, datetime)):
                return obj.isoformat()
            return obj

        gen_start = time.perf_counter()
        dashboard = DepreciationReportService.pd_generate_depreciation_analytics_dashboard(
            time_period=time_period,
            filters=None,
            metrics=metrics,
        )
        gen_end = time.perf_counter()
        logger.info("---------- time taken to generate dashboard: %s", gen_end - gen_start)

        san_monthly = _sanitize(dashboard.get("monthlyExpenseTrend", {}))
        san_by_category = _sanitize(dashboard.get("byCategory", {}))
        san_by_location = _sanitize(dashboard.get("byLocation", {}))
        san_nbv = _sanitize(dashboard.get("nbvPercentageDistribution", {}))

        try:
            defaults = {
                "total_assets": dashboard.get("summary", {}).get("totalAssets", 0),
                "total_nbv": dashboard.get("summary", {}).get("totalNetBookValue", 0),
                "total_accumulated_depreciation": dashboard.get("summary", {}).get("totalAccumulatedDepreciation", 0),
                "depreciated_assets": dashboard.get("summary", {}).get("fullyDepreciatedAssets", 0),
                "monthly_depreciation_trend": san_monthly,
                "depreciation_by_category": san_by_category,
                "depreciation_by_location": san_by_location,
                "nbv_distribution": san_nbv,
            }

            # Try to fetch existing snapshot for this company/date if exists then update else create
            with transaction.atomic():

                obj = DepreciationDashboardAnalytics.objects.filter(
                    reported_datetime__date=target_date
                ).first()
                logger.info(f"Fetched existing DepreciationDashboardAnalytics: {obj}")

                # UPDATE
                if obj:
                    logger.info("Updating existing DepreciationDashboardAnalytics")

                    for field, value in defaults.items():
                        setattr(obj, field, value)

                    obj.save()

                # CREATE
                else:
                    logger.info("Creating new DepreciationDashboardAnalytics")
                    defaults["reported_datetime"] = timezone.now()
                    DepreciationDashboardAnalytics.objects.create(
                        **defaults
                    )
                    
        except (ProgrammingError, DatabaseError):
            logger.error(
                f"Database error for tenant {client_org.id} "
                "(missing migrations?)",
                exc_info=True,
            )
            raise

    tenant_end = time.perf_counter()

    logger.info(
        f"Tenant {client_org.id} completed in "
        f"{tenant_end - tenant_start:.2f}s "
        f"(generation {gen_end - gen_start:.2f}s)"
    )

    return {
        "tenant_id": str(client_org.id),
        "status": "success",
        "snapshot_date": str(target_date),
    }


# =====================================================
# PARENT TASK (DISPATCHES PARALLEL TENANT JOBS)
# =====================================================
@shared_task
def generate_depreciation_analytics_dashboard_daily():
    job_start = time.perf_counter()
    logger.info("generate_depreciation_analytics_dashboard_daily started")

    target_date = date.today()

    from apps.multi_tenancy.models import ClientOrganization

    tenant_ids = list(
        ClientOrganization.objects.filter(is_active=True)
        .values_list("id", flat=True)
    )

    tenant_jobs = group(
        _generate_depreciation_dashboard_for_tenant.s(
            tenant_id, target_date
        )
        for tenant_id in tenant_ids
    )

    async_result = tenant_jobs.apply_async()

    job_end = time.perf_counter()

    logger.info(
        f"Dispatched {len(tenant_ids)} tenants in parallel "
        f"(group_id={async_result.id}) "
        f"in {job_end - job_start:.2f}s"
    )

    return {
        "tenants_dispatched": len(tenant_ids),
        "group_id": async_result.id,
        "snapshot_date": str(target_date),
    }
