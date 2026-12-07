"""
WebSocket / channel-layer configuration factory.

Reads a single env var:
    WS_TRANSPORT=redis   (default) — use Redis channel layer (cloud / scaled on-prem)
    WS_TRANSPORT=memory             — use InMemoryChannelLayer (single-process on-prem / CI)

All Redis knobs (host, port, TLS, password) are controlled by REDIS_URL /
individual Redis env vars that are already used for Celery and caching, so no
new env vars are introduced for the connection itself.

The result is assigned to CHANNEL_LAYERS in base.py:
    from settings.channels import CHANNEL_LAYERS
"""

import os

_transport = os.environ.get("WS_TRANSPORT", "redis").lower()

if _transport == "memory":
    # Single-process mode — no external broker required.
    # Suitable for on-premise single-node deployments or local development
    # without Redis.  Group delivery only works within one process.
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer",
        }
    }
else:
    # Redis-backed channel layer — works for both cloud (multi-replica) and
    # on-premise multi-node deployments. Uses the same Redis connection
    # environment variables already used by other services.
    _redis_url = os.environ.get("WS_REDIS_URL") or os.environ.get("REDIS_URL") or "redis://redis_ams_instance:6379/2"

    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {
                "hosts": [_redis_url],
                # Capacity / expiry tuning — sensible defaults, override via env
                "capacity": int(os.environ.get("WS_CHANNEL_CAPACITY", "1000")),
                "expiry": int(os.environ.get("WS_CHANNEL_EXPIRY", "60")),
            },
        }
    }
