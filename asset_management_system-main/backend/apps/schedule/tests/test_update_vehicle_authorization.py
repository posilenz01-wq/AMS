"""
Tests for Activity vehicle-reassignment authorization.

Only the user who started an activity (Activity.assigned_user) may change
its vehicle, via the dedicated update_vehicle action - not any other member
of the activity's user group, and not through the generic activity update
endpoint (vehicle is read-only there).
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
from apps.schedule.models import Activity, ActivityStatus, TrackingType, UserGroup, UserGroupMember
from apps.rfid.models import Vehicle

User = get_user_model()


class ActivityUpdateVehicleAuthorizationTestCase(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Test Company")

        self.starter = User.objects.create_user(
            username="starter", email="starter@example.com", password="testpassword",
        )
        self.starter.company = self.company
        self.starter.save()

        self.other_group_member = User.objects.create_user(
            username="other", email="other@example.com", password="testpassword",
        )
        self.other_group_member.company = self.company
        self.other_group_member.save()

        # Owner role bypasses HasActivityExecutePermission's own checks, so
        # these tests exercise the assigned-user check itself rather than
        # the permission-grant plumbing.
        owner_role = Role.objects.create(
            name="Owner", company=self.company, is_system_role=True, role_type="owner",
        )
        UserRoleAssignment.objects.create(user=self.starter, role=owner_role)
        UserRoleAssignment.objects.create(user=self.other_group_member, role=owner_role)

        self.location = Location.objects.create(name="Location 1", company=self.company)
        self.activity_type = ActivityType.objects.create(
            name="Maintenance", company=self.company,
            payment_required=False, checklist_required=False, file_upload_required=False,
        )

        self.user_group = UserGroup.objects.create(company=self.company, name="Group 1")
        UserGroupMember.objects.create(user_group=self.user_group, user=self.starter)
        UserGroupMember.objects.create(user_group=self.user_group, user=self.other_group_member)

        self.vehicle = Vehicle.objects.create(
            name="Vehicle 1", registration_number=f"V-{uuid.uuid4().hex[:8]}",
            epc_id=f"EPC-{uuid.uuid4().hex[:8]}", company=self.company,
        )
        self.other_vehicle = Vehicle.objects.create(
            name="Vehicle 2", registration_number=f"V-{uuid.uuid4().hex[:8]}",
            epc_id=f"EPC-{uuid.uuid4().hex[:8]}", company=self.company,
        )

        self.activity = Activity.objects.create(
            task_id=f"TASK-{uuid.uuid4().hex[:8]}",
            activity_type=self.activity_type,
            location=self.location,
            user_group=self.user_group,
            assigned_user=self.starter,
            generation_date=date.today(),
            due_date=date.today(),
            status=ActivityStatus.IN_PROGRESS,
            movement_tracking_required=True,
            tracking_type=TrackingType.VEHICLE,
        )

    def _update_vehicle_url(self):
        return reverse('activity-update-vehicle', args=[self.activity.id])

    def test_assigned_user_can_update_vehicle(self):
        client = APIClient()
        client.force_authenticate(user=self.starter)

        response = client.post(self._update_vehicle_url(), {'vehicle_id': str(self.vehicle.id)}, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.activity.refresh_from_db()
        self.assertEqual(self.activity.vehicle_id, self.vehicle.id)

    def test_other_user_group_member_cannot_update_vehicle(self):
        """Belonging to the same user group is no longer sufficient - only
        the user who started the activity may reassign its vehicle."""
        client = APIClient()
        client.force_authenticate(user=self.other_group_member)

        response = client.post(self._update_vehicle_url(), {'vehicle_id': str(self.vehicle.id)}, format='json')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.activity.refresh_from_db()
        self.assertIsNone(self.activity.vehicle_id)

    def test_unstarted_activity_cannot_have_its_vehicle_updated(self):
        """An activity with no assigned_user yet (never started) has no
        eligible user for this endpoint at all."""
        self.activity.assigned_user = None
        self.activity.save(update_fields=['assigned_user'])

        client = APIClient()
        client.force_authenticate(user=self.starter)

        response = client.post(self._update_vehicle_url(), {'vehicle_id': str(self.vehicle.id)}, format='json')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_generic_activity_update_endpoint_does_not_change_vehicle(self):
        """vehicle is read-only on the generic update path - it must only be
        changed through the dedicated update_vehicle action."""
        self.activity.vehicle = self.vehicle
        self.activity.save(update_fields=['vehicle'])

        client = APIClient()
        client.force_authenticate(user=self.starter)

        url = reverse('activity-detail', args=[self.activity.id])
        response = client.patch(url, {'vehicle': str(self.other_vehicle.id)}, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.activity.refresh_from_db()
        self.assertEqual(self.activity.vehicle_id, self.vehicle.id)
