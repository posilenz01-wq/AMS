"""
Tests for JWTWebSocketAuthMiddleware — the single WS auth middleware for every
route, including ws/notifications/ serving both web and mobile clients (see
ws_auth.py's module docstring).

Follows the fully-mocked, no-DB style of test_push_websocket_signal.py — the
middleware's async methods are driven via asgiref.sync.async_to_sync from plain
sync test functions, avoiding any need for pytest-asyncio or a Django TestCase.
_authenticate_device itself is synchronous (no DB read — see ws_auth.py), so
it's called directly rather than through async_to_sync.
"""
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from asgiref.sync import async_to_sync
from django.contrib.auth.models import AnonymousUser
from rest_framework.exceptions import AuthenticationFailed

from apps.core.middleware.ws_auth import JWTWebSocketAuthMiddleware


async def _fake_inner_app(scope, receive, send):
    """Captures the scope the middleware produced, without running a real consumer."""
    return scope


def _make_middleware():
    return JWTWebSocketAuthMiddleware(_fake_inner_app)


def _scope_with_query_string(query_string: str) -> dict:
    return {"query_string": query_string.encode(), "type": "websocket"}


@patch("apps.core.middleware.ws_auth.JWTWebSocketAuthMiddleware._authenticate_device")
@patch("apps.core.middleware.ws_auth.JWTWebSocketAuthMiddleware._authenticate", new_callable=AsyncMock)
def test_token_takes_precedence_over_app_token(mock_authenticate, mock_authenticate_device):
    fake_user = SimpleNamespace(id=uuid4())
    mock_authenticate.return_value = (fake_user, "tenant-1")

    middleware = _make_middleware()
    scope = _scope_with_query_string("token=jwt123&app_token=devicetok")

    result_scope = async_to_sync(middleware.__call__)(scope, None, None)

    mock_authenticate.assert_called_once_with("jwt123")
    mock_authenticate_device.assert_not_called()
    assert result_scope["user"] is fake_user
    assert result_scope["company_id"] == "tenant-1"
    assert result_scope["platform"] is None
    assert result_scope["device_id"] is None


@patch("apps.core.middleware.ws_auth.JWTWebSocketAuthMiddleware._authenticate_device")
@patch("apps.core.middleware.ws_auth.JWTWebSocketAuthMiddleware._authenticate", new_callable=AsyncMock)
def test_access_token_is_accepted_as_a_token_alias(mock_authenticate, mock_authenticate_device):
    """access_token is the mobile route's historical query-param name for the
    exact same JWT credential `token` uses elsewhere — both must resolve the
    same way through this one middleware."""
    fake_user = SimpleNamespace(id=uuid4())
    mock_authenticate.return_value = (fake_user, "tenant-1")

    middleware = _make_middleware()
    scope = _scope_with_query_string("access_token=jwt123")

    result_scope = async_to_sync(middleware.__call__)(scope, None, None)

    mock_authenticate.assert_called_once_with("jwt123")
    mock_authenticate_device.assert_not_called()
    assert result_scope["user"] is fake_user
    assert result_scope["company_id"] == "tenant-1"
    assert result_scope["platform"] is None
    assert result_scope["device_id"] is None


@patch("apps.core.middleware.ws_auth.JWTWebSocketAuthMiddleware._authenticate", new_callable=AsyncMock)
def test_app_token_used_when_no_token_present(mock_authenticate):
    fake_user = SimpleNamespace(id=uuid4())

    with patch(
        "apps.core.middleware.ws_auth.JWTWebSocketAuthMiddleware._authenticate_device",
        return_value=(fake_user, "tenant-2", "android", "dev-1"),
    ) as mock_authenticate_device:
        middleware = _make_middleware()
        scope = _scope_with_query_string("app_token=devicetok")

        result_scope = async_to_sync(middleware.__call__)(scope, None, None)

        mock_authenticate.assert_not_called()
        mock_authenticate_device.assert_called_once_with("devicetok")
        assert result_scope["user"] is fake_user
        assert result_scope["company_id"] == "tenant-2"
        assert result_scope["platform"] == "android"
        assert result_scope["device_id"] == "dev-1"


