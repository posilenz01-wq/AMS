"""
Event WebSocket consumer — the single endpoint (ws/events/) for every
real-time push this app delivers, web or mobile alike. Purpose/topic is
carried by the message body (currently just notification-shaped frames; see
apps.notifications.transport.build_notification_payload), not the URL or the
connection — there's no per-purpose socket to route between, and no separate
mobile route or consumer either (see apps.core.middleware.ws_auth for how a connection's
credential type, not its URL, tells web and mobile apart).

Lives in apps.core because the connection/consumer plumbing (auth handoff,
group lifecycle, frame envelope) is generic transport, reused across
WS-serving apps — group naming and group_send itself have no notion of
"notification" at all (see apps.core.websocket.transport). The
notification-specific pieces (payload shape, the Notification model, the
ack/flush queries) stay in apps.notifications and are only reached via its
public transport module, imported locally where needed below.

Group naming convention (tenant-scoped; see apps.core.websocket.transport):
    ten_<tenant_id>_u_<user_id> — targets one user within one tenant (always
                                  joined when company_id is resolvable)
    ten_<tenant_id>             — per-tenant broadcast (joined alongside)
    u_<user_id>                 — fallback when company_id can't be resolved

Payload shape is per-connection, not per-notification: scope["platform"]
(set only for an app_token/device connection — see apps.core.middleware.ws_auth) picks
between the rich in-app shape and the lean push-tray shape at delivery time,
via transport.reshape_for_platform. A single group_send can fan out to
several connections for the same user (a browser tab and a phone at once),
so this can't be decided once when the notification is built.

The consumer is environment-agnostic: it delegates all auth to
JWTWebSocketAuthMiddleware (scope["user"]/["company_id"]/["platform"]) and
all DB work to database_sync_to_async helpers, keeping the async event loop clean.
"""

import json
import logging

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from apps.core.websocket.transport import (
    build_device_group,
    build_tenant_group,
    build_tenant_user_group,
    build_user_only_group,
)
from apps.notifications.transport import (
    build_notification_payload,
    reshape_for_platform,
)

logger = logging.getLogger(__name__)

# Close codes — browser-visible, use 4xxx namespace (application-defined)
WS_CLOSE_UNAUTHORIZED = 4001
WS_CLOSE_DEVICE_REVOKED = 4002
WS_CLOSE_SERVER_ERROR = 4500


