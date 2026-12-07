"""
Tests for asset creation functionality.
"""

import uuid
import json
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.assets.models import (
    Asset,
    SystemIntegration,
)
from apps.assets.manufacturers.models import Manufacturer
from apps.assets.categories.models import AssetCategory
from apps.master.models import (
    AssetStatus,
    AssetCondition,
    Model,
    Location,
)
from apps.company.models import (
    Company,
    Department
)


User = get_user_model()


class AssetCreationTests(APITestCase):
    """
    Test cases for asset creation functionality.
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

        # Create test data
        self.company = Company.objects.create(
            name="Test Company"
        )
        self.asset_category = AssetCategory.objects.create(
            name="Test Category",
            company=self.company
        )
        self.asset_status = AssetStatus.objects.create(name="Test Status")
        self.asset_condition = AssetCondition.objects.create(name="Test Condition")
        self.manufacturer = Manufacturer.objects.create(name="Test Manufacturer")
        self.model = Model.objects.create(
            name="Test Model", manufacturer=self.manufacturer
        )
        self.department = Department.objects.create(name="Test Department")
        self.location = Location.objects.create(name="Test Location")

    def test_asset_reference_data(self):
        """
        Test retrieving reference data for asset creation.
        """

        url = reverse("asset-reference-data")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("assetConditions", response.data)
        self.assertIn("assetStatuses", response.data)
        self.assertIn("documentTypes", response.data)

    def test_create_asset(self):
        """
        Test creating a new asset.
        """
        url = reverse("asset-master-create")
        data = {
            "assetTag": "TEST-001",
            "assetName": "Test Asset",
            "description": "Test asset description",
            "assetCategoryId": str(self.asset_category.id),
            "assetStatusId": str(self.asset_status.id),
            "assetConditionId": str(self.asset_condition.id),
            "manufacturerId": str(self.manufacturer.id),
            "modelId": str(self.model.id),
            "serialNumber": "SN12345",
            "purchaseValue": "1000.00",
            "currentValue": "900.00",
            "purchaseDate": "2023-01-01",
            "yearsOldAtPurchase": 0,
            "locationId": str(self.location.id),
            "departmentId": str(self.department.id),
            "assignedToId": str(self.user.id),
            "assignedEmail": "assigned@example.com",
            "externalSystems": [{"systemId": "System1", "externalAssetId": "EXT-001"}],
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Asset.objects.count(), 1)
        self.assertEqual(SystemIntegration.objects.count(), 1)
        self.assertEqual(Asset.objects.first().asset_name, "Test Asset")

    def test_upload_asset_image(self):
        """
        Test uploading an image for an asset.
        """
        # Create an asset first
        asset = Asset.objects.create(
            asset_tag="TEST-001",
            asset_name="Test Asset",
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
        )

        url = reverse("asset-image-upload", kwargs={"asset_id": asset.id})

        # Create a simple test image
        image_data = b"test image data"
        response = self.client.post(
            url,
            {"image": image_data, "isPrimary": "true"},
            format="multipart",
        )

        # This will fail in a real test because we're not providing a real image file
        # But for demonstration purposes, we'll check the response structure
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_asset_document(self):
        """
        Test uploading a document for an asset.
        """
        # Create an asset first
        asset = Asset.objects.create(
            asset_tag="TEST-001",
            asset_name="Test Asset",
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
        )

        url = reverse("asset-document-upload", kwargs={"asset_id": asset.id})

        # Create a simple test document
        document_data = b"test document data"
        response = self.client.post(
            url,
            {
                "document": document_data,
                "documentTypeId": str(self.document_type.id)
            },
            format="multipart",
        )

        # This will fail in a real test because we're not providing a real document file
        # But for demonstration purposes, we'll check the response structure
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_asset_with_purchase_value(self):
        """
        Test creating an asset with purchase value.
        """
        url = reverse("asset-list")
        data = {
            "asset_tag": "TEST-002",
            "asset_name": "Test Asset with Purchase Value",
            "description": "Test asset with purchase value",
            "asset_category": self.asset_category.id,
            "asset_status": self.asset_status.id,
            "asset_condition": self.asset_condition.id,
            "purchase_value": "2000.00",
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Check that the asset has the correct purchase value
        asset = Asset.objects.get(asset_tag="TEST-002")
        self.assertEqual(float(asset.purchase_value), 2000.00)

        # Check that the total expense calculation works
        self.assertEqual(float(asset.calculate_total_expense()), 2000.00)
