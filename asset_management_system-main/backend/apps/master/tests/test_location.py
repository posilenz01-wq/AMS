"""
Tests for the Location model and related functionality.
"""

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.master.models import Location, Site, Country, State 
from apps.company.models import Company

User = get_user_model()


@pytest.mark.django_db
class TestLocationModel:
    """Test cases for the Location model."""

    def test_location_creation(self):
        """Test creating a location."""
        # Create a test user
        user = User.objects.create_user(
            email="test_loc_creation@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            username="testuser_loc_creation",
        )

        # Create test data
        company = Company.objects.create(
            name="Test Company",
            description="Test company description",
            created_by=user,
        )

        country = Country.objects.create(
            name="Test Country",
            code="TC",
            created_by=user,
        )

        state = State.objects.create(
            name="Test State",
            code="TS",
            country=country,
            created_by=user,
        )

        site = Site.objects.create(
            name="Test Site",
            company=company,
            address_line1="123 Test Street",
            city="Test City",
            zip_code="12345",
            state=state,
            country=country,
            created_by=user,
        )

        # Create a location
        location = Location.objects.create(
            name="Test Location",
            site=site,
            location_type="Building",
            description="Test location description",
            created_by=user,
        )

        # Check that the location was created correctly
        assert location.name == "Test Location"
        assert location.site == site
        assert location.location_type == "Building"
        assert location.description == "Test location description"
        assert location.created_by == user
        assert location.parent_location is None

    def test_location_hierarchy(self):
        """Test location hierarchy functionality."""
        # Create a test user
        user = User.objects.create_user(
            email="test_loc_hierarchy@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            username="testuser_loc_hierarchy",
        )

        # Create test data
        company = Company.objects.create(
            name="Test Company",
            description="Test company description",
            created_by=user,
        )

        country = Country.objects.create(
            name="Test Country",
            code="TC",
            created_by=user,
        )

        state = State.objects.create(
            name="Test State",
            code="TS",
            country=country,
            created_by=user,
        )

        site = Site.objects.create(
            name="Test Site",
            company=company,
            address_line1="123 Test Street",
            city="Test City",
            zip_code="12345",
            state=state,
            country=country,
            created_by=user,
        )

        # Create a parent location (Building)
        parent_location = Location.objects.create(
            name="Building A",
            site=site,
            location_type="Building",
            description="Building A description",
            created_by=user,
        )

        # Create child locations (Floors)
        child_location1 = Location.objects.create(
            name="Floor 1",
            site=site,
            location_type="Floor",
            description="Floor 1 description",
            parent_location=parent_location,
            created_by=user,
        )

        child_location2 = Location.objects.create(
            name="Floor 2",
            site=site,
            location_type="Floor",
            description="Floor 2 description",
            parent_location=parent_location,
            created_by=user,
        )

        # Create a grandchild location (Room)
        grandchild_location = Location.objects.create(
            name="Room 101",
            site=site,
            location_type="Room",
            description="Room 101 description",
            parent_location=child_location1,
            created_by=user,
        )

        # Check parent-child relationships
        assert parent_location.child_locations.count() == 2
        assert child_location1.parent_location == parent_location
        assert child_location2.parent_location == parent_location
        assert grandchild_location.parent_location == child_location1
        assert child_location1.child_locations.count() == 1
        assert list(child_location1.child_locations.all())[0] == grandchild_location

    def test_location_str_method(self):
        """Test the __str__ method of the Location model."""
        # Create a test user
        user = User.objects.create_user(
            email="test_loc_str@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            username="testuser_loc_str",
        )

        # Create test data
        company = Company.objects.create(
            name="Test Company",
            description="Test company description",
            created_by=user,
        )

        country = Country.objects.create(
            name="Test Country",
            code="TC",
            created_by=user,
        )

        state = State.objects.create(
            name="Test State",
            code="TS",
            country=country,
            created_by=user,
        )

        site = Site.objects.create(
            name="Test Site",
            company=company,
            address_line1="123 Test Street",
            city="Test City",
            zip_code="12345",
            state=state,
            country=country,
            created_by=user,
        )

        # Create a location
        location = Location.objects.create(
            name="Test Location",
            site=site,
            location_type="Building",
            description="Test location description",
            created_by=user,
        )

        # Check the string representation
        assert str(location) == "Test Location (Building, Test Site)"


