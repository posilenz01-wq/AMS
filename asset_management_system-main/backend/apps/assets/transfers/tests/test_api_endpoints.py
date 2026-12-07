"""
Tests for the API endpoints.
"""
import uuid
import json
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.assets.models import Asset
from apps.master.models import Location
from apps.company.models import Company, Department
from apps.assets.transfers.models import (
    AssetTransferRequest,
    AssetTransferRequestDetail,
    TransferStatus
)
from apps.rfid.models import Vehicle, Reader

User = get_user_model()

class APIEndpointsTestCase(TestCase):
    """
    Test case for the API endpoints.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        # Create company
        self.company = Company.objects.create(name="Test Company")
        
        # Create user
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpassword"
        )
        self.user.company = self.company
        self.user.save()
        
        # Create locations
        self.location1 = Location.objects.create(
            name="Location 1",
            company=self.company
        )
        self.location2 = Location.objects.create(
            name="Location 2",
            company=self.company
        )
        
        # Create department
        self.department = Department.objects.create(
            name="Test Department",
            company=self.company
        )
        
        # Create assets
        self.asset1 = Asset.objects.create(
            asset_name="Asset 1",
            asset_tag="A001",
            location=self.location1,
            department=self.department,
            assigned_to=self.user,
            company=self.company,
            epc_id="EPC-ASSET-001"
        )
        self.asset2 = Asset.objects.create(
            asset_name="Asset 2",
            asset_tag="A002",
            location=self.location1,
            department=self.department,
            assigned_to=self.user,
            company=self.company,
            epc_id="EPC-ASSET-002"
        )
        
        # Create vehicle
        self.vehicle = Vehicle.objects.create(
            name="Test Vehicle",
            registration_number="TV001",
            epc_id="EPC-VEHICLE-001",
            company=self.company
        )
        
        # Create readers
        self.exit_reader = Reader.objects.create(
            name="Exit Reader",
            device_id="EXIT-001",
            reader_type="EXIT",
            location=self.location1,
            company=self.company
        )
        self.entry_reader = Reader.objects.create(
            name="Entry Reader",
            device_id="ENTRY-001",
            reader_type="ENTRY",
            location=self.location2,
            company=self.company
        )
        
        # Create transfer request
        self.transfer_request = AssetTransferRequest.objects.create(
            reason="relocation",
            to_location=self.location2,
            target_custodian=self.user,
            target_department=self.department,
            status=TransferStatus.APPROVED,
            created_by=self.user,
            company=self.company,
            movement_tracking_enabled=True,
            tracking_type='VEHICLE',
            vehicle=self.vehicle
        )
        
        # Add assets to transfer request
        self.transfer_detail1 = AssetTransferRequestDetail.objects.create(
            transfer_request=self.transfer_request,
            asset=self.asset1,
            from_location=self.location1,
            current_custodian=self.user,
            current_department=self.department
        )
        
        # Set up API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
    
    def test_transfer_status_flow_endpoint(self):
        """
        Test the transfer status flow endpoint.
        """
        # Create URL
        url = reverse('transfer-status-flow')
        
        # Make request
        response = self.client.get(url)
        
        # Check response
        self.assertEqual(response.status_code, 200)
        self.assertIn(TransferStatus.APPROVED, response.data)
        self.assertIn(TransferStatus.CHECKED_OUT, response.data)
        self.assertIn(TransferStatus.CHECKED_IN, response.data)
        
        # Check APPROVED status details
        approved_status = response.data[TransferStatus.APPROVED]
        self.assertIn(TransferStatus.CHECKED_OUT, approved_status['next_statuses'])
        self.assertTrue(approved_status['rfid_triggered'])
    
    def test_transfer_status_update_endpoint(self):
        """
        Test the transfer status update endpoint.
        """
        # Create URL
        url = reverse('transfer-status-update', args=[self.transfer_request.id])
        
        # Create data
        data = {
            'new_status': TransferStatus.CANCELLED,
            'reason': 'Test cancellation'
        }
        
        # Make request
        response = self.client.post(url, data, format='json')
        
        # Check response
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['transfer_id'], str(self.transfer_request.id))
        self.assertEqual(response.data['previous_status'], TransferStatus.APPROVED)
        self.assertEqual(response.data['new_status'], TransferStatus.CANCELLED)
        
        # Check transfer request
        self.transfer_request.refresh_from_db()
        self.assertEqual(self.transfer_request.status, TransferStatus.CANCELLED)
    
    def test_transfer_status_update_endpoint_invalid_transition(self):
        """
        Test the transfer status update endpoint with an invalid transition.
        """
        # Create URL
        url = reverse('transfer-status-update', args=[self.transfer_request.id])
        
        # Create data
        data = {
            'new_status': TransferStatus.DRAFT,  # Invalid transition from APPROVED to DRAFT
            'reason': 'Test invalid transition'
        }
        
        # Make request
        response = self.client.post(url, data, format='json')
        
        # Check response
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', response.data)
        self.assertIn('Invalid status transition', response.data['error'])
        
        # Check transfer request (should not be changed)
        self.transfer_request.refresh_from_db()
        self.assertEqual(self.transfer_request.status, TransferStatus.APPROVED)