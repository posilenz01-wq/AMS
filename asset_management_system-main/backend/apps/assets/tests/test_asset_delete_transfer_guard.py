"""
Asset delete vs. transfer history (VAMSG-1768) - DB-backed.

Only transfers still in flight (draft, pending, approved, checked out,
checked in) block deleting an asset. Completed, rejected and cancelled
transfers are history, so they do not block. Asset delete is a soft delete,
so the transfer request and transfer history rows of a deleted asset are
kept and still readable.

Real rows in the fixed test tenant database (settings.test). Views are called
directly via APIRequestFactory, the same approach as
apps/workflows/tests/test_master_data_delete_guards.py.

    python -m pytest apps/assets/tests/test_asset_delete_transfer_guard.py --ds=settings.test
"""
from unittest.mock import patch

import pytest
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.test import APIRequestFactory, force_authenticate

if not hasattr(settings, "TEST_TENANT_ID"):
    pytest.skip(
        "requires settings.test - run with --ds=settings.test",
        allow_module_level=True,
    )

from apps.assets.models import Asset  # noqa: E402
from apps.assets.transfers.models import (  # noqa: E402
    AssetTransferHistory,
    AssetTransferRequest,
    AssetTransferRequestDetail,
    TransferStatus,
)
from apps.assets.transfers.views import AssetTransferRequestViewSet  # noqa: E402
from apps.assets.validators import validate_asset  # noqa: E402
from apps.assets.views import AssetDetailView  # noqa: E402
from apps.company.models import Company  # noqa: E402
from apps.core.company_context import company_context  # noqa: E402
from apps.multi_tenancy.testing import TEST_TENANT_ID, TenantAPITestCase  # noqa: E402
from apps.users.models import User  # noqa: E402

FINISHED_STATUSES = (TransferStatus.COMPLETED, TransferStatus.REJECTED, TransferStatus.CANCELLED)
OPEN_STATUSES = (
    TransferStatus.DRAFT,
    TransferStatus.PENDING,
    TransferStatus.APPROVED,
    TransferStatus.CHECKED_OUT,
    TransferStatus.CHECKED_IN,
)
DETAILS_ERROR = "Cannot delete asset that is referenced by asset transfer request details"
HISTORY_ERROR = "Cannot delete asset that is referenced by asset transfer history"


class TransferTestCase(TenantAPITestCase):

    def setUp(self):
        super().setUp()
        # Company id doubles as the tenant id, so it must match the registered
        # test tenant database.
        self.company = Company.objects.create(id=TEST_TENANT_ID, name="Test Company")
        self.user = User.objects.create_user(
            email="transfer-guard@example.com",
            password="testpassword",
            first_name="Transfer",
            last_name="Guard",
        )
        self._assets = 0

    def asset(self):
        self._assets += 1
        return Asset.objects.create(asset_name=f"Test-A-{self._assets}", company=self.company)

    def transfer(self, transfer_status, *assets):
        """A transfer request in ``transfer_status`` covering ``assets``."""
        request = AssetTransferRequest.objects.create(
            company=self.company,
            status=transfer_status,
            created_by=self.user,
        )
        for asset in assets:
            AssetTransferRequestDetail.objects.create(transfer_request=request, asset=asset)
        return request

    def history(self, asset, history_status=TransferStatus.COMPLETED):
        """A history row, as AssetTransferService writes one when a transfer completes."""
        return AssetTransferHistory.objects.create(
            asset=asset,
            transfer_date=timezone.now().date(),
            status=history_status,
            created_by=self.user,
        )

    def completed_transfer(self, asset):
        request = self.transfer(TransferStatus.COMPLETED, asset)
        self.history(asset)
        return request


class OpenStatusesTests(TransferTestCase):

    def test_open_statuses_are_exactly_the_in_flight_statuses(self):
        # Fails if a new TransferStatus is added without deciding whether it blocks delete.
        self.assertCountEqual(TransferStatus.open_statuses(), OPEN_STATUSES)
        self.assertCountEqual(
            set(TransferStatus.values) - set(TransferStatus.open_statuses()), FINISHED_STATUSES
        )


