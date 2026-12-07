"""
Tests for VehicleViewSet.movement_sessions - the vehicle's RFID movement
history. The vehicle detail page used to call movements/vehicles/vehicle/<id>/,
which was removed with the VehicleMovement model, so every View click showed
a 404 "Endpoint not found." popup.

DB-backed: real Vehicle / Reader / MovementSession rows in the fixed test
tenant database (settings.test). Calls the view directly via
APIRequestFactory (not self.client) so this stays independent of
TenantMiddleware's JWT org lookup - the same approach
test_reader_mobile_list.py and test_tenant_database_harness.py take.
"""

from datetime import datetime, timezone

import pytest
from django.conf import settings
from django.urls import resolve
from rest_framework.permissions import AllowAny
from rest_framework.test import APIRequestFactory, force_authenticate

if not hasattr(settings, "TEST_TENANT_ID"):
    pytest.skip(
        "requires settings.test - run with --ds=settings.test",
        allow_module_level=True,
    )

from unittest.mock import patch  # noqa: E402

from apps.company.models import Company  # noqa: E402
from apps.core.company_context import company_context  # noqa: E402
from apps.multi_tenancy.testing import TEST_TENANT_ID, TenantAPITestCase  # noqa: E402
from apps.rfid.models import MovementSession, MovementStatus, Reader, Vehicle  # noqa: E402
from apps.rfid.views import VehicleViewSet  # noqa: E402
from apps.users.models import User  # noqa: E402


def _at(day, hour=12):
    return datetime(2026, 10, day, hour, 0, tzinfo=timezone.utc)


def test_route_is_registered():
    vehicle_id = '8e729454-a119-42ea-bc9c-059cee5cf0f6'
    match = resolve(f'/api/v1/rfid/vehicles/{vehicle_id}/movement-sessions/')

    assert match.url_name == 'vehicle-movement-sessions'
    assert match.func.actions == {'get': 'movement_sessions'}


@patch.object(VehicleViewSet, "permission_classes", [AllowAny])
class VehicleMovementSessionsTests(TenantAPITestCase):

    def setUp(self):
        super().setUp()
        # Company id doubles as the tenant id, so it must match the
        # registered test tenant database.
        self.company = Company.objects.create(id=TEST_TENANT_ID, name="Test Company")
        self.user = User.objects.create_user(
            email="vehicle-history@example.com",
            password="testpassword",
            first_name="History",
            last_name="Tester",
        )
        self.vehicle = Vehicle.objects.create(
            name="Truck 1", registration_number="TN-01-TEST-1", company=self.company,
        )
        other_vehicle = Vehicle.objects.create(
            name="Truck 2", registration_number="TN-01-TEST-2", company=self.company,
        )
        self.reader = Reader.objects.create(
            name="Gate Reader", device_id="GATE-001", reader_type="entry", company=self.company,
        )

        def session(vehicle=self.vehicle, **fields):
            return MovementSession.objects.create(
                vehicle=vehicle, company=self.company, movement_type='vehicle', **fields,
            )

        self.oldest = session(
            reader=self.reader, is_authorized=True,
            movement_status=MovementStatus.CHECKOUT, scanned_at=_at(1),
        )
        self.middle = session(
            reader=self.reader, is_authorized=False,
            movement_status=MovementStatus.CHECKIN, scanned_at=_at(15),
        )
        self.newest = session(
            reader=self.reader, is_authorized=True,
            movement_status=MovementStatus.CHECKIN, scanned_at=_at(27),
        )
        # Force-closed step: no scan, no reader - must sort after scanned rows.
        self.force_closed = session(
            is_authorized=True, movement_status=MovementStatus.FORCE_CHECKIN,
            force_closed_by=self.user, force_closure_comments="Reader offline",
        )
        # Another vehicle's session must never leak into this history.
        session(vehicle=other_vehicle, reader=self.reader, scanned_at=_at(20))

        self.view = VehicleViewSet.as_view({"get": "movement_sessions"})

    def _get(self, vehicle_id=None, **params):
        vehicle_id = vehicle_id or self.vehicle.id
        request = APIRequestFactory().get(
            f"/api/v1/rfid/vehicles/{vehicle_id}/movement-sessions/", params,
        )
        force_authenticate(request, user=self.user)
        with company_context(str(self.company.id)):
            return self.view(request, pk=vehicle_id)

    def _ids(self, response):
        self.assertEqual(response.status_code, 200, response.data)
        return [row["id"] for row in response.data["results"]]

    def test_lists_only_this_vehicles_sessions_newest_scan_first(self):
        response = self._get()

        self.assertEqual(response.data["count"], 4)
        self.assertEqual(
            self._ids(response),
            [str(s.id) for s in (self.newest, self.middle, self.oldest, self.force_closed)],
        )

    def test_serializes_reader_and_force_closure_details(self):
        rows = {row["id"]: row for row in self._get().data["results"]}

        scanned = rows[str(self.newest.id)]
        self.assertEqual(scanned["reader_detail"]["name"], "Gate Reader")
        self.assertEqual(scanned["movement_status_display"], "Check-in")
        self.assertTrue(scanned["is_authorized"])

        forced = rows[str(self.force_closed.id)]
        self.assertIsNone(forced["reader_detail"])
        self.assertIsNone(forced["scanned_at"])
        self.assertEqual(forced["movement_status"], "force_checkin")
        self.assertEqual(forced["force_closed_by_detail"]["id"], str(self.user.id))
        self.assertEqual(forced["force_closure_comments"], "Reader offline")

    def test_filters_by_authorization(self):
        self.assertEqual(self._ids(self._get(is_authorized="false")), [str(self.middle.id)])
        self.assertEqual(
            self._ids(self._get(is_authorized="TRUE")),
            [str(s.id) for s in (self.newest, self.oldest, self.force_closed)],
        )

    def test_filters_by_scan_date_inclusive(self):
        response = self._get(start_date="2026-10-15", end_date="2026-10-27")

        self.assertEqual(self._ids(response), [str(self.newest.id), str(self.middle.id)])

    def test_paginates_with_limit(self):
        response = self._get(page=2, limit=3)

        self.assertEqual(response.data["count"], 4)
        self.assertEqual(self._ids(response), [str(self.force_closed.id)])

    def test_rejects_malformed_filter_values(self):
        for params, field in (
            ({"is_authorized": "maybe"}, "is_authorized"),
            ({"start_date": "yesterday"}, "start_date"),
            ({"end_date": "2026-02-30"}, "end_date"),
        ):
            with self.subTest(params=params):
                response = self._get(**params)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)

    def test_unknown_vehicle_returns_404(self):
        response = self._get(vehicle_id="00000000-0000-0000-0000-000000000000")

        self.assertEqual(response.status_code, 404)
