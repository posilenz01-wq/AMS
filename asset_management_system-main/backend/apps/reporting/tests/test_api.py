"""
Tests for the reporting API.
"""

import json
from datetime import datetime, timedelta
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from apps.assets.transfers.models import AssetTransferRequest, AssetTransferHistory, TransferStatus
from apps.users.models import Role
from apps.core.enums import PermissionEntityType, PermissionAction

User = get_user_model()


class ReportingAPITestCase(APITestCase):
    """
    Test case for the reporting API.
    """

    def setUp(self):
        """
        Set up the test case.
        """
        # Create a test user
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@example.com",
            password="testpassword",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        # Create a role with report permissions
        self.role = Role.objects.create(
            name="Report Viewer",
            description="Role for viewing reports",
        )
        
        # Add report permissions to the role
        self.role.permissions.create(
            entity_type=PermissionEntityType.REPORT.value,
            action=PermissionAction.VIEW.value,
        )
        
        # Assign the role to the user
        self.user.roles.add(self.role)

    def test_get_report_categories(self):
        """
        Test getting report categories.
        """
        url = reverse("report-categories")
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertTrue(len(response.data) > 0)
        
        # Check that the asset transfer category is in the response
        asset_transfer_category = next(
            (cat for cat in response.data if cat["id"] == "asset_transfer"),
            None,
        )
        self.assertIsNotNone(asset_transfer_category)
        self.assertEqual(asset_transfer_category["name"], "Asset Transfer")

    def test_get_asset_transfer_report_types(self):
        """
        Test getting asset transfer report types.
        """
        url = reverse("asset-transfer-report-types")
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertTrue(len(response.data) > 0)
        
        # Check that the transfer status report type is in the response
        transfer_status_report = next(
            (rt for rt in response.data if rt["id"] == "transfer_status"),
            None,
        )
        self.assertIsNotNone(transfer_status_report)
        self.assertEqual(transfer_status_report["name"], "Transfer Status Report")

    def test_get_asset_transfer_report_data(self):
        """
        Test getting asset transfer report data.
        """
        # Create some test data
        self._create_test_data()
        
        # Test getting transfer status report data
        url = reverse("asset-transfer-report-data", kwargs={"report_type": "transfer_status"})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["report_type"], "transfer_status")
        self.assertIsInstance(response.data["data"], list)

    def test_export_asset_transfer_report(self):
        """
        Test exporting an asset transfer report.
        """
        # Create some test data
        self._create_test_data()
        
        # Test exporting transfer status report as CSV
        url = reverse("asset-transfer-report-export", kwargs={"report_type": "transfer_status"})
        response = self.client.get(f"{url}?format=csv")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertTrue("attachment; filename=transfer_status.csv" in response["Content-Disposition"])

    def _create_test_data(self):
        """
        Create test data for the tests.
        """
        # Create some asset transfer requests
        for i in range(5):
            AssetTransferRequest.objects.create(
                reason="relocation",
                status=TransferStatus.COMPLETED if i % 2 == 0 else TransferStatus.PENDING,
                created_by=self.user,
                created_at=datetime.now() - timedelta(days=i),
                completed_at=datetime.now() if i % 2 == 0 else None,
            )
        
        # Create some asset transfer history
        for i in range(5):
            AssetTransferHistory.objects.create(
                transfer_date=datetime.now().date() - timedelta(days=i),
                reason="relocation",
                status=TransferStatus.COMPLETED,
                created_by=self.user,
            )