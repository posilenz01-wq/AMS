"""
Tests for the company-filtered API views.
"""

import uuid
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status

from apps.master.models import Site, Location, Country, State
from apps.users.models import User


class CompanyFilteredViewsTestCase(TestCase):
    """
    Test case for the company-filtered API views.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create test users with different company IDs
        self.user1 = User.objects.create_user(
            username="testuser1",
            email="test1@example.com",
            password="password123",
            company_id=uuid.uuid4(),
        )
        self.user2 = User.objects.create_user(
            username="testuser2",
            email="test2@example.com",
            password="password123",
            company_id=uuid.uuid4(),
        )

        # Create test countries and states
        self.country = Country.objects.create(
            name="Test Country",
            code="TC",
        )
        self.state = State.objects.create(
            name="Test State",
            code="TS",
            country=self.country,
        )

        # Create test sites for each company
        self.site1 = Site.objects.create(
            name="Site 1",
            company_id=self.user1.company_id,
            address_line1="123 Test St",
            city="Test City",
            zip_code="12345",
            state=self.state,
            country=self.country,
        )
        self.site2 = Site.objects.create(
            name="Site 2",
            company_id=self.user2.company_id,
            address_line1="456 Test Ave",
            city="Test City",
            zip_code="67890",
            state=self.state,
            country=self.country,
        )

        # Create test locations for each site
        self.location1 = Location.objects.create(
            name="Location 1",
            site=self.site1,
            location_type="Building",
        )
        self.location2 = Location.objects.create(
            name="Location 2",
            site=self.site2,
            location_type="Building",
        )

        # Set up API client
        self.client = APIClient()

    def _authenticate_user1(self):
        """
        Authenticate as user1 and set company_id in request.
        """
        self.client.force_authenticate(user=self.user1)
        # Simulate the Auth0Middleware setting company_id in request
        self.client.defaults['HTTP_X_COMPANY_ID'] = str(self.user1.company_id)

    def _authenticate_user2(self):
        """
        Authenticate as user2 and set company_id in request.
        """
        self.client.force_authenticate(user=self.user2)
        # Simulate the Auth0Middleware setting company_id in request
        self.client.defaults['HTTP_X_COMPANY_ID'] = str(self.user2.company_id)

    def test_company_filtered_site_list(self):
        """
        Test that the company-filtered site list only returns sites for the authenticated user's company.
        """
        url = reverse('company-site-list')

        # Test with user1
        self._authenticate_user1()
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], self.site1.name)

        # Test with user2
        self._authenticate_user2()
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], self.site2.name)

    def test_company_filtered_location_list(self):
        """
        Test that the company-filtered location list only returns locations for the authenticated user's company.
        """
        url = reverse('company-location-list')

        # Test with user1
        self._authenticate_user1()
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], self.location1.name)

        # Test with user2
        self._authenticate_user2()
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], self.location2.name)

    def test_company_filtered_location_hierarchy(self):
        """
        Test that the company-filtered location hierarchy only returns locations for the authenticated user's company.
        """
        # Create child locations for testing hierarchy
        child_location1 = Location.objects.create(
            name="Child Location 1",
            site=self.site1,
            location_type="Room",
            parent_location=self.location1,
            location_hierarchy=f"{self.location1.id}/",
        )
        child_location2 = Location.objects.create(
            name="Child Location 2",
            site=self.site2,
            location_type="Room",
            parent_location=self.location2,
            location_hierarchy=f"{self.location2.id}/",
        )

        url = reverse('company-location-hierarchy')

        # Test with user1
        self._authenticate_user1()
        response = self.client.get(url, {'site_id': str(self.site1.id)})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)  # One top-level location
        self.assertEqual(response.data[0]['name'], self.location1.name)
        self.assertEqual(len(response.data[0]['children']), 1)  # One child location
        self.assertEqual(response.data[0]['children'][0]['name'], child_location1.name)

        # Test with user2
        self._authenticate_user2()
        response = self.client.get(url, {'site_id': str(self.site2.id)})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)  # One top-level location
        self.assertEqual(response.data[0]['name'], self.location2.name)
        self.assertEqual(len(response.data[0]['children']), 1)  # One child location
        self.assertEqual(response.data[0]['children'][0]['name'], child_location2.name)

    def test_company_filtered_site_list_no_company_id(self):
        """
        Test that the company-filtered site list returns no sites when no company_id is provided.
        """
        url = reverse('company-site-list')

        # Authenticate but don't set company_id
        self.client.force_authenticate(user=self.user1)
        self.client.defaults.pop('HTTP_X_COMPANY_ID', None)
        
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)  # No sites returned

    def test_company_filtered_location_hierarchy_wrong_site(self):
        """
        Test that the company-filtered location hierarchy returns an error when trying to access a site
        from a different company.
        """
        url = reverse('company-location-hierarchy')

        # Test with user1 trying to access site2
        self._authenticate_user1()
        response = self.client.get(url, {'site_id': str(self.site2.id)})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('error', response.data)
        self.assertIn('not found or does not belong to your company', response.data['error'])

        # Test with user2 trying to access site1
        self._authenticate_user2()
        response = self.client.get(url, {'site_id': str(self.site1.id)})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('error', response.data)
        self.assertIn('not found or does not belong to your company', response.data['error'])