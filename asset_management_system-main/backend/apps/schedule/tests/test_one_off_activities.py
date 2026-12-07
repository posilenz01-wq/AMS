"""
Tests for one-off activities functionality.
"""
import uuid
from datetime import date, timedelta
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.schedule.models import Activity, UserGroup
from apps.master.models import ActivityType
from apps.assets.models import Asset
from apps.company.models import Company
from django.contrib.auth import get_user_model

User = get_user_model()


class OneOffActivityTests(TestCase):
    """
    Test cases for one-off activities.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a test company
        self.company = Company.objects.create(
            name="Test Company",
            code="TEST",
            is_active=True
        )

        # Create a test user
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpassword"
        )

        # Create a test user group
        self.user_group = UserGroup.objects.create(
            company=self.company,
            name="Test User Group",
            description="Test User Group Description",
            is_active=True,
            created_by=self.user
        )

        # Create a test activity type
        self.activity_type = ActivityType.objects.create(
            name="Test Activity Type",
            description="Test Activity Type Description",
            is_active=True
        )

        # Create a test asset
        self.asset = Asset.objects.create(
            asset_name="Test Asset",
            asset_tag="TAG001"
        )

        # Set up the API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_create_one_off_activity(self):
        """
        Test creating a one-off activity.
        """
        url = reverse('activity-create-one-off')
        
        # Prepare data for one-off activity creation
        data = {
            'name': 'Test One-Off Activity',
            'asset_ids': [str(self.asset.id)],
            'activity_type_id': str(self.activity_type.id),
            'user_group_id': str(self.user_group.id),
            'start_date': (date.today() + timedelta(days=1)).isoformat(),
            'execution_before': 7
        }

        # Make the request
        response = self.client.post(url, data, format='json')

        # Check response
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['count'], 1)

        # Verify activity was created
        activity_id = response.data['activities'][0]['id']
        activity = Activity.objects.get(id=activity_id)
        
        # Check activity properties
        self.assertTrue(activity.is_one_off)
        self.assertIsNone(activity.schedule)
        self.assertEqual(activity.activity_type, self.activity_type)
        self.assertEqual(activity.asset, self.asset)
        self.assertEqual(activity.user_group, self.user_group)
        self.assertEqual(activity.status, 'PENDING')
        self.assertEqual(activity.due_date, date.today() + timedelta(days=8))  # start_date + execution_before

    def test_list_activities_with_one_off(self):
        """
        Test listing activities including one-off activities.
        """
        # Create a one-off activity
        activity = Activity.objects.create(
            is_one_off=True,
            activity_type=self.activity_type,
            asset=self.asset,
            user_group=self.user_group,
            generation_date=date.today(),
            due_date=date.today() + timedelta(days=7),
            status='PENDING',
            task_id='TEST-ONE-OFF'
        )

        # Get activities list
        url = reverse('activity-list')
        response = self.client.get(url)

        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify one-off activity is in the list
        activity_ids = [item['id'] for item in response.data['results']]
        self.assertIn(str(activity.id), activity_ids)

    def test_filter_by_one_off_status(self):
        """
        Test filtering activities by one-off status.
        """
        # Create a one-off activity
        one_off_activity = Activity.objects.create(
            is_one_off=True,
            activity_type=self.activity_type,
            asset=self.asset,
            user_group=self.user_group,
            generation_date=date.today(),
            due_date=date.today() + timedelta(days=7),
            status='PENDING',
            task_id='TEST-ONE-OFF'
        )

        # Create a regular activity (not one-off)
        regular_activity = Activity.objects.create(
            is_one_off=False,
            activity_type=self.activity_type,
            asset=self.asset,
            user_group=self.user_group,
            generation_date=date.today(),
            due_date=date.today() + timedelta(days=7),
            status='PENDING',
            task_id='TEST-REGULAR'
        )

        # Filter for one-off activities
        url = reverse('activity-list') + '?is_one_off=true'
        response = self.client.get(url)

        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify only one-off activities are returned
        activity_ids = [item['id'] for item in response.data['results']]
        self.assertIn(str(one_off_activity.id), activity_ids)
        self.assertNotIn(str(regular_activity.id), activity_ids)

        # Filter for non-one-off activities
        url = reverse('activity-list') + '?is_one_off=false'
        response = self.client.get(url)

        # Check response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify only regular activities are returned
        activity_ids = [item['id'] for item in response.data['results']]
        self.assertNotIn(str(one_off_activity.id), activity_ids)
        self.assertIn(str(regular_activity.id), activity_ids)