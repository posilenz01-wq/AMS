"""
Tests for depreciation recalculation functionality.
"""
import uuid
from decimal import Decimal
from datetime import date, timedelta
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.assets.models import Asset
from apps.assets.depreciations.models import DepreciationCalculation, DepreciationParametersHistory
from apps.assets.depreciations.services.calculation_service import (
    recalculate_depreciation_after_parameter_changes,
    store_calculation_result
)
from apps.company.models import Company
from apps.users.models import User


class DepreciationRecalculationTests(TestCase):
    """
    Test cases for depreciation recalculation functionality.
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

        # Set up API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_recalculate_depreciation_after_parameter_changes(self):
        """
        Test recalculating depreciation after parameter changes.
        """
        # Define old and new parameters
        old_parameters = {
            'depreciation_rate': Decimal("10.00"),
            'depreciation_start_date': date(2025, 1, 1),
            'expected_end_date': date(2035, 1, 1),
            'residual_value': Decimal("1000.00"),
            'accumulated_depreciation_opening_balance': Decimal("0.00")
        }
        
        new_parameters = {
            'depreciation_rate': Decimal("15.00"),
            'residual_value': Decimal("500.00")
        }
        
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Recalculate depreciation
        result = recalculate_depreciation_after_parameter_changes(
            asset_id=self.asset.id,
            old_parameters=old_parameters,
            new_parameters=new_parameters,
            report_date=report_date
        )
        
        # Check result structure
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["assetName"], "Test Asset")
        self.assertEqual(result["reportDate"], report_date)
        
        # Check old parameters
        self.assertEqual(result["oldParameters"]["depreciationRate"], Decimal("10.00"))
        self.assertEqual(result["oldParameters"]["residualValue"], Decimal("1000.00"))
        
        # Check new parameters
        self.assertEqual(result["newParameters"]["depreciationRate"], Decimal("15.00"))
        self.assertEqual(result["newParameters"]["residualValue"], Decimal("500.00"))
        
        # Check old calculation
        self.assertEqual(result["oldCalculation"]["depreciableAmount"], Decimal("9000.00"))  # 10000 - 1000
        self.assertEqual(result["oldCalculation"]["annualDepreciation"], Decimal("900.00"))  # 9000 * 10%
        self.assertEqual(result["oldCalculation"]["periodDepreciation"], Decimal("900.00"))  # 900 / 365 * 365
        self.assertEqual(result["oldCalculation"]["accumulatedDepreciation"], Decimal("900.00"))  # 0 + 900
        self.assertEqual(result["oldCalculation"]["netBookValue"], Decimal("9100.00"))  # 10000 - 900
        
        # Check new calculation
        self.assertEqual(result["newCalculation"]["depreciableAmount"], Decimal("9500.00"))  # 10000 - 500
        self.assertEqual(result["newCalculation"]["annualDepreciation"], Decimal("1425.00"))  # 9500 * 15%
        self.assertEqual(result["newCalculation"]["periodDepreciation"], Decimal("1425.00"))  # 1425 / 365 * 365
        self.assertEqual(result["newCalculation"]["accumulatedDepreciation"], Decimal("1425.00"))  # 0 + 1425
        self.assertEqual(result["newCalculation"]["netBookValue"], Decimal("8575.00"))  # 10000 - 1425
        
        # Check differences
        self.assertEqual(result["differences"]["depreciableAmount"], Decimal("500.00"))  # 9500 - 9000
        self.assertEqual(result["differences"]["annualDepreciation"], Decimal("525.00"))  # 1425 - 900
        self.assertEqual(result["differences"]["periodDepreciation"], Decimal("525.00"))  # 1425 - 900
        self.assertEqual(result["differences"]["accumulatedDepreciation"], Decimal("525.00"))  # 1425 - 900
        self.assertEqual(result["differences"]["netBookValue"], Decimal("-525.00"))  # 8575 - 9100

    def test_recalculate_depreciation_with_no_changes(self):
        """
        Test recalculating depreciation with no parameter changes.
        """
        # Define old and new parameters (same values)
        old_parameters = {
            'depreciation_rate': Decimal("10.00"),
            'depreciation_start_date': date(2025, 1, 1),
            'expected_end_date': date(2035, 1, 1),
            'residual_value': Decimal("1000.00"),
            'accumulated_depreciation_opening_balance': Decimal("0.00")
        }
        
        new_parameters = {}  # No changes
        
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Recalculate depreciation
        result = recalculate_depreciation_after_parameter_changes(
            asset_id=self.asset.id,
            old_parameters=old_parameters,
            new_parameters=new_parameters,
            report_date=report_date
        )
        
        # Check differences (should all be zero)
        self.assertEqual(result["differences"]["depreciableAmount"], Decimal("0.00"))
        self.assertEqual(result["differences"]["annualDepreciation"], Decimal("0.00"))
        self.assertEqual(result["differences"]["periodDepreciation"], Decimal("0.00"))
        self.assertEqual(result["differences"]["accumulatedDepreciation"], Decimal("0.00"))
        self.assertEqual(result["differences"]["netBookValue"], Decimal("0.00"))

    def test_api_preview_recalculation(self):
        """
        Test API endpoint for previewing depreciation recalculation.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Define new parameters
        data = {
            'depreciation_rate': "15.00",
            'residual_value': "500.00",
            'report_date': report_date.isoformat()
        }
        
        # Make API request
        url = reverse('depreciation-parameters-recalculation-preview', args=[str(self.asset.id)])
        response = self.client.post(url, data, format='json')
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        
        # Check result structure
        self.assertEqual(response.data['data']['assetId'], str(self.asset.id))
        self.assertEqual(response.data['data']['assetName'], "Test Asset")
        self.assertEqual(response.data['data']['reportDate'], report_date.isoformat())
        
        # Check old parameters
        self.assertEqual(Decimal(response.data['data']['oldParameters']['depreciationRate']), Decimal("10.00"))
        self.assertEqual(Decimal(response.data['data']['oldParameters']['residualValue']), Decimal("1000.00"))
        
        # Check new parameters
        self.assertEqual(Decimal(response.data['data']['newParameters']['depreciationRate']), Decimal("15.00"))
        self.assertEqual(Decimal(response.data['data']['newParameters']['residualValue']), Decimal("500.00"))
        
        # Check differences
        self.assertEqual(Decimal(response.data['data']['differences']['depreciableAmount']), Decimal("500.00"))
        self.assertEqual(Decimal(response.data['data']['differences']['annualDepreciation']), Decimal("525.00"))
        
        # Check that no parameters were actually updated
        asset = Asset.objects.get(pk=self.asset.id)
        self.assertEqual(asset.depreciation_rate, Decimal("10.00"))
        self.assertEqual(asset.residual_value, Decimal("1000.00"))
        
        # Check that no history record was created
        self.assertEqual(DepreciationParametersHistory.objects.filter(asset=self.asset).count(), 0)

    def test_api_confirm_recalculation(self):
        """
        Test API endpoint for confirming depreciation recalculation.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Define new parameters
        data = {
            'depreciation_rate': "15.00",
            'residual_value': "500.00",
            'report_date': report_date.isoformat(),
            'change_reason': "Testing parameter changes"
        }
        
        # Make API request
        url = reverse('depreciation-parameters-recalculation-confirm', args=[str(self.asset.id)])
        response = self.client.post(url, data, format='json')
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        
        # Check that parameters were updated
        asset = Asset.objects.get(pk=self.asset.id)
        self.assertEqual(asset.depreciation_rate, Decimal("15.00"))
        self.assertEqual(asset.residual_value, Decimal("500.00"))
        
        # Check that history record was created
        history = DepreciationParametersHistory.objects.filter(asset=self.asset).first()
        self.assertIsNotNone(history)
        self.assertEqual(history.previous_depreciation_rate, Decimal("10.00"))
        self.assertEqual(history.previous_residual_value, Decimal("1000.00"))
        self.assertEqual(history.depreciation_rate, Decimal("15.00"))
        self.assertEqual(history.residual_value, Decimal("500.00"))
        self.assertEqual(history.change_reason, "Testing parameter changes")
        
        # Check that calculation was stored
        calculation = DepreciationCalculation.objects.filter(
            asset=self.asset,
            depreciation_rate=Decimal("15.00"),
            residual_value=Decimal("500.00")
        ).first()
        self.assertIsNotNone(calculation)
        self.assertEqual(calculation.depreciable_amount, Decimal("9500.00"))
        self.assertEqual(calculation.annual_depreciation, Decimal("1425.00"))
        self.assertEqual(calculation.accumulated_depreciation, Decimal("1425.00"))
        self.assertEqual(calculation.net_book_value, Decimal("8575.00"))

    def test_api_recalculation_invalid_asset(self):
        """
        Test API endpoints for recalculation with invalid asset ID.
        """
        # Set report date to 1 year after depreciation start date
        report_date = date(2026, 1, 1)
        
        # Define new parameters
        data = {
            'depreciation_rate': "15.00",
            'residual_value': "500.00",
            'report_date': report_date.isoformat()
        }
        
        # Test preview endpoint
        url = reverse('depreciation-parameters-recalculation-preview', args=[str(uuid.uuid4())])
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        
        # Test confirm endpoint
        url = reverse('depreciation-parameters-recalculation-confirm', args=[str(uuid.uuid4())])
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_api_recalculation_invalid_parameters(self):
        """
        Test API endpoints for recalculation with invalid parameters.
        """
        # Define invalid parameters (negative depreciation rate)
        data = {
            'depreciation_rate': "-15.00",
            'residual_value': "500.00"
        }
        
        # Test preview endpoint
        url = reverse('depreciation-parameters-recalculation-preview', args=[str(self.asset.id)])
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        
        # Test confirm endpoint
        url = reverse('depreciation-parameters-recalculation-confirm', args=[str(self.asset.id)])
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_automatic_recalculation_on_parameter_update(self):
        """
        Test automatic recalculation when updating depreciation parameters.
        """
        # Get initial calculation count
        initial_count = DepreciationCalculation.objects.filter(asset=self.asset).count()
        
        # Update depreciation parameters
        data = {
            'depreciation_rate': "15.00",
            'residual_value': "500.00",
            'change_reason': "Testing automatic recalculation"
        }
        
        # Make API request to update parameters
        url = reverse('depreciation-parameters-detail', args=[str(self.asset.id)])
        response = self.client.put(url, data, format='json')
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        
        # Check that parameters were updated
        asset = Asset.objects.get(pk=self.asset.id)
        self.assertEqual(asset.depreciation_rate, Decimal("15.00"))
        self.assertEqual(asset.residual_value, Decimal("500.00"))
        
        # Check that history record was created
        history = DepreciationParametersHistory.objects.filter(asset=self.asset).first()
        self.assertIsNotNone(history)
        
        # Check that a new calculation was stored (automatic recalculation)
        new_count = DepreciationCalculation.objects.filter(asset=self.asset).count()
        self.assertEqual(new_count, initial_count + 1)
        
        # Check the latest calculation
        calculation = DepreciationCalculation.objects.filter(asset=self.asset).latest('created_at')
        self.assertEqual(calculation.depreciation_rate, Decimal("15.00"))
        self.assertEqual(calculation.residual_value, Decimal("500.00"))
        self.assertEqual(calculation.depreciable_amount, Decimal("9500.00"))  # 10000 - 500