"""
Tests for the canonical WS payload built by
apps.notifications.transport.build_notification_payload, and the per-connection
reshape applied on top of it by reshape_for_platform.

Uses a SimpleNamespace stand-in for Notification — same approach as
test_push_websocket_signal.py — since NotificationListSerializer only does attribute
lookups (no ORM machinery) to produce its representation, this avoids needing a real
DB-backed instance (which would otherwise trip the multi-tenant DB router on FK access).
"""
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from django.utils import timezone

from apps.notifications.models import NotificationChannel, NotificationStatus, NotificationType
from apps.notifications.transport import build_notification_payload, reshape_for_platform


def _make_notification(**overrides):
    user_id = overrides.pop("user_id", uuid4())
    defaults = dict(
        id=uuid4(),
        user_id=user_id,
        user=SimpleNamespace(id=user_id),
        title="Task assigned to you",
        message="You have been assigned to approve Asset Transfer #1234.",
        notification_type=NotificationType.TASK_ASSIGNMENT,
        created_date=timezone.now(),
        status=NotificationStatus.DELIVERED,
        channel=NotificationChannel.IN_APP,
        metadata={"related_entity_type": "workflow_transaction", "related_entity_id": "f1e2d3c4"},
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


@patch("apps.notifications.models.Notification.objects.filter")
def test_canonical_payload_keeps_the_rich_shape_regardless_of_channel(mock_filter):
    """channel no longer decides the shape — every canonical payload is the
    full in-app shape; reshape_for_platform decides per-connection instead."""
    mock_filter.return_value.count.return_value = 3
    notification = _make_notification(channel=NotificationChannel.PUSH, status=NotificationStatus.SENT)

    payload = build_notification_payload(notification, event="push_notification")

    assert payload["message"] == notification.message
    assert payload["user"] == str(notification.user_id)
    assert payload["read"] is False
    assert payload["related_entity_type"] == "workflow_transaction"
    assert payload["related_entity_id"] == "f1e2d3c4"
    assert payload["metadata"] == notification.metadata
    assert payload["badge_count"] == 3
    assert payload["event"] == "push_notification"
    assert payload["channel"] == NotificationChannel.PUSH
    mock_filter.assert_called_once_with(user_id=notification.user_id, status=NotificationStatus.DELIVERED)


@patch("apps.notifications.models.Notification.objects.filter")
def test_canonical_payload_always_includes_badge_count(mock_filter):
    mock_filter.return_value.count.return_value = 0
    notification = _make_notification(channel=NotificationChannel.IN_APP)

    payload = build_notification_payload(notification, event="new_notification")

    assert payload["badge_count"] == 0


def test_reshape_for_platform_none_keeps_payload_unchanged():
    payload = {"message": "hi", "user": "u1", "read": False}

    assert reshape_for_platform(payload, None) is payload


def test_reshape_for_platform_device_flattens_to_push_tray_shape():
    payload = {
        "message": "You have been assigned to approve Asset Transfer #1234.",
        "user": "u1",
        "read": False,
        "related_entity_type": "workflow_transaction",
        "related_entity_id": "f1e2d3c4",
        "metadata": {"foo": "bar"},
        "badge_count": 3,
        "event": "new_notification",
        "channel": NotificationChannel.IN_APP,
    }

    reshaped = reshape_for_platform(payload, "android")

    assert reshaped["body"] == payload["message"]
    assert "message" not in reshaped
    assert "user" not in reshaped
    assert "read" not in reshaped
    assert "related_entity_type" not in reshaped
    assert "related_entity_id" not in reshaped
    assert "metadata" not in reshaped
    assert reshaped["data"] == {
        "related_entity_type": "workflow_transaction",
        "related_entity_id": "f1e2d3c4",
        "metadata": {"foo": "bar"},
    }
    assert reshaped["badge_count"] == 3
    assert reshaped["event"] == "new_notification"


def test_reshape_for_platform_applies_to_web_device_platform_too():
    """DevicePlatform.WEB (e.g. a browser push subscription) is still an
    app_token/device connection, not the live in-app tab — it gets the lean
    shape just like android/ios."""
    payload = {"message": "hi", "user": "u1", "read": False}

    reshaped = reshape_for_platform(payload, "web")

    assert reshaped["body"] == "hi"
    assert "message" not in reshaped
