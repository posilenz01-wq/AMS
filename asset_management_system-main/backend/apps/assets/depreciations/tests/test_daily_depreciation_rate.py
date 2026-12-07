"""
Tests for daily depreciation rate calculation.
"""
import uuid
from decimal import Decimal
from datetime import date
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.assets.models import Asset
from apps.assets.depreciations.models import DepreciationCalculation
from apps.assets.depreciations.services.calculation_service import calculate_daily_depreciation_rate, store_calculation_result
from apps.company.models import Company
from apps.users.models import User


class DailyDepreciationRateCalculationTests(TestCase):
    """
    Test cases for daily depreciation rate calculation.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a company
        self.company = Company.objects.create(
            name="Test Company",
            address="Test Address",
            phone="1234567890",
            email="test@example.com",
        )

        # Create a user
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@example.com",
            password="testpassword",
            company=self.company,
        )

        # Create an asset with normal values
        self.asset = Asset.objects.create(
            asset_tag="ASSET-001",
            asset_name="Test Asset",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("1000.00"),
            depreciation_rate=Decimal("10.00"),
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2030, 1, 1),
        )

        # Create an asset with zero depreciation rate
        self.asset_zero_rate = Asset.objects.create(
            asset_tag="ASSET-002",
            asset_name="Test Asset Zero Rate",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("1000.00"),
            depreciation_rate=Decimal("0.00"),
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2030, 1, 1),
        )

        # Create an asset with zero residual value
        self.asset_zero_residual = Asset.objects.create(
            asset_tag="ASSET-003",
            asset_name="Test Asset Zero Residual",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("0.00"),
            depreciation_rate=Decimal("10.00"),
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2030, 1, 1),
        )

        # Create an asset with residual value equal to purchase value
        self.asset_equal_values = Asset.objects.create(
            asset_tag="ASSET-004",
            asset_name="Test Asset Equal Values",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("10000.00"),
            depreciation_rate=Decimal("10.00"),
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2030, 1, 1),
        )

        # Set up API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_calculate_daily_depreciation_rate_normal(self):
        """
        Test calculating daily depreciation rate for a normal asset.
        """
        # Calculate daily depreciation rate
        result = calculate_daily_depreciation_rate(self.asset.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("1000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("9000.00"))
        self.assertEqual(result["depreciationRate"], Decimal("10.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("900.00"))  # 9000 * 10%
        self.assertEqual(result["dailyDepreciation"], Decimal("900.00") / Decimal("365.00"))  # 900 / 365

    def test_calculate_daily_depreciation_rate_zero_rate(self):
        """
        Test calculating daily depreciation rate for an asset with zero depreciation rate.
        """
        # Calculate daily depreciation rate
        result = calculate_daily_depreciation_rate(self.asset_zero_rate.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_zero_rate.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("1000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("9000.00"))
        self.assertEqual(result["depreciationRate"], Decimal("0.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("0.00"))  # 9000 * 0%
        self.assertEqual(result["dailyDepreciation"], Decimal("0.00"))  # 0 / 365

    def test_calculate_daily_depreciation_rate_zero_residual(self):
        """
        Test calculating daily depreciation rate for an asset with zero residual value.
        """
        # Calculate daily depreciation rate
        result = calculate_daily_depreciation_rate(self.asset_zero_residual.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_zero_residual.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("0.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("10000.00"))
        self.assertEqual(result["depreciationRate"], Decimal("10.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("1000.00"))  # 10000 * 10%
        self.assertEqual(result["dailyDepreciation"], Decimal("1000.00") / Decimal("365.00"))  # 1000 / 365

    def test_calculate_daily_depreciation_rate_equal_values(self):
        """
        Test calculating daily depreciation rate for an asset with residual value equal to purchase value.
        """
        # Calculate daily depreciation rate
        result = calculate_daily_depreciation_rate(self.asset_equal_values.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_equal_values.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("10000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("0.00"))
        self.assertEqual(result["depreciationRate"], Decimal("10.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("0.00"))  # 0 * 10%
        self.assertEqual(result["dailyDepreciation"], Decimal("0.00"))  # 0 / 365

    def test_store_calculation_result_with_daily_depreciation(self):
        """
        Test storing calculation result with daily depreciation rate.
        """
        # Calculate daily depreciation rate
        calculation_data = calculate_daily_depreciation_rate(self.asset.id)

        # Store calculation result
        calculation = store_calculation_result(self.asset.id, calculation_data, self.user)

        # Check stored calculation
        self.assertEqual(calculation.asset, self.asset)
        self.assertEqual(calculation.asset_cost, Decimal("10000.00"))
        self.assertEqual(calculation.residual_value, Decimal("1000.00"))
        self.assertEqual(calculation.depreciable_amount, Decimal("9000.00"))
        self.assertEqual(calculation.depreciation_rate, Decimal("10.00"))
        self.assertEqual(calculation.annual_depreciation, Decimal("900.00"))
        self.assertEqual(calculation.daily_depreciation, Decimal("900.00") / Decimal("365.00"))
        self.assertEqual(calculation.created_by, self.user)

    def test_api_calculate_daily_depreciation_rate(self):
        """
        Test API endpoint for calculating daily depreciation rate.
        """
        # Make API request
        url = reverse('asset-daily-depreciation-rate', args=[str(self.asset.id)])
        response = self.client.get(url)

        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['assetId'], str(self.asset.id))
        self.assertEqual(Decimal(response.data['data']['assetCost']), Decimal("10000.00"))
        self.assertEqual(Decimal(response.data['data']['residualValue']), Decimal("1000.00"))
        self.assertEqual(Decimal(response.data['data']['depreciableAmount']), Decimal("9000.00"))
        self.assertEqual(Decimal(response.data['data']['depreciationRate']), Decimal("10.00"))
        self.assertEqual(Decimal(response.data['data']['annualDepreciation']), Decimal("900.00"))
        
        # Calculate expected daily depreciation
        expected_daily = Decimal("900.00") / Decimal("365.00")
        self.assertEqual(Decimal(response.data['data']['dailyDepreciation']), expected_daily)

        # Check that calculation was stored
        self.assertTrue(DepreciationCalculation.objects.filter(
            asset=self.asset, 
            daily_depreciation=expected_daily
        ).exists())

    def test_api_calculate_daily_depreciation_rate_invalid_asset(self):
        """
        Test API endpoint for calculating daily depreciation rate with invalid asset ID.
        """
        # Make API request with invalid asset ID
        url = reverse('asset-daily-depreciation-rate', args=[str(uuid.uuid4())])
        response = self.client.get(url)

        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_api_calculate_daily_depreciation_rate_missing_rate(self):
        """
        Test API endpoint for calculating daily depreciation rate with missing depreciation rate.
        """
        # Create an asset without depreciation rate
        asset_no_rate = Asset.objects.create(
            asset_tag="ASSET-005",
            asset_name="Test Asset No Rate",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("1000.00"),
            depreciation_rate=None,
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2030, 1, 1),
        )

        # Make API request
        url = reverse('asset-daily-depreciation-rate', args=[str(asset_no_rate.id)])
        response = self.client.get(url)

        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])