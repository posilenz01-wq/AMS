"""
Tests for Activity Force Closure, per the RFID Reader Enhancements spec's
Activity Lifecycle for Scheduled Asset Movement / One-Off Activity sections.

Covers:
  1. A non-movement-tracked activity completes with no force_complete
     involvement at all (baseline regression check).
  2. A movement-tracked activity with both a check-out and check-in scan
     already recorded completes normally, without needing force_complete
     and without writing any force-closure audit row.
  3. A movement-tracked (non-one-off) activity missing both scans is
     blocked with force_complete_required until force_complete=true is
     sent, at which point it completes and a MovementSession audit row is
     written for each missing step (movement_status=FORCE_*,
     force_closed_by/force_closure_comments set).
  4. A movement-tracked (non-one-off) activity missing only the check-out
     scan (check-in present) is still blocked - check-out is a blocking
     step for a regular scheduled activity.
  5. A movement-tracked ONE-OFF activity missing only the check-out scan
     completes WITHOUT force_complete (check-out is non-blocking for
     one-off), but a FORCE_CHECKOUT audit row is still written so the
     history reflects the gap.
  6. A movement-tracked ONE-OFF activity missing the check-in scan is
     still blocked - check-in always blocks, one-off or not.
  7. Comments remain mandatory even with force_complete=true.
  8. A vehicle-tracked activity's force-closure audit row is written
     against the vehicle, not an asset.
  9. GET .../movement-sessions/ returns the full audit trail, including
     force-closed steps, via MovementSessionSerializer.
"""
import uuid
from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from apps.company.models import Company
from apps.master.models import ActivityType, Location
from apps.assets.models import Asset
from apps.users.models import Role, UserRoleAssignment
from apps.schedule.models import (
    Activity,
    ActivityStatus,
    TrackingType,
    UserGroup,
    UserGroupMember,
)
from apps.rfid.models import MovementSession, MovementStatus, MovementTracking, Vehicle
from django.contrib.contenttypes.models import ContentType

User = get_user_model()


