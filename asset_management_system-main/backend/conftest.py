"""
Pytest fixtures for the Asset Management System.
"""

import contextlib

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

User = get_user_model()


@contextlib.contextmanager
def _test_tenant_context():
    """
    Activate the fixed test tenant, or do nothing under settings that have none.

    Every fixture that touches a tenant-scoped model needs this: without an
    active tenant id, TenantDatabaseRouter raises TenantNotAvailableError
    rather than falling back to `default`. Under a settings module without
    TEST_TENANT_ID (e.g. settings.development) this is a no-op, so fixtures
    behave exactly as they did before.
    """
    tenant_id = getattr(settings, "TEST_TENANT_ID", None)
    if tenant_id is None:
        yield
        return

    from apps.multi_tenancy.tenant_context import tenant_context

    with tenant_context(tenant_id):
        yield


@pytest.fixture(scope="session", autouse=True)
def _tenant_context_for_db_setup():
    """
    Hold the test tenant active for the whole session, including test-database
    creation.

    pytest-django builds the test databases inside `django_db_setup`, and
    Django's post_migrate signal then runs `create_permissions`, which assigns
    Permission.content_type and so calls TenantDatabaseRouter.allow_relation.
    allow_relation delegates to db_for_read, which raises
    TenantNotAvailableError when no tenant is active - so without this the
    databases cannot be created at all and every tenant-scoped test errors
    during setup.

    Session-scoped and autouse so it is established before django_db_setup.
    """
    with _test_tenant_context():
        yield


@pytest.fixture
def tenant_id():
    """The fixed test tenant's id, as a string."""
    return getattr(settings, "TEST_TENANT_ID", None)


@pytest.fixture
def tenant_organization(tenant_id):
    """
    The ClientOrganization row backing the fixed test tenant, created on demand
    in the admin (`default`) database.
    """
    from apps.multi_tenancy.testing import get_or_create_test_tenant_organization

    with _test_tenant_context():
        return get_or_create_test_tenant_organization()


@pytest.fixture
def api_client():
    """
    Return an API client for testing.
    
    Returns:
        APIClient: A DRF API client.
    """
    return APIClient()


@pytest.fixture
def admin_user():
    """
    Create and return an admin user for testing.
    
    Returns:
        User: An admin user.
    """
    with _test_tenant_context():
        return User.objects.create_superuser(
            email='admin@example.com',
            password='adminpassword',
            first_name='Admin',
            last_name='User'
        )


@pytest.fixture
def authenticated_client(admin_user):
    """
    Return an authenticated API client for testing.
    
    Args:
        admin_user: The admin user fixture.
        
    Returns:
        APIClient: An authenticated DRF API client.
    """
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def regular_user():
    """
    Create and return a regular user for testing.
    
    Returns:
        User: A regular user.
    """
    with _test_tenant_context():
        return User.objects.create_user(
            email='user@example.com',
            password='userpassword',
            first_name='Regular',
            last_name='User'
        )


@pytest.fixture
def authenticated_regular_client(regular_user):
    """
    Return an authenticated API client for a regular user.
    
    Args:
        regular_user: The regular user fixture.
        
    Returns:
        APIClient: An authenticated DRF API client.
    """
    client = APIClient()
    client.force_authenticate(user=regular_user)
    return client
