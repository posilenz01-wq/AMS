"""
Tests for the TransferStatusAutomationService.
"""
from django.test import TestCase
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
from apps.assets.transfers.services.transfer_status_automation_service import TransferStatusAutomationService
from apps.rfid.models import Vehicle, Reader

User = get_user_model()

class TransferStatusAutomationServiceTestCase(TestCase):
    """
    Test case for the TransferStatusAutomationService.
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
        self.transfer_detail2 = AssetTransferRequestDetail.objects.create(
            transfer_request=self.transfer_request,
            asset=self.asset2,
            from_location=self.location1,
            current_custodian=self.user,
            current_department=self.department
        )
    
    def test_update_transfer_status(self):
        """
        Test manually updating a transfer status.
        """
        # Update transfer status
        updated_transfer = TransferStatusAutomationService.update_transfer_status(
            transfer_id=str(self.transfer_request.id),
            new_status=TransferStatus.CANCELLED,
            user=self.user,
            comments="Test cancellation"
        )

        # Check the returned transfer
        self.assertEqual(updated_transfer.id, self.transfer_request.id)
        self.assertEqual(updated_transfer.status, TransferStatus.CANCELLED)

        # Check transfer request
        self.transfer_request.refresh_from_db()
        self.assertEqual(self.transfer_request.status, TransferStatus.CANCELLED)

    def test_get_valid_status_transitions(self):
        """
        Test getting valid status transitions.
        """
        # Get valid transitions for APPROVED status
        transitions = TransferStatusAutomationService.get_valid_status_transitions(TransferStatus.APPROVED)
        
        # Check transitions
        self.assertIn(TransferStatus.CHECKED_OUT, transitions)
        self.assertIn(TransferStatus.CANCELLED, transitions)
        self.assertEqual(len(transitions), 2)
        
        # Get valid transitions for CHECKED_OUT status
        transitions = TransferStatusAutomationService.get_valid_status_transitions(TransferStatus.CHECKED_OUT)

        # Check transitions
        self.assertIn(TransferStatus.CHECKED_IN, transitions)
        self.assertIn(TransferStatus.CANCELLED, transitions)
        self.assertEqual(len(transitions), 2)
    
    def test_get_status_flow(self):
        """
        Test getting the complete status flow.
        """
        # Get status flow
        status_flow = TransferStatusAutomationService.get_status_flow()
        
        # Check status flow
        self.assertIn(TransferStatus.APPROVED, status_flow)
        self.assertIn(TransferStatus.CHECKED_OUT, status_flow)
        self.assertIn(TransferStatus.CHECKED_IN, status_flow)
        
        # Check APPROVED status details
        approved_status = status_flow[TransferStatus.APPROVED]
        self.assertIn(TransferStatus.CHECKED_OUT, approved_status['next_statuses'])
        self.assertTrue(approved_status['rfid_triggered'])
        
        # Check CHECKED_OUT status details
        checked_out_status = status_flow[TransferStatus.CHECKED_OUT]
        self.assertIn(TransferStatus.CHECKED_IN, checked_out_status['next_statuses'])
        self.assertTrue(checked_out_status['rfid_triggered'])