class ActivityForceClosureTestCase(TestCase):
    """Test case for Force Closure scenarios on Activity.complete()."""

    def setUp(self):
        self.company = Company.objects.create(name="Test Company")

        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpassword",
        )
        self.user.company = self.company
        self.user.save()

        # Owner role bypasses every HasEntityPermission check outright
        # (context_obj.is_owner short-circuits company/entity lookups), so
        # tests exercise Force Closure logic itself rather than the
        # permission-grant plumbing.
        owner_role = Role.objects.create(
            name="Owner",
            company=self.company,
            is_system_role=True,
            role_type="owner",
        )
        UserRoleAssignment.objects.create(user=self.user, role=owner_role)

        self.location = Location.objects.create(name="Location 1", company=self.company)
        self.other_location = Location.objects.create(name="Location 2", company=self.company)

        self.activity_type = ActivityType.objects.create(
            name="Maintenance",
            company=self.company,
            payment_required=False,
            checklist_required=False,
            file_upload_required=False,
        )

        self.user_group = UserGroup.objects.create(company=self.company, name="Group 1")
        UserGroupMember.objects.create(user_group=self.user_group, user=self.user)

        self.asset = Asset.objects.create(
            asset_name="Asset 1",
            asset_tag="A001",
            location=self.location,
            company=self.company,
        )

        self.vehicle = Vehicle.objects.create(
            name="Test Vehicle",
            registration_number=f"TV-{uuid.uuid4().hex[:8]}",
            epc_id=f"EPC-{uuid.uuid4().hex[:8]}",
            company=self.company,
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def _make_activity(self, movement_tracking_required=False, tracking_type=None,
                        is_one_off=False, vehicle=None, asset=None):
        return Activity.objects.create(
            task_id=f"TASK-{uuid.uuid4().hex[:8]}",
            activity_type=self.activity_type,
            asset=self.asset if asset is None else asset,
            location=self.location,
            expected_return_location=self.location,
            user_group=self.user_group,
            assigned_user=self.user,
            generation_date=date.today(),
            due_date=date.today(),
            status=ActivityStatus.IN_PROGRESS,
            movement_tracking_required=movement_tracking_required,
            tracking_type=tracking_type,
            vehicle=vehicle,
            is_one_off=is_one_off,
        )

    def _make_session(self, activity, movement_status, is_authorized=True,
                       asset=None, vehicle=None, force_closed_by=None, force_closure_comments=None):
        return MovementSession.objects.create(
            entity_type=ContentType.objects.get_for_model(Activity),
            entity_id=activity.id,
            asset=asset,
            vehicle=vehicle,
            movement_type=MovementTracking.VEHICLE if vehicle else MovementTracking.ASSET,
            movement_status=movement_status,
            is_authorized=is_authorized,
            company=self.company,
            force_closed_by=force_closed_by,
            force_closure_comments=force_closure_comments,
        )

    def _complete_url(self, activity):
        return reverse('activity-complete', kwargs={'pk': activity.id})

    def _movement_sessions_url(self, activity):
        return reverse('activity-movement-sessions', kwargs={'pk': activity.id})

    # ------------------------------------------------------------------
    # Baseline: no movement tracking at all
    # ------------------------------------------------------------------

    def test_non_movement_tracked_activity_completes_without_force_complete(self):
        activity = self._make_activity(movement_tracking_required=False)

        response = self.client.post(
            self._complete_url(activity),
            {"comments": "All done"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        activity.refresh_from_db()
        self.assertEqual(activity.status, "COMPLETED")

    # ------------------------------------------------------------------
    # Movement-tracked, both scans already present
    # ------------------------------------------------------------------

    def test_movement_tracked_activity_with_both_scans_completes_normally(self):
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.ASSET,
        )
        self._make_session(activity, MovementStatus.CHECKOUT, asset=self.asset)
        self._make_session(activity, MovementStatus.CHECKIN, asset=self.asset)

        response = self.client.post(
            self._complete_url(activity),
            {"comments": "Checked out and back in"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        activity.refresh_from_db()
        self.assertEqual(activity.status, "COMPLETED")

        # No force-closure row should have been written - both scans were real.
        sessions = MovementSession.objects.filter(
            entity_type=ContentType.objects.get_for_model(Activity), entity_id=activity.id,
        )
        self.assertEqual(sessions.count(), 2)
        self.assertFalse(sessions.filter(force_closed_by__isnull=False).exists())

    # ------------------------------------------------------------------
    # Missing both scans - blocked, then force-completed
    # ------------------------------------------------------------------

    def test_movement_tracked_activity_missing_both_scans_is_blocked_without_force_complete(self):
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.ASSET,
        )

        response = self.client.post(
            self._complete_url(activity),
            {"comments": "Trying to close without any scans"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(response.data.get("force_complete_required"))
        activity.refresh_from_db()
        self.assertEqual(activity.status, "IN_PROGRESS")

    def test_force_complete_true_closes_activity_and_records_both_force_closure_rows(self):
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.ASSET,
        )

        response = self.client.post(
            self._complete_url(activity),
            {"comments": "Asset confirmed back on site, scans never registered", "force_complete": True},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        activity.refresh_from_db()
        self.assertEqual(activity.status, "COMPLETED")

        sessions = MovementSession.objects.filter(
            entity_type=ContentType.objects.get_for_model(Activity), entity_id=activity.id,
        )
        self.assertEqual(sessions.count(), 2)
        statuses = set(sessions.values_list("movement_status", flat=True))
        self.assertEqual(statuses, {MovementStatus.FORCE_CHECKOUT, MovementStatus.FORCE_CHECKIN})
        for session in sessions:
            self.assertEqual(session.force_closed_by_id, self.user.id)
            self.assertIn("scans never registered", session.force_closure_comments)
            self.assertTrue(session.is_authorized)
            self.assertEqual(session.asset_id, self.asset.id)

    # ------------------------------------------------------------------
    # Missing only check-out (check-in present)
    # ------------------------------------------------------------------

    def test_scheduled_activity_missing_only_checkout_is_still_blocked(self):
        """Check-out is a blocking step for a regular (non-one-off) activity."""
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.ASSET, is_one_off=False,
        )
        self._make_session(activity, MovementStatus.CHECKIN, asset=self.asset)

        response = self.client.post(
            self._complete_url(activity),
            {"comments": "Check-in happened, check-out missing"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(response.data.get("force_complete_required"))
        self.assertIn("check-out", response.data.get("detail", ""))

    def test_one_off_activity_missing_only_checkout_completes_without_force_complete(self):
        """
        Per the spec's One-Off Activity section, Force Closure there only
        gates on check-in - a missing check-out alone doesn't block, but
        the gap must still show up in the movement history.
        """
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.ASSET, is_one_off=True,
        )
        self._make_session(activity, MovementStatus.CHECKIN, asset=self.asset)

        response = self.client.post(
            self._complete_url(activity),
            {"comments": "One-off activity, check-in happened, check-out was never scanned"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        activity.refresh_from_db()
        self.assertEqual(activity.status, "COMPLETED")

        sessions = MovementSession.objects.filter(
            entity_type=ContentType.objects.get_for_model(Activity), entity_id=activity.id,
        )
        # The real check-in row, plus one force-closure row for the missing check-out.
        self.assertEqual(sessions.count(), 2)
        force_rows = sessions.filter(movement_status=MovementStatus.FORCE_CHECKOUT)
        self.assertEqual(force_rows.count(), 1)
        self.assertEqual(force_rows.first().force_closed_by_id, self.user.id)

    def test_one_off_activity_missing_checkin_is_still_blocked(self):
        """Check-in always blocks completion, one-off or not."""
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.ASSET, is_one_off=True,
        )
        self._make_session(activity, MovementStatus.CHECKOUT, asset=self.asset)

        response = self.client.post(
            self._complete_url(activity),
            {"comments": "Checked out, never checked back in"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(response.data.get("force_complete_required"))
        self.assertIn("check-in", response.data.get("detail", ""))
        self.assertNotIn("check-out", response.data.get("detail", ""))

    # ------------------------------------------------------------------
    # Comments remain mandatory
    # ------------------------------------------------------------------

    def test_force_complete_without_comments_is_rejected(self):
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.ASSET,
        )

        response = self.client.post(
            self._complete_url(activity),
            {"force_complete": True},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        activity.refresh_from_db()
        self.assertEqual(activity.status, "IN_PROGRESS")

    # ------------------------------------------------------------------
    # Vehicle-tracked activity
    # ------------------------------------------------------------------

    def test_vehicle_tracked_activity_force_closure_records_vehicle_not_asset(self):
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.VEHICLE, vehicle=self.vehicle,
        )

        response = self.client.post(
            self._complete_url(activity),
            {"comments": "Vehicle never scanned either way", "force_complete": True},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

        sessions = MovementSession.objects.filter(
            entity_type=ContentType.objects.get_for_model(Activity), entity_id=activity.id,
        )
        self.assertEqual(sessions.count(), 2)
        for session in sessions:
            self.assertEqual(session.vehicle_id, self.vehicle.id)
            self.assertIsNone(session.asset_id)
            self.assertEqual(session.movement_type, MovementTracking.VEHICLE)

    # ------------------------------------------------------------------
    # movement-sessions read endpoint
    # ------------------------------------------------------------------

    def test_movement_sessions_endpoint_returns_full_history_including_force_closed(self):
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.ASSET,
        )
        self._make_session(activity, MovementStatus.CHECKOUT, asset=self.asset)

        # Force-complete the missing check-in via the API, exercising the
        # write path exactly like a real user would.
        complete_response = self.client.post(
            self._complete_url(activity),
            {"comments": "Confirmed returned, check-in scan missed", "force_complete": True},
            format="json",
        )
        self.assertEqual(complete_response.status_code, status.HTTP_200_OK, complete_response.data)

        response = self.client.get(self._movement_sessions_url(activity))

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(len(response.data), 2)

        by_status = {row["movement_status"]: row for row in response.data}
        self.assertIn(MovementStatus.CHECKOUT, by_status)
        self.assertIn(MovementStatus.FORCE_CHECKIN, by_status)

        forced_row = by_status[MovementStatus.FORCE_CHECKIN]
        self.assertIsNotNone(forced_row["force_closed_by"])
        self.assertEqual(forced_row["force_closed_by_detail"]["id"], str(self.user.id))
        self.assertIn("check-in scan missed", forced_row["force_closure_comments"])

        real_row = by_status[MovementStatus.CHECKOUT]
        self.assertIsNone(real_row["force_closed_by"])


class ActivityForceCheckoutCheckinTestCase(ActivityForceClosureTestCase):
    """
    Tests for the dedicated force-checkout/force-checkin endpoints
    (ActivityViewSet.force_checkout/force_checkin) - the Activity-side
    analogues of AssetTransferRequestViewSet.force_checkout/force_checkin.

    Unlike complete()'s force_complete flag (which force-closes whatever
    steps are still missing at completion time, only as part of completing
    the activity), these can be called independently and immediately, before
    the activity is ready to complete - e.g. as soon as the asset has
    physically left, or as soon as it's back on site.
    """

    def _force_checkout_url(self, activity):
        return reverse('activity-force-checkout', kwargs={'pk': activity.id})

    def _force_checkin_url(self, activity):
        return reverse('activity-force-checkin', kwargs={'pk': activity.id})

    def _sessions_for(self, activity):
        return MovementSession.objects.filter(
            entity_type=ContentType.objects.get_for_model(Activity), entity_id=activity.id,
        )

    # ------------------------------------------------------------------
    # force_checkout
    # ------------------------------------------------------------------

    def test_force_checkout_records_a_force_checkout_session(self):
        activity = self._make_activity(movement_tracking_required=True, tracking_type=TrackingType.ASSET)

        response = self.client.post(
            self._force_checkout_url(activity),
            {"comments": "Asset walked out, gate reader was offline"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        sessions = self._sessions_for(activity)
        self.assertEqual(sessions.count(), 1)
        session = sessions.first()
        self.assertEqual(session.movement_status, MovementStatus.FORCE_CHECKOUT)
        self.assertEqual(session.force_closed_by_id, self.user.id)
        self.assertIn("gate reader was offline", session.force_closure_comments)
        self.assertTrue(session.is_authorized)

        # Activity status itself is untouched - Activity has no CHECKED_OUT
        # equivalent, unlike AssetTransferRequest.
        activity.refresh_from_db()
        self.assertEqual(activity.status, "IN_PROGRESS")

    def test_force_checkout_requires_comments(self):
        activity = self._make_activity(movement_tracking_required=True, tracking_type=TrackingType.ASSET)

        response = self.client.post(self._force_checkout_url(activity), {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self._sessions_for(activity).count(), 0)

    def test_force_checkout_rejected_when_movement_tracking_not_required(self):
        activity = self._make_activity(movement_tracking_required=False)

        response = self.client.post(
            self._force_checkout_url(activity), {"comments": "n/a"}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_force_checkout_rejected_when_not_in_progress(self):
        activity = self._make_activity(movement_tracking_required=True, tracking_type=TrackingType.ASSET)
        activity.status = ActivityStatus.PENDING
        activity.save(update_fields=["status"])

        response = self.client.post(
            self._force_checkout_url(activity), {"comments": "too early"}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_force_checkout_rejected_when_already_checked_out(self):
        activity = self._make_activity(movement_tracking_required=True, tracking_type=TrackingType.ASSET)
        self._make_session(activity, MovementStatus.CHECKOUT, asset=self.asset)

        response = self.client.post(
            self._force_checkout_url(activity), {"comments": "trying again"}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # Still just the one original scan - no duplicate force-closure row.
        self.assertEqual(self._sessions_for(activity).count(), 1)

    # ------------------------------------------------------------------
    # force_checkin
    # ------------------------------------------------------------------

    def test_force_checkin_requires_prior_checkout_for_scheduled_activity(self):
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.ASSET, is_one_off=False,
        )

        response = self.client.post(
            self._force_checkin_url(activity), {"comments": "no checkout yet"}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self._sessions_for(activity).count(), 0)

    def test_force_checkin_allowed_without_checkout_for_one_off_activity(self):
        """Mirrors complete()'s one-off exception: check-out isn't required first."""
        activity = self._make_activity(
            movement_tracking_required=True, tracking_type=TrackingType.ASSET, is_one_off=True,
        )

        response = self.client.post(
            self._force_checkin_url(activity), {"comments": "one-off, no checkout needed"}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        sessions = self._sessions_for(activity)
        self.assertEqual(sessions.count(), 1)
        self.assertEqual(sessions.first().movement_status, MovementStatus.FORCE_CHECKIN)

    def test_force_checkin_after_real_checkout_records_force_checkin_session(self):
        activity = self._make_activity(movement_tracking_required=True, tracking_type=TrackingType.ASSET)
        self._make_session(activity, MovementStatus.CHECKOUT, asset=self.asset)

        response = self.client.post(
            self._force_checkin_url(activity), {"comments": "returned, entry reader was offline"}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        sessions = self._sessions_for(activity)
        self.assertEqual(sessions.count(), 2)
        forced = sessions.get(movement_status=MovementStatus.FORCE_CHECKIN)
        self.assertEqual(forced.force_closed_by_id, self.user.id)
        self.assertIn("entry reader was offline", forced.force_closure_comments)

    def test_force_checkin_rejected_when_already_checked_in(self):
        activity = self._make_activity(movement_tracking_required=True, tracking_type=TrackingType.ASSET)
        self._make_session(activity, MovementStatus.CHECKOUT, asset=self.asset)
        self._make_session(activity, MovementStatus.CHECKIN, asset=self.asset)

        response = self.client.post(
            self._force_checkin_url(activity), {"comments": "again"}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self._sessions_for(activity).count(), 2)

    def test_force_checkin_requires_comments(self):
        activity = self._make_activity(movement_tracking_required=True, tracking_type=TrackingType.ASSET)
        self._make_session(activity, MovementStatus.CHECKOUT, asset=self.asset)

        response = self.client.post(self._force_checkin_url(activity), {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_force_checkin_does_not_change_activity_status(self):
        """
        Unlike AssetTransferRequest's CHECKED_IN (which auto-completes the
        transfer), Activity has no equivalent - completion stays a separate,
        explicit step via complete().
        """
        activity = self._make_activity(movement_tracking_required=True, tracking_type=TrackingType.ASSET)
        self._make_session(activity, MovementStatus.CHECKOUT, asset=self.asset)

        response = self.client.post(
            self._force_checkin_url(activity), {"comments": "back on site"}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        activity.refresh_from_db()
        self.assertEqual(activity.status, "IN_PROGRESS")

    # ------------------------------------------------------------------
    # access control (mirrors complete()'s inline checks)
    # ------------------------------------------------------------------

    def test_force_checkout_denied_for_user_outside_activity_user_group(self):
        activity = self._make_activity(movement_tracking_required=True, tracking_type=TrackingType.ASSET)
        outsider = User.objects.create_user(username="outsider", email="outsider@example.com", password="pw")
        outsider.company = self.company
        outsider.save()
        owner_role = Role.objects.get(company=self.company, role_type="owner")
        UserRoleAssignment.objects.create(user=outsider, role=owner_role)
        self.client.force_authenticate(user=outsider)

        response = self.client.post(
            self._force_checkout_url(activity), {"comments": "not my activity"}, format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