class ValidateAssetTransferTests(TransferTestCase):
    """validate_asset against real transfer rows."""

    def test_finished_transfer_does_not_block(self):
        for transfer_status in FINISHED_STATUSES:
            with self.subTest(status=transfer_status):
                asset = self.asset()
                self.transfer(transfer_status, asset)
                if transfer_status == TransferStatus.COMPLETED:
                    self.history(asset)

                validate_asset(asset)

    def test_in_flight_transfer_blocks(self):
        for transfer_status in OPEN_STATUSES:
            with self.subTest(status=transfer_status):
                asset = self.asset()
                self.transfer(transfer_status, asset)

                with self.assertRaisesMessage(ValidationError, DETAILS_ERROR):
                    validate_asset(asset)

    def test_in_flight_transfer_blocks_even_with_completed_history(self):
        asset = self.asset()
        self.completed_transfer(asset)
        self.transfer(TransferStatus.PENDING, asset)

        with self.assertRaisesMessage(ValidationError, DETAILS_ERROR):
            validate_asset(asset)

    def test_in_flight_multi_asset_transfer_blocks_each_asset(self):
        first, second = self.asset(), self.asset()
        self.transfer(TransferStatus.APPROVED, first, second)

        for asset in (first, second):
            with self.subTest(asset=asset.asset_name):
                with self.assertRaisesMessage(ValidationError, DETAILS_ERROR):
                    validate_asset(asset)

    def test_in_flight_transfer_of_another_asset_does_not_block(self):
        asset, other = self.asset(), self.asset()
        self.completed_transfer(asset)
        self.transfer(TransferStatus.PENDING, other)

        validate_asset(asset)

    def test_in_flight_history_row_blocks(self):
        # AssetTransferService only writes COMPLETED history rows; this guards
        # against any other writer leaving an open one behind.
        asset = self.asset()
        self.history(asset, TransferStatus.CHECKED_OUT)

        with self.assertRaisesMessage(ValidationError, HISTORY_ERROR):
            validate_asset(asset)


@patch.object(AssetDetailView, "permission_classes", [AllowAny])
@patch.object(AssetDetailView, "filter_backends", [])
@patch.object(AssetTransferRequestViewSet, "permission_classes", [AllowAny])
@patch.object(AssetTransferRequestViewSet, "filter_backends", [])
class AssetDeleteApiTests(TransferTestCase):
    """End-to-end through DELETE /assets/<id>/ (no workflow template configured)."""

    def _call(self, method, view, **kwargs):
        request = getattr(APIRequestFactory(), method)("/")
        force_authenticate(request, user=self.user)
        with company_context(str(self.company.id)):
            return view(request, **kwargs)

    def delete_asset(self, asset):
        return self._call("delete", AssetDetailView.as_view({"delete": "destroy"}), pk=asset.id)

    def get_transfer(self, transfer_request):
        return self._call(
            "get", AssetTransferRequestViewSet.as_view({"get": "retrieve"}), pk=transfer_request.id
        )

    @staticmethod
    def is_deleted(asset):
        # An explicit is_deleted filter stops CompanyManager injecting is_deleted=False.
        return Asset.objects.filter(id=asset.id, is_deleted=True).exists()

    def assert_deleted(self, asset):
        self.assertTrue(self.is_deleted(asset))

    def test_delete_allowed_after_finished_transfer(self):
        for transfer_status in FINISHED_STATUSES:
            with self.subTest(status=transfer_status):
                asset = self.asset()
                self.transfer(transfer_status, asset)

                response = self.delete_asset(asset)

                self.assertEqual(
                    response.status_code, status.HTTP_204_NO_CONTENT, getattr(response, "data", None)
                )
                self.assert_deleted(asset)

    def test_transfer_history_kept_and_readable_after_delete(self):
        asset = self.asset()
        transfer_request = self.completed_transfer(asset)

        response = self.delete_asset(asset)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT, getattr(response, "data", None))
        self.assert_deleted(asset)

        self.assertTrue(AssetTransferRequestDetail.objects.filter(asset=asset).exists())
        self.assertTrue(AssetTransferHistory.objects.filter(asset=asset).exists())

        response = self.get_transfer(transfer_request)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        details = response.data["details"]
        self.assertEqual(len(details), 1)
        self.assertEqual(str(details[0]["asset"]), str(asset.id))
        self.assertEqual(details[0]["asset_detail"]["asset_name"], asset.asset_name)

    def test_delete_blocked_while_transfer_in_flight(self):
        for transfer_status in OPEN_STATUSES:
            with self.subTest(status=transfer_status):
                asset = self.asset()
                self.transfer(transfer_status, asset)

                response = self.delete_asset(asset)

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
                self.assertIn(DETAILS_ERROR, str(response.data))
                self.assertFalse(self.is_deleted(asset))
