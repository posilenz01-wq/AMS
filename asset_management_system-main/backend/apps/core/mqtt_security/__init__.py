"""
apps.core.mqtt_security
========================

MQTT broker security administration: provisioning per-reader credentials,
roles, and ACLs, and per-tenant groups, across one or more supported broker
backends. See README.md (in this package) for the full domain-relationship
diagram; the short version:

    ClientOrganization (tenant)      -> broker Group
    Reader                           -> broker Client + its own dedicated Role
    a cross-tenant consumer service
    (e.g. rfid-middleware)           -> broker Client + a wildcard-scoped Role

MQTTSecurityBroker (base.py) is the abstract interface every broker
implements. MosquittoDynSecBroker (mosquitto.py) is the only working
implementation today, talking to Mosquitto's Dynamic Security plugin over its
native MQTT control-topic API. EMQXSecurityBroker (emqx.py) is a structural
stub for a future broker. get_broker() (manager.py) is the entry point for
callers that don't need to import a concrete class directly.

Nothing in this package is wired into Django signals or a management command
yet - Reader creation/deletion doesn't automatically provision/revoke broker
credentials today. That integration is a deliberate next step, not part of
this package.
"""

from .base import MQTTSecurityBroker
from .exceptions import (
    BrokerCommandError,
    BrokerConnectionError,
    BrokerTimeoutError,
    BrokerVerificationError,
    MQTTSecurityError,
)
from .manager import get_broker
from .values import ACLRule, ACLType, ConsumerCredential, ReaderCredential

__all__ = [
    "MQTTSecurityBroker",
    "MQTTSecurityError",
    "BrokerConnectionError",
    "BrokerTimeoutError",
    "BrokerCommandError",
    "BrokerVerificationError",
    "get_broker",
    "ACLType",
    "ACLRule",
    "ReaderCredential",
    "ConsumerCredential",
]
