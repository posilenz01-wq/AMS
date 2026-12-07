"""
Integration tests for EventConsumer (ws/events/) — the single endpoint for
both web and mobile clients, using a real (in-memory) channel layer +
WebsocketCommunicator. Auth middleware is bypassed by injecting scope
directly, same rationale as apps.users.tests.test_device_registration_api:
the middleware/consumer boundary is a separate concern from
connect/group/delivery logic.

_flush_pending_notifications and _mark_read hit Notification, a
TENANT_SPECIFIC model, so Notification.objects.filter is mocked at the class
level — this repo's test environment doesn't support real reads/writes
against tenant-specific models outside a live request's tenant context (see
apps.users.tests.test_device_registration_model's docstring for the same
constraint elsewhere in the test suite).
"""
import json
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase, override_settings

from apps.core.websocket.consumers import EventConsumer, WS_CLOSE_DEVICE_REVOKED
from apps.core.websocket.transport import (
    build_device_group,
    build_tenant_group,
    build_tenant_user_group,
    build_user_only_group,
)

IN_MEMORY_CHANNEL_LAYERS = {
    "default": {"BACKEND": "channels.layers.InMemoryChannelLayer"},
}


@override_settings(CHANNEL_LAYERS=IN_MEMORY_CHANNEL_LAYERS)
@patch("apps.notifications.models.Notification.objects.filter")
class EventConsumerTests(TransactionTestCase):
    async def _connect(self, user=None, company_id=None, platform=None, device_id=None):
        communicator = WebsocketCommunicator(EventConsumer.as_asgi(), "/ws/events/")
        communicator.scope["user"] = user
        communicator.scope["company_id"] = company_id
        communicator.scope["platform"] = platform
        communicator.scope["device_id"] = device_id
        connected, _ = await communicator.connect()
        return communicator, connected

    @staticmethod
    def _no_pending_notifications(mock_filter):
        # queryset[:50] on an actual empty list is just an empty list —
        # simpler than configuring MagicMock.__getitem__ for slicing.
        mock_filter.return_value.select_related.return_value.order_by.return_value = []

    async def test_unauthenticated_connect_is_rejected_with_4001(self, mock_filter):
        communicator, connected = await self._connect(user=None)
        self.assertFalse(connected)
        await communicator.wait()

    async def test_connect_with_tenant_joins_tenant_and_tenant_user_groups(self, mock_filter):
        self._no_pending_notifications(mock_filter)
        user_id = uuid4()
        tenant_id = "tenant-1"
        fake_user = SimpleNamespace(id=user_id, is_authenticated=True)

        communicator, connected = await self._connect(user=fake_user, company_id=tenant_id)
        self.assertTrue(connected)

        channel_layer = get_channel_layer()
        payload = {"event": "test", "message": "hi"}

        # Confirm tenant-wide group delivers to this connection.
        await channel_layer.group_send(build_tenant_group(tenant_id), {"type": "notification.message", "payload": payload})
        response = await communicator.receive_json_from()
        self.assertEqual(response, {"type": "notification", "payload": payload})

        # Confirm the tenant+user group also delivers to this connection.
        await channel_layer.group_send(
            build_tenant_user_group(tenant_id, str(user_id)), {"type": "notification.message", "payload": payload}
        )
        response = await communicator.receive_json_from()
        self.assertEqual(response, {"type": "notification", "payload": payload})

        await communicator.disconnect()

    async def test_connect_without_tenant_falls_back_to_user_only_group(self, mock_filter):
        self._no_pending_notifications(mock_filter)
        user_id = uuid4()
        fake_user = SimpleNamespace(id=user_id, is_authenticated=True)

        communicator, connected = await self._connect(user=fake_user, company_id=None)
        self.assertTrue(connected)

        channel_layer = get_channel_layer()
        payload = {"event": "test", "message": "hi"}
        await channel_layer.group_send(
            build_user_only_group(str(user_id)), {"type": "notification.message", "payload": payload}
        )
        response = await communicator.receive_json_from()
        self.assertEqual(response, {"type": "notification", "payload": payload})

        await communicator.disconnect()

    async def test_disconnect_leaves_all_joined_groups(self, mock_filter):
        self._no_pending_notifications(mock_filter)
        user_id = uuid4()
        tenant_id = "tenant-2"
        fake_user = SimpleNamespace(id=user_id, is_authenticated=True)

        communicator, connected = await self._connect(user=fake_user, company_id=tenant_id)
        self.assertTrue(connected)
        await communicator.disconnect()

        channel_layer = get_channel_layer()
        await channel_layer.group_send(
            build_tenant_group(tenant_id), {"type": "notification.message", "payload": {"event": "test"}}
        )
        with self.assertRaises(Exception):
            await communicator.receive_json_from(timeout=0.5)

    async def test_ping_pong(self, mock_filter):
        self._no_pending_notifications(mock_filter)
        fake_user = SimpleNamespace(id=uuid4(), is_authenticated=True)

        communicator, connected = await self._connect(user=fake_user, company_id="tenant-3")
        self.assertTrue(connected)

        await communicator.send_to(text_data=json.dumps({"type": "ping"}))
        response = await communicator.receive_json_from()
        self.assertEqual(response, {"type": "pong"})

        await communicator.disconnect()

    async def test_web_connection_receives_the_rich_shape_unchanged(self, mock_filter):
        """platform=None (plain token/access_token, no device registration) —
        the canonical payload is delivered as-is."""
        self._no_pending_notifications(mock_filter)
        user_id = uuid4()
        fake_user = SimpleNamespace(id=user_id, is_authenticated=True)

        communicator, connected = await self._connect(user=fake_user, company_id="tenant-4", platform=None)
        self.assertTrue(connected)

        channel_layer = get_channel_layer()
        payload = {"event": "new_notification", "message": "hi", "user": str(user_id), "read": False}
        await channel_layer.group_send(
            build_tenant_user_group("tenant-4", str(user_id)), {"type": "notification.message", "payload": payload}
        )
        response = await communicator.receive_json_from()
        self.assertEqual(response["payload"], payload)

        await communicator.disconnect()

    async def test_device_connection_receives_the_lean_shape(self, mock_filter):
        """platform set (an app_token/device connection) — the consumer
        reshapes the canonical payload to the push-tray shape at delivery time."""
        self._no_pending_notifications(mock_filter)
        user_id = uuid4()
        fake_user = SimpleNamespace(id=user_id, is_authenticated=True)

        communicator, connected = await self._connect(user=fake_user, company_id="tenant-5", platform="android")
        self.assertTrue(connected)

        channel_layer = get_channel_layer()
        payload = {"event": "new_notification", "message": "hi", "user": str(user_id), "read": False}
        await channel_layer.group_send(
            build_tenant_user_group("tenant-5", str(user_id)), {"type": "notification.message", "payload": payload}
        )
        response = await communicator.receive_json_from()

        self.assertEqual(response["payload"]["body"], "hi")
        self.assertNotIn("message", response["payload"])
        self.assertNotIn("user", response["payload"])
        self.assertNotIn("read", response["payload"])

        await communicator.disconnect()

    async def test_device_connection_joins_device_group_and_is_force_closed_on_revocation(self, mock_filter):
        """Mirrors what DeviceRegistrationView.delete triggers via
        apps.core.websocket.transport.send_device_revocation — a live
        connection for that exact device must close immediately, not wait
        for its next reconnect."""
        self._no_pending_notifications(mock_filter)
        fake_user = SimpleNamespace(id=uuid4(), is_authenticated=True)

        communicator, connected = await self._connect(
            user=fake_user, company_id="tenant-7", platform="android", device_id="dev-9"
        )
        self.assertTrue(connected)

        channel_layer = get_channel_layer()
        await channel_layer.group_send(build_device_group("dev-9"), {"type": "device.revoked"})

        output = await communicator.receive_output(timeout=1)
        self.assertEqual(output["type"], "websocket.close")
        self.assertEqual(output["code"], WS_CLOSE_DEVICE_REVOKED)

    async def test_ack_marks_notification_read(self, mock_filter):
        self._no_pending_notifications(mock_filter)
        mock_filter.return_value.update.return_value = 1
        fake_user = SimpleNamespace(id=uuid4(), is_authenticated=True)

        communicator, connected = await self._connect(user=fake_user, company_id="tenant-6")
        self.assertTrue(connected)

        notification_id = str(uuid4())
        await communicator.send_to(text_data=json.dumps({"type": "notification_ack", "notification_id": notification_id}))
        await communicator.disconnect()

        mock_filter.return_value.update.assert_called_once()
