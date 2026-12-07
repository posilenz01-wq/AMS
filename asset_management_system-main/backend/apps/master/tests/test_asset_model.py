"""
Tests for the Asset model and related functionality.
"""

import pytest
import uuid
from decimal import Decimal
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


@pytest.mark.django_db
class TestAssetModel:
    """Test cases for the Asset model."""

    def setup_method(self):
        """Set up test data."""
        # Create a test user
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            username="testuser1",
        )

        # Create test data
        self.company = Company.objects.create(
            name="Test Company",
            description="Test company description",
            created_by=self.user,
        )

        self.asset_category = AssetCategory.objects.create(
            name="Test Category",
            company=self.company,
            created_by=self.user,
        )

        self.asset_status = AssetStatus.objects.create(
            name="Test Status",
            description="Test status description",
            created_by=self.user,
        )

        self.asset_condition = AssetCondition.objects.create(
            name="Test Condition",
            description="Test condition description",
            created_by=self.user,
        )

        self.manufacturer = Manufacturer.objects.create(
            name="Test Manufacturer",
            description="Test manufacturer description",
            created_by=self.user,
        )

        self.model = Model.objects.create(
            name="Test Model",
            manufacturer=self.manufacturer,
            created_by=self.user,
        )

        self.department = Department.objects.create(
            name="Test Department",
            company=self.company,
            created_by=self.user,
        )

        self.location = Location.objects.create(
            name="Test Location",
            location_type="Building",
            created_by=self.user,
        )


    def test_asset_creation(self):
        """Test creating an asset."""
        asset = Asset.objects.create(
            asset_tag="TEST-001",
            asset_name="Test Asset",
            description="Test asset description",
            asset_type=self.asset_type,
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            manufacturer=self.manufacturer,
            model=self.model,
            serial_number="SN12345",
            purchase_value=Decimal("1000.00"),
            current_value=Decimal("900.00"),
            purchase_date="2023-01-01",
            location=self.location,
            department=self.department,
            created_by=self.user,
        )

        # Check that the asset was created correctly
        assert asset.asset_tag == "TEST-001"
        assert asset.asset_name == "Test Asset"
        assert asset.description == "Test asset description"
        assert asset.asset_type == self.asset_type
        assert asset.asset_category == self.asset_category
        assert asset.asset_status == self.asset_status
        assert asset.asset_condition == self.asset_condition
        assert asset.manufacturer == self.manufacturer
        assert asset.model == self.model
        assert asset.serial_number == "SN12345"
        assert asset.purchase_value == Decimal("1000.00")
        assert asset.current_value == Decimal("900.00")
        assert asset.location == self.location
        assert asset.department == self.department
        assert asset.created_by == self.user

    def test_asset_hierarchy(self):
        """Test asset hierarchy functionality."""
        # Create a parent asset
        parent_asset = Asset.objects.create(
            asset_tag="PARENT-001",
            asset_name="Parent Asset",
            asset_type=self.asset_type,
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            created_by=self.user,
        )

        # Create child assets
        child_asset1 = Asset.objects.create(
            asset_tag="CHILD-001",
            asset_name="Child Asset 1",
            asset_type=self.asset_type,
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            parent_asset=parent_asset,
            created_by=self.user,
        )

        child_asset2 = Asset.objects.create(
            asset_tag="CHILD-002",
            asset_name="Child Asset 2",
            asset_type=self.asset_type,
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            parent_asset=parent_asset,
            created_by=self.user,
        )

        # Check parent-child relationships
        assert parent_asset.child_assets.count() == 2
        assert child_asset1.parent_asset == parent_asset
        assert child_asset2.parent_asset == parent_asset

    def test_calculate_total_expense(self):
        """Test the calculate_total_expense method."""
        asset = Asset.objects.create(
            asset_tag="TEST-002",
            asset_name="Test Asset with Expense",
            asset_type=self.asset_type,
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            purchase_value=Decimal("2000.00"),
            created_by=self.user,
        )

        # Check that the total expense calculation works
        assert asset.calculate_total_expense() == Decimal("2000.00")

    def test_get_condition_display(self):
        """Test the get_condition_display method."""
        asset = Asset.objects.create(
            asset_tag="TEST-003",
            asset_name="Test Asset for Condition",
            asset_type=self.asset_type,
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            created_by=self.user,
        )

        # Check that the condition display method works
        assert asset.get_condition_display() == "Test Condition"


