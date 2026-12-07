"""
Tests for the bulk depreciation parameters API endpoints.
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
class TestBulkDepreciationParametersAPI:
    """
    Test class for bulk depreciation parameters API endpoints.
    """

    def test_bulk_update_depreciation_parameters(self, api_client, asset_factory, user_factory):
        """
        Test bulk updating depreciation parameters for multiple assets.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Create assets of the same type
        asset_type = None
        assets = []
        for i in range(3):
            asset = asset_factory(
                company=user.company,
                asset_type=asset_type
            )
            if i == 0:
                asset_type = asset.asset_type
            assets.append(asset)
        
        # Update data
        update_data = {
            'assetIds': [str(asset.id) for asset in assets],
            'parameters': {
                'depreciation_rate': '10.00',
                'depreciation_start_date': date.today().isoformat(),
                'expected_end_date': (date.today() + timedelta(days=365 * 10)).isoformat(),  # 10 years
                'residual_value': '1000.00',
                'accumulated_depreciation_opening_balance': '0.00',
                'change_reason': 'Bulk update'
            }
        }
        
        # Bulk update the depreciation parameters
        url = reverse('asset-depreciation-parameters-bulk')
        response = api_client.post(url, update_data, format='json')
        
        # Check the response
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert response.data['data']['updatedCount'] == 3
        assert response.data['data']['failedCount'] == 0
        
        # Check that the assets were updated
        for asset in assets:
            asset.refresh_from_db()
            assert asset.depreciation_rate == Decimal(update_data['parameters']['depreciation_rate'])
            assert asset.depreciation_start_date.isoformat() == update_data['parameters']['depreciation_start_date']
            assert asset.expected_end_date.isoformat() == update_data['parameters']['expected_end_date']
            assert asset.residual_value == Decimal(update_data['parameters']['residual_value'])
            assert asset.accumulated_depreciation_opening_balance == Decimal(update_data['parameters']['accumulated_depreciation_opening_balance'])
        
        # Check that history records were created
        for asset in assets:
            history = DepreciationParametersHistory.objects.filter(asset=asset).first()
            assert history is not None
            assert history.depreciation_rate == Decimal(update_data['parameters']['depreciation_rate'])
            assert history.change_reason == update_data['parameters']['change_reason']
            assert history.created_by == user

    def test_bulk_update_different_asset_types(self, api_client, asset_factory, user_factory):
        """
        Test bulk update validation for assets of different types.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Create assets of different types
        assets = []
        for i in range(2):
            asset = asset_factory(
                company=user.company,
                asset_type=None  # This will create assets with different types
            )
            assets.append(asset)
        
        # Update data
        update_data = {
            'assetIds': [str(asset.id) for asset in assets],
            'parameters': {
                'depreciation_rate': '10.00',
                'change_reason': 'Bulk update'
            }
        }
        
        # Bulk update the depreciation parameters
        url = reverse('asset-depreciation-parameters-bulk')
        response = api_client.post(url, update_data, format='json')
        
        # Check the response - should fail because assets are of different types
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data['success'] is False
        assert 'All assets must be of the same type' in response.data['message']

    def test_preview_bulk_update(self, api_client, asset_factory, user_factory):
        """
        Test previewing bulk update of depreciation parameters.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Create assets of the same type
        asset_type = None
        assets = []
        for i in range(3):
            asset = asset_factory(
                company=user.company,
                asset_type=asset_type,
                purchase_value=Decimal('10000.00')
            )
            if i == 0:
                asset_type = asset.asset_type
            assets.append(asset)
        
        # Update data
        update_data = {
            'assetIds': [str(asset.id) for asset in assets],
            'parameters': {
                'depreciation_rate': '10.00',
                'depreciation_start_date': date.today().isoformat(),
                'expected_end_date': (date.today() + timedelta(days=365 * 10)).isoformat(),  # 10 years
                'residual_value': '1000.00',
                'accumulated_depreciation_opening_balance': '0.00'
            }
        }
        
        # Preview bulk update
        url = reverse('asset-depreciation-parameters-bulk-preview')
        response = api_client.post(url, update_data, format='json')
        
        # Check the response
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert len(response.data['data']['assets']) == 3
        
        # Check preview data for each asset
        for i, asset in enumerate(assets):
            preview = response.data['data']['assets'][i]
            assert preview['assetId'] == str(asset.id)
            assert preview['assetName'] == asset.asset_name
            assert preview['newParameters']['depreciation_rate'] == update_data['parameters']['depreciation_rate']
            assert preview['newParameters']['depreciation_start_date'] == update_data['parameters']['depreciation_start_date']
            assert preview['newParameters']['expected_end_date'] == update_data['parameters']['expected_end_date']
            assert preview['newParameters']['residual_value'] == update_data['parameters']['residual_value']
            assert preview['newParameters']['accumulated_depreciation_opening_balance'] == update_data['parameters']['accumulated_depreciation_opening_balance']
            assert len(preview['validationIssues']) == 0

    def test_preview_bulk_update_validation_issues(self, api_client, asset_factory, user_factory):
        """
        Test previewing bulk update with validation issues.
        """
        # Create a user and authenticate
        user = user_factory()
        api_client.force_authenticate(user=user)
        
        # Create assets of the same type
        asset_type = None
        assets = []
        for i in range(3):
            asset = asset_factory(
                company=user.company,
                asset_type=asset_type,
                purchase_value=Decimal('10000.00')
            )
            if i == 0:
                asset_type = asset.asset_type
            assets.append(asset)
        
        # Update data with invalid values
        update_data = {
            'assetIds': [str(asset.id) for asset in assets],
            'parameters': {
                'depreciation_rate': '101.00',  # Invalid: > 100%
                'depreciation_start_date': date.today().isoformat(),
                'expected_end_date': (date.today() - timedelta(days=1)).isoformat(),  # Invalid: before start date
                'residual_value': '10000.00',  # Invalid: equal to asset cost
                'accumulated_depreciation_opening_balance': '0.00'
            }
        }
        
        # Preview bulk update
        url = reverse('asset-depreciation-parameters-bulk-preview')
        response = api_client.post(url, update_data, format='json')
        
        # Check the response
        assert response.status_code == status.HTTP_200_OK
        assert response.data['success'] is True
        assert len(response.data['data']['assets']) == 3
        
        # Check validation issues for each asset
        for i, asset in enumerate(assets):
            preview = response.data['data']['assets'][i]
            assert preview['assetId'] == str(asset.id)
            assert len(preview['validationIssues']) > 0
            # Check for specific validation issues
            validation_issues = ' '.join(preview['validationIssues'])
            assert 'depreciation_rate' in validation_issues
            assert 'expected_end_date' in validation_issues
            assert 'residual_value' in validation_issues