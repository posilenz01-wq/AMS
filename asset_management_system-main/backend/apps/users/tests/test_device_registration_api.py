"""
Tests for DeviceRegistrationView (POST/DELETE /api/v1/users/devices/).

DeviceRegistration is a TENANT_SPECIFIC model, so its ORM calls are mocked —
this repo's test environment doesn't support real reads/writes against
tenant-specific models outside a live request's tenant context (see
test_device_registration_model.py's docstring for the same constraint
elsewhere in this app). Uses APIRequestFactory + force_authenticate rather
than APIClient/TestCase, so these run as plain functions with no DB setup.

CACHES is overridden to LocMemCache: going through the real APIView.dispatch()
(unlike the mocked-consumer WS tests) also runs DRF's throttle classes, which
hit the cache directly — Redis-backed and unreachable here, same as
apps.core.tests.test_device_revocation's reasoning.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

from django.test import override_settings
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.users.views import DeviceRegistrationView

factory = APIRequestFactory()

LOCMEM_CACHE = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
}


def _fake_user():
    user_id = uuid4()
    return SimpleNamespace(
        id=user_id, pk=user_id, is_authenticated=True, company_id=uuid4(), auth0_user_id="auth0|123"
    )


@override_settings(CACHES=LOCMEM_CACHE)
@patch("apps.core.device_revocation.clear_device_revoked")
@patch("apps.core.token_utils.create_app_token")
@patch("apps.users.models.DeviceRegistration.objects.update_or_create")
def test_register_creates_device_and_returns_app_token(
    mock_update_or_create, mock_create_app_token, mock_clear_revoked
):
    registration = MagicMock(id=uuid4(), device_id="dev-1")
    mock_update_or_create.return_value = (registration, True)
    mock_create_app_token.return_value = "minted-token-1"
    user = _fake_user()

    request = factory.post(
        "/api/v1/users/devices/",
        {"device_id": "dev-1", "platform": "android"},
        format="json",
    )
    force_authenticate(request, user=user)
    response = DeviceRegistrationView.as_view()(request)

    assert response.status_code == 200
    assert response.data["device_id"] == "dev-1"
    assert response.data["app_token"] == "minted-token-1"
    mock_create_app_token.assert_called_once_with(user, "dev-1", "android")
    mock_update_or_create.assert_called_once_with(
        user=user,
        device_id="dev-1",
        defaults={"app_token": "minted-token-1", "platform": "android"},
    )
    mock_clear_revoked.assert_called_once_with("dev-1")


@override_settings(CACHES=LOCMEM_CACHE)
@patch("apps.users.models.DeviceRegistration.objects.update_or_create")
def test_register_missing_device_id_returns_400(mock_update_or_create):
    user = _fake_user()

    request = factory.post(
        "/api/v1/users/devices/", {"platform": "android"}, format="json"
    )
    force_authenticate(request, user=user)
    response = DeviceRegistrationView.as_view()(request)

    assert response.status_code == 400
    mock_update_or_create.assert_not_called()


@override_settings(CACHES=LOCMEM_CACHE)
@patch("apps.users.models.DeviceRegistration.objects.update_or_create")
def test_register_invalid_platform_returns_400(mock_update_or_create):
    user = _fake_user()

    request = factory.post(
        "/api/v1/users/devices/",
        {"device_id": "dev-1", "platform": "toaster"},
        format="json",
    )
    force_authenticate(request, user=user)
    response = DeviceRegistrationView.as_view()(request)

    assert response.status_code == 400
    mock_update_or_create.assert_not_called()


@override_settings(CACHES=LOCMEM_CACHE)
@patch("apps.core.websocket.transport.send_device_revocation")
@patch("apps.core.device_revocation.mark_device_revoked")
@patch("apps.users.models.DeviceRegistration.objects.filter")
def test_deregister_deletes_row_and_revokes_the_device(
    mock_filter, mock_mark_revoked, mock_send_revocation
):
    mock_filter.return_value.delete.return_value = (1, {})
    user = _fake_user()

    request = factory.delete("/api/v1/users/devices/dev-4/")
    force_authenticate(request, user=user)
    response = DeviceRegistrationView.as_view()(request, device_id="dev-4")

    assert response.status_code == 204
    mock_filter.assert_called_once_with(user=user, device_id="dev-4")
    mock_mark_revoked.assert_called_once_with("dev-4")
    mock_send_revocation.assert_called_once_with("dev-4")


@override_settings(CACHES=LOCMEM_CACHE)
@patch("apps.core.websocket.transport.send_device_revocation")
@patch("apps.core.device_revocation.mark_device_revoked")
@patch("apps.users.models.DeviceRegistration.objects.filter")
def test_deregister_not_found_returns_404_without_revoking(
    mock_filter, mock_mark_revoked, mock_send_revocation
):
    mock_filter.return_value.delete.return_value = (0, {})
    user = _fake_user()

    request = factory.delete("/api/v1/users/devices/no-such-device/")
    force_authenticate(request, user=user)
    response = DeviceRegistrationView.as_view()(request, device_id="no-such-device")

    assert response.status_code == 404
    mock_mark_revoked.assert_not_called()
    mock_send_revocation.assert_not_called()


@override_settings(CACHES=LOCMEM_CACHE)
def test_unauthenticated_register_request_is_rejected():
    request = factory.post(
        "/api/v1/users/devices/",
        {"device_id": "dev-5", "platform": "ios"},
        format="json",
    )
    response = DeviceRegistrationView.as_view()(request)

    assert response.status_code in (401, 403)
