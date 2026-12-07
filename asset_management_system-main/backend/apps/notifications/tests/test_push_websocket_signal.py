from unittest.mock import patch
from types import SimpleNamespace
from uuid import uuid4

from apps.notifications.models import NotificationChannel, NotificationStatus
from apps.notifications.signals import notification_realtime_push


@patch("apps.notifications.signals.transaction.on_commit", side_effect=lambda fn: fn())
@patch("apps.notifications.transport.build_notification_payload")
@patch("apps.notifications.push.push_to_tenant_user")
def test_push_notification_status_update_emits_websocket(
    mock_push_to_tenant_user,
    mock_build_payload,
    _mock_on_commit,
):
    """A push-channel notification should emit WS only after it becomes SENT/DELIVERED,
    dispatched to the user's tenant-scoped group when their company is resolvable."""
    user_id = uuid4()
    company_id = uuid4()
    notification_id = uuid4()

    mock_build_payload.return_value = {
        "id": str(notification_id),
        "event": "push_notification",
        "channel": NotificationChannel.PUSH,
    }

    notification = SimpleNamespace(
        id=notification_id,
        user_id=user_id,
        user=SimpleNamespace(company_id=company_id),
        channel=NotificationChannel.PUSH,
        status=NotificationStatus.SENT,
    )

    notification_realtime_push(
        sender=None,
        instance=notification,
        created=False,
        update_fields={"status"},
    )

    mock_push_to_tenant_user.assert_called_once()
    call_args = mock_push_to_tenant_user.call_args.args
    assert call_args[0] == str(company_id)
    assert call_args[1] == str(user_id)
    assert call_args[2]["event"] == "push_notification"
    assert call_args[2]["channel"] == NotificationChannel.PUSH
    assert call_args[2]["id"] == str(notification_id)


@patch("apps.notifications.signals.transaction.on_commit", side_effect=lambda fn: fn())
@patch("apps.notifications.transport.build_notification_payload")
@patch("apps.notifications.push.push_to_user_only")
def test_push_notification_falls_back_to_user_only_group_when_no_company(
    mock_push_to_user_only,
    mock_build_payload,
    _mock_on_commit,
):
    """A user with no resolvable company falls back to the tenant-less group."""
    user_id = uuid4()
    notification_id = uuid4()

    mock_build_payload.return_value = {"id": str(notification_id), "event": "push_notification"}

    notification = SimpleNamespace(
        id=notification_id,
        user_id=user_id,
        user=SimpleNamespace(company_id=None),
        channel=NotificationChannel.PUSH,
        status=NotificationStatus.DELIVERED,
    )

    notification_realtime_push(
        sender=None,
        instance=notification,
        created=False,
        update_fields={"status"},
    )

    mock_push_to_user_only.assert_called_once()
    call_args = mock_push_to_user_only.call_args.args
    assert call_args[0] == str(user_id)
    assert call_args[1]["event"] == "push_notification"