class EventConsumer(AsyncWebsocketConsumer):
    """
    WebSocket endpoint: ws/events/

    Lifecycle
    ---------
    connect     → validate auth → join groups → accept → flush pending
    receive     → handle 'notification_ack' frame → mark notification read
    disconnect  → leave groups
    """

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------

    async def connect(self):
        user = self.scope.get("user")

        if not user or not user.is_authenticated:
            logger.warning("WS connect rejected: unauthenticated scope")
            await self.close(code=WS_CLOSE_UNAUTHORIZED)
            return

        self.user_id = str(user.id)
        self.platform = self.scope.get("platform")
        tenant_id = self.scope.get("company_id") or (
            str(user.company_id) if getattr(user, "company_id", None) else None
        )

        if tenant_id:
            self.tenant_id = tenant_id
            self.tenant_group = build_tenant_group(tenant_id)
            self.tenant_user_group = build_tenant_user_group(tenant_id, self.user_id)
            self.fallback_group = None
            await self.channel_layer.group_add(self.tenant_group, self.channel_name)
            await self.channel_layer.group_add(self.tenant_user_group, self.channel_name)
        else:
            self.tenant_id = None
            self.tenant_group = None
            self.tenant_user_group = None
            self.fallback_group = build_user_only_group(self.user_id)
            await self.channel_layer.group_add(self.fallback_group, self.channel_name)

        # Only an app_token/device connection has a device_id — joining its
        # group is what lets de-registering this exact device force-close
        # this exact connection, without touching the user's other devices/tabs.
        device_id = self.scope.get("device_id")
        self.device_group = build_device_group(device_id) if device_id else None
        if self.device_group:
            await self.channel_layer.group_add(self.device_group, self.channel_name)

        await self.accept()
        logger.info(
            "WS connected: user=%s tenant=%s platform=%s", self.user_id, self.tenant_id, self.platform
        )

        # Flush unread in-app notifications that arrived while the user was offline
        await self._flush_pending_notifications(user)

    async def disconnect(self, code):
        if not hasattr(self, "user_id"):
            return  # connect() was rejected before groups were set

        if self.tenant_group:
            await self.channel_layer.group_discard(self.tenant_group, self.channel_name)
        if self.tenant_user_group:
            await self.channel_layer.group_discard(self.tenant_user_group, self.channel_name)
        if self.fallback_group:
            await self.channel_layer.group_discard(self.fallback_group, self.channel_name)
        if self.device_group:
            await self.channel_layer.group_discard(self.device_group, self.channel_name)

        logger.info("WS disconnected: user=%s code=%s", self.user_id, code)

    # ------------------------------------------------------------------
    # Inbound frames from the client
    # ------------------------------------------------------------------

    async def receive(self, text_data=None, bytes_data=None):
        if not text_data:
            return

        try:
            frame = json.loads(text_data)
        except json.JSONDecodeError:
            logger.warning("WS receive: malformed JSON from user=%s", self.user_id)
            return

        frame_type = frame.get("type")

        if frame_type == "notification_ack":
            notification_id = frame.get("notification_id")
            if notification_id:
                await self._mark_read(notification_id)

        elif frame_type == "ping":
            await self.send(text_data=json.dumps({"type": "pong"}))

    # ------------------------------------------------------------------
    # Outbound handler — called by channel layer group_send
    # Message type: "notification.message" maps to method notification_message
    # (Django Channels converts dots to underscores for method dispatch)
    # ------------------------------------------------------------------

    async def notification_message(self, event):
        """Relay a notification payload to the connected WebSocket client,
        reshaped for this connection's platform."""
        payload = reshape_for_platform(event["payload"], self.platform)
        await self.send(
            text_data=json.dumps(
                {
                    "type": "notification",
                    "payload": payload,
                }
            )
        )

    async def device_revoked(self, event):
        """
        Dispatch target for transport.send_device_revocation — fired when the
        device registration REST endpoint (apps.users.views.
        DeviceRegistrationView.delete) de-registers this connection's device.
        Closes immediately rather than waiting for the client's next
        reconnect attempt (which _authenticate_device would also now reject,
        but only once the client happens to retry).
        """
        logger.info("WS closing: device revoked, user=%s", self.user_id)
        await self.close(code=WS_CLOSE_DEVICE_REVOKED)

    # ------------------------------------------------------------------
    # DB helpers (run in thread pool)
    # ------------------------------------------------------------------

    @database_sync_to_async
    def _flush_pending_notifications(self, user):
        """
        Send all unread in-app notifications that were persisted while the
        user was offline. Uses database_sync_to_async to keep the event loop
        free — the queryset is evaluated once and iterated synchronously.

        Looked up by self.user_id (a plain id), not the `user` object itself:
        an app_token/device connection's scope["user"] is a lightweight
        stand-in (see apps.core.middleware.ws_auth._authenticate_device), not
        a real User row the ORM can resolve as a filter value.
        """
        from asgiref.sync import async_to_sync

        from apps.notifications.transport import get_pending_notifications

        pending = get_pending_notifications(self.user_id)

        for notification in pending:
            payload = build_notification_payload(notification, event="pending_flush")
            payload = reshape_for_platform(payload, self.platform)
            # send() is a coroutine — bridge back via async_to_sync from within the thread
            async_to_sync(self.send)(
                text_data=json.dumps(
                    {
                        "type": "notification",
                        "payload": payload,
                    }
                )
            )

    @database_sync_to_async
    def _mark_read(self, notification_id: str):
        from apps.notifications.transport import mark_notification_read

        if mark_notification_read(self.user_id, notification_id):
            logger.debug("WS ack: notification %s marked read", notification_id)
