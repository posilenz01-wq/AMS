"""
Regression coverage for the tenant test-database harness itself
(apps/multi_tenancy/testing.py, settings/test.py, conftest.py).

If this file starts failing, the test-DB setup is broken for every other
tenant-scoped test in the suite, not just this one.
"""

import pytest
from django.conf import settings
from django.db import connections
from django.http import HttpResponse
from django.test import RequestFactory

# apps.multi_tenancy.testing hard-requires settings.TEST_TENANT_ID (only
# defined under settings/test.py). Skip this whole file cleanly instead of
# erroring out collection of the entire suite when running under any other
# settings module (e.g. the settings.development the backend container sets
# by default) - run with `--ds=settings.test` to actually exercise it.
if not hasattr(settings, "TEST_TENANT_ID"):
    pytest.skip(
        "requires settings.test (TEST_TENANT_ID not defined under the "
        f"current DJANGO_SETTINGS_MODULE={settings.SETTINGS_MODULE!r}) - "
        "run with --ds=settings.test",
        allow_module_level=True,
    )

from apps.multi_tenancy.middleware import TenantMiddleware  # noqa: E402
from apps.multi_tenancy.testing import (  # noqa: E402
    TEST_TENANT_DB_ALIAS,
    TEST_TENANT_ID,
    TenantAPITestCase,
    TenantTestCase,
    get_or_create_test_tenant_organization,
)
from apps.multi_tenancy.tenant_context import get_current_tenant_id, tenant_context  # noqa: E402
from apps.users.models import User  # noqa: E402


class TenantTestCaseHarnessTests(TenantTestCase):
    """Confirms TenantTestCase activates tenant context and routes writes
    to the registered tenant test database alias."""

    def test_tenant_context_is_active(self):
        self.assertEqual(get_current_tenant_id(), TEST_TENANT_ID)

    def test_tenant_scoped_model_write_routes_to_tenant_alias(self):
        user = User.objects.create_user(
            email="harness@example.com",
            password="testpassword",
            first_name="Harness",
            last_name="User",
        )

        self.assertTrue(User.objects.filter(pk=user.pk).exists())
        self.assertTrue(User.objects.using(TEST_TENANT_DB_ALIAS).filter(pk=user.pk).exists())

        # apps.users is tenant-scoped, so its table shouldn't exist on the
        # admin ("default") database at all - not just be empty there.
        self.assertNotIn("users_user", connections["default"].introspection.table_names())


class TenantAPITestCaseHarnessTests(TenantAPITestCase):
    """Confirms the caveat documented in testing.py: TenantMiddleware clears
    tenant context after processing a request, even context this harness
    set rather than the middleware itself, so callers must re-enter it for
    any ORM assertions made after an API call.

    Exercises TenantMiddleware directly (not via self.client) so this stays
    a fast, isolated unit check rather than resolving the project's full
    URLconf - which pulls in every app's views/serializers, unrelated to
    what this test is about.
    """

    def test_context_is_cleared_after_a_request_and_must_be_reentered(self):
        self.assertEqual(get_current_tenant_id(), TEST_TENANT_ID)

        request = RequestFactory().get("/")
        request.is_admin_portal = False
        TenantMiddleware(lambda req: HttpResponse())(request)

        self.assertIsNone(get_current_tenant_id())

        with tenant_context(TEST_TENANT_ID):
            self.assertEqual(get_current_tenant_id(), TEST_TENANT_ID)


@pytest.mark.django_db(databases=["default", TEST_TENANT_DB_ALIAS])
def test_tenant_organization_fixture_and_context_work_together(tenant_id, tenant_organization):
    assert str(tenant_organization.id) == tenant_id
    assert tenant_organization.is_active is True


@pytest.mark.django_db(databases=["default", TEST_TENANT_DB_ALIAS])
def test_admin_user_fixture_is_created_in_tenant_alias(admin_user):
    assert connections[TEST_TENANT_DB_ALIAS].introspection.table_names()  # alias is real and migrated
    assert User.objects.using(TEST_TENANT_DB_ALIAS).filter(pk=admin_user.pk).exists()


def test_get_or_create_test_tenant_organization_is_idempotent(db):
    with tenant_context(TEST_TENANT_ID):
        first = get_or_create_test_tenant_organization()
        second = get_or_create_test_tenant_organization()

    # UUIDField round-trips as a plain str until it's reloaded from the
    # database, so compare string form rather than the raw pk values.
    assert str(first.pk) == str(second.pk)
