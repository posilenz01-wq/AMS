"""
Value objects shared by every apps.core.mqtt_security broker implementation.

Keeping these broker-agnostic (plain enums/dataclasses, no Mosquitto- or
EMQX-specific vocabulary) is what lets MQTTSecurityBroker's public API stay
identical across implementations - each concrete broker translates ACLType to
its own wire format internally (see e.g. mosquitto.py's _ACL_TYPE_MAP).
"""

from dataclasses import dataclass
from enum import Enum


class ACLType(Enum):
    """
    The six permission axes a dynsec-style broker needs to express control
    over, independent of any one broker's own naming. Mirrors the Mosquitto
    dynamic-security plugin's ACL types 1:1 (the most granular vocabulary of
    the brokers this abstraction currently targets); EMQX's coarser
    publish/subscribe rules would collapse onto a subset of these.
    """

    PUBLISH_SEND = "publish_send"  # client -> broker (publishing a message)
    PUBLISH_RECEIVE = "publish_receive"  # broker -> client (delivery to a subscriber)
    SUBSCRIBE_LITERAL = "subscribe_literal"  # SUBSCRIBE using an exact, non-wildcard filter
    SUBSCRIBE_PATTERN = "subscribe_pattern"  # SUBSCRIBE using a filter containing +/# wildcards
    UNSUBSCRIBE_LITERAL = "unsubscribe_literal"
    UNSUBSCRIBE_PATTERN = "unsubscribe_pattern"


@dataclass(frozen=True)
class ACLRule:
    """
    One allow/deny rule for a role. `priority` resolves precedence when more
    than one rule could match the same topic (higher wins) - 1 is fine for
    now, since every role this package provisions only ever carries one or
    two rules; it only starts to matter once a client accumulates several
    roles with overlapping topics.
    """

    acl_type: ACLType
    topic: str
    allow: bool = True
    priority: int = 1


@dataclass(frozen=True)
class ReaderCredential:
    """
    Everything MQTTSecurityBroker.provision_reader() creates for one physical
    reader. Returned to the caller (today, apps.rfid.services.
    reader_mqtt_credential_service.ReaderMqttCredentialService) to hand off
    to the device or persist - never persisted by this package itself,
    mirroring mosquitto/scripts/provision-reader.sh's existing behavior.

    No reader_id field: identity here is keyed by (tenant_id, device_id) only
    (see MQTTSecurityBroker.reader_role_name()); username/client_id are
    randomly generated and carry neither tenant_id nor a reader's database id
    (see generate_reader_username()) - a caller that needs to associate this
    back with a specific Reader row already has that on hand.
    """

    tenant_id: str
    device_id: str
    username: str
    password: str
    client_id: str
    role_name: str
    publish_topic: str
    reply_topic: str


@dataclass(frozen=True)
class ConsumerCredential:
    """
    Everything MQTTSecurityBroker.provision_consumer() or
    provision_broad_read_consumer() creates for one cross-tenant subscriber
    service (e.g. rfid-middleware, or any future service that needs to read
    across every tenant's topics - or every non-system topic - rather than
    one reader's own). Same shape either way; role_name only equals username
    for the broad_read variant - see that method's docstring.
    """

    name: str
    username: str
    password: str
    role_name: str
    topic_pattern: str
