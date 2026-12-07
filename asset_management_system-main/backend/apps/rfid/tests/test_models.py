"""
Tests for the RFID app models.
"""
import uuid
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from apps.rfid.models import Reader
from apps.master.models import Location
from apps.assets.models import Asset
from apps.company.models import Company

User = get_user_model()


class ReaderModelTest(TestCase):
    """
    Tests for the Reader model.
    """

    def setUp(self):
        """Set up test data."""
        self.company = Company.objects.create(name="Test Company")
        self.location = Location.objects.create(
            name="Test Location",
            location_type="Building"
        )
        self.reader = Reader.objects.create(
            name="Test Reader",
            device_id="TEST-001",
            location=self.location,
            reader_type="entry",
            company=self.company
        )

    def test_reader_creation(self):
        """Test that a reader can be created."""
        self.assertEqual(self.reader.name, "Test Reader")
        self.assertEqual(self.reader.device_id, "TEST-001")
        self.assertEqual(self.reader.location, self.location)
        self.assertEqual(self.reader.reader_type, "entry")
        self.assertEqual(self.reader.company, self.company)
        self.assertFalse(self.reader.is_deleted)

    def test_reader_str(self):
        """Test the string representation of a reader."""
        self.assertEqual(str(self.reader), "Test Reader")


# TODO(rfid-cleanup): AssetScanModelTest and AssetMovementModelTest were removed along with the
# AssetScan / AssetMovement models they exercised (see apps/rfid/models.py). Rewrite equivalent
# coverage against `MovementSession` (apps.rfid.models) if/when that model gets a scan write path.
