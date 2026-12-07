"""
Tests for the Vehicle API endpoints.
"""
import json
import uuid
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from apps.rfid.models import Vehicle, Reader
from apps.master.models import Location, Model
from apps.assets.manufacturers.models import Manufacturer  # Manufacturer moved out of apps.master.models
from apps.company.models import Company
from apps.assets.transfers.models import AssetTransferRequest, TransferStatus

User = get_user_model()


class VehicleAPITestCase(TestCase):
    """
    Test case for the Vehicle API endpoints.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        # Create a company
        self.company = Company.objects.create(
            name="Test Company",
            code="TEST"
        )
        
        # Create a user
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpassword",
            company=self.company
        )
        
        # Create a manufacturer
        self.manufacturer = Manufacturer.objects.create(
            name="Test Manufacturer",
            company=self.company
        )
        
        # Create a model
        self.model = Model.objects.create(
            name="Test Model",
            manufacturer=self.manufacturer,
            company=self.company
        )
        
        # Create a vehicle
        self.vehicle = Vehicle.objects.create(
            name="Test Vehicle",
            registration_number="ABC123",
            manufacturer=self.manufacturer,
            model=self.model,
            description="Test description",
            epc_id="EPC123",
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        # Set up API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
    
    def test_list_vehicles(self):
        """
        Test listing vehicles.
        """
        url = reverse('vehicle-list-create')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], "Test Vehicle")
        self.assertEqual(response.data[0]['registration_number'], "ABC123")
    
    def test_create_vehicle(self):
        """
        Test creating a vehicle.
        """
        url = reverse('vehicle-list-create')
        data = {
            'name': 'New Vehicle',
            'registration_number': 'DEF456',
            'manufacturer': str(self.manufacturer.id),
            'model': str(self.model.id),
            'description': 'New description',
            'epc_id': 'EPC456'
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'New Vehicle')
        self.assertEqual(response.data['registration_number'], 'DEF456')
        
        # Check that the vehicle was created in the database
        self.assertTrue(Vehicle.objects.filter(registration_number='DEF456').exists())
    
    def test_retrieve_vehicle(self):
        """
        Test retrieving a vehicle.
        """
        url = reverse('vehicle-detail', args=[self.vehicle.id])
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], "Test Vehicle")
        self.assertEqual(response.data['registration_number'], "ABC123")
    
    def test_update_vehicle(self):
        """
        Test updating a vehicle.
        """
        url = reverse('vehicle-detail', args=[self.vehicle.id])
        data = {
            'name': 'Updated Vehicle',
            'registration_number': 'ABC123',
            'description': 'Updated description'
        }
        
        response = self.client.patch(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Vehicle')
        self.assertEqual(response.data['description'], 'Updated description')
        
        # Check that the vehicle was updated in the database
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.name, 'Updated Vehicle')
        self.assertEqual(self.vehicle.description, 'Updated description')
    
    def test_delete_vehicle(self):
        """
        Test deleting a vehicle.
        """
        url = reverse('vehicle-detail', args=[self.vehicle.id])
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        
        # Check that the vehicle was deleted from the database
        self.assertFalse(Vehicle.objects.filter(id=self.vehicle.id).exists())
    
    def test_update_vehicle_epc(self):
        """
        Test updating a vehicle's EPC ID via the standard partial update endpoint.
        """
        url = reverse('vehicle-detail', args=[self.vehicle.id])
        data = {
            'epc_id': 'NEW_EPC'
        }

        response = self.client.patch(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['epc_id'], 'NEW_EPC')

        # Check that the vehicle was updated in the database
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.epc_id, 'NEW_EPC')


class VehicleScanAPITestCase(TestCase):
    """
    Test case for the Vehicle Scan API endpoints.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        # Create a company
        self.company = Company.objects.create(
            name="Test Company",
            code="TEST"
        )
        
        # Create a user
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpassword",
            company=self.company
        )
        
        # Create a location
        self.location = Location.objects.create(
            name="Test Location",
            company=self.company
        )
        
        # Create a reader
        self.reader = Reader.objects.create(
            name="Test Reader",
            device_id="READER123",
            reader_type="ENTRY",
            location=self.location,
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        # Create a vehicle
        self.vehicle = Vehicle.objects.create(
            name="Test Vehicle",
            registration_number="ABC123",
            epc_id="EPC123",
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        # Set up API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_handheld_scan(self):
        """
        Test scanning a vehicle with a handheld reader.
        """
        # Create a handheld reader
        handheld_reader = Reader.objects.create(
            name="Handheld Reader",
            device_id="HANDHELD123",
            reader_type="OTHER",
            location=self.location,
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        url = reverse('vehicle-scan-handheld')
        data = {
            'epc_id': 'EPC123',
            'reader_id': str(handheld_reader.id)
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['vehicle']['epc_id'], 'EPC123')
        self.assertEqual(response.data['reader']['id'], str(handheld_reader.id))
    
    def test_fixed_reader_scan(self):
        """
        Test scanning a vehicle with a fixed reader.
        """
        url = reverse('reader-vehicle-scan', args=[self.reader.id])
        data = {
            'epc_ids': ['EPC123']
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['scanned_vehicles']), 1)
        self.assertEqual(response.data['scanned_vehicles'][0]['epc_id'], 'EPC123')
        self.assertEqual(len(response.data['scanned_assets']), 0)
        self.assertEqual(len(response.data['unrecognized_epc_ids']), 0)


class VehicleTransferAPITestCase(TestCase):
    """
    Test case for the Vehicle Transfer API endpoints.
    """
    
    def setUp(self):
        """
        Set up test data.
        """
        # Create a company
        self.company = Company.objects.create(
            name="Test Company",
            code="TEST"
        )
        
        # Create a user
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpassword",
            company=self.company
        )
        
        # Create a location
        self.location = Location.objects.create(
            name="Test Location",
            company=self.company
        )
        
        # Create a vehicle
        self.vehicle = Vehicle.objects.create(
            name="Test Vehicle",
            registration_number="ABC123",
            epc_id="EPC123",
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        # Set up API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
    
    def test_vehicle_availability(self):
        """
        Test checking vehicle availability.
        """
        url = reverse('vehicle-availability', args=[self.vehicle.id])
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['vehicle_id'], str(self.vehicle.id))
        self.assertTrue(response.data['available'])
        self.assertIsNone(response.data['active_transfer'])
        
        # Create a transfer request with the vehicle
        transfer = AssetTransferRequest.objects.create(
            to_location=self.location,
            target_custodian=self.user,
            target_department=self.user.department,
            status=TransferStatus.PENDING,
            movement_tracking_enabled=True,
            tracking_type="VEHICLE",
            vehicle=self.vehicle,
            created_by=self.user
        )
        
        # Check availability again
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['vehicle_id'], str(self.vehicle.id))
        self.assertFalse(response.data['available'])
        self.assertIsNotNone(response.data['active_transfer'])