"""
Tests for annual depreciation calculation.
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
from apps.assets.depreciations.services.calculation_service import calculate_annual_depreciation, store_calculation_result
from apps.company.models import Company
from apps.users.models import User


class AnnualDepreciationCalculationTests(TestCase):
    """
    Test cases for annual depreciation calculation.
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

    def test_calculate_annual_depreciation_normal(self):
        """
        Test calculating annual depreciation for a normal asset.
        """
        # Calculate annual depreciation
        result = calculate_annual_depreciation(self.asset.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("1000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("9000.00"))
        self.assertEqual(result["depreciationRate"], Decimal("10.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("900.00"))  # 9000 * 10%

    def test_calculate_annual_depreciation_zero_rate(self):
        """
        Test calculating annual depreciation for an asset with zero depreciation rate.
        """
        # Calculate annual depreciation
        result = calculate_annual_depreciation(self.asset_zero_rate.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_zero_rate.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("1000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("9000.00"))
        self.assertEqual(result["depreciationRate"], Decimal("0.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("0.00"))  # 9000 * 0%

    def test_calculate_annual_depreciation_zero_residual(self):
        """
        Test calculating annual depreciation for an asset with zero residual value.
        """
        # Calculate annual depreciation
        result = calculate_annual_depreciation(self.asset_zero_residual.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_zero_residual.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("0.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("10000.00"))
        self.assertEqual(result["depreciationRate"], Decimal("10.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("1000.00"))  # 10000 * 10%

    def test_calculate_annual_depreciation_equal_values(self):
        """
        Test calculating annual depreciation for an asset with residual value equal to purchase value.
        """
        # Calculate annual depreciation
        result = calculate_annual_depreciation(self.asset_equal_values.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_equal_values.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("10000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("0.00"))
        self.assertEqual(result["depreciationRate"], Decimal("10.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("0.00"))  # 0 * 10%

    def test_store_calculation_result_with_annual_depreciation(self):
        """
        Test storing calculation result with annual depreciation.
        """
        # Calculate annual depreciation
        calculation_data = calculate_annual_depreciation(self.asset.id)

        # Store calculation result
        calculation = store_calculation_result(self.asset.id, calculation_data, self.user)

        # Check stored calculation
        self.assertEqual(calculation.asset, self.asset)
        self.assertEqual(calculation.asset_cost, Decimal("10000.00"))
        self.assertEqual(calculation.residual_value, Decimal("1000.00"))
        self.assertEqual(calculation.depreciable_amount, Decimal("9000.00"))
        self.assertEqual(calculation.depreciation_rate, Decimal("10.00"))
        self.assertEqual(calculation.annual_depreciation, Decimal("900.00"))
        self.assertEqual(calculation.created_by, self.user)

    def test_api_calculate_annual_depreciation(self):
        """
        Test API endpoint for calculating annual depreciation.
        """
        # Make API request
        url = reverse('depreciationcalculation-annual-depreciation')
        response = self.client.get(url, {'asset_id': str(self.asset.id)})

        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['assetId'], str(self.asset.id))
        self.assertEqual(Decimal(response.data['data']['assetCost']), Decimal("10000.00"))
        self.assertEqual(Decimal(response.data['data']['residualValue']), Decimal("1000.00"))
        self.assertEqual(Decimal(response.data['data']['depreciableAmount']), Decimal("9000.00"))
        self.assertEqual(Decimal(response.data['data']['depreciationRate']), Decimal("10.00"))
        self.assertEqual(Decimal(response.data['data']['annualDepreciation']), Decimal("900.00"))

        # Check that calculation was stored
        self.assertTrue(DepreciationCalculation.objects.filter(
            asset=self.asset, 
            annual_depreciation=Decimal("900.00")
        ).exists())

    def test_api_calculate_annual_depreciation_invalid_asset(self):
        """
        Test API endpoint for calculating annual depreciation with invalid asset ID.
        """
        # Make API request with invalid asset ID
        url = reverse('depreciationcalculation-annual-depreciation')
        response = self.client.get(url, {'asset_id': str(uuid.uuid4())})

        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_api_calculate_annual_depreciation_missing_rate(self):
        """
        Test API endpoint for calculating annual depreciation with missing depreciation rate.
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
        url = reverse('depreciationcalculation-annual-depreciation')
        response = self.client.get(url, {'asset_id': str(asset_no_rate.id)})

        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])