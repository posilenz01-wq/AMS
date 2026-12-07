"""
Test settings for Asset Management System project.

TenantDatabaseRouter (apps/multi_tenancy/db_router.py) requires two things
that plain pytest-django defaults don't provide:
  1. a real, registered database alias for the tenant being written to
  2. an active tenant id in thread-local context (apps.multi_tenancy.tenant_context)

The production path provisions tenant databases dynamically at request time
via Azure Key Vault (apps.multi_tenancy.service.setup_tenant_database), which
isn't appropriate for a test run. Instead, this settings module registers
ONE fixed, deterministic tenant database alias directly in DATABASES, so
Django's normal test-database bootstrap creates and migrates it exactly the
way it already does for `default` - no Key Vault, no dynamic provisioning.

See apps/multi_tenancy/testing.py for the TestCase base classes and helpers
that pair with this (they set the matching tenant context and declare the
alias so Django's multi-db test guard allows queries to it).
"""

from .base import *  # noqa: F401,F403

DEBUG = False

# Local disk instead of Azure Blob Storage - tests shouldn't need real cloud
# credentials to exercise file-upload code paths.
DEFAULT_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"
MEDIA_ROOT = BASE_DIR / "test_media"

# Default PBKDF2 iteration count is deliberately slow; tests don't need
# production-grade hashing cost.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Fixed tenant used by the whole test suite. Not a real provisioned tenant -
# apps.multi_tenancy.testing creates a matching ClientOrganization row with
# this same id on demand. This alias connects to the same tenant Postgres
# instance docker-compose already runs for local dev (POSTGRES_* env vars
# for HOST/PORT/USER/PASSWORD), but deliberately NOT to POSTGRES_DB's real
# database name - NAME is a distinct, hardcoded, obviously-test-only value,
# so it's never mistaken for (or accidentally pointed at) real tenant data,
# independent of whatever Django's own `test_` prefixing already does.
TEST_TENANT_ID = "11111111-1111-1111-1111-111111111111"
TEST_TENANT_DB_ALIAS = f"tenant_{TEST_TENANT_ID}"

DATABASES[TEST_TENANT_DB_ALIAS] = {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": "ams_test_tenant_db",
    "USER": os.environ.get("POSTGRES_USER", "postgres"),
    "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "postgres"),
    "HOST": os.environ.get("POSTGRES_HOST", "postgres_ams_instance"),
    "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    "CONN_MAX_AGE": 0,
}
