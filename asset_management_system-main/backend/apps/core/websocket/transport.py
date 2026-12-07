"""
Generic channel-layer transport for apps.core.websocket.EventConsumer —
group naming, the raw group_send primitive, and device-connection revocation.

Nothing here knows about Notification (or any other domain model): a group
is identified purely by tenant/user/device id, and group_send just relays an
arbitrary payload under a caller-supplied message type. Domain-specific
delivery (building a notification-shaped payload, tagging it with the
"notification.message" type) lives in apps.notifications.transport, which
calls back into these primitives rather than duplicating them.
"""

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer as _get_channel_layer

logger = logging.getLogger(__name__)

_DEVICE_REVOKED_MESSAGE_TYPE = "device.revoked"

TENANT_GROUP_PREFIX = "ten_"
USER_ONLY_GROUP_PREFIX = "u_"
DEVICE_GROUP_PREFIX = "device_"


def build_tenant_user_group(tenant_id: str, user_id: str) -> str:
    """Targets one specific user within one specific tenant."""
    return f"{TENANT_GROUP_PREFIX}{tenant_id}_u_{user_id}"


def build_tenant_group(tenant_id: str) -> str:
    """Targets every connection in a tenant."""
    return f"{TENANT_GROUP_PREFIX}{tenant_id}"


def build_user_only_group(user_id: str) -> str:
    """Fallback for a connection whose tenant couldn't be resolved."""
    return f"{USER_ONLY_GROUP_PREFIX}{user_id}"


def build_device_group(device_id: str) -> str:
    """
    Joined only by an app_token-authenticated connection for this specific
    device (see apps.core.websocket.consumers::connect). Lets de-registering
    one device force-close just that device's live connection, without
    touching any other connection the same user has open (another device, or
    a web tab).
    """
    return f"{DEVICE_GROUP_PREFIX}{device_id}"


def get_channel_layer():
    layer = _get_channel_layer()
    if layer is None:
        logger.warning(
            "websocket transport: no active channel layer configured, WS delivery will be skipped"
        )
    return layer


def group_send(group: str, message_type: str, payload: dict) -> bool:
    """
    Send a payload to a channel-layer group under an explicit message type —
    the reusable routing primitive every real-time WS delivery goes through,
    regardless of domain. `message_type` is a Channels dispatch key: dots are
    converted to underscores to find the matching consumer method (e.g.
    "notification.message" -> EventConsumer.notification_message).
    """
    layer = get_channel_layer()
    if layer is None:
        return False

    try:
        async_to_sync(layer.group_send)(
            group,
            {"type": message_type, "payload": payload},
        )
        return True
    except Exception as exc:
        logger.error("websocket transport: group_send failed for %s: %s", group, exc, exc_info=True)
        return False


def send_device_revocation(device_id: str) -> bool:
    """
    Force-close whatever live connection is currently in this device's group
    (see apps.core.websocket.consumers::device_revoked). A no-op, not an
    error, if the device has no live connection right now — de-registering
    an offline device is the normal case, not a failure.
    """
    layer = get_channel_layer()
    if layer is None:
        return False

    try:
        async_to_sync(layer.group_send)(
            build_device_group(device_id),
            {"type": _DEVICE_REVOKED_MESSAGE_TYPE},
        )
        return True
    except Exception as exc:
        logger.error("websocket transport: device revocation send failed for %s: %s", device_id, exc, exc_info=True)
        return False
