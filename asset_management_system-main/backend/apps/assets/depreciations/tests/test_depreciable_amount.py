"""
Tests for depreciable amount calculation.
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
from apps.assets.depreciations.services.calculation_service import calculate_depreciable_amount, store_calculation_result
from apps.company.models import Company
from apps.users.models import User


class DepreciableAmountCalculationTests(TestCase):
    """
    Test cases for depreciable amount calculation.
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

        # Create an asset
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

        # Create an asset with zero residual value
        self.asset_zero_residual = Asset.objects.create(
            asset_tag="ASSET-002",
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
            asset_tag="ASSET-003",
            asset_name="Test Asset Equal Values",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("10000.00"),
            depreciation_rate=Decimal("10.00"),
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2030, 1, 1),
        )

        # Create an asset with residual value greater than purchase value
        self.asset_greater_residual = Asset.objects.create(
            asset_tag="ASSET-004",
            asset_name="Test Asset Greater Residual",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("12000.00"),
            depreciation_rate=Decimal("10.00"),
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2030, 1, 1),
        )

        # Set up API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_calculate_depreciable_amount_normal(self):
        """
        Test calculating depreciable amount for a normal asset.
        """
        # Calculate depreciable amount
        result = calculate_depreciable_amount(self.asset.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("1000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("9000.00"))

    def test_calculate_depreciable_amount_zero_residual(self):
        """
        Test calculating depreciable amount for an asset with zero residual value.
        """
        # Calculate depreciable amount
        result = calculate_depreciable_amount(self.asset_zero_residual.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_zero_residual.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("0.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("10000.00"))

    def test_calculate_depreciable_amount_equal_values(self):
        """
        Test calculating depreciable amount for an asset with residual value equal to purchase value.
        """
        # Calculate depreciable amount
        result = calculate_depreciable_amount(self.asset_equal_values.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_equal_values.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("10000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("0.00"))

    def test_calculate_depreciable_amount_greater_residual(self):
        """
        Test calculating depreciable amount for an asset with residual value greater than purchase value.
        """
        # Calculate depreciable amount
        result = calculate_depreciable_amount(self.asset_greater_residual.id)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_greater_residual.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("12000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("0.00"))

    def test_store_calculation_result(self):
        """
        Test storing calculation result.
        """
        # Calculate depreciable amount
        calculation_data = calculate_depreciable_amount(self.asset.id)

        # Store calculation result
        calculation = store_calculation_result(self.asset.id, calculation_data, self.user)

        # Check stored calculation
        self.assertEqual(calculation.asset, self.asset)
        self.assertEqual(calculation.asset_cost, Decimal("10000.00"))
        self.assertEqual(calculation.residual_value, Decimal("1000.00"))
        self.assertEqual(calculation.depreciable_amount, Decimal("9000.00"))
        self.assertEqual(calculation.depreciation_rate, Decimal("10.00"))
        self.assertEqual(calculation.created_by, self.user)

    def test_api_calculate_depreciable_amount(self):
        """
        Test API endpoint for calculating depreciable amount.
        """
        # Make API request
        url = reverse('depreciationcalculation-calculate-depreciable-amount')
        response = self.client.get(url, {'asset_id': str(self.asset.id)})

        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['assetId'], str(self.asset.id))
        self.assertEqual(Decimal(response.data['data']['assetCost']), Decimal("10000.00"))
        self.assertEqual(Decimal(response.data['data']['residualValue']), Decimal("1000.00"))
        self.assertEqual(Decimal(response.data['data']['depreciableAmount']), Decimal("9000.00"))

        # Check that calculation was stored
        self.assertTrue(DepreciationCalculation.objects.filter(asset=self.asset).exists())

    def test_api_calculate_depreciable_amount_invalid_asset(self):
        """
        Test API endpoint for calculating depreciable amount with invalid asset ID.
        """
        # Make API request with invalid asset ID
        url = reverse('depreciationcalculation-calculate-depreciable-amount')
        response = self.client.get(url, {'asset_id': str(uuid.uuid4())})

        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])