"""
Test harness for models routed through TenantDatabaseRouter.

TenantDatabaseRouter (db_router.py) raises TenantNotAvailableError unless
(a) a tenant id is active in thread-local context and (b) that tenant's
database alias is registered - neither of which plain Django/DRF TestCase
defaults set up. This module wires both to the single fixed tenant
configured in settings.TEST_TENANT_ID / TEST_TENANT_DB_ALIAS (see
settings/test.py), which is registered directly in DATABASES so Django's
test-database bootstrap creates and migrates it the same way it already
does for `default`.

Usage:
    from apps.multi_tenancy.testing import TenantTestCase

    class AssetCreationTests(TenantTestCase):
        def test_create_asset(self):
            Asset.objects.create(...)  # routes to the tenant test DB

Caveat - TenantMiddleware clears tenant context after every request it
processes, even context it didn't itself set (see
apps/multi_tenancy/middleware.py: cleanup_tenant_context() runs
unconditionally). For TenantAPITestCase tests that call self.client and then
make ORM assertions against tenant-scoped models afterward, re-enter tenant
context explicitly around those assertions:

    from apps.multi_tenancy.tenant_context import tenant_context
    from apps.multi_tenancy.testing import TEST_TENANT_ID

    response = self.client.post(url, data)
    with tenant_context(TEST_TENANT_ID):
        assert Asset.objects.count() == 1
"""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase
from rest_framework.test import APITestCase

from apps.multi_tenancy.tenant_context import clear_current_tenant_id, set_current_tenant_id

if not hasattr(settings, "TEST_TENANT_ID"):
    raise ImproperlyConfigured(
        f"settings.TEST_TENANT_ID is not defined (current DJANGO_SETTINGS_MODULE="
        f"{settings.SETTINGS_MODULE!r}). apps.multi_tenancy.testing requires "
        f"settings/test.py - run pytest with --ds=settings.test (already the "
        f"default via pytest.ini's addopts) rather than relying on the "
        f"DJANGO_SETTINGS_MODULE environment variable, which the backend "
        f"Docker image/compose services already set to something else."
    )

TEST_TENANT_ID = settings.TEST_TENANT_ID
TEST_TENANT_DB_ALIAS = settings.TEST_TENANT_DB_ALIAS


class TenantDatabaseMixin:
    """Activates the fixed test tenant for each test and declares its
    database alias so Django's multi-db test guard allows queries to it."""

    databases = {"default", TEST_TENANT_DB_ALIAS}

    def setUp(self):
        super().setUp()
        set_current_tenant_id(TEST_TENANT_ID)
        self.addCleanup(clear_current_tenant_id)


class TenantTestCase(TenantDatabaseMixin, TestCase):
    """TestCase for tenant-scoped models (apps.assets, apps.users, ...)."""


class TenantAPITestCase(TenantDatabaseMixin, APITestCase):
    """APITestCase for tenant-scoped models - see module docstring for the
    caveat on re-entering tenant context after an API call."""


def get_or_create_test_tenant_organization():
    """
    Return the fixed ClientOrganization backing TEST_TENANT_ID, creating it
    in the admin (`default`) database on first use.

    Needed only by tests that exercise TenantMiddleware's real request-time
    lookup (JWT org_id -> ClientOrganization) rather than setting tenant
    context directly - see conftest.py's `tenant_organization` fixture.
    """
    from apps.multi_tenancy.models import ClientOrganization

    client_org, _ = ClientOrganization.objects.get_or_create(
        id=TEST_TENANT_ID,
        defaults={
            "name": "Test Tenant",
            "slug": "test-tenant",
            "organization_id": "test-tenant-org",
            "is_active": True,
        },
    )
    return client_org
