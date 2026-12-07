"""
Tests for Net Book Value (NBV) calculation.
"""
import uuid
from decimal import Decimal
from datetime import date, datetime, timedelta
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.assets.models import Asset
from apps.assets.depreciations.models import DepreciationCalculation, NBVHistory
from apps.assets.depreciations.services.calculation_service import (
    calculate_net_book_value,
    store_nbv_history,
    generate_nbv_projection,
    compare_actual_vs_projected_nbv
)
from apps.company.models import Company
from apps.users.models import User


class NetBookValueCalculationTests(TestCase):
    """
    Test cases for Net Book Value calculation.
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

    def test_calculate_net_book_value_normal(self):
        """
        Test calculating NBV for a normal asset with a date after depreciation start date.
        """
        # Set as_of_date to 1 year after depreciation start date
        as_of_date = date(2026, 1, 1)
        
        # Calculate NBV
        result = calculate_net_book_value(self.asset.id, as_of_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["assetName"], self.asset.asset_name)
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["totalDepreciation"], Decimal("900.00"))  # 9000 * 10% = 900
        self.assertEqual(result["netBookValue"], Decimal("9100.00"))  # 10000 - 900
        self.assertEqual(result["asOfDate"], as_of_date)
        self.assertIsInstance(result["calculationDate"], datetime)

    def test_calculate_net_book_value_before_start(self):
        """
        Test calculating NBV for a date before depreciation start date.
        """
        # Set as_of_date to before depreciation start date
        as_of_date = date(2024, 12, 31)
        
        # Calculate NBV
        result = calculate_net_book_value(self.asset.id, as_of_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["assetName"], self.asset.asset_name)
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["totalDepreciation"], Decimal("0.00"))  # No depreciation before start date
        self.assertEqual(result["netBookValue"], Decimal("10000.00"))  # 10000 - 0
        self.assertEqual(result["asOfDate"], as_of_date)

    def test_calculate_net_book_value_after_end(self):
        """
        Test calculating NBV for a date after expected end date.
        """
        # Set as_of_date to after expected end date
        as_of_date = date(2036, 1, 1)
        
        # Calculate NBV
        result = calculate_net_book_value(self.asset.id, as_of_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["assetName"], self.asset.asset_name)
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["totalDepreciation"], Decimal("9000.00"))  # Full depreciable amount
        self.assertEqual(result["netBookValue"], Decimal("1000.00"))  # 10000 - 9000 = residual value
        self.assertEqual(result["asOfDate"], as_of_date)

    def test_calculate_net_book_value_zero_rate(self):
        """
        Test calculating NBV for an asset with zero depreciation rate.
        """
        # Set as_of_date to 1 year after depreciation start date
        as_of_date = date(2026, 1, 1)
        
        # Calculate NBV
        result = calculate_net_book_value(self.asset_zero_rate.id, as_of_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_zero_rate.id))
        self.assertEqual(result["assetName"], self.asset_zero_rate.asset_name)
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["totalDepreciation"], Decimal("0.00"))  # No depreciation with zero rate
        self.assertEqual(result["netBookValue"], Decimal("10000.00"))  # 10000 - 0
        self.assertEqual(result["asOfDate"], as_of_date)

    def test_calculate_net_book_value_with_opening_balance(self):
        """
        Test calculating NBV for an asset with accumulated depreciation opening balance.
        """
        # Set as_of_date to 1 year after depreciation start date
        as_of_date = date(2026, 1, 1)
        
        # Calculate NBV
        result = calculate_net_book_value(self.asset_with_opening_balance.id, as_of_date)

        # Check result
        self.assertEqual(result["assetId"], str(self.asset_with_opening_balance.id))
        self.assertEqual(result["assetName"], self.asset_with_opening_balance.asset_name)
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["totalDepreciation"], Decimal("1400.00"))  # 500 + 900
        self.assertEqual(result["netBookValue"], Decimal("8600.00"))  # 10000 - 1400
        self.assertEqual(result["asOfDate"], as_of_date)
        
    def test_residual_value_protection(self):
        """
        Test that NBV never falls below residual value.
        """
        # Create an asset with high depreciation rate to quickly reach residual value
        asset_high_rate = Asset.objects.create(
            asset_tag="ASSET-006",
            asset_name="Test Asset High Rate",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("8000.00"),  # High residual value
            depreciation_rate=Decimal("50.00"),  # High depreciation rate
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2027, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
        )
        
        # Set as_of_date to 1 year after depreciation start date
        # With 50% depreciation rate, the calculated NBV would be 5000.00
        # But with residual value protection, it should be 8000.00
        as_of_date = date(2026, 1, 1)
        
        # Calculate NBV
        result = calculate_net_book_value(asset_high_rate.id, as_of_date)
        
        # Check result
        self.assertEqual(result["assetId"], str(asset_high_rate.id))
        self.assertEqual(result["assetName"], asset_high_rate.asset_name)
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        self.assertEqual(result["totalDepreciation"], Decimal("5000.00"))  # 10000 * 50% = 5000
        self.assertEqual(result["calculatedNBV"], Decimal("5000.00"))  # 10000 - 5000 = 5000
        self.assertEqual(result["residualValue"], Decimal("8000.00"))
        self.assertEqual(result["netBookValue"], Decimal("8000.00"))  # Protected at residual value
        self.assertTrue(result["residualValueReached"])
        self.assertEqual(result["asOfDate"], as_of_date)
        
    def test_point_in_time_nbv_future_date(self):
        """
        Test calculating NBV for a future date.
        """
        # Current date is 2025-10-01 (from environment_details)
        # Set as_of_date to 2 years in the future
        as_of_date = date(2027, 10, 1)
        
        # Calculate NBV
        result = calculate_net_book_value(self.asset.id, as_of_date)
        
        # Check result
        self.assertEqual(result["assetId"], str(self.asset.id))
        self.assertEqual(result["assetName"], self.asset.asset_name)
        self.assertEqual(result["assetCost"], Decimal("10000.00"))
        # Approximately 2.75 years of depreciation (from 2025-01-01 to 2027-10-01)
        # 9000 * 10% * 2.75 = 2475
        self.assertGreater(result["totalDepreciation"], Decimal("2400.00"))
        self.assertLess(result["totalDepreciation"], Decimal("2500.00"))
        # 10000 - totalDepreciation
        self.assertGreater(result["netBookValue"], Decimal("7500.00"))
        self.assertLess(result["netBookValue"], Decimal("7600.00"))
        self.assertEqual(result["asOfDate"], as_of_date)


    def test_store_nbv_history(self):
        """
        Test storing NBV calculation result in history.
        """
        # Set as_of_date to 1 year after depreciation start date
        as_of_date = date(2026, 1, 1)
        
        # Calculate NBV
        nbv_data = calculate_net_book_value(self.asset.id, as_of_date)
        
        # Store NBV history
        history = store_nbv_history(self.asset.id, nbv_data, self.user)
        
        # Check stored history
        self.assertEqual(history.asset, self.asset)
        self.assertEqual(history.as_of_date, as_of_date)
        self.assertEqual(history.asset_cost, Decimal("10000.00"))
        self.assertEqual(history.total_depreciation, Decimal("900.00"))
        self.assertEqual(history.residual_value, Decimal("1000.00"))
        self.assertEqual(history.residual_value_reached, False)
        self.assertEqual(history.net_book_value, Decimal("9100.00"))
        self.assertEqual(history.created_by, self.user)

    def test_api_calculate_net_book_value(self):
        """
        Test API endpoint for calculating NBV.
        """
        # Set as_of_date to 1 year after depreciation start date
        as_of_date = date(2026, 1, 1)
        
        # Make API request
        url = reverse('asset-nbv', args=[str(self.asset.id)])
        response = self.client.get(url, {'as_of_date': as_of_date.isoformat()})
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['assetId'], str(self.asset.id))
        self.assertEqual(response.data['data']['assetName'], self.asset.asset_name)
        self.assertEqual(Decimal(response.data['data']['assetCost']), Decimal("10000.00"))
        self.assertEqual(Decimal(response.data['data']['totalDepreciation']), Decimal("900.00"))
        self.assertEqual(Decimal(response.data['data']['netBookValue']), Decimal("9100.00"))
        self.assertEqual(response.data['data']['asOfDate'], as_of_date.isoformat())
        
        # Check that NBV history was stored
        self.assertTrue(NBVHistory.objects.filter(
            asset=self.asset,
            as_of_date=as_of_date,
            asset_cost=Decimal("10000.00"),
            total_depreciation=Decimal("900.00"),
            net_book_value=Decimal("9100.00")
        ).exists())

    def test_api_calculate_net_book_value_invalid_asset(self):
        """
        Test API endpoint for calculating NBV with invalid asset ID.
        """
        # Set as_of_date to 1 year after depreciation start date
        as_of_date = date(2026, 1, 1)
        
        # Make API request with invalid asset ID
        url = reverse('asset-nbv', args=[str(uuid.uuid4())])
        response = self.client.get(url, {'as_of_date': as_of_date.isoformat()})
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_api_calculate_net_book_value_future_date(self):
        """
        Test API endpoint for calculating NBV with future date.
        """
        # Set as_of_date to future
        future_date = date.today() + timedelta(days=30)
        
        # Make API request with future date
        url = reverse('asset-nbv', args=[str(self.asset.id)])
        response = self.client.get(url, {'as_of_date': future_date.isoformat()})
        
        # Check response - should now be successful with point-in-time calculation
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['asOfDate'], future_date.isoformat())

    def test_api_residual_value_protection(self):
        """
        Test API endpoint for calculating NBV with residual value protection.
        """
        # Create an asset with high depreciation rate to quickly reach residual value
        asset_high_rate = Asset.objects.create(
            asset_tag="ASSET-007",
            asset_name="Test Asset High Rate API",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("8000.00"),  # High residual value
            depreciation_rate=Decimal("50.00"),  # High depreciation rate
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2027, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
        )
        
        # Set as_of_date to 1 year after depreciation start date
        as_of_date = date(2026, 1, 1)
        
        # Make API request
        url = reverse('asset-nbv', args=[str(asset_high_rate.id)])
        response = self.client.get(url, {'as_of_date': as_of_date.isoformat()})
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['assetId'], str(asset_high_rate.id))
        self.assertEqual(response.data['data']['assetName'], asset_high_rate.asset_name)
        self.assertEqual(Decimal(response.data['data']['assetCost']), Decimal("10000.00"))
        self.assertEqual(Decimal(response.data['data']['totalDepreciation']), Decimal("5000.00"))
        self.assertEqual(Decimal(response.data['data']['residualValue']), Decimal("8000.00"))
        self.assertEqual(Decimal(response.data['data']['netBookValue']), Decimal("8000.00"))  # Protected at residual value
        self.assertTrue(response.data['data']['residualValueReached'])
        self.assertEqual(response.data['data']['asOfDate'], as_of_date.isoformat())
        
        # Check that NBV history was stored with residual value protection
        self.assertTrue(NBVHistory.objects.filter(
            asset=asset_high_rate,
            as_of_date=as_of_date,
            asset_cost=Decimal("10000.00"),
            total_depreciation=Decimal("5000.00"),
            residual_value=Decimal("8000.00"),
            residual_value_reached=True,
            net_book_value=Decimal("8000.00")
        ).exists())
    
    def test_api_batch_calculate_net_book_value(self):
        """
        Test API endpoint for batch calculating NBV.
        """
        # Set as_of_date to 1 year after depreciation start date
        as_of_date = date(2026, 1, 1)
        
        # Make API request
        url = reverse('asset-nbv-batch')
        data = {
            'asset_ids': [str(self.asset.id), str(self.asset_zero_rate.id), str(self.asset_with_opening_balance.id)],
            'as_of_date': as_of_date.isoformat()
        }
        response = self.client.post(url, data, format='json')
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(len(response.data['data']['assets']), 3)
        self.assertEqual(response.data['data']['asOfDate'], as_of_date.isoformat())
        
        # Check that NBV history was stored for each asset
        for asset_id in [self.asset.id, self.asset_zero_rate.id, self.asset_with_opening_balance.id]:
            self.assertTrue(NBVHistory.objects.filter(
                asset_id=asset_id,
                as_of_date=as_of_date
            ).exists())

    def test_api_batch_calculate_net_book_value_invalid_assets(self):
        """
        Test API endpoint for batch calculating NBV with invalid asset IDs.
        """
        # Set as_of_date to 1 year after depreciation start date
        as_of_date = date(2026, 1, 1)
        
        # Make API request with invalid asset IDs
        url = reverse('asset-nbv-batch')
        data = {
            'asset_ids': [str(uuid.uuid4()), str(uuid.uuid4())],
            'as_of_date': as_of_date.isoformat()
        }
        response = self.client.post(url, data, format='json')
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_api_nbv_history(self):
        """
        Test API endpoint for retrieving NBV history.
        """
        # Create some NBV history records
        as_of_date1 = date(2026, 1, 1)
        as_of_date2 = date(2027, 1, 1)
        
        # Calculate and store NBV for different dates
        nbv_data1 = calculate_net_book_value(self.asset.id, as_of_date1)
        store_nbv_history(self.asset.id, nbv_data1, self.user)
        
        nbv_data2 = calculate_net_book_value(self.asset.id, as_of_date2)
        store_nbv_history(self.asset.id, nbv_data2, self.user)
        
        # Make API request
        url = reverse('nbv-history-list')
        response = self.client.get(url, {'asset_id': str(self.asset.id)})
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(len(response.data['data']), 2)
        
        # Check that history records are returned in descending order by calculation_date
        self.assertEqual(response.data['data'][0]['as_of_date'], as_of_date2.isoformat())
        self.assertEqual(response.data['data'][1]['as_of_date'], as_of_date1.isoformat())

    def test_api_nbv_history_export(self):
        """
        Test API endpoint for exporting NBV history.
        """
        # Create some NBV history records
        as_of_date1 = date(2026, 1, 1)
        as_of_date2 = date(2027, 1, 1)
        
        # Calculate and store NBV for different dates
        nbv_data1 = calculate_net_book_value(self.asset.id, as_of_date1)
        store_nbv_history(self.asset.id, nbv_data1, self.user)
        
        nbv_data2 = calculate_net_book_value(self.asset.id, as_of_date2)
        store_nbv_history(self.asset.id, nbv_data2, self.user)
        
        # Make API request
        url = reverse('nbv-history-export')
        response = self.client.get(url, {'asset_id': str(self.asset.id)})
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'text/csv')
        self.assertTrue('attachment; filename=' in response['Content-Disposition'])
        
        # Check CSV content
        content = response.content.decode('utf-8')
        self.assertTrue('Calculation Date' in content)
        self.assertTrue('As Of Date' in content)
        self.assertTrue('Asset Cost' in content)
        self.assertTrue('Total Depreciation' in content)
        self.assertTrue('Residual Value' in content)
        self.assertTrue('Residual Value Reached' in content)
        self.assertTrue('Net Book Value' in content)
        self.assertTrue('2026-01-01' in content)
        self.assertTrue('2027-01-01' in content)
    
    def test_generate_nbv_projection(self):
        """
        Test generating NBV projection for an asset.
        """
        # Set start_date to depreciation start date
        start_date = self.asset.depreciation_start_date
        
        # Set end_date to 2 years after depreciation start date
        end_date = date(start_date.year + 2, start_date.month, start_date.day)
        
        # Generate projection with monthly interval
        projection_result = generate_nbv_projection(
            asset_id=self.asset.id,
            interval='monthly',
            start_date=start_date,
            end_date=end_date
        )
        
        # Check result
        self.assertEqual(projection_result["assetId"], str(self.asset.id))
        self.assertEqual(projection_result["assetName"], self.asset.asset_name)
        self.assertEqual(projection_result["interval"], 'monthly')
        self.assertEqual(projection_result["startDate"], start_date)
        self.assertEqual(projection_result["endDate"], end_date)
        self.assertEqual(projection_result["residualValue"], Decimal("1000.00"))
        
        # Check projection points
        self.assertEqual(len(projection_result["projectionPoints"]), 25)  # 24 months + start date
        
        # Check first projection point (start date)
        first_point = projection_result["projectionPoints"][0]
        self.assertEqual(first_point["date"], start_date)
        self.assertEqual(first_point["assetCost"], Decimal("10000.00"))
        self.assertEqual(first_point["totalDepreciation"], Decimal("0.00"))
        self.assertEqual(first_point["netBookValue"], Decimal("10000.00"))
        self.assertFalse(first_point["residualValueReached"])
        
        # Check last projection point (end date)
        last_point = projection_result["projectionPoints"][-1]
        self.assertEqual(last_point["date"], end_date)
        self.assertEqual(last_point["assetCost"], Decimal("10000.00"))
        self.assertGreater(last_point["totalDepreciation"], Decimal("1800.00"))  # Approximately 2 years of depreciation
        self.assertLess(last_point["netBookValue"], Decimal("8200.00"))
        self.assertFalse(last_point["residualValueReached"])
    
    def test_generate_nbv_projection_quarterly(self):
        """
        Test generating NBV projection with quarterly interval.
        """
        # Set start_date to depreciation start date
        start_date = self.asset.depreciation_start_date
        
        # Set end_date to 2 years after depreciation start date
        end_date = date(start_date.year + 2, start_date.month, start_date.day)
        
        # Generate projection with quarterly interval
        projection_result = generate_nbv_projection(
            asset_id=self.asset.id,
            interval='quarterly',
            start_date=start_date,
            end_date=end_date
        )
        
        # Check result
        self.assertEqual(projection_result["interval"], 'quarterly')
        
        # Check projection points
        self.assertEqual(len(projection_result["projectionPoints"]), 9)  # 8 quarters + start date
    
    def test_generate_nbv_projection_yearly(self):
        """
        Test generating NBV projection with yearly interval.
        """
        # Set start_date to depreciation start date
        start_date = self.asset.depreciation_start_date
        
        # Set end_date to 5 years after depreciation start date
        end_date = date(start_date.year + 5, start_date.month, start_date.day)
        
        # Generate projection with yearly interval
        projection_result = generate_nbv_projection(
            asset_id=self.asset.id,
            interval='yearly',
            start_date=start_date,
            end_date=end_date
        )
        
        # Check result
        self.assertEqual(projection_result["interval"], 'yearly')
        
        # Check projection points
        self.assertEqual(len(projection_result["projectionPoints"]), 6)  # 5 years + start date
    
    def test_generate_nbv_projection_residual_value_reached(self):
        """
        Test generating NBV projection where residual value is reached.
        """
        # Create an asset with high depreciation rate to quickly reach residual value
        asset_high_rate = Asset.objects.create(
            asset_tag="ASSET-008",
            asset_name="Test Asset High Rate Projection",
            company=self.company,
            purchase_value=Decimal("10000.00"),
            residual_value=Decimal("8000.00"),  # High residual value
            depreciation_rate=Decimal("50.00"),  # High depreciation rate
            depreciation_start_date=date(2025, 1, 1),
            expected_end_date=date(2027, 1, 1),
            accumulated_depreciation_opening_balance=Decimal("0.00"),
        )
        
        # Set start_date to depreciation start date
        start_date = asset_high_rate.depreciation_start_date
        
        # Set end_date to 2 years after depreciation start date
        end_date = date(start_date.year + 2, start_date.month, start_date.day)
        
        # Generate projection
        projection_result = generate_nbv_projection(
            asset_id=asset_high_rate.id,
            interval='quarterly',
            start_date=start_date,
            end_date=end_date
        )
        
        # Check result
        self.assertEqual(projection_result["assetId"], str(asset_high_rate.id))
        self.assertEqual(projection_result["residualValue"], Decimal("8000.00"))
        self.assertIsNotNone(projection_result["residualValueReachedDate"])
        
        # Check that residual value is reached in some projection points
        residual_value_reached_points = [
            point for point in projection_result["projectionPoints"]
            if point["residualValueReached"]
        ]
        self.assertGreater(len(residual_value_reached_points), 0)
        
        # Check that all points after residual value is reached have NBV equal to residual value
        for point in residual_value_reached_points:
            self.assertEqual(point["netBookValue"], Decimal("8000.00"))
    
    def test_api_generate_nbv_projection(self):
        """
        Test API endpoint for generating NBV projection.
        """
        # Set start_date to depreciation start date
        start_date = self.asset.depreciation_start_date
        
        # Set end_date to 2 years after depreciation start date
        end_date = date(start_date.year + 2, start_date.month, start_date.day)
        
        # Make API request
        url = reverse('asset-nbv-projection')
        response = self.client.get(url, {
            'asset_id': str(self.asset.id),
            'interval': 'monthly',
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat()
        })
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['assetId'], str(self.asset.id))
        self.assertEqual(response.data['data']['interval'], 'monthly')
        self.assertEqual(response.data['data']['startDate'], start_date.isoformat())
        self.assertEqual(response.data['data']['endDate'], end_date.isoformat())
        self.assertEqual(len(response.data['data']['projectionPoints']), 25)  # 24 months + start date
    
    def test_compare_actual_vs_projected_nbv(self):
        """
        Test comparing actual vs. projected NBV.
        """
        # Create some NBV history records
        as_of_date1 = date(2026, 1, 1)
        as_of_date2 = date(2027, 1, 1)
        
        # Calculate and store NBV for different dates
        nbv_data1 = calculate_net_book_value(self.asset.id, as_of_date1)
        store_nbv_history(self.asset.id, nbv_data1, self.user)
        
        nbv_data2 = calculate_net_book_value(self.asset.id, as_of_date2)
        store_nbv_history(self.asset.id, nbv_data2, self.user)
        
        # Set projection_date to first NBV history date
        projection_date = as_of_date1
        
        # Set as_of_date to last NBV history date
        as_of_date = as_of_date2
        
        # Compare actual vs. projected NBV
        comparison_result = compare_actual_vs_projected_nbv(
            asset_id=self.asset.id,
            projection_date=projection_date,
            as_of_date=as_of_date
        )
        
        # Check result
        self.assertEqual(comparison_result["assetId"], str(self.asset.id))
        self.assertEqual(comparison_result["assetName"], self.asset.asset_name)
        self.assertEqual(comparison_result["projectionDate"], projection_date)
        self.assertEqual(comparison_result["asOfDate"], as_of_date)
        
        # Check projection parameters
        self.assertEqual(comparison_result["projectionParameters"]["depreciationRate"], self.asset.depreciation_rate)
        self.assertEqual(comparison_result["projectionParameters"]["depreciationStartDate"], self.asset.depreciation_start_date)
        
        # Check comparison data
        self.assertGreater(len(comparison_result["comparisonData"]), 0)
        
        # Check variance analysis
        self.assertIsInstance(comparison_result["varianceAnalysis"], list)
    
    def test_api_compare_actual_vs_projected_nbv(self):
        """
        Test API endpoint for comparing actual vs. projected NBV.
        """
        # Create some NBV history records
        as_of_date1 = date(2026, 1, 1)
        as_of_date2 = date(2027, 1, 1)
        
        # Calculate and store NBV for different dates
        nbv_data1 = calculate_net_book_value(self.asset.id, as_of_date1)
        store_nbv_history(self.asset.id, nbv_data1, self.user)
        
        nbv_data2 = calculate_net_book_value(self.asset.id, as_of_date2)
        store_nbv_history(self.asset.id, nbv_data2, self.user)
        
        # Make API request
        url = reverse('asset-nbv-comparison')
        response = self.client.get(url, {
            'asset_id': str(self.asset.id),
            'projection_date': as_of_date1.isoformat(),
            'as_of_date': as_of_date2.isoformat()
        })
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['assetId'], str(self.asset.id))
        self.assertEqual(response.data['data']['projectionDate'], as_of_date1.isoformat())
        self.assertEqual(response.data['data']['asOfDate'], as_of_date2.isoformat())
        self.assertGreater(len(response.data['data']['comparisonData']), 0)
        self.assertIsInstance(response.data['data']['varianceAnalysis'], list)