"""
Management command to initialize dashboard chart configurations.
"""
from django.core.management.base import BaseCommand
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.reporting.models import DashboardChartConfig

from apps.core.company_context import company_context
from apps.company.models import Company


class Command(BaseCommand):
    """
    Command to initialize dashboard chart configurations.
    """

    help = "Initialize dashboard chart configurations with default values"

    @transaction.atomic
    def handle(self, *args, **options):
        """
        Handle the command execution.

        Args:
            *args: Variable length argument list.
            **options: Arbitrary keyword arguments.
        """
        self.stdout.write("Initializing dashboard chart configurations...")

        # Define default chart configurations
        default_charts = [
            {
                "chart_type": "assetStatus",
                "display_name": "Asset Status Distribution",
                "description": "Distribution of assets by their current status",
                "required_permission": "admin",
                "default_visible": True,
                "chart_order": 1,
            },
            {
                "chart_type": "assetCondition",
                "display_name": "Asset Condition Distribution",
                "description": "Distribution of assets by their condition",
                "required_permission": "admin",
                "default_visible": True,
                "chart_order": 2,
            },
            {
                "chart_type": "assetLocation",
                "display_name": "Asset Location Distribution",
                "description": "Distribution of assets by their location",
                "required_permission": "admin",
                "default_visible": True,
                "chart_order": 3,
            },
            {
                "chart_type": "assetCategory",
                "display_name": "Asset Category Distribution",
                "description": "Distribution of assets by their category",
                "required_permission": "admin",
                "default_visible": True,
                "chart_order": 4,
            },
            {
                "chart_type": "assetStatusTrend",
                "display_name": "Asset Status Trend",
                "description": "Historical trend of asset status distribution",
                "required_permission": "admin",
                "default_visible": True,
                "chart_order": 5,
            },
            {
                "chart_type": "activitySLA",
                "display_name": "Activity SLA Metrics",
                "description": "SLA compliance metrics for asset-related activities",
                "required_permission": "manager",
                "default_visible": True,
                "chart_order": 6,
            },
            {
                "chart_type": "disposalMetrics",
                "display_name": "Asset Disposal Metrics",
                "description": "Metrics related to asset disposals",
                "required_permission": "asset_manager",
                "default_visible": True,
                "chart_order": 7,
            },
            {
                "chart_type": "transferMetrics",
                "display_name": "Asset Transfer Metrics",
                "description": "Metrics related to asset transfers",
                "required_permission": "asset_manager",
                "default_visible": True,
                "chart_order": 8,
            },
            {
                "chart_type": "dashboardSummary",
                "display_name": "Dashboard Summary Metrics",
                "description": "Combined summary metrics for assets, transfers, disposals, and audits",
                "required_permission": "admin",
                "default_visible": True,
                "chart_order": 9,
            },
        ]


        for company in Company.objects.all():
            try:

                with company_context(company.id):

                    # Create or update chart configurations
                    charts_created = 0
                    charts_updated = 0

                    for chart_data in default_charts:
                        chart, created = DashboardChartConfig.objects.update_or_create(
                            chart_type=chart_data["chart_type"],
                            defaults={
                                "display_name": chart_data["display_name"],
                                "description": chart_data["description"],
                                "required_permission": chart_data["required_permission"],
                                "default_visible": chart_data["default_visible"],
                                "chart_order": chart_data["chart_order"],
                            },
                        )

                        if created:
                            charts_created += 1
                        else:
                            charts_updated += 1

                    self.stdout.write(
                        self.style.SUCCESS(
                            f"Successfully initialized dashboard charts: {charts_created} created, {charts_updated} updated"
                        )
                    )

            except Exception as e:
                self.stderr.write(
                    self.style.ERROR(
                        f"Error initializing charts for company {company.name}: {str(e)}"
                    )
                )
