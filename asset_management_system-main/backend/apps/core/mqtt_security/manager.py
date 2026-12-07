"""
Factory/registry for MQTTSecurityBroker implementations - mirrors
apps.core.storage.manager.StorageManager and
apps.core.email_backends.manager.MailManager: a plain string-key -> class
registry, with config resolution left to the caller.

Concrete broker modules are imported lazily inside _get_broker_class() rather
than at module load time, for the same reason StorageManager.BACKENDS does:
so selecting "mosquitto" never has to import emqx.py (or whatever heavier
SDK a future broker needs) into a process that only ever talks to Mosquitto.
"""

from typing import Any, Dict, Type

from .base import MQTTSecurityBroker

#: Broker types this registry knows how to construct. "emqx" is listed even
#: though it's a structural stub (see emqx.py) - selecting it and calling any
#: method beyond validate_config() raises NotImplementedError immediately,
#: which is the correct behavior for "not built yet", not a reason to hide it.
BROKER_TYPES = ("mosquitto", "emqx")


def _get_broker_class(broker_type: str) -> Type[MQTTSecurityBroker]:
    if broker_type == "mosquitto":
        from .mosquitto import MosquittoDynSecBroker

        return MosquittoDynSecBroker
    if broker_type == "emqx":
        from .emqx import EMQXSecurityBroker

        return EMQXSecurityBroker
    raise ValueError(f"Unknown MQTT broker type {broker_type!r}; expected one of {BROKER_TYPES}")


def get_broker(broker_type: str, config: Dict[str, Any]) -> MQTTSecurityBroker:
    """
    Instantiate a broker security client.

    This system runs a single shared broker today (docker-compose.admin.yml's
    standalone Mosquitto instance) - there's no call site wiring Django
    settings or per-tenant config into this yet. Per-tenant broker selection
    (ClientOrganization -> its own broker + config, the way StorageManager
    resolves storage per tenant via ConnectionConfiguration) is a real
    extension point for "multiple authenticated/authorized brokers", but
    isn't built here since there's no BrokerConfiguration model yet to
    resolve from - add one and a get_broker_for_tenant() alongside it when
    that becomes an actual requirement, rather than speculatively now.

    Args:
        broker_type: One of BROKER_TYPES.
        config: Passed straight through to the broker class's constructor.

    Returns:
        An unconnected broker instance - use as a context manager
        (`with get_broker(...) as broker:`) or call connect()/disconnect()
        directly.
    """
    broker_class = _get_broker_class(broker_type)
    return broker_class(config)