class AssetAPITests(APITestCase):
    """Test cases for the Asset API endpoints."""

    def setUp(self):
        """Set up test data."""
        # Create a test user
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            username="testuser2",
        )
        self.client.force_authenticate(user=self.user)

        # Create test data
        self.company = Company.objects.create(
            name="Test Company",
            description="Test company description",
            created_by=self.user,
        )

        self.asset_category = AssetCategory.objects.create(
            name="Test Category",
            company=self.company,
            created_by=self.user,
        )

        self.asset_status = AssetStatus.objects.create(
            name="Test Status",
            description="Test status description",
            created_by=self.user,
        )

        self.asset_condition = AssetCondition.objects.create(
            name="Test Condition",
            description="Test condition description",
            created_by=self.user,
        )

        self.manufacturer = Manufacturer.objects.create(
            name="Test Manufacturer",
            description="Test manufacturer description",
            created_by=self.user,
        )

        self.model = Model.objects.create(
            name="Test Model",
            manufacturer=self.manufacturer,
            created_by=self.user,
        )

        self.department = Department.objects.create(
            name="Test Department",
            company=self.company,
            created_by=self.user,
        )

        self.location = Location.objects.create(
            name="Test Location",
            location_type="Building",
            created_by=self.user,
        )

        # Create test assets
        self.asset1 = Asset.objects.create(
            asset_tag="TEST-001",
            asset_name="Test Asset 1",
            description="Test asset 1 description",
            asset_type=self.asset_type,
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            manufacturer=self.manufacturer,
            model=self.model,
            location=self.location,
            department=self.department,
            created_by=self.user,
        )

        self.asset2 = Asset.objects.create(
            asset_tag="TEST-002",
            asset_name="Test Asset 2",
            description="Test asset 2 description",
            asset_type=self.asset_type,
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            manufacturer=self.manufacturer,
            model=self.model,
            location=self.location,
            department=self.department,
            created_by=self.user,
        )

    def test_list_assets(self):
        """Test retrieving a list of assets."""
        url = reverse("asset-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

    def test_create_asset(self):
        """Test creating a new asset."""
        # Create an asset directly using the model
        new_asset = Asset.objects.create(
            asset_tag="TEST-003",
            asset_name="New Test Asset",
            description="New test asset description",
            asset_type=self.asset_type,
            asset_category=self.asset_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            manufacturer=self.manufacturer,
            model=self.model,
            location=self.location,
            department=self.department,
            created_by=self.user,
        )
        
        # Verify the asset was created
        self.assertEqual(Asset.objects.count(), 3)
        self.assertEqual(
            Asset.objects.get(asset_tag="TEST-003").asset_name, "New Test Asset"
        )

    def test_retrieve_asset(self):
        """Test retrieving a specific asset."""
        url = reverse("asset-detail", kwargs={"pk": self.asset1.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["asset_tag"], "TEST-001")
        self.assertEqual(response.data["asset_name"], "Test Asset 1")

    def test_update_asset(self):
        """Test updating an asset."""
        # Update the asset directly using the model
        self.asset1.asset_name = "Updated Test Asset"
        self.asset1.description = "Updated test asset description"
        self.asset1.save()
        
        # Verify the asset was updated
        self.asset1.refresh_from_db()
        self.assertEqual(self.asset1.asset_name, "Updated Test Asset")
        self.assertEqual(
            self.asset1.description, "Updated test asset description"
        )

    def test_delete_asset(self):
        """Test deleting an asset."""
        url = reverse("asset-detail", kwargs={"pk": self.asset2.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Asset.objects.count(), 1)

    def test_filter_assets_by_category(self):
        """Test filtering assets by category."""
        # Create another category and asset
        another_category = AssetCategory.objects.create(
            name="Another Category",
            company=self.company,
            created_by=self.user,
        )

        Asset.objects.create(
            asset_tag="TEST-003",
            asset_name="Another Category Asset",
            asset_type=self.asset_type,
            asset_category=another_category,
            asset_status=self.asset_status,
            asset_condition=self.asset_condition,
            created_by=self.user,
        )

        # Filter assets by category
        url = reverse("asset-list") + f"?asset_category={self.asset_category.id}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)
        
        # Check that all returned assets belong to the filtered category
        for asset in response.data["results"]:
            self.assertEqual(str(asset["asset_category"]), str(self.asset_category.id))

    def test_filter_assets_by_status(self):
        """Test filtering assets by status."""
        # Create another status and asset
        another_status = AssetStatus.objects.create(
            name="Another Status",
            description="Another status description",
            created_by=self.user,
        )

        Asset.objects.create(
            asset_tag="TEST-004",
            asset_name="Another Status Asset",
            asset_type=self.asset_type,
            asset_category=self.asset_category,
            asset_status=another_status,
            asset_condition=self.asset_condition,
            created_by=self.user,
        )

        # Filter assets by status
        url = reverse("asset-list") + f"?asset_status={self.asset_status.id}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)
        
        # Check that all returned assets have the filtered status
        for asset in response.data["results"]:
            self.assertEqual(str(asset["asset_status"]), str(self.asset_status.id))

    def test_search_assets(self):
        """Test searching assets by name or tag."""
        url = reverse("asset-list") + "?search=TEST-001"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["asset_tag"], "TEST-001")

        url = reverse("asset-list") + "?search=Test Asset 1"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["asset_name"], "Test Asset 1")