"""
Tests for the UserGroup API endpoints.
"""
import uuid
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

from apps.company.models import Company
from apps.schedule.models import UserGroup, UserGroupMember
from apps.master.models import Location, Site
from apps.assets.categories.models import AssetCategory

User = get_user_model()


class UserGroupAPITestCase(APITestCase):
    """
    Test case for the UserGroup API endpoints.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a test company
        self.company = Company.objects.create(
            name="Test Company",
            industry_type="Technology",
            address="123 Test St",
            city="Test City",
            zip_code="12345",
            country="Test Country",
            phone_number="123-456-7890",
            website="https://testcompany.com",
            is_active=True
        )

        # Create a test user
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpassword",
            first_name="Test",
            last_name="User",
            company=self.company,
            is_active=True
        )

        # Create another test user for group membership
        self.user2 = User.objects.create_user(
            email="test2@example.com",
            password="testpassword",
            first_name="Test2",
            last_name="User2",
            company=self.company,
            is_active=True
        )

        # Create a test site
        self.site = Site.objects.create(
            name="Test Site",
            company=self.company,
            address_line1="123 Test St",
            city="Test City",
            zip_code="12345"
        )

        # Create a test location
        self.location = Location.objects.create(
            name="Test Location",
            site=self.site
        )

        # Create a test asset category
        self.category = AssetCategory.objects.create(
            name="Test Category",
            company=self.company
        )

        # Create a test user group
        self.user_group = UserGroup.objects.create(
            name="Test User Group",
            description="Test Description",
            is_external=False,
            company=self.company,
            created_by=self.user
        )

        # Add a user to the group
        self.user_group_member = UserGroupMember.objects.create(
            user_group=self.user_group,
            user=self.user
        )

        # Authenticate the test user
        self.client.force_authenticate(user=self.user)

        # URLs for the API endpoints
        self.list_url = reverse(
            'user-group-list',
            kwargs={'company_id': self.company.id}
        )
        self.detail_url = reverse(
            'user-group-detail',
            kwargs={'company_id': self.company.id, 'pk': self.user_group.id}
        )

    def test_create_user_group(self):
        """
        Test creating a new user group.
        """
        data = {
            'name': 'New User Group',
            'description': 'New Description',
            'is_external': True,
            'user_ids': [str(self.user.id), str(self.user2.id)],
            'location_ids': [str(self.location.id)],
            'category_ids': [str(self.category.id)]
        }

        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(UserGroup.objects.count(), 2)
        self.assertEqual(response.data['name'], 'New User Group')
        self.assertEqual(response.data['description'], 'New Description')
        self.assertEqual(response.data['is_external'], True)
        self.assertEqual(len(response.data['users']), 2)
        self.assertEqual(len(response.data['locations']), 1)
        self.assertEqual(len(response.data['categories']), 1)

    def test_get_user_group_list(self):
        """
        Test retrieving a list of user groups.
        """
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['name'], 'Test User Group')

    def test_get_user_group_detail(self):
        """
        Test retrieving a specific user group.
        """
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Test User Group')
        self.assertEqual(response.data['description'], 'Test Description')
        self.assertEqual(response.data['is_external'], False)
        self.assertEqual(len(response.data['users']), 1)

    def test_update_user_group(self):
        """
        Test updating a user group.
        """
        data = {
            'name': 'Updated User Group',
            'description': 'Updated Description',
            'is_external': True,
            'user_ids': [str(self.user.id), str(self.user2.id)],
            'location_ids': [str(self.location.id)],
            'category_ids': [str(self.category.id)]
        }

        response = self.client.put(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated User Group')
        self.assertEqual(response.data['description'], 'Updated Description')
        self.assertEqual(response.data['is_external'], True)
        self.assertEqual(len(response.data['users']), 2)
        self.assertEqual(len(response.data['locations']), 1)
        self.assertEqual(len(response.data['categories']), 1)

    def test_delete_user_group(self):
        """
        Test deleting a user group.
        """
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(UserGroup.objects.count(), 0)
        self.assertEqual(response.data['success'], True)

    def test_validation_errors(self):
        """
        Test validation errors when creating a user group.
        """
        # Test missing required fields
        data = {
            'name': '',
            'description': '',
            'is_external': True,
            'user_ids': []
        }

        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', response.data)
        self.assertIn('description', response.data)
        self.assertIn('user_ids', response.data)

        # Test duplicate name
        data = {
            'name': 'Test User Group',  # Same name as existing group
            'description': 'New Description',
            'is_external': False,
            'user_ids': [str(self.user.id)]
        }

        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', response.data)

        # Test invalid user ID
        data = {
            'name': 'New User Group',
            'description': 'New Description',
            'is_external': False,
            'user_ids': [str(uuid.uuid4())]  # Random UUID that doesn't exist
        }

        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('user_ids', response.data)