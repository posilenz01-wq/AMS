"""
Tests for apps.core.device_revocation — run against Django's
in-process LocMemCache rather than the real (Redis) default cache, so these
exercise real get/set/delete behavior without needing a reachable Redis.

Plain functions rather than a Django TestCase subclass — this repo's test
environment can't reach Postgres, and even a DB-free TestCase (e.g.
SimpleTestCase) triggers pytest-django's test-database setup for the whole
session; plain functions avoid that entirely, matching the style of
apps.notifications.tests.test_push_payload_shape/test_transport_groups.
"""
from django.test import override_settings

from apps.core.device_revocation import (
    clear_device_revoked,
    is_device_revoked,
    mark_device_revoked,
)

LOCMEM_CACHE = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
}


@override_settings(CACHES=LOCMEM_CACHE)
def test_device_not_revoked_by_default():
    assert is_device_revoked("dev-never-touched") is False


@override_settings(CACHES=LOCMEM_CACHE)
def test_mark_device_revoked_makes_it_revoked():
    mark_device_revoked("dev-1")
    assert is_device_revoked("dev-1") is True


@override_settings(CACHES=LOCMEM_CACHE)
def test_clear_device_revoked_makes_it_valid_again():
    mark_device_revoked("dev-2")
    assert is_device_revoked("dev-2") is True

    clear_device_revoked("dev-2")
    assert is_device_revoked("dev-2") is False


@override_settings(CACHES=LOCMEM_CACHE)
def test_revocation_is_scoped_to_its_own_device_id():
    mark_device_revoked("dev-3")
    assert is_device_revoked("dev-other") is False
