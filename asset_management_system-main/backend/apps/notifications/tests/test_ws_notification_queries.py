"""
Tests for the two ORM-touching queries apps.core.websocket.consumers.EventConsumer
delegates to — get_pending_notifications (connect-time flush) and
mark_notification_read (inbound notification_ack). Both take a plain user_id
rather than a user instance and must filter on user_id=, never user=: an
app_token/device connection's scope["user"] is a lightweight stand-in (see
apps.core.middleware.ws_auth._authenticate_device) with no .pk the ORM can
resolve, so filter(user=<stand-in>) raises ValidationError instead of
matching nothing.
"""
from unittest.mock import patch
from uuid import uuid4

from apps.notifications.models import NotificationStatus


@patch("apps.notifications.models.Notification.objects.filter")
def test_get_pending_notifications_filters_by_user_id(mock_filter):
    from apps.notifications.transport import get_pending_notifications

    mock_filter.return_value.select_related.return_value.order_by.return_value = ["n1", "n2"]
    user_id = str(uuid4())

    result = get_pending_notifications(user_id, limit=50)

    mock_filter.assert_called_once_with(
        user_id=user_id, status=NotificationStatus.DELIVERED, channel="in_app"
    )
    assert list(result) == ["n1", "n2"]


@patch("apps.notifications.models.Notification.objects.filter")
def test_mark_notification_read_scopes_to_user_id_and_delivered_status(mock_filter):
    from apps.notifications.transport import mark_notification_read

    mock_filter.return_value.update.return_value = 1
    user_id = str(uuid4())
    notification_id = str(uuid4())

    result = mark_notification_read(user_id, notification_id)

    assert result is True
    mock_filter.assert_called_once_with(id=notification_id, user_id=user_id, status=NotificationStatus.DELIVERED)


@patch("apps.notifications.models.Notification.objects.filter")
def test_mark_notification_read_returns_false_when_nothing_updated(mock_filter):
    from apps.notifications.transport import mark_notification_read

    mock_filter.return_value.update.return_value = 0

    result = mark_notification_read(str(uuid4()), str(uuid4()))

    assert result is False
