"""
Tests for the notification-specific delivery wrappers in
apps.notifications.transport — push_to_tenant_user_group/push_to_tenant_group/
push_to_user_only_group, and their apps.notifications.push delegates. The
underlying group-naming/group_send primitives are generic and covered by
apps.core.tests.test_websocket_transport.
"""
from unittest.mock import patch


@patch("apps.notifications.transport.group_send")
def test_push_to_tenant_user_group_sends_correct_group(mock_group_send):
    from apps.notifications.transport import push_to_tenant_user_group

    mock_group_send.return_value = True
    payload = {"event": "ping"}

    result = push_to_tenant_user_group("t1", "u1", payload)

    assert result is True
    mock_group_send.assert_called_once_with("ten_t1_u_u1", "notification.message", payload)


@patch("apps.notifications.transport.group_send")
def test_push_to_tenant_group_sends_correct_group(mock_group_send):
    from apps.notifications.transport import push_to_tenant_group

    mock_group_send.return_value = True
    payload = {"event": "ping"}

    result = push_to_tenant_group("t1", payload)

    assert result is True
    mock_group_send.assert_called_once_with("ten_t1", "notification.message", payload)


@patch("apps.notifications.transport.group_send")
def test_push_to_user_only_group_sends_correct_group(mock_group_send):
    from apps.notifications.transport import push_to_user_only_group

    mock_group_send.return_value = True
    payload = {"event": "ping"}

    result = push_to_user_only_group("u1", payload)

    assert result is True
    mock_group_send.assert_called_once_with("u_u1", "notification.message", payload)


@patch("apps.notifications.push.push_to_tenant_user_group")
def test_push_to_tenant_user_delegates_with_str_coercion(mock_push_to_tenant_user_group):
    from apps.notifications.push import push_to_tenant_user

    mock_push_to_tenant_user_group.return_value = True
    payload = {"foo": "bar"}

    result = push_to_tenant_user("t1", "u1", payload)

    assert result is True
    mock_push_to_tenant_user_group.assert_called_once_with("t1", "u1", payload)


@patch("apps.notifications.push.push_to_tenant_group")
def test_push_to_tenant_delegates(mock_push_to_tenant_group):
    from apps.notifications.push import push_to_tenant

    mock_push_to_tenant_group.return_value = True
    payload = {"foo": "bar"}

    result = push_to_tenant("t1", payload)

    assert result is True
    mock_push_to_tenant_group.assert_called_once_with("t1", payload)
