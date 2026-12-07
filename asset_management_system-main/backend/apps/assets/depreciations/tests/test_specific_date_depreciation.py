"""
Tests for specific date depreciation calculation.
"""
import uuid
from decimal import Decimal
from datetime import date, timedelta
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.assets.models import Asset
from apps.assets.depreciations.models import DepreciationCalculation
from apps.assets.depreciations.services.calculation_service import calculate_depreciation_for_date, store_calculation_result
from apps.company.models import Company
from apps.users.models import User


class SpecificDateDepreciationCalculationTests(TestCase):
    """
    Test cases for specific date depreciation calculation.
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
            expected_end_date=date(2035, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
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
            expected_end_date=date(2035, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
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
            expected_end_date=date(2035, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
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
            expected_end_date=date(2035, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
        )

        # Create an asset with opening balance
        self.asset_with_opening_balance = Asset.objects.create(
            asset_tag="ASSET-005",
            asset_name="Test Asset With Opening Balance",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("1000.00"),
            depreciation_rate=Decimal("10.00"),
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2035, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("500.00"),
        )

        # Set up API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_calculate_depreciation_for_date_normal(self):
        """
        Test calculating depreciation for a normal asset with a date after depreciation start date.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Calculate depreciation for date
        result = calculate_depreciation_for_date(self.asset.id, report_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("1000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("9000.00"))
        self.assertEqual(result["depreciationRate"], Decimal("10.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("900.00"))  # 9000 * 10%
        self.assertEqual(result["dailyDepreciation"], Decimal("900.00") / Decimal("365.00"))  # 900 / 365
        self.assertEqual(result["reportDate"], report_date)
        self.assertEqual(result["elapsedDays"], 365)  # 1 year
        self.assertEqual(result["periodDepreciation"], Decimal("900.00"))  # 900 / 365 * 365
        self.assertEqual(result["accumulatedDepreciation"], Decimal("900.00"))  # 0 + 900
        self.assertEqual(result["netBookValue"], Decimal("9100.00"))  # 10000 - 900

    def test_calculate_depreciation_for_date_before_start(self):
        """
        Test calculating depreciation for a date before depreciation start date.
        """
        # Set report date to before depreciation start date
        report_date = date(2024, 12, 31)
        
        # Calculate depreciation for date
        result = calculate_depreciation_for_date(self.asset.id, report_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["reportDate"], report_date)
        self.assertEqual(result["elapsedDays"], 0)  # No elapsed days
        self.assertEqual(result["accumulatedDepreciation"], Decimal("0.00"))  # No depreciation
        self.assertEqual(result["netBookValue"], Decimal("10000.00"))  # 10000 - 0

    def test_calculate_depreciation_for_date_after_end(self):
        """
        Test calculating depreciation for a date after expected end date.
        """
        # Set report date to after expected end date
        report_date = date(2036, 1, 1)
        
        # Calculate depreciation for date
        result = calculate_depreciation_for_date(self.asset.id, report_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["reportDate"], report_date)
        
        # Should be limited to days until expected end date (10 years = 3650 days)
        self.assertEqual(result["elapsedDays"], 3650)
        
        # 900 / 365 * 3650 = 9000 (full depreciable amount)
        self.assertEqual(result["periodDepreciation"], Decimal("9000.00"))
        self.assertEqual(result["accumulatedDepreciation"], Decimal("9000.00"))
        self.assertEqual(result["netBookValue"], Decimal("1000.00"))  # 10000 - 9000 = residual value

    def test_calculate_depreciation_for_date_zero_rate(self):
        """
        Test calculating depreciation for an asset with zero depreciation rate.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Calculate depreciation for date
        result = calculate_depreciation_for_date(self.asset_zero_rate.id, report_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_zero_rate.id))
        self.assertEqual(result["depreciationRate"], Decimal("0.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("0.00"))
        self.assertEqual(result["dailyDepreciation"], Decimal("0.00"))
        self.assertEqual(result["reportDate"], report_date)
        self.assertEqual(result["elapsedDays"], 365)  # 1 year
        self.assertEqual(result["periodDepreciation"], Decimal("0.00"))  # 0 * 365
        self.assertEqual(result["accumulatedDepreciation"], Decimal("0.00"))  # 0 + 0
        self.assertEqual(result["netBookValue"], Decimal("10000.00"))  # 10000 - 0

    def test_calculate_depreciation_for_date_zero_residual(self):
        """
        Test calculating depreciation for an asset with zero residual value.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Calculate depreciation for date
        result = calculate_depreciation_for_date(self.asset_zero_residual.id, report_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_zero_residual.id))
        self.assertEqual(result["residualValue"], Decimal("0.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("10000.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("1000.00"))  # 10000 * 10%
        self.assertEqual(result["dailyDepreciation"], Decimal("1000.00") / Decimal("365.00"))
        self.assertEqual(result["reportDate"], report_date)
        self.assertEqual(result["elapsedDays"], 365)  # 1 year
        self.assertEqual(result["periodDepreciation"], Decimal("1000.00"))  # 1000 / 365 * 365
        self.assertEqual(result["accumulatedDepreciation"], Decimal("1000.00"))  # 0 + 1000
        self.assertEqual(result["netBookValue"], Decimal("9000.00"))  # 10000 - 1000

    def test_calculate_depreciation_for_date_equal_values(self):
        """
        Test calculating depreciation for an asset with residual value equal to purchase value.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Calculate depreciation for date
        result = calculate_depreciation_for_date(self.asset_equal_values.id, report_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_equal_values.id))
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["residualValue"], Decimal("10000.00"))
        self.assertEqual(result["depreciableAmount"], Decimal("0.00"))
        self.assertEqual(result["annualDepreciation"], Decimal("0.00"))  # 0 * 10%
        self.assertEqual(result["dailyDepreciation"], Decimal("0.00"))
        self.assertEqual(result["reportDate"], report_date)
        self.assertEqual(result["elapsedDays"], 365)  # 1 year
        self.assertEqual(result["periodDepreciation"], Decimal("0.00"))  # 0 * 365
        self.assertEqual(result["accumulatedDepreciation"], Decimal("0.00"))  # 0 + 0
        self.assertEqual(result["netBookValue"], Decimal("10000.00"))  # 10000 - 0

    def test_calculate_depreciation_for_date_with_opening_balance(self):
        """
        Test calculating depreciation for an asset with accumulated depreciation opening balance.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Calculate depreciation for date
        result = calculate_depreciation_for_date(self.asset_with_opening_balance.id, report_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_with_opening_balance.id))
        self.assertEqual(result["reportDate"], report_date)
        self.assertEqual(result["elapsedDays"], 365)  # 1 year
        self.assertEqual(result["periodDepreciation"], Decimal("900.00"))  # 900 / 365 * 365
        
        # Opening balance + period depreciation
        self.assertEqual(result["accumulatedDepreciation"], Decimal("1400.00"))  # 500 + 900
        self.assertEqual(result["netBookValue"], Decimal("8600.00"))  # 10000 - 1400

    def test_store_calculation_result_with_specific_date_depreciation(self):
        """
        Test storing calculation result with specific date depreciation.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Calculate depreciation for date
        calculation_data = calculate_depreciation_for_date(self.asset.id, report_date)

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
        self.assertEqual(calculation.accumulated_depreciation, Decimal("900.00"))
        self.assertEqual(calculation.net_book_value, Decimal("9100.00"))
        self.assertEqual(calculation.created_by, self.user)

    def test_api_calculate_depreciation_for_date(self):
        """
        Test API endpoint for calculating depreciation for a specific date.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Make API request
        url = reverse('asset-depreciation-for-date', args=[str(self.asset.id)])
        response = self.client.get(url, {'report_date': report_date.isoformat()})

        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['assetId'], str(self.asset.id))
        self.assertEqual(Decimal(response.data['data']['assetCost']), Decimal("10000.00"))
        self.assertEqual(Decimal(response.data['data']['residualValue']), Decimal("1000.00"))
        self.assertEqual(Decimal(response.data['data']['depreciableAmount']), Decimal("9000.00"))
        self.assertEqual(Decimal(response.data['data']['depreciationRate']), Decimal("10.00"))
        self.assertEqual(Decimal(response.data['data']['annualDepreciation']), Decimal("900.00"))
        
        # Check specific date depreciation values
        self.assertEqual(response.data['data']['reportDate'], report_date.isoformat())
        self.assertEqual(response.data['data']['elapsedDays'], 365)
        self.assertEqual(Decimal(response.data['data']['periodDepreciation']), Decimal("900.00"))
        self.assertEqual(Decimal(response.data['data']['accumulatedDepreciation']), Decimal("900.00"))
        self.assertEqual(Decimal(response.data['data']['netBookValue']), Decimal("9100.00"))

        # Check that calculation was stored
        self.assertTrue(DepreciationCalculation.objects.filter(
            asset=self.asset, 
            accumulated_depreciation=Decimal("900.00"),
            net_book_value=Decimal("9100.00")
        ).exists())

    def test_api_calculate_depreciation_for_date_invalid_asset(self):
        """
        Test API endpoint for calculating depreciation for a specific date with invalid asset ID.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Make API request with invalid asset ID
        url = reverse('asset-depreciation-for-date', args=[str(uuid.uuid4())])
        response = self.client.get(url, {'report_date': report_date.isoformat()})

        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_api_calculate_depreciation_for_date_missing_report_date(self):
        """
        Test API endpoint for calculating depreciation for a specific date with missing report date.
        """
        # Make API request without report date
        url = reverse('asset-depreciation-for-date', args=[str(self.asset.id)])
        response = self.client.get(url)

        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_api_calculate_depreciation_for_date_future_report_date(self):
        """
        Test API endpoint for calculating depreciation for a specific date with future report date.
        """
        # Set report date to future
        future_date = date.today() + timedelta(days=30)
        
        # Make API request with future report date
        url = reverse('asset-depreciation-for-date', args=[str(self.asset.id)])
        response = self.client.get(url, {'report_date': future_date.isoformat()})

        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])