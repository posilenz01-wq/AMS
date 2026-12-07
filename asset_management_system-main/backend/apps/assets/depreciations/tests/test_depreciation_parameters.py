"""
Tests for the depreciation parameters API endpoints.
"""
import uuid
from decimal import Decimal
from datetime import date, timedelta
import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.assets.models import Asset
from apps.assets.depreciations.models import DepreciationParametersHistory


@pytest.mark.django_db
class TestDepreciationParametersAPI:
    """
    Test class for depreciation parameters API endpoints.
    """

    def test_get_depreciation_parameters(self, api_client, asset_factory, user_factory):
        """
        Test getting depreciation parameters for an asset.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Create an asset with depreciation parameters
        asset = asset_factory(
            company=user.company,
            depreciation_rate=Decimal('10.00'),
            depreciation_start_date=date.today(),
            expected_end_date=date.today() + timedelta(days=365 * 10),  # 10 years
            residual_value=Decimal('1000.00'),
            accumulated_depreciation_opening_balance=Decimal('0.00')
        )
        
        # Get the depreciation parameters
        url = reverse('asset-depreciation-parameters', kwargs={'pk': asset.id})
        response = api_client.get(url)
        
        # Check the response
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert response.data['data']['assetId'] == str(asset.id)
        assert Decimal(response.data['data']['depreciation_rate']) == asset.depreciation_rate
        assert response.data['data']['depreciation_start_date'] == asset.depreciation_start_date.isoformat()
        assert response.data['data']['expected_end_date'] == asset.expected_end_date.isoformat()
        assert Decimal(response.data['data']['residual_value']) == asset.residual_value
        assert Decimal(response.data['data']['accumulated_depreciation_opening_balance']) == asset.accumulated_depreciation_opening_balance

    def test_update_depreciation_parameters(self, api_client, asset_factory, user_factory):
        """
        Test updating depreciation parameters for an asset.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Create an asset without depreciation parameters
        asset = asset_factory(company=user.company)
        
        # Update data
        update_data = {
            'depreciation_rate': '10.00',
            'depreciation_start_date': date.today().isoformat(),
            'expected_end_date': (date.today() + timedelta(days=365 * 10)).isoformat(),  # 10 years
            'residual_value': '1000.00',
            'accumulated_depreciation_opening_balance': '0.00',
            'change_reason': 'Initial setup'
        }
        
        # Update the depreciation parameters
        url = reverse('asset-depreciation-parameters', kwargs={'pk': asset.id})
        response = api_client.put(url, update_data, format='json')
        
        # Check the response
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert response.data['data']['assetId'] == str(asset.id)
        assert Decimal(response.data['data']['depreciation_rate']) == Decimal(update_data['depreciation_rate'])
        assert response.data['data']['depreciation_start_date'] == update_data['depreciation_start_date']
        assert response.data['data']['expected_end_date'] == update_data['expected_end_date']
        assert Decimal(response.data['data']['residual_value']) == Decimal(update_data['residual_value'])
        assert Decimal(response.data['data']['accumulated_depreciation_opening_balance']) == Decimal(update_data['accumulated_depreciation_opening_balance'])
        
        # Check that a history record was created
        history = DepreciationParametersHistory.objects.filter(asset=asset).first()
        assert history is not None
        assert history.depreciation_rate == Decimal(update_data['depreciation_rate'])
        assert history.change_reason == update_data['change_reason']
        assert history.created_by == user

    def test_update_depreciation_parameters_validation(self, api_client, asset_factory, user_factory):
        """
        Test validation when updating depreciation parameters.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Create an asset with purchase value
        asset = asset_factory(company=user.company, purchase_value=Decimal('10000.00'))
        
        # Invalid data - depreciation rate out of range
        invalid_data = {
            'depreciation_rate': '101.00',  # Invalid: > 100%
            'depreciation_start_date': date.today().isoformat(),
            'expected_end_date': (date.today() + timedelta(days=365 * 10)).isoformat(),
            'residual_value': '1000.00',
            'accumulated_depreciation_opening_balance': '0.00'
        }
        
        # Try to update with invalid data
        url = reverse('asset-depreciation-parameters', kwargs={'pk': asset.id})
        response = api_client.put(url, invalid_data, format='json')
        
        # Check the response
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['success'] is False
        assert 'depreciation_rate' in response.data['errors']
        
        # Invalid data - expected end date before start date
        invalid_data = {
            'depreciation_rate': '10.00',
            'depreciation_start_date': date.today().isoformat(),
            'expected_end_date': (date.today() - timedelta(days=1)).isoformat(),  # Invalid: before start date
            'residual_value': '1000.00',
            'accumulated_depreciation_opening_balance': '0.00'
        }
        
        # Try to update with invalid data
        response = api_client.put(url, invalid_data, format='json')
        
        # Check the response
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['success'] is False
        assert 'expected_end_date' in response.data['errors']
        
        # Invalid data - residual value >= asset cost
        invalid_data = {
            'depreciation_rate': '10.00',
            'depreciation_start_date': date.today().isoformat(),
            'expected_end_date': (date.today() + timedelta(days=365 * 10)).isoformat(),
            'residual_value': '10000.00',  # Invalid: equal to asset cost
            'accumulated_depreciation_opening_balance': '0.00'
        }
        
        # Try to update with invalid data
        response = api_client.put(url, invalid_data, format='json')
        
        # Check the response
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['success'] is False
        assert 'residual_value' in response.data['errors']