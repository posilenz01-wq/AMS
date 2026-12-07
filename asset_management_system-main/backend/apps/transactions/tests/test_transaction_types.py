import uuid
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from apps.transactions.models import TransactionType

User = get_user_model()


class TransactionTypeModelTest(TestCase):
    """
    Test case for the TransactionType model.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a user
        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpassword"
        )

        # Create a transaction type
        self.transaction_type = TransactionType.objects.create(
            name="Test Transaction Type",
            description="Test Description",
            created_by=self.user,
        )

    def test_transaction_type_creation(self):
        """
        Test that a transaction type can be created.
        """
        self.assertEqual(TransactionType.objects.count(), 1)
        self.assertEqual(self.transaction_type.name, "Test Transaction Type")
        self.assertEqual(self.transaction_type.description, "Test Description")
        self.assertEqual(self.transaction_type.created_by, self.user)
        self.assertTrue(self.transaction_type.is_active)

    def test_transaction_type_str_method(self):
        """
        Test the __str__ method of the TransactionType model.
        """
        self.assertEqual(str(self.transaction_type), "Test Transaction Type")


class TransactionTypeAPITest(APITestCase):
    """
    Test case for the TransactionType API.
    """

    def setUp(self):
        """
        Set up test data.
        """
        # Create a user
        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpassword"
        )

        # Create a staff user
        self.staff_user = User.objects.create_user(
            username="staffuser",
            email="staff@example.com",
            password="staffpassword",
            is_staff=True,
        )

        # Create a transaction type
        self.transaction_type = TransactionType.objects.create(
            name="Test Transaction Type",
            description="Test Description",
            created_by=self.user,
        )

        # Set up the API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.staff_user)

        # URLs
        self.list_url = reverse("transaction-type-list")
        self.detail_url = reverse(
            "transaction-type-detail", kwargs={"pk": self.transaction_type.pk}
        )
        self.toggle_active_url = reverse(
            "transaction-type-toggle-active", kwargs={"pk": self.transaction_type.pk}
        )

    def test_list_transaction_types(self):
        """
        Test listing transaction types.
        """
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

    def test_retrieve_transaction_type(self):
        """
        Test retrieving a transaction type.
        """
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], str(self.transaction_type.id))
        self.assertEqual(response.data["name"], "Test Transaction Type")
        self.assertEqual(response.data["description"], "Test Description")

    def test_create_transaction_type(self):
        """
        Test creating a transaction type.
        """
        data = {
            "name": "New Transaction Type",
            "description": "New Description",
            "is_active": True,
        }
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TransactionType.objects.count(), 2)
        self.assertEqual(response.data["name"], "New Transaction Type")
        self.assertEqual(response.data["description"], "New Description")

    def test_update_transaction_type(self):
        """
        Test updating a transaction type.
        """
        data = {
            "name": "Updated Transaction Type",
            "description": "Updated Description",
            "is_active": True,
        }
        response = self.client.put(self.detail_url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.transaction_type.refresh_from_db()
        self.assertEqual(self.transaction_type.name, "Updated Transaction Type")
        self.assertEqual(self.transaction_type.description, "Updated Description")

    def test_delete_transaction_type(self):
        """
        Test deleting a transaction type.
        """
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(TransactionType.objects.count(), 0)

    def test_toggle_active_transaction_type(self):
        """
        Test toggling the active status of a transaction type.
        """
        self.assertTrue(self.transaction_type.is_active)
        response = self.client.patch(self.toggle_active_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.transaction_type.refresh_from_db()
        self.assertFalse(self.transaction_type.is_active)

        # Toggle back to active
        response = self.client.patch(self.toggle_active_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.transaction_type.refresh_from_db()
        self.assertTrue(self.transaction_type.is_active)

    def test_filter_transaction_types(self):
        """
        Test filtering transaction types.
        """
        # Create another transaction type
        TransactionType.objects.create(
            name="Inactive Transaction Type",
            description="Inactive Description",
            is_active=False,
            created_by=self.user,
        )

        # Test filtering by is_active
        response = self.client.get(f"{self.list_url}?is_active=true")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["name"], "Test Transaction Type")

        # Test filtering by name
        response = self.client.get(f"{self.list_url}?name=Inactive")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["name"], "Inactive Transaction Type"
        )

    def test_unauthorized_access(self):
        """
        Test that non-staff users cannot create, update, or delete transaction types.
        """
        # Switch to non-staff user
        self.client.force_authenticate(user=self.user)

        # Test create
        data = {
            "name": "Unauthorized Transaction Type",
            "description": "Unauthorized Description",
            "is_active": True,
        }
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Test update
        data = {
            "name": "Unauthorized Update",
            "description": "Unauthorized Update Description",
            "is_active": True,
        }
        response = self.client.put(self.detail_url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Test delete
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Test toggle active
        response = self.client.patch(self.toggle_active_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_validation_unique_name(self):
        """
        Test that transaction type names must be unique.
        """
        data = {
            "name": "Test Transaction Type",  # Same name as existing
            "description": "Duplicate Name Test",
            "is_active": True,
        }
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data.get('errors', {}))

    def test_validation_empty_name(self):
        """
        Test that transaction type names cannot be empty.
        """
        data = {
            "name": "",
            "description": "Empty Name Test",
            "is_active": True,
        }
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data.get('errors', {}))
