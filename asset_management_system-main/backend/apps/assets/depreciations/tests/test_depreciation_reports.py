"""
Tests for the depreciation reports.
"""

import uuid
from decimal import Decimal
from datetime import date, datetime, timedelta
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth import get_user_model

from apps.assets.models import Asset
from apps.assets.categories.models import AssetCategory
from apps.company.models import Department
from apps.master.models import Location
from apps.assets.depreciations.models import (
    DepreciationCalculation,
    NBVHistory,
    DepreciationParametersHistory
)
from apps.assets.depreciations.services.report_service import DepreciationReportService

User = get_user_model()


class DepreciationReportServiceTestCase(TestCase):
    """
    Test case for the DepreciationReportService.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a test user
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@example.com",
            password="testpassword"
        )

        # Create test categories
        self.category1 = AssetCategory.objects.create(
            name="Test Category 1",
            description="Test Category 1 Description"
        )
        self.category2 = AssetCategory.objects.create(
            name="Test Category 2",
            description="Test Category 2 Description"
        )

        # Create test departments
        self.department1 = Department.objects.create(
            name="Test Department 1",
            description="Test Department 1 Description"
        )
        self.department2 = Department.objects.create(
            name="Test Department 2",
            description="Test Department 2 Description"
        )

        # Create test locations
        self.location1 = Location.objects.create(
            name="Test Location 1",
            description="Test Location 1 Description"
        )
        self.location2 = Location.objects.create(
            name="Test Location 2",
            description="Test Location 2 Description"
        )

        # Create test assets
        self.asset1 = Asset.objects.create(
            asset_name="Test Asset 1",
            asset_code="TA001",
            asset_category=self.category1,
            department=self.department1,
            location=self.location1,
            purchase_date=date(2022, 1, 1),
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("1000.00"),
            depreciation_rate=Decimal("10.00"),
            depreciation_start_date=date(2022, 1, 1),
            expected_end_date=date(2032, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
            created_by=self.user
        )

        self.asset2 = Asset.objects.create(
            asset_name="Test Asset 2",
            asset_code="TA002",
            asset_category=self.category2,
            department=self.department2,
            location=self.location2,
            purchase_date=date(2022, 6, 1),
            purchase_value=Decimal("20000.00"),
            residual_value=Decimal("2000.00"),
            depreciation_rate=Decimal("20.00"),
            depreciation_start_date=date(2022, 6, 1),
            expected_end_date=date(2027, 6, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
            created_by=self.user
        )

        # Create a fully depreciated asset
        self.asset3 = Asset.objects.create(
            asset_name="Fully Depreciated Asset",
            asset_code="FDA001",
            asset_category=self.category1,
            department=self.department1,
            location=self.location1,
            purchase_date=date(2020, 1, 1),
            purchase_value=Decimal("5000.00"),
            residual_value=Decimal("500.00"),
            depreciation_rate=Decimal("100.00"),
            depreciation_start_date=date(2020, 1, 1),
            expected_end_date=date(2021, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("4500.00"),
            current_value=Decimal("500.00"),
            created_by=self.user
        )

    def test_generate_depreciation_schedule_report(self):
        """
        Test generating a depreciation schedule report.
        """
        # Generate a report for all assets
        report = DepreciationReportService.generate_depreciation_schedule_report(
            report_period={
                "startDate": date(2023, 1, 1),
                "endDate": date(2023, 12, 31)
            },
            interval="monthly",
            include_fully_depreciated=True
        )

        # Check report structure
        self.assertIn("reportId", report)
        self.assertIn("reportName", report)
        self.assertIn("reportPeriod", report)
        self.assertIn("interval", report)
        self.assertIn("generatedAt", report)
        self.assertIn("assets", report)
        self.assertIn("summary", report)

        # Check report data
        self.assertEqual(report["reportName"], "Depreciation Schedule Report")
        self.assertEqual(report["interval"], "monthly")
        self.assertEqual(report["reportPeriod"]["startDate"], date(2023, 1, 1))
        self.assertEqual(report["reportPeriod"]["endDate"], date(2023, 12, 31))

        # Check assets data
        self.assertGreaterEqual(len(report["assets"]), 2)  # At least 2 assets
        
        # Check summary data
        self.assertIn("totalAssets", report["summary"])
        self.assertIn("totalAssetCost", report["summary"])
        self.assertIn("totalResidualValue", report["summary"])
        self.assertIn("totalAccumulatedDepreciationToDate", report["summary"])
        self.assertIn("totalNetBookValueToDate", report["summary"])
        self.assertIn("periodTotals", report["summary"])

    def test_generate_depreciation_schedule_report_with_filters(self):
        """
        Test generating a depreciation schedule report with filters.
        """
        # Generate a report for assets in category 1
        report = DepreciationReportService.generate_depreciation_schedule_report(
            filters={
                "categories": [self.category1.id]
            },
            report_period={
                "startDate": date(2023, 1, 1),
                "endDate": date(2023, 12, 31)
            },
            interval="monthly",
            include_fully_depreciated=True
        )

        # Check that only assets in category 1 are included
        asset_ids = [asset["assetId"] for asset in report["assets"]]
        self.assertIn(str(self.asset1.id), asset_ids)
        self.assertIn(str(self.asset3.id), asset_ids)
        self.assertNotIn(str(self.asset2.id), asset_ids)

    def test_generate_depreciation_schedule_report_exclude_fully_depreciated(self):
        """
        Test generating a depreciation schedule report excluding fully depreciated assets.
        """
        # Generate a report excluding fully depreciated assets
        report = DepreciationReportService.generate_depreciation_schedule_report(
            report_period={
                "startDate": date(2023, 1, 1),
                "endDate": date(2023, 12, 31)
            },
            interval="monthly",
            include_fully_depreciated=False
        )

        # Check that fully depreciated assets are excluded
        asset_ids = [asset["assetId"] for asset in report["assets"]]
        self.assertIn(str(self.asset1.id), asset_ids)
        self.assertIn(str(self.asset2.id), asset_ids)
        self.assertNotIn(str(self.asset3.id), asset_ids)

    def test_generate_accumulated_depreciation_report(self):
        """
        Test generating an accumulated depreciation report.
        """
        # Generate a report for all assets
        report = DepreciationReportService.generate_accumulated_depreciation_report(
            report_date=date(2023, 12, 31),
            include_fully_depreciated=True,
            include_zero_depreciation=True
        )

        # Check report structure
        self.assertIn("reportId", report)
        self.assertIn("reportName", report)
        self.assertIn("reportDate", report)
        self.assertIn("generatedAt", report)
        self.assertIn("assets", report)
        self.assertIn("groupings", report)
        self.assertIn("summary", report)

        # Check report data
        self.assertEqual(report["reportName"], "Accumulated Depreciation Report")
        self.assertEqual(report["reportDate"], date(2023, 12, 31))

        # Check assets data
        self.assertGreaterEqual(len(report["assets"]), 2)  # At least 2 assets
        
        # Check summary data
        self.assertIn("totalAssets", report["summary"])
        self.assertIn("totalAssetCost", report["summary"])
        self.assertIn("totalResidualValue", report["summary"])
        self.assertIn("totalAccumulatedDepreciation", report["summary"])
        self.assertIn("totalNetBookValue", report["summary"])
        self.assertIn("overallDepreciationPercentage", report["summary"])

    def test_generate_accumulated_depreciation_report_with_grouping(self):
        """
        Test generating an accumulated depreciation report with grouping.
        """
        # Generate a report with grouping by category
        report = DepreciationReportService.generate_accumulated_depreciation_report(
            report_date=date(2023, 12, 31),
            group_by=["assetCategory"],
            include_fully_depreciated=True,
            include_zero_depreciation=True
        )

        # Check groupings
        self.assertGreaterEqual(len(report["groupings"]), 2)  # At least 2 groups (one for each category)
        
        # Check that groupings contain the expected data
        for grouping in report["groupings"]:
            self.assertEqual(grouping["groupName"], "assetCategory")
            self.assertIn(grouping["groupValue"], [self.category1.name, self.category2.name])
            self.assertIn("assetCount", grouping)
            self.assertIn("totalAssetCost", grouping)
            self.assertIn("totalResidualValue", grouping)
            self.assertIn("totalAccumulatedDepreciation", grouping)
            self.assertIn("totalNetBookValue", grouping)
            self.assertIn("averageDepreciationPercentage", grouping)


class DepreciationReportAPITestCase(TestCase):
    """
    Test case for the depreciation report API endpoints.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a test user
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@example.com",
            password="testpassword"
        )

        # Create test categories
        self.category = AssetCategory.objects.create(
            name="Test Category",
            description="Test Category Description"
        )

        # Create test departments
        self.department = Department.objects.create(
            name="Test Department",
            description="Test Department Description"
        )

        # Create test locations
        self.location = Location.objects.create(
            name="Test Location",
            description="Test Location Description"
        )

        # Create test assets
        self.asset = Asset.objects.create(
            asset_name="Test Asset",
            asset_code="TA001",
            asset_category=self.category,
            department=self.department,
            location=self.location,
            purchase_date=date(2022, 1, 1),
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("1000.00"),
            depreciation_rate=Decimal("10.00"),
            depreciation_start_date=date(2022, 1, 1),
            expected_end_date=date(2032, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
            created_by=self.user
        )

        # Set up API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_depreciation_schedule_endpoint(self):
        """
        Test the depreciation schedule endpoint.
        """
        url = reverse("depreciation-reports-depreciation-schedule")
        data = {
            "report_period": {
                "startDate": "2023-01-01",
                "endDate": "2023-12-31"
            },
            "interval": "monthly",
            "include_fully_depreciated": True
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["success"])
        self.assertIn("data", response.data)
        
        # Check report data
        report = response.data["data"]
        self.assertIn("reportId", report)
        self.assertIn("reportName", report)
        self.assertIn("reportPeriod", report)
        self.assertIn("interval", report)
        self.assertIn("generatedAt", report)
        self.assertIn("assets", report)
        self.assertIn("summary", report)

    def test_export_depreciation_schedule_endpoint(self):
        """
        Test the export depreciation schedule endpoint.
        """
        url = reverse("depreciation-reports-depreciation-schedule-export")
        data = {
            "report_period": {
                "startDate": "2023-01-01",
                "endDate": "2023-12-31"
            },
            "interval": "monthly",
            "include_fully_depreciated": True,
            "export_format": "json"
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertIn("attachment; filename=", response["Content-Disposition"])

    def test_accumulated_depreciation_endpoint(self):
        """
        Test the accumulated depreciation endpoint.
        """
        url = reverse("depreciation-reports-accumulated-depreciation")
        data = {
            "report_date": "2023-12-31",
            "group_by": ["assetCategory"],
            "include_fully_depreciated": True,
            "include_zero_depreciation": True
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["success"])
        self.assertIn("data", response.data)
        
        # Check report data
        report = response.data["data"]
        self.assertIn("reportId", report)
        self.assertIn("reportName", report)
        self.assertIn("reportDate", report)
        self.assertIn("generatedAt", report)
        self.assertIn("assets", report)
        self.assertIn("groupings", report)
        self.assertIn("summary", report)

    def test_export_accumulated_depreciation_endpoint(self):
        """
        Test the export accumulated depreciation endpoint.
        """
        url = reverse("depreciation-reports-accumulated-depreciation-export")
        data = {
            "report_date": "2023-12-31",
            "group_by": ["assetCategory"],
            "include_fully_depreciated": True,
            "include_zero_depreciation": True,
            "export_format": "json"
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertIn("attachment; filename=", response["Content-Disposition"])

    def test_invalid_request_data(self):
        """
        Test handling of invalid request data.
        """
        url = reverse("depreciation-reports-depreciation-schedule")
        data = {
            "report_period": {
                "startDate": "2023-01-01",
                "endDate": "2022-12-31"  # End date before start date
            },
            "interval": "monthly"
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["success"])
        self.assertIn("errors", response.data)

    def test_invalid_export_format(self):
        """
        Test handling of invalid export format.
        """
        url = reverse("depreciation-reports-depreciation-schedule-export")
        data = {
            "report_period": {
                "startDate": "2023-01-01",
                "endDate": "2023-12-31"
            },
            "interval": "monthly",
            "export_format": "invalid"  # Invalid export format
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["success"])
        self.assertIn("error", response.data)

    def test_analytics_dashboard_endpoint(self):
        """
        Test the analytics dashboard endpoint.
        """
        url = reverse("depreciation-reports-analytics-dashboard")
        data = {
            "time_period": {
                "startDate": "2023-01-01",
                "endDate": "2023-12-31"
            },
            "metrics": [
                "monthly_expense", "quarterly_expense", "yearly_expense",
                "by_category", "by_department", "by_location",
                "approaching_full_depreciation", "nbv_percentage",
                "actual_vs_projected"
            ]
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["success"])
        self.assertIn("data", response.data)
        
        # Check dashboard data
        dashboard = response.data["data"]
        self.assertIn("dashboardId", dashboard)
        self.assertIn("dashboardName", dashboard)
        self.assertIn("timePeriod", dashboard)
        self.assertIn("generatedAt", dashboard)
        self.assertIn("summary", dashboard)
        
        # Check metrics
        if "monthlyExpenseTrend" in dashboard:
            self.assertIsInstance(dashboard["monthlyExpenseTrend"], list)
        
        if "quarterlyExpenseTrend" in dashboard:
            self.assertIsInstance(dashboard["quarterlyExpenseTrend"], list)
        
        if "yearlyExpenseTrend" in dashboard:
            self.assertIsInstance(dashboard["yearlyExpenseTrend"], list)
        
        if "byCategory" in dashboard:
            self.assertIsInstance(dashboard["byCategory"], list)
        
        if "byDepartment" in dashboard:
            self.assertIsInstance(dashboard["byDepartment"], list)
        
        if "byLocation" in dashboard:
            self.assertIsInstance(dashboard["byLocation"], list)
        
        if "approachingFullDepreciation" in dashboard:
            self.assertIsInstance(dashboard["approachingFullDepreciation"], list)
        
        if "nbvPercentageDistribution" in dashboard:
            self.assertIsInstance(dashboard["nbvPercentageDistribution"], list)
        
        if "actualVsProjected" in dashboard:
            self.assertIsInstance(dashboard["actualVsProjected"], list)

    def test_export_analytics_dashboard_endpoint(self):
        """
        Test the export analytics dashboard endpoint.
        """
        url = reverse("depreciation-reports-analytics-dashboard-export")
        data = {
            "time_period": {
                "startDate": "2023-01-01",
                "endDate": "2023-12-31"
            },
            "metrics": [
                "monthly_expense", "quarterly_expense", "yearly_expense"
            ],
            "export_format": "json"
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertIn("attachment; filename=", response["Content-Disposition"])

    def test_financial_impact_analysis_endpoint(self):
        """
        Test the financial impact analysis endpoint.
        """
        url = reverse("depreciation-reports-financial-impact-analysis")
        data = {
            "alternative_parameters": {
                "depreciation_rate": 15.00,
                "residual_value_percentage": 10.00
            },
            "analysis_period": {
                "startDate": "2023-01-01",
                "endDate": "2024-12-31"
            },
            "interval": "monthly"
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["success"])
        self.assertIn("data", response.data)
        
        # Check analysis data
        analysis = response.data["data"]
        self.assertIn("analysisId", analysis)
        self.assertIn("analysisName", analysis)
        self.assertIn("analysisPeriod", analysis)
        self.assertIn("interval", analysis)
        self.assertIn("generatedAt", analysis)
        self.assertIn("currentParameters", analysis)
        self.assertIn("alternativeParameters", analysis)
        self.assertIn("assets", analysis)
        self.assertIn("summary", analysis)
        
        # Check alternative parameters
        self.assertEqual(analysis["alternativeParameters"]["depreciation_rate"], 15.00)
        self.assertEqual(analysis["alternativeParameters"]["residual_value_percentage"], 10.00)
        
        # Check summary
        self.assertIn("totalAssets", analysis["summary"])
        self.assertIn("totalAssetCost", analysis["summary"])
        self.assertIn("currentTotalDepreciation", analysis["summary"])
        self.assertIn("alternativeTotalDepreciation", analysis["summary"])
        self.assertIn("totalDifference", analysis["summary"])
        self.assertIn("overallPercentageChange", analysis["summary"])
        self.assertIn("periodTotals", analysis["summary"])

    def test_export_financial_impact_analysis_endpoint(self):
        """
        Test the export financial impact analysis endpoint.
        """
        url = reverse("depreciation-reports-financial-impact-analysis-export")
        data = {
            "alternative_parameters": {
                "depreciation_rate": 15.00,
                "residual_value_percentage": 10.00
            },
            "analysis_period": {
                "startDate": "2023-01-01",
                "endDate": "2024-12-31"
            },
            "interval": "monthly",
            "export_format": "json"
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertIn("attachment; filename=", response["Content-Disposition"])

    def test_invalid_analytics_dashboard_request(self):
        """
        Test handling of invalid analytics dashboard request.
        """
        url = reverse("depreciation-reports-analytics-dashboard")
        data = {
            "time_period": {
                "startDate": "2023-01-01",
                "endDate": "2022-12-31"  # End date before start date
            }
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["success"])
        self.assertIn("errors", response.data)

    def test_invalid_financial_impact_analysis_request(self):
        """
        Test handling of invalid financial impact analysis request.
        """
        url = reverse("depreciation-reports-financial-impact-analysis")
        data = {
            # Missing required alternative_parameters
            "analysis_period": {
                "startDate": "2023-01-01",
                "endDate": "2024-12-31"
            }
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["success"])
        self.assertIn("errors", response.data)

    def test_depreciation_forecast_report_endpoint(self):
        """
        Test the depreciation forecast report endpoint.
        """
        url = reverse("depreciation-reports-depreciation-forecast")
        data = {
            "forecast_period": {
                "startDate": "2023-01-01",
                "endDate": "2025-12-31"
            },
            "interval": "yearly",
            "include_planned_acquisitions": True,
            "planned_acquisitions": [
                {
                    "asset_name": "Planned Asset 1",
                    "asset_category": self.category.id,
                    "department": self.department.id,
                    "location": self.location.id,
                    "purchase_date": "2023-06-01",
                    "purchase_value": "15000.00",
                    "residual_value": "1500.00",
                    "depreciation_rate": "10.00",
                    "expected_useful_life_years": 10
                }
            ],
            "include_confidence_intervals": True,
            "confidence_level": 95
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["success"])
        self.assertIn("data", response.data)
        
        # Check report data
        report = response.data["data"]
        self.assertIn("reportId", report)
        self.assertIn("reportName", report)
        self.assertIn("forecastPeriod", report)
        self.assertIn("interval", report)
        self.assertIn("generatedAt", report)
        self.assertIn("assets", report)
        self.assertIn("plannedAcquisitions", report)
        self.assertIn("summary", report)
        
        # Check planned acquisitions
        self.assertEqual(len(report["plannedAcquisitions"]), 1)
        planned_asset = report["plannedAcquisitions"][0]
        self.assertIn("assetName", planned_asset)
        self.assertIn("assetCategory", planned_asset)
        self.assertIn("purchaseDate", planned_asset)
        self.assertIn("purchaseValue", planned_asset)
        self.assertIn("forecastPeriods", planned_asset)
        
        # Check summary
        self.assertIn("totalExistingAssets", report["summary"])
        self.assertIn("totalPlannedAcquisitions", report["summary"])
        self.assertIn("totalAssetCost", report["summary"])
        self.assertIn("totalForecastDepreciation", report["summary"])
        self.assertIn("periodTotals", report["summary"])
        
        # Check confidence intervals if included
        if report["includeConfidenceIntervals"]:
            self.assertIn("confidenceLevel", report)
            self.assertIn("lowerBound", report["summary"]["totalForecastDepreciation"])
            self.assertIn("upperBound", report["summary"]["totalForecastDepreciation"])

    def test_export_depreciation_forecast_report_endpoint(self):
        """
        Test the export depreciation forecast report endpoint.
        """
        url = reverse("depreciation-reports-depreciation-forecast-export")
        data = {
            "forecast_period": {
                "startDate": "2023-01-01",
                "endDate": "2025-12-31"
            },
            "interval": "yearly",
            "include_planned_acquisitions": False,
            "export_format": "json"
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertIn("attachment; filename=", response["Content-Disposition"])

    def test_invalid_depreciation_forecast_report_request(self):
        """
        Test handling of invalid depreciation forecast report request.
        """
        url = reverse("depreciation-reports-depreciation-forecast")
        data = {
            "forecast_period": {
                "startDate": "2023-01-01",
                "endDate": "2022-12-31"  # End date before start date
            },
            "interval": "yearly"
        }

        response = self.client.post(url, data, format="json")
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["success"])
        self.assertIn("errors", response.data)


class DepreciationReportServiceExtendedTestCase(TestCase):
    """
    Test case for the extended functionality of DepreciationReportService.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a test user
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@example.com",
            password="testpassword"
        )

        # Create test categories
        self.category1 = AssetCategory.objects.create(
            name="Test Category 1",
            description="Test Category 1 Description"
        )
        self.category2 = AssetCategory.objects.create(
            name="Test Category 2",
            description="Test Category 2 Description"
        )

        # Create test departments
        self.department1 = Department.objects.create(
            name="Test Department 1",
            description="Test Department 1 Description"
        )
        self.department2 = Department.objects.create(
            name="Test Department 2",
            description="Test Department 2 Description"
        )

        # Create test locations
        self.location1 = Location.objects.create(
            name="Test Location 1",
            description="Test Location 1 Description"
        )
        self.location2 = Location.objects.create(
            name="Test Location 2",
            description="Test Location 2 Description"
        )

        # Create test assets
        self.asset1 = Asset.objects.create(
            asset_name="Test Asset 1",
            asset_code="TA001",
            asset_category=self.category1,
            department=self.department1,
            location=self.location1,
            purchase_date=date(2022, 1, 1),
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("1000.00"),
            depreciation_rate=Decimal("10.00"),
            depreciation_start_date=date(2022, 1, 1),
            expected_end_date=date(2032, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
            created_by=self.user
        )

        self.asset2 = Asset.objects.create(
            asset_name="Test Asset 2",
            asset_code="TA002",
            asset_category=self.category2,
            department=self.department2,
            location=self.location2,
            purchase_date=date(2022, 6, 1),
            purchase_value=Decimal("20000.00"),
            residual_value=Decimal("2000.00"),
            depreciation_rate=Decimal("20.00"),
            depreciation_start_date=date(2022, 6, 1),
            expected_end_date=date(2027, 6, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
            created_by=self.user
        )

        # Create NBV history for actual vs projected comparison
        self.nbv_history1 = NBVHistory.objects.create(
            asset=self.asset1,
            calculation_date=date(2022, 12, 31),
            opening_value=Decimal("10000.00"),
            depreciation_amount=Decimal("900.00"),
            closing_value=Decimal("9100.00")
        )

        self.nbv_history2 = NBVHistory.objects.create(
            asset=self.asset2,
            calculation_date=date(2022, 12, 31),
            opening_value=Decimal("20000.00"),
            depreciation_amount=Decimal("1800.00"),
            closing_value=Decimal("18200.00")
        )

    def test_generate_depreciation_analytics_dashboard(self):
        """
        Test generating a depreciation analytics dashboard.
        """
        # Generate a dashboard for all assets
        dashboard = DepreciationReportService.pd_generate_depreciation_analytics_dashboard(
            time_period={
                "startDate": date(2022, 1, 1),
                "endDate": date(2023, 12, 31)
            },
            metrics=[
                "monthly_expense", "quarterly_expense", "yearly_expense",
                "by_category", "by_department", "by_location",
                "approaching_full_depreciation", "nbv_percentage",
                "actual_vs_projected"
            ]
        )

        # Check dashboard structure
        self.assertIn("dashboardId", dashboard)
        self.assertIn("dashboardName", dashboard)
        self.assertIn("timePeriod", dashboard)
        self.assertIn("generatedAt", dashboard)
        self.assertIn("summary", dashboard)

        # Check dashboard data
        self.assertEqual(dashboard["dashboardName"], "Depreciation Analytics Dashboard")
        self.assertEqual(dashboard["timePeriod"]["startDate"], date(2022, 1, 1))
        self.assertEqual(dashboard["timePeriod"]["endDate"], date(2023, 12, 31))

        # Check summary data
        self.assertIn("totalAssets", dashboard["summary"])
        self.assertIn("totalAssetCost", dashboard["summary"])
        self.assertIn("totalAccumulatedDepreciation", dashboard["summary"])
        self.assertIn("totalNetBookValue", dashboard["summary"])
        self.assertIn("averageDepreciationRate", dashboard["summary"])
        self.assertIn("fullyDepreciatedAssets", dashboard["summary"])
        self.assertIn("approachingFullDepreciationAssets", dashboard["summary"])

        # Check metrics
        if "monthlyExpenseTrend" in dashboard:
            self.assertIsInstance(dashboard["monthlyExpenseTrend"], list)
        
        if "quarterlyExpenseTrend" in dashboard:
            self.assertIsInstance(dashboard["quarterlyExpenseTrend"], list)
        
        if "yearlyExpenseTrend" in dashboard:
            self.assertIsInstance(dashboard["yearlyExpenseTrend"], list)
        
        if "byCategory" in dashboard:
            self.assertIsInstance(dashboard["byCategory"], list)
            self.assertGreaterEqual(len(dashboard["byCategory"]), 2)  # At least 2 categories
        
        if "byDepartment" in dashboard:
            self.assertIsInstance(dashboard["byDepartment"], list)
            self.assertGreaterEqual(len(dashboard["byDepartment"]), 2)  # At least 2 departments
        
        if "byLocation" in dashboard:
            self.assertIsInstance(dashboard["byLocation"], list)
            self.assertGreaterEqual(len(dashboard["byLocation"]), 2)  # At least 2 locations

    def test_generate_financial_impact_analysis(self):
        """
        Test generating a financial impact analysis.
        """
        # Generate an analysis for all assets
        analysis = DepreciationReportService.generate_financial_impact_analysis(
            alternative_parameters={
                "depreciation_rate": Decimal("15.00"),
                "residual_value_percentage": Decimal("10.00")
            },
            analysis_period={
                "startDate": date(2023, 1, 1),
                "endDate": date(2024, 12, 31)
            },
            interval="monthly"
        )

        # Check analysis structure
        self.assertIn("analysisId", analysis)
        self.assertIn("analysisName", analysis)
        self.assertIn("analysisPeriod", analysis)
        self.assertIn("interval", analysis)
        self.assertIn("generatedAt", analysis)
        self.assertIn("currentParameters", analysis)
        self.assertIn("alternativeParameters", analysis)
        self.assertIn("assets", analysis)
        self.assertIn("summary", analysis)

        # Check analysis data
        self.assertEqual(analysis["analysisName"], "Financial Impact Analysis")
        self.assertEqual(analysis["analysisPeriod"]["startDate"], date(2023, 1, 1))
        self.assertEqual(analysis["analysisPeriod"]["endDate"], date(2024, 12, 31))
        self.assertEqual(analysis["interval"], "monthly")

        # Check alternative parameters
        self.assertEqual(analysis["alternativeParameters"]["depreciation_rate"], Decimal("15.00"))
        self.assertEqual(analysis["alternativeParameters"]["residual_value_percentage"], Decimal("10.00"))

        # Check assets data
        self.assertGreaterEqual(len(analysis["assets"]), 2)  # At least 2 assets
        
        # Check first asset data
        asset = analysis["assets"][0]
        self.assertIn("assetId", asset)
        self.assertIn("assetName", asset)
        self.assertIn("assetCategory", asset)
        self.assertIn("assetCost", asset)
        self.assertIn("currentParameters", asset)
        self.assertIn("alternativeParameters", asset)
        self.assertIn("currentTotalDepreciation", asset)
        self.assertIn("alternativeTotalDepreciation", asset)
        self.assertIn("totalDifference", asset)
        self.assertIn("totalPercentageChange", asset)
        self.assertIn("impactPoints", asset)
        
        # Check impact points
        self.assertGreaterEqual(len(asset["impactPoints"]), 1)
        impact_point = asset["impactPoints"][0]
        self.assertIn("periodEndDate", impact_point)
        self.assertIn("currentDepreciation", impact_point)
        self.assertIn("alternativeDepreciation", impact_point)
        self.assertIn("difference", impact_point)
        self.assertIn("percentageChange", impact_point)
        
        # Check summary data
        self.assertIn("totalAssets", analysis["summary"])
        self.assertIn("totalAssetCost", analysis["summary"])
        self.assertIn("currentTotalDepreciation", analysis["summary"])
        self.assertIn("alternativeTotalDepreciation", analysis["summary"])
        self.assertIn("totalDifference", analysis["summary"])
        self.assertIn("overallPercentageChange", analysis["summary"])
        self.assertIn("periodTotals", analysis["summary"])
        
        # Check period totals
        self.assertGreaterEqual(len(analysis["summary"]["periodTotals"]), 1)
        period_total = analysis["summary"]["periodTotals"][0]
        self.assertIn("periodEndDate", period_total)
        self.assertIn("totalCurrentDepreciation", period_total)
        self.assertIn("totalAlternativeDepreciation", period_total)
        self.assertIn("totalDifference", period_total)
        self.assertIn("averagePercentageChange", period_total)

    def test_generate_financial_impact_analysis_with_filters(self):
        """
        Test generating a financial impact analysis with filters.
        """
        # Generate an analysis for assets in category 1
        analysis = DepreciationReportService.generate_financial_impact_analysis(
            filters={
                "categories": [self.category1.id]
            },
            alternative_parameters={
                "depreciation_rate": Decimal("15.00")
            },
            analysis_period={
                "startDate": date(2023, 1, 1),
                "endDate": date(2024, 12, 31)
            },
            interval="monthly"
        )

        # Check that only assets in category 1 are included
        asset_ids = [asset["assetId"] for asset in analysis["assets"]]
        self.assertIn(str(self.asset1.id), asset_ids)
        self.assertNotIn(str(self.asset2.id), asset_ids)

    def test_generate_depreciation_forecast_report(self):
        """
        Test generating a depreciation forecast report without planned acquisitions.
        """
        # Generate a forecast report for all assets
        report = DepreciationReportService.generate_depreciation_forecast_report(
            forecast_period={
                "startDate": date(2023, 1, 1),
                "endDate": date(2025, 12, 31)
            },
            interval="yearly",
            include_planned_acquisitions=False
        )

        # Check report structure
        self.assertIn("reportId", report)
        self.assertIn("reportName", report)
        self.assertIn("forecastPeriod", report)
        self.assertIn("interval", report)
        self.assertIn("generatedAt", report)
        self.assertIn("assets", report)
        self.assertIn("plannedAcquisitions", report)
        self.assertIn("summary", report)

        # Check report data
        self.assertEqual(report["reportName"], "Depreciation Forecast Report")
        self.assertEqual(report["interval"], "yearly")
        self.assertEqual(report["forecastPeriod"]["startDate"], date(2023, 1, 1))
        self.assertEqual(report["forecastPeriod"]["endDate"], date(2025, 12, 31))
        self.assertEqual(report["includePlannedAcquisitions"], False)
        self.assertEqual(len(report["plannedAcquisitions"]), 0)

        # Check assets data
        self.assertGreaterEqual(len(report["assets"]), 2)  # At least 2 assets
        
        # Check first asset data
        asset = report["assets"][0]
        self.assertIn("assetId", asset)
        self.assertIn("assetName", asset)
        self.assertIn("assetCategory", asset)
        self.assertIn("purchaseDate", asset)
        self.assertIn("purchaseValue", asset)
        self.assertIn("residualValue", asset)
        self.assertIn("depreciationRate", asset)
        self.assertIn("currentValue", asset)
        self.assertIn("forecastPeriods", asset)
        
        # Check forecast periods
        self.assertGreaterEqual(len(asset["forecastPeriods"]), 1)
        forecast_period = asset["forecastPeriods"][0]
        self.assertIn("periodEndDate", forecast_period)
        self.assertIn("depreciationAmount", forecast_period)
        self.assertIn("accumulatedDepreciation", forecast_period)
        self.assertIn("closingValue", forecast_period)
        
        # Check summary data
        self.assertIn("totalExistingAssets", report["summary"])
        self.assertIn("totalPlannedAcquisitions", report["summary"])
        self.assertIn("totalAssetCost", report["summary"])
        self.assertIn("totalForecastDepreciation", report["summary"])
        self.assertIn("periodTotals", report["summary"])
        
        # Check period totals
        self.assertGreaterEqual(len(report["summary"]["periodTotals"]), 1)
        period_total = report["summary"]["periodTotals"][0]
        self.assertIn("periodEndDate", period_total)
        self.assertIn("totalDepreciation", period_total)
        self.assertIn("totalAccumulatedDepreciation", period_total)

    def test_generate_depreciation_forecast_report_with_planned_acquisitions(self):
        """
        Test generating a depreciation forecast report with planned acquisitions.
        """
        # Generate a forecast report with planned acquisitions
        report = DepreciationReportService.generate_depreciation_forecast_report(
            forecast_period={
                "startDate": date(2023, 1, 1),
                "endDate": date(2025, 12, 31)
            },
            interval="yearly",
            include_planned_acquisitions=True,
            planned_acquisitions=[
                {
                    "asset_name": "Planned Asset 1",
                    "asset_category": self.category1.id,
                    "department": self.department1.id,
                    "location": self.location1.id,
                    "purchase_date": date(2023, 6, 1),
                    "purchase_value": Decimal("15000.00"),
                    "residual_value": Decimal("1500.00"),
                    "depreciation_rate": Decimal("10.00"),
                    "expected_useful_life_years": 10
                },
                {
                    "asset_name": "Planned Asset 2",
                    "asset_category": self.category2.id,
                    "department": self.department2.id,
                    "location": self.location2.id,
                    "purchase_date": date(2024, 1, 1),
                    "purchase_value": Decimal("25000.00"),
                    "residual_value": Decimal("2500.00"),
                    "depreciation_rate": Decimal("20.00"),
                    "expected_useful_life_years": 5
                }
            ]
        )

        # Check report data
        self.assertEqual(report["includePlannedAcquisitions"], True)
        self.assertEqual(len(report["plannedAcquisitions"]), 2)

        # Check planned acquisitions data
        planned_asset = report["plannedAcquisitions"][0]
        self.assertIn("assetName", planned_asset)
        self.assertIn("assetCategory", planned_asset)
        self.assertIn("department", planned_asset)
        self.assertIn("location", planned_asset)
        self.assertIn("purchaseDate", planned_asset)
        self.assertIn("purchaseValue", planned_asset)
        self.assertIn("residualValue", planned_asset)
        self.assertIn("depreciationRate", planned_asset)
        self.assertIn("forecastPeriods", planned_asset)
        
        # Check forecast periods for planned asset
        self.assertGreaterEqual(len(planned_asset["forecastPeriods"]), 1)
        forecast_period = planned_asset["forecastPeriods"][0]
        self.assertIn("periodEndDate", forecast_period)
        self.assertIn("depreciationAmount", forecast_period)
        self.assertIn("accumulatedDepreciation", forecast_period)
        self.assertIn("closingValue", forecast_period)
        
        # Check summary data
        self.assertEqual(report["summary"]["totalExistingAssets"], 2)
        self.assertEqual(report["summary"]["totalPlannedAcquisitions"], 2)
        self.assertGreater(report["summary"]["totalAssetCost"], 0)
        self.assertGreater(report["summary"]["totalForecastDepreciation"], 0)

    def test_generate_depreciation_forecast_report_with_filters(self):
        """
        Test generating a depreciation forecast report with filters.
        """
        # Generate a forecast report for assets in category 1
        report = DepreciationReportService.generate_depreciation_forecast_report(
            filters={
                "categories": [self.category1.id]
            },
            forecast_period={
                "startDate": date(2023, 1, 1),
                "endDate": date(2025, 12, 31)
            },
            interval="yearly",
            include_planned_acquisitions=False
        )

        # Check that only assets in category 1 are included
        asset_ids = [asset["assetId"] for asset in report["assets"]]
        self.assertIn(str(self.asset1.id), asset_ids)
        self.assertNotIn(str(self.asset2.id), asset_ids)

    def test_generate_depreciation_forecast_report_with_confidence_intervals(self):
        """
        Test generating a depreciation forecast report with confidence intervals.
        """
        # Generate a forecast report with confidence intervals
        report = DepreciationReportService.generate_depreciation_forecast_report(
            forecast_period={
                "startDate": date(2023, 1, 1),
                "endDate": date(2025, 12, 31)
            },
            interval="yearly",
            include_planned_acquisitions=False,
            include_confidence_intervals=True,
            confidence_level=95
        )

        # Check confidence intervals
        self.assertEqual(report["includeConfidenceIntervals"], True)
        self.assertEqual(report["confidenceLevel"], 95)
        
        # Check total forecast depreciation with confidence intervals
        self.assertIn("value", report["summary"]["totalForecastDepreciation"])
        self.assertIn("lowerBound", report["summary"]["totalForecastDepreciation"])
        self.assertIn("upperBound", report["summary"]["totalForecastDepreciation"])
        
        # Check period totals with confidence intervals
        period_total = report["summary"]["periodTotals"][0]
        self.assertIn("totalDepreciation", period_total)
        self.assertIn("value", period_total["totalDepreciation"])
        self.assertIn("lowerBound", period_total["totalDepreciation"])
        self.assertIn("upperBound", period_total["totalDepreciation"])