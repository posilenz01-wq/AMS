"""
Tests for the depreciation parameters history API endpoints.
"""
import uuid
import csv
from io import StringIO
from decimal import Decimal
from datetime import date, timedelta
import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.assets.models import Asset
from apps.assets.depreciations.models import DepreciationParametersHistory


@pytest.mark.django_db
class TestDepreciationParametersHistoryAPI:
    """
    Test class for depreciation parameters history API endpoints.
    """

    def test_list_depreciation_parameters_history(self, api_client, asset_factory, user_factory):
        """
        Test listing depreciation parameters history for an asset.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Create an asset
        asset = asset_factory(company=user.company)
        
        # Create some history records
        history1 = DepreciationParametersHistory.objects.create(
            asset=asset,
            depreciation_rate=Decimal('10.00'),
            depreciation_start_date=date.today(),
            expected_end_date=date.today() + timedelta(days=365 * 10),
            residual_value=Decimal('1000.00'),
            accumulated_depreciation_opening_balance=Decimal('0.00'),
            change_reason='Initial setup',
            created_by=user
        )
        
        history2 = DepreciationParametersHistory.objects.create(
            asset=asset,
            depreciation_rate=Decimal('15.00'),
            depreciation_start_date=date.today(),
            expected_end_date=date.today() + timedelta(days=365 * 7),
            residual_value=Decimal('800.00'),
            accumulated_depreciation_opening_balance=Decimal('0.00'),
            change_reason='Updated parameters',
            created_by=user
        )
        
        # Get the history list
        url = reverse('depreciation-parameters-history-list')
        response = api_client.get(f"{url}?asset_id={asset.id}")
        
        # Check the response
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert len(response.data['data']) == 2
        
        # Check that the history records are returned in the correct order (newest first)
        assert response.data['data'][0]['id'] == str(history2.id)
        assert response.data['data'][1]['id'] == str(history1.id)
    
    def test_list_depreciation_parameters_history_without_asset_id(self, api_client, user_factory):
        """
        Test listing depreciation parameters history without providing an asset ID.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Get the history list without asset_id
        url = reverse('depreciation-parameters-history-list')
        response = api_client.get(url)
        
        # Check the response
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['success'] is False
        assert 'Asset ID is required' in response.data['message']
    
    def test_list_depreciation_parameters_history_nonexistent_asset(self, api_client, user_factory):
        """
        Test listing depreciation parameters history for a nonexistent asset.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Get the history list with nonexistent asset_id
        url = reverse('depreciation-parameters-history-list')
        response = api_client.get(f"{url}?asset_id={uuid.uuid4()}")
        
        # Check the response
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_export_depreciation_parameters_history(self, api_client, asset_factory, user_factory):
        """
        Test exporting depreciation parameters history for an asset.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Create an asset
        asset = asset_factory(company=user.company, asset_name="Test Asset")
        
        # Create some history records
        history1 = DepreciationParametersHistory.objects.create(
            asset=asset,
            depreciation_method="straight-line",
            useful_life_years=10,
            depreciation_rate=Decimal('10.00'),
            depreciation_start_date=date.today(),
            expected_end_date=date.today() + timedelta(days=365 * 10),
            residual_value=Decimal('1000.00'),
            accumulated_depreciation_opening_balance=Decimal('0.00'),
            change_reason='Initial setup',
            created_by=user
        )
        
        history2 = DepreciationParametersHistory.objects.create(
            asset=asset,
            depreciation_method="straight-line",
            useful_life_years=7,
            depreciation_rate=Decimal('15.00'),
            depreciation_start_date=date.today(),
            expected_end_date=date.today() + timedelta(days=365 * 7),
            residual_value=Decimal('800.00'),
            accumulated_depreciation_opening_balance=Decimal('0.00'),
            change_reason='Updated parameters',
            created_by=user
        )
        
        # Export the history
        url = reverse('depreciation-parameters-history-export-history')
        response = api_client.get(f"{url}?asset_id={asset.id}")
        
        # Check the response
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'text/csv'
        assert 'attachment; filename=' in response['Content-Disposition']
        assert 'depreciation_history_Test Asset_' in response['Content-Disposition']
        
        # Parse the CSV content
        content = response.content.decode('utf-8')
        csv_reader = csv.reader(StringIO(content))
        rows = list(csv_reader)
        
        # Check the header row
        assert rows[0] == [
            'Date', 
            'User', 
            'Depreciation Method', 
            'Useful Life (Years)', 
            'Residual Value', 
            'Depreciation Start Date',
            'Notes'
        ]
        
        # Check that we have the correct number of data rows
        assert len(rows) == 3  # Header + 2 history records
        
        # Check the data rows (newest first)
        assert rows[1][1] == user.username
        assert rows[1][2] == 'straight-line'
        assert rows[1][3] == '7'
        assert rows[1][4] == '800.00'
        
        assert rows[2][1] == user.username
        assert rows[2][2] == 'straight-line'
        assert rows[2][3] == '10'
        assert rows[2][4] == '1000.00'
    
    def test_export_depreciation_parameters_history_without_asset_id(self, api_client, user_factory):
        """
        Test exporting depreciation parameters history without providing an asset ID.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Export the history without asset_id
        url = reverse('depreciation-parameters-history-export-history')
        response = api_client.get(url)
        
        # Check the response
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['success'] is False
        assert 'Asset ID is required' in response.data['message']
    
    def test_export_depreciation_parameters_history_nonexistent_asset(self, api_client, user_factory):
        """
        Test exporting depreciation parameters history for a nonexistent asset.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Export the history with nonexistent asset_id
        url = reverse('depreciation-parameters-history-export-history')
        response = api_client.get(f"{url}?asset_id={uuid.uuid4()}")
        
        # Check the response
        assert response.status_code == status.HTTP_404_NOT_FOUND