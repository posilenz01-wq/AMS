"""
Client issue: "Last Login not showing in User List".

The user list API must return last_login (read-only, stamped by
Auth0UserMeView), and the "user" table config must show it by default as a
date + time column placed after Application Access.

Mock-free SimpleTestCase (no DB access) so it runs without a tenant database.
"""

from datetime import datetime, timezone

from django.test import SimpleTestCase

from apps.table_config.registry import registry
from apps.users.serializers import UserSerializer


class UserSerializerLastLoginTests(SimpleTestCase):
    """UserSerializer (used by the User List API) exposes last_login read-only."""

    def setUp(self):
        self.field = UserSerializer().get_fields()["last_login"]

    def test_last_login_is_returned(self):
        self.assertIn("last_login", UserSerializer.Meta.fields)

    def test_last_login_is_read_only(self):
        # Read-only also keeps it out of the user Change History
        # (ModelHistorySerializer skips read-only fields).
        self.assertTrue(self.field.read_only)

    def test_last_login_serialised_as_iso_datetime(self):
        value = datetime(2026, 10, 28, 7, 41, 5, tzinfo=timezone.utc)

        self.assertEqual(self.field.to_representation(value), "2026-10-28T07:41:05Z")


class UserTableLastLoginColumnTests(SimpleTestCase):
    """The User List shows Last Login by default with date and time."""

    def setUp(self):
        columns = registry.get("user").columns
        self.by_key = {col.key: col for col in columns}
        self.col = self.by_key["last_login"]

    def test_visible_by_default_as_datetime(self):
        self.assertTrue(self.col.visible)
        self.assertEqual(self.col.label, "Last Login")
        self.assertEqual(self.col.cell_type, "datetime")

    def test_placed_after_application_access(self):
        self.assertGreater(self.col.order, self.by_key["has_app_access"].order)

    def test_sortable_and_filterable(self):
        self.assertEqual(self.col.sort_key, "last_login")
        self.assertEqual(self.col.filter_key, "last_login")
        self.assertEqual(self.col.filter_type, "date")
