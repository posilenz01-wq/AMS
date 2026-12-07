"""
Tests for the disposal depreciation service.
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
from apps.assets.disposals.models import AssetDisposalRequest, AssetDisposalRequestDetail, DisposalStatus
from apps.assets.disposals.services.depreciation_service import DisposalDepreciationService
from apps.company.models import Company
from apps.users.models import User


class DisposalDepreciationServiceTests(TestCase):
    """
    Test cases for the disposal depreciation service.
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

    def test_calculate_depreciation_value(self):
        """
        Test calculating depreciation value for an asset.
        """
        # Set disposal date to 1 year after depreciation start date
        disposal_date = date(2026, 1, 1)
        
        # Calculate depreciation value
        depreciation_value = DisposalDepreciationService.calculate_depreciation_value(
            self.asset.id, 
            disposal_date
        )
        
        # Check result
        self.assertEqual(depreciation_value, Decimal("900.00"))  # 9000 * 10% = 900
    
    def test_update_disposal_depreciation_value(self):
        """
        Test updating depreciation value for a disposal detail.
        """
        # Create a disposal request
        disposal_request = AssetDisposalRequest.objects.create(
            status=DisposalStatus.DRAFT,
            created_by=self.user
        )
        
        # Create a disposal detail
        disposal_detail = AssetDisposalRequestDetail.objects.create(
            asset_disposal_request=disposal_request,
            asset=self.asset,
            disposal_date=date(2026, 1, 1),
            reason="Test disposal"
        )
        
        # Update depreciation value
        result = DisposalDepreciationService.update_disposal_depreciation_value(disposal_detail.id)
        
        # Check result
        self.assertTrue(result)
        
        # Refresh from database
        disposal_detail.refresh_from_db()
        
        # Check updated value
        self.assertEqual(disposal_detail.calculated_depreciation_value, Decimal("900.00"))
    
    def test_integration_with_serializer(self):
        """
        Test integration with serializer when creating a disposal request.
        """
        # Create disposal request data
        data = {
            "details": [
                {
                    "asset": self.asset.id,
                    "disposal_date": date(2026, 1, 1).isoformat(),
                    "reason": "Test disposal"
                }
            ]
        }
        
        # Make API request
        url = reverse('asset-disposal-requests-list')
        response = self.client.post(url, data, format='json')
        
        # Check response
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        # Get the created disposal detail
        disposal_request_id = response.data['id']
        disposal_detail = AssetDisposalRequestDetail.objects.filter(
            asset_disposal_request_id=disposal_request_id
        ).first()
        
        # Check calculated depreciation value
        self.assertEqual(disposal_detail.calculated_depreciation_value, Decimal("900.00"))
    
    def test_integration_with_workflow_handler(self):
        """
        Test integration with workflow handler when approving a disposal request.
        """
        # Create a disposal request
        disposal_request = AssetDisposalRequest.objects.create(
            status=DisposalStatus.PENDING,
            created_by=self.user
        )
        
        # Create a disposal detail
        disposal_detail = AssetDisposalRequestDetail.objects.create(
            asset_disposal_request=disposal_request,
            asset=self.asset,
            disposal_date=date(2026, 1, 1),
            reason="Test disposal"
        )
        
        # Import the handler
        from apps.assets.disposals.workflow_handlers import AssetDisposalApprovalHandler
        
        # Call the handler
        AssetDisposalApprovalHandler.handle_without_wftemplate(disposal_request)
        
        # Refresh from database
        disposal_detail.refresh_from_db()
        
        # Check calculated depreciation value
        self.assertEqual(disposal_detail.calculated_depreciation_value, Decimal("900.00"))
        
        # Check that asset is marked as disposed
        self.asset.refresh_from_db()
        self.assertTrue(self.asset.is_disposed)