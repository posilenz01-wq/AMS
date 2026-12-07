"""
Tests for the RFID app APIs.
"""
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from apps.rfid.models import Reader
from apps.master.models import Location
from apps.company.models import Company

User = get_user_model()


class ReaderManagementAPITest(TestCase):
    """
    Tests for the reader management APIs.
    """

    def setUp(self):
        """Set up test data."""
        self.client = APIClient()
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
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword',
            company=self.company,
        )
        self.client.force_authenticate(user=self.user)
        self.list_create_url = reverse('reader-list-create')
        self.detail_url = reverse('reader-detail', args=[self.reader.id])

    def test_list_readers(self):
        """Test listing readers."""
        response = self.client.get(self.list_create_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['name'], self.reader.name)

    def test_create_reader(self):
        """Test creating a reader."""
        data = {
            'name': 'New Reader',
            'device_id': 'NEW-001',
            'location': str(self.location.id),
            'reader_type': 'exit',
            # A caller-supplied company is ignored; the authenticated tenant
            # is the only source of ownership.
            'company': str(self.company.id)
        }
        response = self.client.post(self.list_create_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'New Reader')
        self.assertEqual(response.data['device_id'], 'NEW-001')
        self.assertEqual(str(response.data['company']), str(self.company.id))

        # Check that the reader was created
        reader = Reader.objects.filter(device_id='NEW-001').first()
        self.assertIsNotNone(reader)

    def test_retrieve_reader(self):
        """Test retrieving a reader."""
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], self.reader.name)
        self.assertEqual(response.data['device_id'], self.reader.device_id)

    def test_update_reader(self):
        """Test updating a reader."""
        data = {
            'name': 'Updated Reader',
            'device_id': 'TEST-001',
            'location': str(self.location.id),
            'reader_type': 'exit',
            'company': str(self.company.id)
        }
        response = self.client.put(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Reader')

        # Check that the reader was updated
        self.reader.refresh_from_db()
        self.assertEqual(self.reader.name, 'Updated Reader')

    def test_delete_reader(self):
        """Test deleting a reader."""
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        # Check that the reader was deleted
        self.reader.refresh_from_db()
        self.assertTrue(self.reader.is_deleted)
        self.assertNotEqual(self.reader.name, 'Test Reader')
        self.assertNotEqual(self.reader.device_id, 'TEST-001')

    def test_deleted_identifiers_can_be_reused(self):
        self.client.delete(self.detail_url)
        response = self.client.post(self.list_create_url, {
            'name': 'Test Reader',
            'device_id': 'TEST-001',
            'location': str(self.location.id),
            'reader_type': 'entry',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_ignores_client_supplied_company_and_config(self):
        other_company = Company.objects.create(name='Other Company')
        response = self.client.post(self.list_create_url, {
            'name': 'Tenant Reader',
            'device_id': 'TENANT-001',
            'location': str(self.location.id),
            'reader_type': 'entry',
            'company': str(other_company.id),
            'config': {'mqtt': {'keep_alive': 999}},
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(str(response.data['company']), str(self.company.id))
        self.assertEqual(response.data['config'], {})
        self.assertEqual(response.data['mqtt_config']['keep_alive'], 30)

    def test_reader_returns_mqtt_config(self):
        """Test that the serializer returns the auto-generated MQTT config payload."""
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('mqtt_config', response.data)
        self.assertEqual(response.data['mqtt_config']['keep_alive'], 30)
        self.assertIn('ams/t/', response.data['mqtt_config']['publish_topic'])
        self.assertIn(self.reader.device_id, response.data['mqtt_config']['publish_topic'])
        self.assertFalse(response.data['mqtt_config']['publish_topic'].startswith('/'))

    def test_reader_grid_schema_is_registered(self):
        response = self.client.get(
            reverse('table-config-schema', args=['rfid_reader'])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'rfid_reader')
        self.assertIn('name', [column['key'] for column in response.data['columns']])
