"""
Tests for the integration between RFID scans and transfer status automation.
"""
import uuid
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
from apps.rfid.models import Vehicle, Reader
import unittest

User = get_user_model()

# TODO(rfid-cleanup): This whole test module was already permanently skipped before this cleanup
# (it targets `process_fixed_reader_scan`, a method that has never existed on any RFID service).
# It previously imported the removed `VehicleTransferMatchingService` under the alias
# `VehicleScanService`; that import has been dropped so the module can still be collected. The
# tests below need a real rewrite against whatever scan-processing entry point replaces it (see
# the TODO in apps/rfid/service.py about rebuilding on `MovementSession`) before they can be
# unskipped — `VehicleScanService` is left undefined here on purpose so a naive unskip fails fast.
# Separately, TransferStatusHistory (models_status.py) was removed in a follow-up cleanup — the
# `history = TransferStatusHistory.objects.filter(...)` assertions further down need to go too
# whenever this module gets its real rewrite.
@unittest.skip("VehicleScanService.process_fixed_reader_scan is not yet implemented in any service")
class RFIDIntegrationTestCase(TestCase):
    """
    Test case for the integration between RFID scans and transfer status automation.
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
    
    def test_process_fixed_reader_scan_vehicle_checkout(self):
        """
        Test processing a fixed reader scan of a vehicle for checkout.
        """
        # Process fixed reader scan
        result = VehicleScanService.process_fixed_reader_scan(
            reader_id=self.exit_reader.id,
            epc_ids=[self.vehicle.epc_id]
        )
        
        # Check result
        self.assertEqual(len(result['scanned_vehicles']), 1)
        self.assertEqual(len(result['scanned_assets']), 0)
        self.assertEqual(len(result['unrecognized_epc_ids']), 0)
        self.assertEqual(len(result['transfer_updates']), 1)
        
        # Check transfer update
        transfer_update = result['transfer_updates'][0]
        self.assertTrue(transfer_update.get('transfer_updated'))
        self.assertEqual(transfer_update.get('transfer_id'), str(self.transfer_request.id))
        self.assertEqual(transfer_update.get('previous_status'), TransferStatus.APPROVED)
        self.assertEqual(transfer_update.get('new_status'), TransferStatus.CHECKED_OUT)
        
        # Check transfer request
        self.transfer_request.refresh_from_db()
        self.assertEqual(self.transfer_request.status, TransferStatus.CHECKED_OUT)
        self.assertIsNotNone(self.transfer_request.checkout_scan_id)
        self.assertIsNotNone(self.transfer_request.checkout_timestamp)
        self.assertEqual(str(self.transfer_request.checkout_reader_id), str(self.exit_reader.id))
        
        # Check status history
        history = TransferStatusHistory.objects.filter(
            transfer_request=self.transfer_request,
            previous_status=TransferStatus.APPROVED,
            new_status=TransferStatus.CHECKED_OUT
        ).first()
        self.assertIsNotNone(history)
        self.assertEqual(str(history.reader_id), str(self.exit_reader.id))
    
    def test_process_fixed_reader_scan_vehicle_checkin(self):
        """
        Test processing a fixed reader scan of a vehicle for checkin.
        """
        # Set transfer request to checked out
        self.transfer_request.status = TransferStatus.CHECKED_OUT
        self.transfer_request.save()
        
        # Process fixed reader scan
        result = VehicleScanService.process_fixed_reader_scan(
            reader_id=self.entry_reader.id,
            epc_ids=[self.vehicle.epc_id]
        )
        
        # Check result
        self.assertEqual(len(result['scanned_vehicles']), 1)
        self.assertEqual(len(result['scanned_assets']), 0)
        self.assertEqual(len(result['unrecognized_epc_ids']), 0)
        self.assertEqual(len(result['transfer_updates']), 1)
        
        # Check transfer update
        transfer_update = result['transfer_updates'][0]
        self.assertTrue(transfer_update.get('transfer_updated'))
        self.assertEqual(transfer_update.get('transfer_id'), str(self.transfer_request.id))
        self.assertEqual(transfer_update.get('previous_status'), TransferStatus.CHECKED_OUT)
        self.assertEqual(transfer_update.get('new_status'), TransferStatus.CHECKED_IN)
        
        # Check transfer request
        self.transfer_request.refresh_from_db()
        self.assertEqual(self.transfer_request.status, TransferStatus.CHECKED_IN)
        self.assertIsNotNone(self.transfer_request.checkin_scan_id)
        self.assertIsNotNone(self.transfer_request.checkin_timestamp)
        self.assertEqual(str(self.transfer_request.checkin_reader_id), str(self.entry_reader.id))
        
        # Check status history
        history = TransferStatusHistory.objects.filter(
            transfer_request=self.transfer_request,
            previous_status=TransferStatus.CHECKED_OUT,
            new_status=TransferStatus.CHECKED_IN
        ).first()
        self.assertIsNotNone(history)
        self.assertEqual(str(history.reader_id), str(self.entry_reader.id))
    
    def test_process_fixed_reader_scan_asset_checkout(self):
        """
        Test processing a fixed reader scan of an asset for checkout.
        """
        # Process fixed reader scan
        result = VehicleScanService.process_fixed_reader_scan(
            reader_id=self.exit_reader.id,
            epc_ids=[self.asset1.epc_id]
        )
        
        # Check result
        self.assertEqual(len(result['scanned_vehicles']), 0)
        self.assertEqual(len(result['scanned_assets']), 1)
        self.assertEqual(len(result['unrecognized_epc_ids']), 0)
        self.assertEqual(len(result['transfer_updates']), 1)
        
        # Check transfer update
        transfer_update = result['transfer_updates'][0]
        self.assertTrue(transfer_update.get('transfer_updated'))
        self.assertEqual(transfer_update.get('transfer_id'), str(self.transfer_request.id))
        self.assertEqual(transfer_update.get('previous_status'), TransferStatus.APPROVED)
        self.assertEqual(transfer_update.get('new_status'), TransferStatus.CHECKED_OUT)
        
        # Check transfer request
        self.transfer_request.refresh_from_db()
        self.assertEqual(self.transfer_request.status, TransferStatus.CHECKED_OUT)
        self.assertIsNotNone(self.transfer_request.checkout_scan_id)
        self.assertIsNotNone(self.transfer_request.checkout_timestamp)
        self.assertEqual(str(self.transfer_request.checkout_reader_id), str(self.exit_reader.id))
    
    def test_process_fixed_reader_scan_asset_checkin(self):
        """
        Test processing a fixed reader scan of an asset for checkin.
        """
        # Set transfer request to checked out
        self.transfer_request.status = TransferStatus.CHECKED_OUT
        self.transfer_request.save()
        
        # Process fixed reader scan
        result = VehicleScanService.process_fixed_reader_scan(
            reader_id=self.entry_reader.id,
            epc_ids=[self.asset1.epc_id]
        )
        
        # Check result
        self.assertEqual(len(result['scanned_vehicles']), 0)
        self.assertEqual(len(result['scanned_assets']), 1)
        self.assertEqual(len(result['unrecognized_epc_ids']), 0)
        self.assertEqual(len(result['transfer_updates']), 1)
        
        # Check transfer update
        transfer_update = result['transfer_updates'][0]
        self.assertTrue(transfer_update.get('transfer_updated'))
        self.assertEqual(transfer_update.get('transfer_id'), str(self.transfer_request.id))
        self.assertEqual(transfer_update.get('previous_status'), TransferStatus.CHECKED_OUT)
        self.assertEqual(transfer_update.get('new_status'), TransferStatus.CHECKED_IN)
        
        # Check transfer request
        self.transfer_request.refresh_from_db()
        self.assertEqual(self.transfer_request.status, TransferStatus.CHECKED_IN)
        self.assertIsNotNone(self.transfer_request.checkin_scan_id)
        self.assertIsNotNone(self.transfer_request.checkin_timestamp)
        self.assertEqual(str(self.transfer_request.checkin_reader_id), str(self.entry_reader.id))