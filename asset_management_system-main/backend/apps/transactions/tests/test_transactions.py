import uuid
from datetime import datetime
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from apps.transactions.models import Transaction
from apps.assets.models import Asset
from apps.transactions.models import TransactionType

User = get_user_model()


class TransactionModelTest(TestCase):
    """
    Test case for the Transaction model.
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

        # Create an asset
        self.asset = Asset.objects.create(
            asset_tag="TEST001", asset_name="Test Asset", created_by=self.user
        )

        # Create a transaction
        self.transaction = Transaction.objects.create(
            transaction_type=self.transaction_type,
            amount=Decimal("100.00"),
            date=datetime.now(),
            description="Test Transaction",
            related_asset=self.asset,
            status=Transaction.STATUS_PENDING,
            created_by=self.user,
        )

    def test_transaction_creation(self):
        """
        Test that a transaction can be created.
        """
        self.assertEqual(Transaction.objects.count(), 1)
        self.assertEqual(self.transaction.transaction_type, self.transaction_type)
        self.assertEqual(self.transaction.amount, Decimal("100.00"))
        self.assertEqual(self.transaction.related_asset, self.asset)
        self.assertEqual(self.transaction.status, Transaction.STATUS_PENDING)
        self.assertEqual(self.transaction.created_by, self.user)

    def test_transaction_str_method(self):
        """
        Test the __str__ method of the Transaction model.
        """
        expected_str = f"{self.transaction_type} - {self.asset} - 100.00"
        self.assertEqual(str(self.transaction), expected_str)

    def test_transaction_validation(self):
        """
        Test transaction validation.
        """
        # Test negative amount validation
        with self.assertRaises(Exception):
            Transaction.objects.create(
                transaction_type=self.transaction_type,
                amount=Decimal("-100.00"),
                date=datetime.now(),
                description="Negative Transaction",
                related_asset=self.asset,
                status=Transaction.STATUS_PENDING,
                created_by=self.user,
            )


class TransactionAPITest(APITestCase):
    """
    Test case for the Transaction API.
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

        # Create an asset
        self.asset = Asset.objects.create(
            asset_tag="TEST001", asset_name="Test Asset", created_by=self.user
        )

        # Create a transaction
        self.transaction = Transaction.objects.create(
            transaction_type=self.transaction_type,
            amount=Decimal("100.00"),
            date=datetime.now(),
            description="Test Transaction",
            related_asset=self.asset,
            status=Transaction.STATUS_PENDING,
            created_by=self.user,
        )

        # Set up the API client
        self.client = APIClient()
        self.client.force_authenticate(user=self.staff_user)

        # URLs
        self.list_url = reverse("transaction-list")
        self.detail_url = reverse(
            "transaction-detail", kwargs={"pk": self.transaction.pk}
        )
        self.complete_url = reverse(
            "transaction-complete", kwargs={"pk": self.transaction.pk}
        )
        self.cancel_url = reverse(
            "transaction-cancel", kwargs={"pk": self.transaction.pk}
        )

    def test_list_transactions(self):
        """
        Test listing transactions.
        """
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

    def test_retrieve_transaction(self):
        """
        Test retrieving a transaction.
        """
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], str(self.transaction.id))
        self.assertEqual(response.data["amount"], "100.00")

    def test_create_transaction(self):
        """
        Test creating a transaction.
        """
        data = {
            "transaction_type": self.transaction_type.id,
            "amount": "200.00",
            "date": datetime.now().isoformat(),
            "description": "New Test Transaction",
            "related_asset": self.asset.id,
            "status": Transaction.STATUS_PENDING,
        }
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Transaction.objects.count(), 2)
        self.assertEqual(response.data["amount"], "200.00")

    def test_update_transaction(self):
        """
        Test updating a transaction.
        """
        data = {
            "transaction_type": self.transaction_type.id,
            "amount": "150.00",
            "date": self.transaction.date.isoformat(),
            "description": "Updated Test Transaction",
            "related_asset": self.asset.id,
            "status": Transaction.STATUS_PENDING,
        }
        response = self.client.put(self.detail_url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.transaction.refresh_from_db()
        self.assertEqual(self.transaction.amount, Decimal("150.00"))
        self.assertEqual(self.transaction.description, "Updated Test Transaction")

    def test_delete_transaction(self):
        """
        Test deleting a transaction.
        """
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Transaction.objects.count(), 0)

    def test_complete_transaction(self):
        """
        Test completing a transaction.
        """
        response = self.client.post(self.complete_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.transaction.refresh_from_db()
        self.assertEqual(self.transaction.status, Transaction.STATUS_COMPLETED)

    def test_cancel_transaction(self):
        """
        Test cancelling a transaction.
        """
        response = self.client.post(self.cancel_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.transaction.refresh_from_db()
        self.assertEqual(self.transaction.status, Transaction.STATUS_CANCELLED)

    def test_filter_transactions(self):
        """
        Test filtering transactions.
        """
        # Create another transaction
        Transaction.objects.create(
            transaction_type=self.transaction_type,
            amount=Decimal("300.00"),
            date=datetime.now(),
            description="Another Test Transaction",
            related_asset=self.asset,
            status=Transaction.STATUS_COMPLETED,
            created_by=self.user,
        )

        # Test filtering by status
        response = self.client.get(
            f"{self.list_url}?status={Transaction.STATUS_PENDING}"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["status"], Transaction.STATUS_PENDING
        )

        # Test filtering by transaction type
        response = self.client.get(
            f"{self.list_url}?transaction_type={self.transaction_type.id}"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

        # Test filtering by related asset
        response = self.client.get(f"{self.list_url}?related_asset={self.asset.id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)
