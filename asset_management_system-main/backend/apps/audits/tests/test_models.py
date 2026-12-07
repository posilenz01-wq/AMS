from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from apps.audits.models import (
    AuditRequest, AuditType, AuditScope, AuditStatus, DetailedAuditConfig,
    SpecificAssetAuditConfig, AuditAsset, AuditAssetStatus, AuditStatusHistory
)
from unittest.mock import patch, MagicMock

User = get_user_model()


class AuditRequestModelTest(TestCase):
    """
    Test case for the AuditRequest model.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        
        self.audit_request = AuditRequest.objects.create(
            name='Test Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag', 'serial_number', 'location'],
            created_by=self.user
        )
    
    def test_audit_request_creation(self):
        """
        Test that an AuditRequest can be created with the expected values.
        """
        self.assertEqual(self.audit_request.name, 'Test Audit')
        self.assertEqual(self.audit_request.audit_type, AuditType.SELF)
        self.assertEqual(self.audit_request.audit_scope, AuditScope.SPECIFIC)
        self.assertEqual(self.audit_request.status, AuditStatus.PENDING)
        self.assertEqual(self.audit_request.created_by, self.user)
        self.assertListEqual(self.audit_request.visible_fields, ['asset_tag', 'serial_number', 'location'])
    
    def test_audit_request_str(self):
        """
        Test the string representation of an AuditRequest.
        """
        self.assertEqual(str(self.audit_request), 'Test Audit')


class DetailedAuditConfigModelTest(TestCase):
    """
    Test case for the DetailedAuditConfig model.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        
        self.audit_request = AuditRequest.objects.create(
            name='Test Detailed Audit',
            audit_type=AuditType.AIDED,
            audit_scope=AuditScope.DETAILED,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag', 'serial_number', 'location'],
            created_by=self.user
        )
        
        self.detailed_config = DetailedAuditConfig.objects.create(
            audit_request=self.audit_request,
            statuses=['active', 'inactive'],
            conditions=['new', 'used'],
            categories=[1, 2],
            locations=[1],
            departments=[1, 2, 3]
        )
    
    def test_detailed_audit_config_creation(self):
        """
        Test that a DetailedAuditConfig can be created with the expected values.
        """
        self.assertEqual(self.detailed_config.audit_request, self.audit_request)
        self.assertListEqual(self.detailed_config.statuses, ['active', 'inactive'])
        self.assertListEqual(self.detailed_config.conditions, ['new', 'used'])
        self.assertListEqual(self.detailed_config.categories, [1, 2])
        self.assertListEqual(self.detailed_config.locations, [1])
        self.assertListEqual(self.detailed_config.departments, [1, 2, 3])
    
    def test_detailed_audit_config_str(self):
        """
        Test the string representation of a DetailedAuditConfig.
        """
        self.assertEqual(str(self.detailed_config), f"Configuration for {self.audit_request.name}")


class SpecificAssetAuditConfigModelTest(TestCase):
    """
    Test case for the SpecificAssetAuditConfig model.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        
        self.audit_request = AuditRequest.objects.create(
            name='Test Specific Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag', 'serial_number', 'location'],
            created_by=self.user
        )
        
        # Create a mock Asset model
        self.asset_patcher = patch('apps.audits.models.AuditAsset.asset')
        self.mock_asset = self.asset_patcher.start()
        self.mock_asset.__str__.return_value = 'Mock Asset'
        
        # Create the specific audit config
        self.specific_config = SpecificAssetAuditConfig.objects.create(
            audit_request=self.audit_request
        )
        
    def tearDown(self):
        """
        Clean up after tests.
        """
        self.asset_patcher.stop()
    
    def test_specific_audit_config_creation(self):
        """
        Test that a SpecificAssetAuditConfig can be created with the expected values.
        """
        self.assertEqual(self.specific_config.audit_request, self.audit_request)
    
    def test_specific_audit_config_str(self):
        """
        Test the string representation of a SpecificAssetAuditConfig.
        """
        self.assertEqual(str(self.specific_config), f"Configuration for {self.audit_request.name}")


class AuditAssetModelTest(TestCase):
    """
    Test case for the AuditAsset model.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        
        self.audit_request = AuditRequest.objects.create(
            name='Test Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag', 'serial_number', 'location'],
            created_by=self.user
        )
        
        # Create a mock Asset model
        self.asset_patcher = patch('apps.audits.models.AuditAsset.asset')
        self.mock_asset = self.asset_patcher.start()
        self.mock_asset.__str__.return_value = 'Mock Asset'
        
        # Create the specific audit config
        self.specific_config = SpecificAssetAuditConfig.objects.create(
            audit_request=self.audit_request
        )
        
        # Create the audit asset
        self.audit_asset = AuditAsset.objects.create(
            audit_request=self.audit_request,
            specific_config=self.specific_config,
            status=AuditAssetStatus.NO_ACTION,
            remarks='Test remarks',
            is_extra_asset=False
        )
        
    def tearDown(self):
        """
        Clean up after tests.
        """
        self.asset_patcher.stop()
    
    def test_audit_asset_creation(self):
        """
        Test that an AuditAsset can be created with the expected values.
        """
        self.assertEqual(self.audit_asset.audit_request, self.audit_request)
        self.assertEqual(self.audit_asset.specific_config, self.specific_config)
        self.assertEqual(self.audit_asset.status, AuditAssetStatus.NO_ACTION)
        self.assertEqual(self.audit_asset.remarks, 'Test remarks')
        self.assertFalse(self.audit_asset.is_extra_asset)
        self.assertIsNone(self.audit_asset.verified_by)
        self.assertIsNone(self.audit_asset.verified_at)
    
    def test_audit_asset_str(self):
        """
        Test the string representation of an AuditAsset.
        """
        self.assertEqual(str(self.audit_asset), f"Mock Asset in {self.audit_request.name}")


class AuditStatusHistoryModelTest(TestCase):
    """
    Test case for the AuditStatusHistory model.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        
        self.audit_request = AuditRequest.objects.create(
            name='Test Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag', 'serial_number', 'location'],
            created_by=self.user
        )
        
        self.status_history = AuditStatusHistory.objects.create(
            audit_request=self.audit_request,
            status=AuditStatus.IN_PROGRESS,
            changed_by=self.user,
            comments='Status changed to In Progress'
        )
    
    def test_audit_status_history_creation(self):
        """
        Test that an AuditStatusHistory can be created with the expected values.
        """
        self.assertEqual(self.status_history.audit_request, self.audit_request)
        self.assertEqual(self.status_history.status, AuditStatus.IN_PROGRESS)
        self.assertEqual(self.status_history.changed_by, self.user)
        self.assertEqual(self.status_history.comments, 'Status changed to In Progress')
        self.assertIsNotNone(self.status_history.changed_at)
    
    def test_audit_status_history_str(self):
        """
        Test the string representation of an AuditStatusHistory.
        """
        expected_str = f"{self.audit_request.name} - {self.status_history.get_status_display()} - {self.status_history.changed_at}"
        self.assertEqual(str(self.status_history), expected_str)