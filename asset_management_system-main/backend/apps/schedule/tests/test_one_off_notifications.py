"""
Tests for one-off activity notifications.
"""
import uuid
from datetime import date, timedelta
from unittest.mock import patch, MagicMock
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.schedule.models import Activity, UserGroup, UserGroupMember
from apps.master.models import ActivityType
from apps.assets.models import Asset
from apps.company.models import Company
from apps.schedule.services.activity_service import ActivityService
from django.contrib.auth import get_user_model

User = get_user_model()


class OneOffActivityNotificationTests(TestCase):
    """
    Test cases for one-off activity notifications.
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

        # Add user to the user group
        UserGroupMember.objects.create(
            user_group=self.user_group,
            user=self.user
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

    @patch('apps.notifications.services.NotificationService.create_notification')
    def test_one_off_activity_notification(self, mock_create_notification):
        """
        Test that notifications are created for one-off activities.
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

        # Call the notification creation method
        ActivityService._create_activity_notifications(activity, self.user_group)

        # Check that the notification service was called
        self.assertTrue(mock_create_notification.called)
        
        # Get the arguments passed to the notification service
        args, kwargs = mock_create_notification.call_args
        
        # Check that the notification type is correct for one-off activities
        self.assertEqual(kwargs['notification_type'], 'ONE_OFF_ACTIVITY_CREATED')
        
        # Check that the context data includes is_one_off=True
        self.assertTrue(kwargs['context_data']['activity']['is_one_off'])

    @patch('apps.notifications.services.NotificationService.create_notification')
    def test_regular_activity_notification(self, mock_create_notification):
        """
        Test that notifications are created for regular activities.
        """
        # Create a regular activity (not one-off)
        activity = Activity.objects.create(
            is_one_off=False,
            activity_type=self.activity_type,
            asset=self.asset,
            user_group=self.user_group,
            generation_date=date.today(),
            due_date=date.today() + timedelta(days=7),
            status='PENDING',
            task_id='TEST-REGULAR'
        )

        # Call the notification creation method
        ActivityService._create_activity_notifications(activity, self.user_group)

        # Check that the notification service was called
        self.assertTrue(mock_create_notification.called)
        
        # Get the arguments passed to the notification service
        args, kwargs = mock_create_notification.call_args
        
        # Check that the notification type is correct for regular activities
        self.assertEqual(kwargs['notification_type'], 'SCHEDULE_ACTIVITY_GENERATED')
        
        # Check that the context data includes is_one_off=False
        self.assertFalse(kwargs['context_data']['activity']['is_one_off'])