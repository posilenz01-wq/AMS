"""
Tests for the generic channel-layer transport in apps.core.websocket.transport —
group naming, group_send, and device revocation. No Notification/domain
concept involved; apps.notifications.tests.test_transport_groups covers the
notification-specific delivery wrappers built on top of these.
"""
from unittest.mock import AsyncMock, patch

from apps.core.websocket.transport import (
    build_device_group,
    build_tenant_group,
    build_tenant_user_group,
    build_user_only_group,
)


def test_build_tenant_user_group_format():
    assert build_tenant_user_group("t1", "u1") == "ten_t1_u_u1"


def test_build_tenant_group_format():
    assert build_tenant_group("t1") == "ten_t1"


def test_build_user_only_group_format():
    assert build_user_only_group("u1") == "u_u1"


def test_build_device_group_format():
    assert build_device_group("dev-1") == "device_dev-1"


@patch("apps.core.websocket.transport.get_channel_layer")
def test_group_send_relays_message_type_and_payload(mock_get_channel_layer):
    from apps.core.websocket.transport import group_send

    mock_get_channel_layer.return_value.group_send = AsyncMock()
    payload = {"event": "ping"}

    result = group_send("ten_t1_u_u1", "notification.message", payload)

    assert result is True
    mock_get_channel_layer.return_value.group_send.assert_called_once_with(
        "ten_t1_u_u1", {"type": "notification.message", "payload": payload}
    )


@patch("apps.core.websocket.transport.get_channel_layer", return_value=None)
def test_group_send_returns_false_without_a_channel_layer(mock_get_channel_layer):
    from apps.core.websocket.transport import group_send

    assert group_send("ten_t1_u_u1", "notification.message", {"event": "ping"}) is False


@patch("apps.core.websocket.transport.get_channel_layer")
def test_send_device_revocation_targets_the_device_group(mock_get_channel_layer):
    from apps.core.websocket.transport import send_device_revocation

    mock_get_channel_layer.return_value.group_send = AsyncMock()

    result = send_device_revocation("dev-1")

    assert result is True
    mock_get_channel_layer.return_value.group_send.assert_called_once_with(
        "device_dev-1", {"type": "device.revoked"}
    )