def test_neither_token_present_resolves_anonymous():
    middleware = _make_middleware()
    scope = _scope_with_query_string("")

    result_scope = async_to_sync(middleware.__call__)(scope, None, None)

    assert isinstance(result_scope["user"], AnonymousUser)
    assert result_scope["company_id"] is None
    assert result_scope["platform"] is None
    assert result_scope["device_id"] is None


@patch("apps.core.middleware.ws_auth.is_device_revoked", return_value=False)
@patch("middleware.auth0.validate_jwt")
def test_authenticate_device_resolves_user_company_platform_and_device_id_from_token_claims(
    mock_validate_jwt, mock_is_revoked
):
    user_id = str(uuid4())
    mock_validate_jwt.return_value = {
        "user_id": user_id,
        "company_id": "company-456",
        "platform": "ios",
        "device_id": "dev-1",
    }

    middleware = _make_middleware()
    user, company_id, platform, device_id = middleware._authenticate_device("devicetok")

    assert user.id == user_id
    assert user.is_authenticated is True
    assert company_id == "company-456"
    assert platform == "ios"
    assert device_id == "dev-1"
    mock_is_revoked.assert_called_once_with("dev-1")


@patch("middleware.auth0.validate_jwt")
def test_authenticate_device_invalid_token_resolves_anonymous(mock_validate_jwt):
    mock_validate_jwt.side_effect = AuthenticationFailed("Token has expired")

    middleware = _make_middleware()
    user, company_id, platform, device_id = middleware._authenticate_device("bad-token")

    assert isinstance(user, AnonymousUser)
    assert company_id is None
    assert platform is None
    assert device_id is None


@patch("middleware.auth0.validate_jwt")
def test_authenticate_device_missing_user_id_claim_resolves_anonymous(mock_validate_jwt):
    mock_validate_jwt.return_value = {
        "company_id": "company-456", "platform": "web", "device_id": "dev-1",
    }  # no user_id claim

    middleware = _make_middleware()
    user, company_id, platform, device_id = middleware._authenticate_device("devicetok")

    assert isinstance(user, AnonymousUser)
    assert company_id is None
    assert platform is None
    assert device_id is None


@patch("apps.core.middleware.ws_auth.is_device_revoked", return_value=False)
@patch("middleware.auth0.validate_jwt")
def test_authenticate_device_no_company_claim_resolves_none_company(mock_validate_jwt, mock_is_revoked):
    user_id = str(uuid4())
    mock_validate_jwt.return_value = {
        "user_id": user_id, "platform": "web", "device_id": "dev-1",
    }  # no company_id claim

    middleware = _make_middleware()
    user, company_id, platform, device_id = middleware._authenticate_device("devicetok")

    assert user.id == user_id
    assert company_id is None
    assert platform == "web"
    assert device_id == "dev-1"


@patch("apps.core.middleware.ws_auth.is_device_revoked", return_value=True)
@patch("middleware.auth0.validate_jwt")
def test_authenticate_device_revoked_resolves_anonymous(mock_validate_jwt, mock_is_revoked):
    """A de-registered device's app_token must stop authenticating new
    connections — see apps.core.device_revocation."""
    user_id = str(uuid4())
    mock_validate_jwt.return_value = {
        "user_id": user_id, "company_id": "company-456", "platform": "android", "device_id": "dev-1",
    }

    middleware = _make_middleware()
    user, company_id, platform, device_id = middleware._authenticate_device("devicetok")

    assert isinstance(user, AnonymousUser)
    assert company_id is None
    assert platform is None
    assert device_id is None
    mock_is_revoked.assert_called_once_with("dev-1")
