"""
Notification-domain transport helpers: payload construction/reshaping and
notification delivery, kept environment-agnostic. Generic channel-layer
mechanics (group naming, group_send, device revocation) live in
apps.core.websocket.transport — this module only adds what's specific to
notifications: the Notification-shaped payload, per-platform reshaping, and
the "notification.message" delivery wrappers business code calls.
"""

import logging

from apps.core.websocket.transport import (
    build_tenant_group,
    build_tenant_user_group,
    build_user_only_group,
    group_send,
)

logger = logging.getLogger(__name__)

_NOTIFICATION_MESSAGE_TYPE = "notification.message"


def build_notification_payload(notification, event: str = "new_notification") -> dict:
    """
    Convert a Notification instance into the one canonical WebSocket payload —
    every connection receives this same shape through the channel layer.
    Per-connection formatting (rich "in-app" vs lean "push-tray") happens at
    delivery time in the consumer via reshape_for_platform, not here: a single
    group_send can fan out to several connections for the same user (a browser
    tab and a phone at once) that each want a different shape, so the shape
    can't be decided once at build time.

    badge_count is always included (previously only for channel=push) so
    reshape_for_platform never needs its own DB read to add it.
    """
    from apps.notifications.models import Notification, NotificationStatus
    from apps.notifications.serializers import NotificationListSerializer

    payload = NotificationListSerializer(notification).data
    payload["event"] = event
    payload["channel"] = notification.channel
    payload["badge_count"] = Notification.objects.filter(
        user_id=notification.user_id,
        status=NotificationStatus.DELIVERED,
    ).count()
    return payload


def reshape_for_platform(payload: dict, platform: str | None) -> dict:
    """
    Reshape a canonical payload for one specific connection.

    platform=None (a plain token/access_token connection — a browser tab with
    no device registration) keeps the full in-app shape as-is. Any device
    platform (android/ios/web — an app_token connection, see
    apps.core.token_utils.create_app_token) gets the leaner, push-tray-oriented
    shape instead:
      - message -> body (push-tray terminology)
      - user, read, related_entity_type/id, metadata move under data{} (or are
        dropped, for `user`/`read` — a push frame doesn't carry read-state, and
        the recipient is implicit in the group it was delivered to)

    A device registration is a push-tray recipient regardless of its literal
    platform value — even DevicePlatform.WEB (e.g. a browser push
    subscription) gets this shape, not the in-app one, since it isn't the
    live in-app tab.

    Pure reshaping only, no DB access, so this is safe to call for an
    app_token-authenticated connection (see apps.core.middleware.ws_auth's
    _authenticate_device, which never touches the DB either).
    """
    if platform is None:
        return payload

    payload = dict(payload)
    payload["body"] = payload.pop("message")
    payload.pop("user", None)
    payload.pop("read", None)
    payload["data"] = {
        "related_entity_type": payload.pop("related_entity_type", None),
        "related_entity_id": payload.pop("related_entity_id", None),
        "metadata": payload.pop("metadata", None),
    }
    return payload


def push_to_tenant_user_group(tenant_id: str, user_id: str, payload: dict) -> bool:
    return group_send(build_tenant_user_group(tenant_id, user_id), _NOTIFICATION_MESSAGE_TYPE, payload)


def push_to_tenant_group(tenant_id: str, payload: dict) -> bool:
    return group_send(build_tenant_group(tenant_id), _NOTIFICATION_MESSAGE_TYPE, payload)


def push_to_user_only_group(user_id: str, payload: dict) -> bool:
    return group_send(build_user_only_group(user_id), _NOTIFICATION_MESSAGE_TYPE, payload)


def get_pending_notifications(user_id: str, limit: int = 50):
    """
    Unread (DELIVERED) in-app notifications for a user, oldest first, capped
    at `limit` — the flush sent to a client right after it connects (see
    apps.core.websocket.consumers::EventConsumer.connect). Takes a plain
    user_id rather than a user instance since an app_token/device connection's
    scope["user"] is a lightweight stand-in (see
    apps.core.middleware.ws_auth._authenticate_device), not a real User row.
    """
    from apps.notifications.models import Notification, NotificationStatus

    return (
        Notification.objects.filter(
            user_id=user_id,
            status=NotificationStatus.DELIVERED,
            channel="in_app",
        )
        .select_related("user")
        .order_by("created_date")[:limit]
    )


def mark_notification_read(user_id: str, notification_id: str) -> bool:
    """
    Mark one DELIVERED notification READ, scoped to its owning user — the
    handler for an inbound `notification_ack` frame (see
    apps.core.websocket.consumers::EventConsumer._mark_read). Returns False
    for a no-op (already read, wrong owner, unknown id, or still PENDING).
    """
    from django.utils import timezone

    from apps.notifications.models import Notification, NotificationStatus

    updated = Notification.objects.filter(
        id=notification_id,
        user_id=user_id,
        status=NotificationStatus.DELIVERED,
    ).update(status=NotificationStatus.READ, read_date=timezone.now())

    return bool(updated)
