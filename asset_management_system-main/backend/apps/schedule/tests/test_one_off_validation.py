"""
Tests for one-off activity validation.
"""
import uuid
from datetime import date, timedelta
from django.test import TestCase
from rest_framework.exceptions import ValidationError

from apps.schedule.models import Activity, UserGroup
from apps.master.models import ActivityType
from apps.assets.models import Asset
from apps.company.models import Company
from apps.schedule.services.activity_validation_service import ActivityValidationService
from django.contrib.auth import get_user_model

User = get_user_model()


class OneOffActivityValidationTests(TestCase):
    """
    Test cases for one-off activity validation.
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

        # Create valid data for tests
        self.valid_data = {
            'name': 'Test One-Off Activity',
            'asset_ids': [str(self.asset.id)],
            'activity_type_id': str(self.activity_type.id),
            'user_group_id': str(self.user_group.id),
            'start_date': date.today() + timedelta(days=1),
            'execution_before': 7
        }

    def test_valid_data(self):
        """
        Test validation with valid data.
        """
        # Validate data
        validated_data = ActivityValidationService.validate_one_off_activity_data(self.valid_data)
        
        # Check that validation passed
        self.assertEqual(validated_data['name'], self.valid_data['name'])
        self.assertEqual(validated_data['asset_ids'], self.valid_data['asset_ids'])
        self.assertEqual(validated_data['activity_type_id'], self.valid_data['activity_type_id'])
        self.assertEqual(validated_data['user_group_id'], self.valid_data['user_group_id'])
        self.assertEqual(validated_data['start_date'], self.valid_data['start_date'])
        self.assertEqual(validated_data['execution_before'], self.valid_data['execution_before'])

    def test_missing_name(self):
        """
        Test validation with missing name.
        """
        # Remove name from data
        data = self.valid_data.copy()
        data.pop('name')
        
        # Validate data
        with self.assertRaises(ValidationError) as context:
            ActivityValidationService.validate_one_off_activity_data(data)
        
        # Check error message
        self.assertIn('name', context.exception.detail)

    def test_missing_asset_ids(self):
        """
        Test validation with missing asset_ids.
        """
        # Remove asset_ids from data
        data = self.valid_data.copy()
        data.pop('asset_ids')
        
        # Validate data
        with self.assertRaises(ValidationError) as context:
            ActivityValidationService.validate_one_off_activity_data(data)
        
        # Check error message
        self.assertIn('asset_ids', context.exception.detail)

    def test_empty_asset_ids(self):
        """
        Test validation with empty asset_ids.
        """
        # Set asset_ids to empty list
        data = self.valid_data.copy()
        data['asset_ids'] = []
        
        # Validate data
        with self.assertRaises(ValidationError) as context:
            ActivityValidationService.validate_one_off_activity_data(data)
        
        # Check error message
        self.assertIn('asset_ids', context.exception.detail)

    def test_invalid_asset_id(self):
        """
        Test validation with invalid asset_id.
        """
        # Set asset_ids to invalid UUID
        data = self.valid_data.copy()
        data['asset_ids'] = [str(uuid.uuid4())]
        
        # Validate data
        with self.assertRaises(ValidationError) as context:
            ActivityValidationService.validate_one_off_activity_data(data)
        
        # Check error message
        self.assertIn('asset_ids', context.exception.detail)

    def test_past_start_date(self):
        """
        Test validation with past start date.
        """
        # Set start_date to past date
        data = self.valid_data.copy()
        data['start_date'] = date.today() - timedelta(days=1)
        
        # Validate data
        with self.assertRaises(ValidationError) as context:
            ActivityValidationService.validate_one_off_activity_data(data)
        
        # Check error message
        self.assertIn('start_date', context.exception.detail)

    def test_negative_execution_before(self):
        """
        Test validation with negative execution_before.
        """
        # Set execution_before to negative value
        data = self.valid_data.copy()
        data['execution_before'] = -1
        
        # Validate data
        with self.assertRaises(ValidationError) as context:
            ActivityValidationService.validate_one_off_activity_data(data)
        
        # Check error message
        self.assertIn('execution_before', context.exception.detail)

    def test_invalid_activity_type_id(self):
        """
        Test validation with invalid activity_type_id.
        """
        # Set activity_type_id to invalid UUID
        data = self.valid_data.copy()
        data['activity_type_id'] = str(uuid.uuid4())
        
        # Validate data
        with self.assertRaises(ValidationError) as context:
            ActivityValidationService.validate_one_off_activity_data(data)
        
        # Check error message
        self.assertIn('activity_type_id', context.exception.detail)

    def test_invalid_user_group_id(self):
        """
        Test validation with invalid user_group_id.
        """
        # Set user_group_id to invalid UUID
        data = self.valid_data.copy()
        data['user_group_id'] = str(uuid.uuid4())
        
        # Validate data
        with self.assertRaises(ValidationError) as context:
            ActivityValidationService.validate_one_off_activity_data(data)
        
        # Check error message
        self.assertIn('user_group_id', context.exception.detail)