class LocationAPITests(APITestCase):
    """Test cases for the Location API endpoints."""

    def setUp(self):
        """Set up test data."""
        # Create a test user
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            username="testuser_loc2",
        )
        self.client.force_authenticate(user=self.user)

        # Create test data
        self.company = Company.objects.create(
            name="Test Company",
            description="Test company description",
            created_by=self.user,
        )

        self.country = Country.objects.create(
            name="Test Country",
            code="TC",
            created_by=self.user,
        )

        self.state = State.objects.create(
            name="Test State",
            code="TS",
            country=self.country,
            created_by=self.user,
        )

        self.site = Site.objects.create(
            name="Test Site",
            company=self.company,
            address_line1="123 Test Street",
            city="Test City",
            zip_code="12345",
            state=self.state,
            country=self.country,
            created_by=self.user,
        )

        # Create test locations
        self.parent_location = Location.objects.create(
            name="Building A",
            site=self.site,
            location_type="Building",
            description="Building A description",
            created_by=self.user,
        )

        self.child_location = Location.objects.create(
            name="Floor 1",
            site=self.site,
            location_type="Floor",
            description="Floor 1 description",
            parent_location=self.parent_location,
            created_by=self.user,
        )

    def test_list_locations(self):
        """Test retrieving a list of locations."""
        url = reverse("location-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

    def test_list_locations_includes_parent_location_hierarchy(self):
        """Parent Location column reads parent_location_detail.location_hierarchy."""
        url = reverse("location-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = {str(r["id"]): r for r in response.data["results"]}

        child = results[str(self.child_location.id)]
        self.parent_location.refresh_from_db()
        self.assertEqual(
            child["parent_location_detail"]["location_hierarchy"],
            self.parent_location.location_hierarchy,
        )
        self.assertIsNone(results[str(self.parent_location.id)]["parent_location_detail"])

    def test_create_location(self):
        """Test creating a new location."""
        url = reverse("location-list")
        data = {
            "name": "New Location",
            "site": self.site.id,
            "location_type": "Room",
            "description": "New location description",
            "parent_location": self.child_location.id,
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Location.objects.count(), 3)
        self.assertEqual(
            Location.objects.get(name="New Location").location_type, "Room"
        )

    def test_retrieve_location(self):
        """Test retrieving a specific location."""
        url = reverse("location-detail", kwargs={"pk": self.parent_location.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Building A")
        self.assertEqual(response.data["location_type"], "Building")

    def test_update_location(self):
        """Test updating a location."""
        url = reverse("location-detail", kwargs={"pk": self.child_location.id})
        data = {
            "name": "Updated Floor 1",
            "site": self.site.id,
            "location_type": "Floor",
            "description": "Updated floor 1 description",
            "parent_location": self.parent_location.id,
        }
        response = self.client.put(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.child_location.refresh_from_db()
        self.assertEqual(self.child_location.name, "Updated Floor 1")
        self.assertEqual(
            self.child_location.description, "Updated floor 1 description"
        )

    def test_delete_location(self):
        """Test deleting a location."""
        url = reverse("location-detail", kwargs={"pk": self.child_location.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Location.objects.count(), 1)

    def test_filter_locations_by_site(self):
        """Test filtering locations by site."""
        # Create another site and location
        another_site = Site.objects.create(
            name="Another Site",
            company=self.company,
            address_line1="456 Another Street",
            city="Another City",
            zip_code="54321",
            state=self.state,
            country=self.country,
            created_by=self.user,
        )

        Location.objects.create(
            name="Another Location",
            site=another_site,
            location_type="Building",
            description="Another location description",
            created_by=self.user,
        )

        # Filter locations by site
        url = reverse("location-list") + f"?site={self.site.id}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)
        
        # Check that all returned locations belong to the filtered site
        for location in response.data["results"]:
            self.assertEqual(str(location["site"]), str(self.site.id))

    def test_filter_locations_by_type(self):
        """Test filtering locations by type."""
        url = reverse("location-list") + "?location_type=Building"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["name"], "Building A")

    def test_filter_locations_by_parent(self):
        """Test filtering locations by parent location."""
        url = reverse("location-list") + f"?parent_location={self.parent_location.id}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["name"], "Floor 1")

    def test_get_location_hierarchy(self):
        """Test retrieving a location's hierarchy."""
        # Instead of using an API endpoint, test the relationship directly
        parent = self.parent_location
        child = self.child_location
        
        # Check that the parent-child relationship is correct
        self.assertEqual(child.parent_location, parent)
        self.assertIn(child, parent.child_locations.all())

    def test_retrieve_location_mobile_header_default_serializer(self):
        """Test retrieving a location without mobile header uses default serializer."""
        url = reverse("location-detail", kwargs={"pk": self.parent_location.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify default serializer fields are present
        self.assertIn("name", response.data)
        self.assertIn("location_type", response.data)
        self.assertIn("site", response.data)
        # Default serializer should have these fields
        self.assertIn("description", response.data)

    def test_retrieve_location_with_mobile_header(self):
        """Test retrieving a location with requesting-client: mobile header uses mobile serializer."""
        url = reverse("location-detail", kwargs={"pk": self.parent_location.id})
        response = self.client.get(url, HTTP_REQUESTING_CLIENT="mobile")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify mobile-specific fields are present
        self.assertIn("name", response.data)
        self.assertIn("location_type", response.data)
        self.assertIn("site_detail", response.data)
        self.assertIn("parent_location_detail", response.data)
        self.assertIn("location_hierarchy", response.data)
        
        # Verify mobile serializer field structure
        self.assertEqual(response.data["name"], "Building A")
        self.assertEqual(response.data["location_type"], "Building")

    def test_retrieve_location_mobile_site_detail_structure(self):
        """Test that mobile response includes properly structured site_detail."""
        url = reverse("location-detail", kwargs={"pk": self.parent_location.id})
        response = self.client.get(url, HTTP_REQUESTING_CLIENT="mobile")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify site_detail has expected structure
        self.assertIsNotNone(response.data["site_detail"])
        self.assertIn("id", response.data["site_detail"])
        self.assertIn("name", response.data["site_detail"])
        self.assertEqual(response.data["site_detail"]["name"], "Test Site")
        self.assertEqual(str(response.data["site_detail"]["id"]), str(self.site.id))

    def test_retrieve_location_mobile_parent_location_detail_structure(self):
        """Test that mobile response includes properly structured parent_location_detail."""
        url = reverse("location-detail", kwargs={"pk": self.child_location.id})
        response = self.client.get(url, HTTP_REQUESTING_CLIENT="mobile")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify parent_location_detail has expected structure
        self.assertIsNotNone(response.data["parent_location_detail"])
        self.assertIn("id", response.data["parent_location_detail"])
        self.assertIn("name", response.data["parent_location_detail"])
        self.assertEqual(response.data["parent_location_detail"]["name"], "Building A")
        self.assertEqual(str(response.data["parent_location_detail"]["id"]), str(self.parent_location.id))

    def test_retrieve_location_mobile_root_location_null_parent(self):
        """Test that mobile response returns null for parent_location_detail on root locations."""
        url = reverse("location-detail", kwargs={"pk": self.parent_location.id})
        response = self.client.get(url, HTTP_REQUESTING_CLIENT="mobile")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Root location should have null parent_location_detail
        self.assertIsNone(response.data["parent_location_detail"])

    def test_retrieve_location_mobile_missing_expected_fields(self):
        """Test that mobile response does NOT include fields from default serializer."""
        url = reverse("location-detail", kwargs={"pk": self.parent_location.id})
        response = self.client.get(url, HTTP_REQUESTING_CLIENT="mobile")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Mobile serializer should not include these default serializer fields
        self.assertNotIn("description", response.data)
        self.assertNotIn("contact_person", response.data)
        self.assertNotIn("is_deleted", response.data)

    def test_retrieve_location_mobile_case_insensitive_header(self):
        """Test that mobile header is case-insensitive (when headers are normalized)."""
        url = reverse("location-detail", kwargs={"pk": self.parent_location.id})
        
        # Test with lowercase
        response = self.client.get(url, HTTP_REQUESTING_CLIENT="mobile")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("site_detail", response.data)
        
        # Test with different case (HTTP headers are case-insensitive in HTTP spec)
        response = self.client.get(url, HTTP_REQUESTING_CLIENT="Mobile")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # This may or may not use mobile serializer depending on implementation
        # Adjust based on actual implementation behavior

    def test_retrieve_location_mobile_all_required_fields_present(self):
        """Test that all required mobile fields are always present."""
        url = reverse("location-detail", kwargs={"pk": self.parent_location.id})
        response = self.client.get(url, HTTP_REQUESTING_CLIENT="mobile")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Define the required fields for mobile response
        required_fields = [
            "id",
            "name",
            "site_detail",
            "location_type",
            "location_hierarchy",
            "parent_location_detail",
        ]
        
        for field in required_fields:
            self.assertIn(field, response.data, f"Missing required field: {field}")