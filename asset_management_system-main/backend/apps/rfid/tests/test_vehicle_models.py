"""
Tests for the Vehicle model.
"""
import uuid
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from apps.rfid.models import Vehicle
from apps.master.models import Location, Model
from apps.assets.manufacturers.models import Manufacturer  # Manufacturer moved out of apps.master.models
from apps.company.models import Company

User = get_user_model()


class VehicleModelTestCase(TestCase):
    """
    Test case for the Vehicle model.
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
    
    def test_create_vehicle(self):
        """
        Test creating a vehicle.
        """
        vehicle = Vehicle.objects.create(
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
        
        self.assertEqual(vehicle.name, "Test Vehicle")
        self.assertEqual(vehicle.registration_number, "ABC123")
        self.assertEqual(vehicle.manufacturer, self.manufacturer)
        self.assertEqual(vehicle.model, self.model)
        self.assertEqual(vehicle.description, "Test description")
        self.assertEqual(vehicle.epc_id, "EPC123")
        self.assertEqual(vehicle.company, self.company)
        self.assertEqual(vehicle.created_by, self.user)
        self.assertEqual(vehicle.updated_by, self.user)
    
    def test_vehicle_str(self):
        """
        Test the string representation of a vehicle.
        """
        vehicle = Vehicle.objects.create(
            name="Test Vehicle",
            registration_number="ABC123",
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        self.assertEqual(str(vehicle), "Test Vehicle (ABC123)")
    
    def test_unique_registration_number(self):
        """
        Test that registration numbers must be unique.
        """
        Vehicle.objects.create(
            name="Test Vehicle 1",
            registration_number="ABC123",
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        with self.assertRaises(Exception):
            Vehicle.objects.create(
                name="Test Vehicle 2",
                registration_number="ABC123",
                company=self.company,
                created_by=self.user,
                updated_by=self.user
            )
    
    def test_unique_epc_id(self):
        """
        Test that EPC IDs must be unique.
        """
        Vehicle.objects.create(
            name="Test Vehicle 1",
            registration_number="ABC123",
            epc_id="EPC123",
            company=self.company,
            created_by=self.user,
            updated_by=self.user
        )
        
        with self.assertRaises(Exception):
            Vehicle.objects.create(
                name="Test Vehicle 2",
                registration_number="DEF456",
                epc_id="EPC123",
                company=self.company,
                created_by=self.user,
                updated_by=self.user
            )


# TODO(rfid-cleanup): VehicleScanModelTestCase was removed along with the VehicleScan model it
# exercised (see apps/rfid/models.py). Rewrite equivalent coverage against `MovementSession`
# (apps.rfid.models) if/when that model gets a scan write path.