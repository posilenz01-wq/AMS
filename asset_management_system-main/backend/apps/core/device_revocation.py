"""
Device-token revocation tracking for the app_token WS auth path (see
apps.core.middleware.ws_auth._authenticate_device).

Deliberately backed by Django's cache framework, not a DB table: app_token
auth is specifically designed to avoid a DB read (a tenant-scoped
DeviceRegistration lookup can't safely run before tenant context exists — see
ws_auth.py's module docstring), and that constraint applies just as much to a
revocation check. `settings.CACHES["default"]` is Redis-backed here
(django_redis) and isn't subject to the tenant DB router, so it's safe to
read/write from the WS auth path.

No entry == not revoked, so every app_token issued before this existed keeps
working unchanged — this is a denylist, not an allowlist.
"""
from django.core.cache import cache

_REVOKED_KEY_PREFIX = "app_token_revoked:"


def _key(device_id: str) -> str:
    return f"{_REVOKED_KEY_PREFIX}{device_id}"


def mark_device_revoked(device_id: str) -> None:
    """Called on de-register. No timeout — app_token itself never expires
    (see apps.core.token_utils.create_app_token), so neither does this."""
    cache.set(_key(device_id), True, timeout=None)


def clear_device_revoked(device_id: str) -> None:
    """Called on (re-)register, in case this device_id was previously revoked."""
    cache.delete(_key(device_id))


def is_device_revoked(device_id: str) -> bool:
    return bool(cache.get(_key(device_id)))
