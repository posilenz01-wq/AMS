"""
Tests for asset status management functionality.
"""

import uuid
import json
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.master.models import AssetStatus

User = get_user_model()


class AssetStatusManagementTests(APITestCase):
    """
    Test cases for asset status management functionality.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a test user
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
        )
        self.client.force_authenticate(user=self.user)

        # Create test asset statuses
        self.status1 = AssetStatus.objects.create(
            name="Available", description="Asset is available for use"
        )
        self.status2 = AssetStatus.objects.create(
            name="In Use", description="Asset is currently in use"
        )
        self.status3 = AssetStatus.objects.create(
            name="Under Maintenance", description="Asset is under maintenance"
        )

    def test_list_asset_statuses(self):
        """
        Test retrieving a list of asset statuses.
        """
        url = reverse("asset-status-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 3)

    def test_create_asset_status(self):
        """
        Test creating a new asset status.
        """
        url = reverse("asset-status-list")
        data = {
            "name": "Disposed",
            "description": "Asset has been disposed",
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(AssetStatus.objects.count(), 4)
        self.assertEqual(
            AssetStatus.objects.get(name="Disposed").description, "Asset has been disposed"
        )

    def test_retrieve_asset_status(self):
        """
        Test retrieving a specific asset status.
        """
        url = reverse("asset-status-detail", kwargs={"pk": self.status1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Available")

    def test_update_asset_status(self):
        """
        Test updating an asset status.
        """
        url = reverse("asset-status-detail", kwargs={"pk": self.status1.id})
        data = {
            "name": "Available",
            "description": "Updated description for available status",
        }
        response = self.client.put(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.status1.refresh_from_db()
        self.assertEqual(self.status1.description, "Updated description for available status")

    def test_delete_asset_status(self):
        """
        Test deleting an asset status.
        """
        url = reverse("asset-status-detail", kwargs={"pk": self.status3.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(AssetStatus.objects.count(), 2)

    def test_search_asset_statuses(self):
        """
        Test searching asset statuses by name.
        """
        url = reverse("asset-status-list") + "?search=Avail"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["name"], "Available")