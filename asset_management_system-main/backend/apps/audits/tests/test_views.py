from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status
from datetime import timedelta
from apps.audits.models import (
    AuditRequest, AuditType, AuditScope, AuditStatus, DetailedAuditConfig,
    SpecificAssetAuditConfig, AuditAsset, AuditAssetStatus, AuditStatusHistory
)
from unittest.mock import patch

User = get_user_model()


class AuditRequestViewSetTest(APITestCase):
    """
    Test case for the AuditRequestViewSet.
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
        
        self.client.force_authenticate(user=self.user)
        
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
        
        self.list_url = reverse('audits_audit-list')
        self.detail_url = reverse('audits_audit-detail', kwargs={'pk': self.audit_request.pk})
    
    def test_list_audit_requests(self):
        """
        Test that a list of audit requests can be retrieved.
        """
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_retrieve_audit_request(self):
        """
        Test that a specific audit request can be retrieved.
        """
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Test Audit')
    
    def test_create_audit_request(self):
        """
        Test that a new audit request can be created.
        """
        data = {
            'name': 'New Audit',
            'audit_type': AuditType.AIDED,
            'audit_scope': AuditScope.DETAILED,
            'start_date': timezone.now().date().isoformat(),
            'end_date': (timezone.now() + timedelta(days=14)).date().isoformat(),
            'visible_fields': ['asset_tag', 'serial_number', 'model', 'status']
        }
        
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(AuditRequest.objects.count(), 2)
        self.assertEqual(response.data['name'], 'New Audit')
        self.assertEqual(response.data['created_by'], self.user.id)
    
    def test_update_audit_request(self):
        """
        Test that an audit request can be updated.
        """
        data = {
            'name': 'Updated Audit',
            'audit_type': self.audit_request.audit_type,
            'audit_scope': self.audit_request.audit_scope,
            'start_date': self.audit_request.start_date.isoformat(),
            'end_date': self.audit_request.end_date.isoformat(),
            'status': AuditStatus.IN_PROGRESS,
            'visible_fields': self.audit_request.visible_fields
        }
        
        response = self.client.put(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.audit_request.refresh_from_db()
        self.assertEqual(self.audit_request.name, 'Updated Audit')
        self.assertEqual(self.audit_request.status, AuditStatus.IN_PROGRESS)
    
    def test_delete_audit_request(self):
        """
        Test that an audit request can be deleted.
        """
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(AuditRequest.objects.count(), 0)
        
    def test_approve_audit(self):
        """
        Test that a re-verifier can approve an audit.
        """
        # Create a re-verifier user
        re_verifier = User.objects.create_user(
            username='reverifier',
            email='reverifier@example.com',
            password='reverifierpassword'
        )
        
        # Assign the re-verifier to the audit request
        self.audit_request.re_verifier = re_verifier
        self.audit_request.status = AuditStatus.PENDING_REVERIFIER
        self.audit_request.save()
        
        # Authenticate as the re-verifier
        self.client.force_authenticate(user=re_verifier)
        
        # Approve the audit
        approve_url = reverse('audits_audit-approve', kwargs={'pk': self.audit_request.pk})
        data = {'comments': 'Audit approved after verification.'}
        response = self.client.post(approve_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.audit_request.refresh_from_db()
        self.assertEqual(self.audit_request.status, AuditStatus.COMPLETED)
        
        # Check that a status history entry was created
        status_history = AuditStatusHistory.objects.filter(
            audit_request=self.audit_request,
            status=AuditStatus.COMPLETED
        ).latest('changed_at')
        self.assertEqual(status_history.changed_by, re_verifier)
        self.assertEqual(status_history.comments, 'Audit approved after verification.')
    
    def test_decline_audit(self):
        """
        Test that a re-verifier can decline an audit.
        """
        # Create a re-verifier user
        re_verifier = User.objects.create_user(
            username='reverifier',
            email='reverifier@example.com',
            password='reverifierpassword'
        )
        
        # Assign the re-verifier to the audit request
        self.audit_request.re_verifier = re_verifier
        self.audit_request.status = AuditStatus.PENDING_REVERIFIER
        self.audit_request.save()
        
        # Create some audit assets
        with patch('apps.audits.models.AuditAsset.asset'):
            for i in range(3):
                AuditAsset.objects.create(
                    audit_request=self.audit_request,
                    status=AuditAssetStatus.PRESENT,
                    verified_by=self.user,
                    verified_at=timezone.now(),
                    remarks=f'Asset {i} verified'
                )
        
        # Authenticate as the re-verifier
        self.client.force_authenticate(user=re_verifier)
        
        # Decline the audit
        decline_url = reverse('audits_audit-decline', kwargs={'pk': self.audit_request.pk})
        revised_end_date = (timezone.now() + timedelta(days=14)).date().isoformat()
        data = {
            'revised_end_date': revised_end_date,
            'comments': 'Audit declined, needs more verification.'
        }
        response = self.client.post(decline_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.audit_request.refresh_from_db()
        self.assertEqual(self.audit_request.status, AuditStatus.PENDING)
        self.assertEqual(self.audit_request.end_date.isoformat(), revised_end_date)
        
        # Check that all assets were reset to NO_ACTION
        for asset in AuditAsset.objects.filter(audit_request=self.audit_request):
            self.assertEqual(asset.status, AuditAssetStatus.NO_ACTION)
            self.assertIsNone(asset.verified_by)
            self.assertIsNone(asset.verified_at)
            self.assertEqual(asset.remarks, '')
            self.assertIsNone(asset.reverified_by)
            self.assertIsNone(asset.reverified_at)
            self.assertEqual(asset.reverification_remarks, '')
        
        # Check that a status history entry was created
        status_history = AuditStatusHistory.objects.filter(
            audit_request=self.audit_request,
            status=AuditStatus.PENDING
        ).latest('changed_at')
        self.assertEqual(status_history.changed_by, re_verifier)
        self.assertEqual(status_history.comments, 'Audit declined, needs more verification.')
    
    def test_approve_audit_not_reverifier(self):
        """
        Test that a non-re-verifier cannot approve an audit.
        """
        # Create a re-verifier user
        re_verifier = User.objects.create_user(
            username='reverifier',
            email='reverifier@example.com',
            password='reverifierpassword'
        )
        
        # Assign the re-verifier to the audit request
        self.audit_request.re_verifier = re_verifier
        self.audit_request.status = AuditStatus.PENDING_REVERIFIER
        self.audit_request.save()
        
        # Authenticate as a different user (not the re-verifier)
        self.client.force_authenticate(user=self.user)
        
        # Try to approve the audit
        approve_url = reverse('audits_audit-approve', kwargs={'pk': self.audit_request.pk})
        data = {'comments': 'Audit approved after verification.'}
        response = self.client.post(approve_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.audit_request.refresh_from_db()
        self.assertEqual(self.audit_request.status, AuditStatus.PENDING_REVERIFIER)
    
    def test_decline_audit_not_reverifier(self):
        """
        Test that a non-re-verifier cannot decline an audit.
        """
        # Create a re-verifier user
        re_verifier = User.objects.create_user(
            username='reverifier',
            email='reverifier@example.com',
            password='reverifierpassword'
        )
        
        # Assign the re-verifier to the audit request
        self.audit_request.re_verifier = re_verifier
        self.audit_request.status = AuditStatus.PENDING_REVERIFIER
        self.audit_request.save()
        
        # Authenticate as a different user (not the re-verifier)
        self.client.force_authenticate(user=self.user)
        
        # Try to decline the audit
        decline_url = reverse('audits_audit-decline', kwargs={'pk': self.audit_request.pk})
        revised_end_date = (timezone.now() + timedelta(days=14)).date().isoformat()
        data = {
            'revised_end_date': revised_end_date,
            'comments': 'Audit declined, needs more verification.'
        }
        response = self.client.post(decline_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.audit_request.refresh_from_db()
        self.assertEqual(self.audit_request.status, AuditStatus.PENDING_REVERIFIER)
    
    def test_approve_audit_wrong_status(self):
        """
        Test that an audit not in PENDING_REVERIFIER status cannot be approved.
        """
        # Create a re-verifier user
        re_verifier = User.objects.create_user(
            username='reverifier',
            email='reverifier@example.com',
            password='reverifierpassword'
        )
        
        # Assign the re-verifier to the audit request but keep status as PENDING
        self.audit_request.re_verifier = re_verifier
        self.audit_request.status = AuditStatus.PENDING
        self.audit_request.save()
        
        # Authenticate as the re-verifier
        self.client.force_authenticate(user=re_verifier)
        
        # Try to approve the audit
        approve_url = reverse('audits_audit-approve', kwargs={'pk': self.audit_request.pk})
        data = {'comments': 'Audit approved after verification.'}
        response = self.client.post(approve_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.audit_request.refresh_from_db()
        self.assertEqual(self.audit_request.status, AuditStatus.PENDING)
    
    def test_decline_audit_missing_end_date(self):
        """
        Test that declining an audit requires a revised_end_date parameter.
        """
        # Create a re-verifier user
        re_verifier = User.objects.create_user(
            username='reverifier',
            email='reverifier@example.com',
            password='reverifierpassword'
        )
        
        # Assign the re-verifier to the audit request
        self.audit_request.re_verifier = re_verifier
        self.audit_request.status = AuditStatus.PENDING_REVERIFIER
        self.audit_request.save()
        
        # Authenticate as the re-verifier
        self.client.force_authenticate(user=re_verifier)
        
        # Try to decline the audit without providing a revised_end_date
        decline_url = reverse('audits_audit-decline', kwargs={'pk': self.audit_request.pk})
        data = {'comments': 'Audit declined, needs more verification.'}
        response = self.client.post(decline_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.audit_request.refresh_from_db()
        self.assertEqual(self.audit_request.status, AuditStatus.PENDING_REVERIFIER)


class DetailedAuditConfigViewSetTest(APITestCase):
    """
    Test case for the DetailedAuditConfigViewSet.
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
        
        self.client.force_authenticate(user=self.user)
        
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
        
        self.list_url = reverse('detailed_audit_config-list')
        self.detail_url = reverse('detailed_audit_config-detail', kwargs={'pk': self.detailed_config.pk})
    
    def test_list_detailed_audit_configs(self):
        """
        Test that a list of detailed audit configs can be retrieved.
        """
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_retrieve_detailed_audit_config(self):
        """
        Test that a specific detailed audit config can be retrieved.
        """
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['audit_request'], self.audit_request.id)
    
    def test_create_detailed_audit_config(self):
        """
        Test that a new detailed audit config can be created.
        """
        # Create a new audit request for this test
        new_audit_request = AuditRequest.objects.create(
            name='New Detailed Audit',
            audit_type=AuditType.AIDED,
            audit_scope=AuditScope.DETAILED,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=14)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag', 'serial_number', 'model'],
            created_by=self.user
        )
        
        data = {
            'audit_request': new_audit_request.id,
            'statuses': ['active', 'maintenance'],
            'conditions': ['excellent', 'good'],
            'categories': [3, 4],
            'locations': [2, 3],
            'departments': [4]
        }
        
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(DetailedAuditConfig.objects.count(), 2)
        self.assertEqual(response.data['audit_request'], new_audit_request.id)
    
    def test_update_detailed_audit_config(self):
        """
        Test that a detailed audit config can be updated.
        """
        data = {
            'audit_request': self.audit_request.id,
            'statuses': ['active', 'inactive', 'maintenance'],
            'conditions': ['new', 'used', 'refurbished'],
            'categories': [1, 2, 3],
            'locations': [1, 2],
            'departments': [1, 2, 3, 4]
        }
        
        response = self.client.put(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.detailed_config.refresh_from_db()
        self.assertEqual(self.detailed_config.statuses, ['active', 'inactive', 'maintenance'])
        self.assertEqual(self.detailed_config.conditions, ['new', 'used', 'refurbished'])
        self.assertEqual(self.detailed_config.categories, [1, 2, 3])
        self.assertEqual(self.detailed_config.locations, [1, 2])
        self.assertEqual(self.detailed_config.departments, [1, 2, 3, 4])
    
    def test_delete_detailed_audit_config(self):
        """
        Test that a detailed audit config can be deleted.
        """
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(DetailedAuditConfig.objects.count(), 0)
    
    def test_validation_audit_scope(self):
        """
        Test that a detailed audit config can only be created for audit requests with 'detailed' scope.
        """
        # Create a specific scope audit request
        specific_audit_request = AuditRequest.objects.create(
            name='Specific Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag'],
            created_by=self.user
        )
        
        data = {
            'audit_request': specific_audit_request.id,
            'statuses': ['active'],
            'conditions': ['new'],
            'categories': [1],
            'locations': [1],
            'departments': [1]
        }
        
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class SpecificAssetAuditConfigViewSetTest(APITestCase):
    """
    Test case for the SpecificAssetAuditConfigViewSet.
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
        
        self.client.force_authenticate(user=self.user)
        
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
        
        # Create a mock for the Asset model
        with patch('apps.audits.models.SpecificAssetAuditConfig.assets'):
            self.specific_config = SpecificAssetAuditConfig.objects.create(
                audit_request=self.audit_request
            )
        
        self.list_url = reverse('specific_audit_config-list')
        self.detail_url = reverse('specific_audit_config-detail', kwargs={'pk': self.specific_config.pk})
    
    def test_list_specific_audit_configs(self):
        """
        Test that a list of specific audit configs can be retrieved.
        """
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_retrieve_specific_audit_config(self):
        """
        Test that a specific audit config can be retrieved.
        """
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['audit_request'], self.audit_request.id)
    
    def test_create_specific_audit_config(self):
        """
        Test that a new specific audit config can be created.
        """
        # Create a new audit request for this test
        new_audit_request = AuditRequest.objects.create(
            name='New Specific Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=14)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag', 'serial_number', 'model'],
            created_by=self.user
        )
        
        data = {
            'audit_request': new_audit_request.id,
        }
        
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(SpecificAssetAuditConfig.objects.count(), 2)
        self.assertEqual(response.data['audit_request'], new_audit_request.id)
    
    def test_update_specific_audit_config(self):
        """
        Test that a specific audit config can be updated.
        """
        data = {
            'audit_request': self.audit_request.id,
        }
        
        response = self.client.put(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.specific_config.refresh_from_db()
        self.assertEqual(self.specific_config.audit_request, self.audit_request)
    
    def test_delete_specific_audit_config(self):
        """
        Test that a specific audit config can be deleted.
        """
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(SpecificAssetAuditConfig.objects.count(), 0)
    
    def test_validation_audit_scope(self):
        """
        Test that a specific audit config can only be created for audit requests with 'specific' scope.
        """
        # Create a detailed scope audit request
        detailed_audit_request = AuditRequest.objects.create(
            name='Detailed Audit',
            audit_type=AuditType.AIDED,
            audit_scope=AuditScope.DETAILED,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag'],
            created_by=self.user
        )
        
        data = {
            'audit_request': detailed_audit_request.id,
        }
        
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class AuditAssetViewSetTest(APITestCase):
    """
    Test case for the AuditAssetViewSet.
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
        
        self.client.force_authenticate(user=self.user)
        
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
        
        # Create a specific audit config
        self.specific_config = SpecificAssetAuditConfig.objects.create(
            audit_request=self.audit_request
        )
        
        # Create a mock for the Asset model
        with patch('apps.audits.models.AuditAsset.asset'):
            self.audit_asset = AuditAsset.objects.create(
                audit_request=self.audit_request,
                specific_config=self.specific_config,
                status=AuditAssetStatus.NO_ACTION,
                remarks='Test remarks',
                is_extra_asset=False
            )
        
        self.list_url = reverse('audit_asset-list')
        self.detail_url = reverse('audit_asset-detail', kwargs={'pk': self.audit_asset.pk})
    
    def test_list_audit_assets(self):
        """
        Test that a list of audit assets can be retrieved.
        """
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_retrieve_audit_asset(self):
        """
        Test that a specific audit asset can be retrieved.
        """
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['audit_request'], self.audit_request.id)
        self.assertEqual(response.data['specific_config'], self.specific_config.id)
        self.assertEqual(response.data['status'], AuditAssetStatus.NO_ACTION)
    
    def test_create_audit_asset(self):
        """
        Test that a new audit asset can be created.
        """
        # Create a new audit request for this test
        new_audit_request = AuditRequest.objects.create(
            name='New Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=14)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag', 'serial_number', 'model'],
            created_by=self.user
        )
        
        # Create a specific audit config for the new audit request
        new_specific_config = SpecificAssetAuditConfig.objects.create(
            audit_request=new_audit_request
        )
        
        # Mock the Asset model for the test
        with patch('apps.audits.models.AuditAsset.asset'):
            data = {
                'audit_request': new_audit_request.id,
                'specific_config': new_specific_config.id,
                'status': AuditAssetStatus.PRESENT,
                'remarks': 'New remarks',
                'is_extra_asset': True
            }
            
            response = self.client.post(self.list_url, data, format='json')
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.assertEqual(AuditAsset.objects.count(), 2)
            self.assertEqual(response.data['audit_request'], new_audit_request.id)
            self.assertEqual(response.data['status'], AuditAssetStatus.PRESENT)
            self.assertEqual(response.data['remarks'], 'New remarks')
            self.assertTrue(response.data['is_extra_asset'])
    
    def test_update_audit_asset(self):
        """
        Test that an audit asset can be updated.
        """
        data = {
            'audit_request': self.audit_request.id,
            'specific_config': self.specific_config.id,
            'status': AuditAssetStatus.PRESENT,
            'remarks': 'Updated remarks',
            'is_extra_asset': True
        }
        
        response = self.client.patch(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.audit_asset.refresh_from_db()
        self.assertEqual(self.audit_asset.status, AuditAssetStatus.PRESENT)
        self.assertEqual(self.audit_asset.remarks, 'Updated remarks')
        self.assertTrue(self.audit_asset.is_extra_asset)
        self.assertEqual(self.audit_asset.verified_by, self.user)
        self.assertIsNotNone(self.audit_asset.verified_at)
    
    def test_delete_audit_asset(self):
        """
        Test that an audit asset can be deleted.
        """
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(AuditAsset.objects.count(), 0)


class AuditStatusHistoryViewSetTest(APITestCase):
    """
    Test case for the AuditStatusHistoryViewSet.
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
        
        self.client.force_authenticate(user=self.user)
        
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
        
        self.list_url = reverse('audit_status_history-list')
        self.detail_url = reverse('audit_status_history-detail', kwargs={'pk': self.status_history.pk})
    
    def test_list_audit_status_histories(self):
        """
        Test that a list of audit status histories can be retrieved.
        """
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_retrieve_audit_status_history(self):
        """
        Test that a specific audit status history can be retrieved.
        """
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['audit_request'], self.audit_request.id)
        self.assertEqual(response.data['status'], AuditStatus.IN_PROGRESS)
        self.assertEqual(response.data['comments'], 'Status changed to In Progress')
    
    def test_create_audit_status_history(self):
        """
        Test that a new audit status history can be created.
        """
        data = {
            'audit_request': self.audit_request.id,
            'status': AuditStatus.COMPLETED,
            'comments': 'Status changed to Completed'
        }
        
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(AuditStatusHistory.objects.count(), 2)
        self.assertEqual(response.data['audit_request'], self.audit_request.id)
        self.assertEqual(response.data['status'], AuditStatus.COMPLETED)
        self.assertEqual(response.data['comments'], 'Status changed to Completed')
        self.assertEqual(response.data['changed_by'], self.user.id)
    
    def test_update_audit_status_history(self):
        """
        Test that an audit status history can be updated.
        """
        data = {
            'audit_request': self.audit_request.id,
            'status': AuditStatus.COMPLETED,
            'comments': 'Updated comments'
        }
        
        response = self.client.put(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.status_history.refresh_from_db()
        self.assertEqual(self.status_history.status, AuditStatus.COMPLETED)
        self.assertEqual(self.status_history.comments, 'Updated comments')
    
    def test_delete_audit_status_history(self):
        """
        Test that an audit status history can be deleted.
        """
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(AuditStatusHistory.objects.count(), 0)


class PendingAuditsEndpointTest(APITestCase):
    """
    Test case for the pending_audits endpoint.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        # Create users
        self.auditor = User.objects.create_user(
            username='auditor',
            email='auditor@example.com',
            password='auditorpassword'
        )
        
        self.reverifier = User.objects.create_user(
            username='reverifier',
            email='reverifier@example.com',
            password='reverifierpassword'
        )
        
        self.asset_manager = User.objects.create_user(
            username='assetmanager',
            email='assetmanager@example.com',
            password='assetmanagerpassword'
        )
        
        # Create audit requests
        # Pending audit assigned to auditor
        self.pending_audit = AuditRequest.objects.create(
            name='Pending Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.PENDING,
            visible_fields=['asset_tag', 'serial_number', 'location'],
            created_by=self.asset_manager,
            assigned_auditor=self.auditor
        )
        
        # In progress audit assigned to auditor
        self.in_progress_audit = AuditRequest.objects.create(
            name='In Progress Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.IN_PROGRESS,
            visible_fields=['asset_tag', 'serial_number', 'location'],
            created_by=self.asset_manager,
            assigned_auditor=self.auditor
        )
        
        # Pending reverifier audit assigned to reverifier
        self.pending_reverifier_audit = AuditRequest.objects.create(
            name='Pending Reverifier Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.PENDING_REVERIFIER,
            visible_fields=['asset_tag', 'serial_number', 'location'],
            created_by=self.asset_manager,
            assigned_auditor=self.auditor,
            re_verifier=self.reverifier
        )
        
        # Completed audit
        self.completed_audit = AuditRequest.objects.create(
            name='Completed Audit',
            audit_type=AuditType.SELF,
            audit_scope=AuditScope.SPECIFIC,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=7)).date(),
            status=AuditStatus.COMPLETED,
            visible_fields=['asset_tag', 'serial_number', 'location'],
            created_by=self.asset_manager,
            assigned_auditor=self.auditor
        )
        
        self.pending_audits_url = reverse('audits_audit-pending-audits')
    
    def test_pending_audits_for_auditor(self):
        """
        Test that the pending_audits endpoint returns pending and in-progress audits for auditors.
        """
        self.client.force_authenticate(user=self.auditor)
        response = self.client.get(self.pending_audits_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Should return pending and in-progress audits assigned to the auditor
        audit_ids = [audit['id'] for audit in response.data['results']]
        self.assertIn(str(self.pending_audit.id), audit_ids)
        self.assertIn(str(self.in_progress_audit.id), audit_ids)
        self.assertNotIn(str(self.completed_audit.id), audit_ids)
    
    def test_pending_audits_for_reverifier(self):
        """
        Test that the pending_audits endpoint returns pending reverifier audits for re-verifiers.
        """
        self.client.force_authenticate(user=self.reverifier)
        response = self.client.get(self.pending_audits_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Should return only pending reverifier audits assigned to the re-verifier
        audit_ids = [audit['id'] for audit in response.data['results']]
        self.assertIn(str(self.pending_reverifier_audit.id), audit_ids)
        self.assertNotIn(str(self.pending_audit.id), audit_ids)
        self.assertNotIn(str(self.in_progress_audit.id), audit_ids)
        self.assertNotIn(str(self.completed_audit.id), audit_ids)
    
    def test_pending_audits_for_asset_manager(self):
        """
        Test that the pending_audits endpoint returns all pending, in-progress, and pending reverifier audits for asset managers.
        """
        # Mock the asset_manager role
        with patch.object(self.asset_manager, 'role_assignments') as mock_role_assignments:
            mock_role_assignments.filter.return_value.exists.return_value = True
            
            self.client.force_authenticate(user=self.asset_manager)
            response = self.client.get(self.pending_audits_url)
            
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            
            # Should return all pending, in-progress, and pending reverifier audits
            audit_ids = [audit['id'] for audit in response.data['results']]
            self.assertIn(str(self.pending_audit.id), audit_ids)
            self.assertIn(str(self.in_progress_audit.id), audit_ids)
            self.assertIn(str(self.pending_reverifier_audit.id), audit_ids)
            self.assertNotIn(str(self.completed_audit.id), audit_ids)