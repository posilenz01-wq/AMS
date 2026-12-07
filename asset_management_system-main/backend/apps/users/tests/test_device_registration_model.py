"""
Tests for the DeviceRegistration model's declared shape (fields, choices,
unique constraint) — introspection only, no DB round-trip.

This repo's test environment does not support real DB writes against
TENANT_SPECIFIC models outside a live request's tenant context (confirmed by
running an existing, unrelated test — apps/assets/tests/test_asset_creation.py
— which fails identically with TenantNotAvailableError even without any of
this feature's code involved). Persistence *behavior* (upsert semantics,
delete-scoping) is instead covered at the consumer layer in
test_app_registration_consumer.py, with the ORM mocked — matching this app's
established test style (test_push_websocket_signal.py, test_push_payload_shape.py).
"""
from apps.users.models import DevicePlatform, DeviceRegistration


def test_device_platform_choices():
    assert set(DevicePlatform.values) == {"android", "ios", "web"}


def test_device_registration_field_names():
    field_names = {f.name for f in DeviceRegistration._meta.get_fields()}
    assert {"id", "user", "app_token", "platform", "device_id", "created_at"} <= field_names


def test_app_token_is_unique():
    field = DeviceRegistration._meta.get_field("app_token")
    assert field.unique is True


def test_user_and_device_id_are_unique_together():
    assert ("user", "device_id") in DeviceRegistration._meta.unique_together


def test_device_registration_is_not_a_base_model():
    """
    Deliberately NOT a BaseModel subclass (see models.py docstring) — a device
    token is a disposable control-plane record, not an auditable one.
    """
    field_names = {f.name for f in DeviceRegistration._meta.get_fields()}
    assert "created_by" not in field_names
    assert "updated_by" not in field_names
    assert "updated_at" not in field_names
