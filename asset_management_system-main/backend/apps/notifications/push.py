"""
WebSocket push helpers.

These are the ONLY functions the rest of the application should call to
deliver a real-time frame to a connected client.  All channel-layer
and delivery details are encapsulated here so notification generation
remains environment-agnostic.
"""

import logging

from apps.notifications.transport import (
    push_to_tenant_group,
    push_to_tenant_user_group,
    push_to_user_only_group,
)

logger = logging.getLogger(__name__)


def push_to_tenant_user(tenant_id, user_id, payload: dict) -> bool:
    """
    Push a notification payload to every WebSocket connection belonging to a
    single user within a single tenant.

    Returns True if delivery was attempted successfully, False otherwise.
    The caller must never let a push failure break the business operation —
    persistence (Notification model) is the source of truth, WebSocket
    delivery is best-effort.
    """
    return push_to_tenant_user_group(str(tenant_id), str(user_id), payload)


def push_to_tenant(tenant_id, payload: dict) -> bool:
    """
    Broadcast a notification payload to every connection in a tenant.
    Use sparingly — prefer push_to_tenant_user for targeted delivery.
    """
    return push_to_tenant_group(str(tenant_id), payload)


def push_to_user_only(user_id, payload: dict) -> bool:
    """
    Push to a single user without any tenant scoping — the fallback for a
    user whose company/tenant couldn't be resolved at connect time (see
    apps.core.middleware.ws_auth). Prefer push_to_tenant_user whenever a
    tenant id is available.
    """
    return push_to_user_only_group(str(user_id), payload)
