"""
Abstract base class for MQTT broker security administration.

Domain model
------------
This package treats every supported broker's access-control model through
three concepts, mapped consistently onto this system's own tenant/reader
model regardless of which broker is actually enforcing them:

    Tenant (apps.multi_tenancy.models.ClientOrganization)  -> a broker Group
    Reader (apps.rfid.models.Reader)                       -> a broker Client
                                                               (credential)
                                                               with its own
                                                               dedicated Role,
                                                               scoped to
                                                               exactly that
                                                               reader's topic
    Consumer (a cross-tenant subscriber service, e.g.
              rfid-middleware/)                             -> a broker Client
                                                               with a Role
                                                               scoped to a
                                                               wildcard topic
                                                               pattern across
                                                               every tenant

See README.md in this package for the full relationship diagram and the
reasoning behind "one role per reader" instead of one shared role.

Adding a new broker
--------------------
Subclass MQTTSecurityBroker, implement every @abstractmethod (the low-level
primitives: create/delete a client, role, group; attach/detach a role; add/
remove an ACL on a role) plus connect()/disconnect(); the Template Methods
below (ensure_tenant_group, provision_reader, provision_consumer, ...) come
for free - they're broker-agnostic orchestration built entirely out of those
primitives plus the naming helpers on this class. Do not override the
Template Methods unless a broker genuinely can't express the same operation
as a sequence of the primitives (see emqx.py for why none of its primitives
are implemented yet).
"""

import secrets
import string
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from .values import ACLRule, ACLType, ConsumerCredential, ReaderCredential

_RANDOM_ALPHABET = string.ascii_lowercase + string.digits


def _random_suffix(length: int) -> str:
    """Lowercase-alphanumeric random string - MQTT-safe, used by generate_reader_username()/generate_reader_client_id()."""
    return "".join(secrets.choice(_RANDOM_ALPHABET) for _ in range(length))


class MQTTSecurityBroker(ABC):
    """
    Abstract base class for all MQTT broker security backends.
    All broker security implementations must inherit from this.
    """

    #: Topic namespace every reader publishes scans under - see
    #: apps.rfid.models.Reader.mqtt_config, which this must stay in sync with.
    TOPIC_PREFIX = "ams/t"

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the broker security client with configuration.

        Args:
            config: Broker-specific configuration (host, admin credentials,
                    API base URL, etc. - whatever that broker's connect()
                    needs). Never mutated by this class.
        """
        self.initial_config = config
        self.validate_config()

    @abstractmethod
    def validate_config(self) -> None:
        """Validate required configuration parameters."""

    @abstractmethod
    def connect(self) -> None:
        """Establish whatever connection/session the broker's admin API needs."""

    @abstractmethod
    def disconnect(self) -> None:
        """Release the admin connection/session."""

    def __enter__(self) -> "MQTTSecurityBroker":
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.disconnect()

    # ------------------------------------------------------------------
    # Naming - deterministic, tenant/device-scoped names for the broker
    # objects that actually carry authorization (groups, roles, topics).
    # Every broker implementation and every caller goes through these,
    # which is what guarantees a reader in one tenant can never collide
    # with a reader in another: every name below is namespaced by
    # tenant_id even though Reader.device_id already carries a global
    # uniqueness constraint at the Django level (apps.rfid.models) - this
    # layer doesn't rely on that constraint holding forever.
    #
    # Reader username/client_id are NOT here - see generate_reader_username()/
    # generate_reader_client_id() further below. They're randomly generated,
    # not deterministically named, and deliberately carry no tenant/device
    # information: authorization is enforced entirely by the role a client
    # is assigned to (whose ACLs DO encode tenant_id/device_id via the topic
    # strings below), not by the credential's own name.
    # ------------------------------------------------------------------

    def tenant_group_name(self, tenant_id: str) -> str:
        """Broker group name for a tenant (ClientOrganization.id)."""
        return f"tenant:{tenant_id}"

    def reader_role_name(self, tenant_id: str, device_id: str) -> str:
        """
        Dedicated role name for one reader, namespaced by its tenant. This is
        what actually carries a reader's topic-level authorization (its
        ACLs) - deterministic and recomputable, unlike the reader's
        username/client_id (see generate_reader_username() below).
        """
        return f"rfid-rr:{tenant_id}:{device_id}"

    def reader_topic(self, tenant_id: str, device_id: str) -> str:
        """
        The topic a reader publishes scans to. Must match
        apps.rfid.models.Reader.mqtt_config's publish_topic exactly.
        """
        return f"{self.TOPIC_PREFIX}/{tenant_id}/r/{device_id}"

    def reader_reply_topic(self, tenant_id: str, device_id: str) -> str:
        """
        The topic a reader is told to subscribe to for reader-directed
        messages. Reserved for future use - nothing publishes to it today
        (see apps.rfid.serializers.validate_device_id's docstring) - but
        it's already advertised to devices via Reader.mqtt_config, so it's
        granted alongside the publish topic rather than left ungranted.
        """
        return f"{self.reader_topic(tenant_id, device_id)}/ry"

    def generate_reader_username(self, device_id: str) -> str:
        """
        Fresh, random reader username: "{device_id}_{3 random chars}".

        NOT deterministic/recomputable, unlike reader_role_name() above -
        there is no way to derive this again later. The caller (see
        apps.rfid.services.reader_mqtt_credential_service) MUST persist
        whatever this returns if it will ever need to revoke this exact
        credential (revoke_reader() takes the username explicitly for
        exactly this reason). Carries no tenant_id: authorization comes
        entirely from the role this gets assigned to
        (reader_role_name()), not from the username string itself.
        device_id is validated to at most 16 characters
        (apps.rfid.serializers.validate_device_id), so this is at most
        16 + 1 + 3 = 20 characters - comfortably under the ~64-character
        hard limit some reader firmware imposes on MQTT username/client_id.
        """
        return f"{device_id}_{_random_suffix(3)}"

    def generate_reader_client_id(self, device_id: str) -> str:
        """
        Fresh, random reader client_id: "{device_id}_{5 random chars}".

        Same non-determinism and persistence requirement as
        generate_reader_username() - kept as a distinct value (not equal to
        the username) by design. At most 16 + 1 + 5 = 22 characters.
        """
        return f"{device_id}_{_random_suffix(5)}"

    def consumer_role_name(self, name: str) -> str:
        """Role name for a cross-tenant subscriber service."""
        return f"{name}-consumer-role"

    def consumer_username(self, name: str) -> str:
        """Broker client/username for a cross-tenant subscriber service."""
        return f"{name}-svc"

    def consumer_topic_pattern(self) -> str:
        """The wildcard filter covering every reader's scan topic, across every tenant."""
        return f"{self.TOPIC_PREFIX}/+/r/+"

    # ------------------------------------------------------------------
    # Abstract primitives - one per broker capability. Concrete brokers
    # implement these against their own transport (MQTT control topics,
    # HTTP API, ...); everything else on this class is built out of them.
    # ------------------------------------------------------------------

    @abstractmethod
    def client_exists(self, username: str) -> bool:
        """Whether a client/credential with this username already exists."""

    @abstractmethod
    def create_client(self, username: str, password: str, client_id: Optional[str] = None) -> None:
        """
        Create a new client/credential. Must be idempotent: calling this for
        a username that already exists must not raise (implementations
        should treat that as success, not silently no-op vs. actually
        creating - see MosquittoDynSecBroker.create_client for the pattern).

        client_id, when given, should be enforced strictly by the broker -
        only a connection presenting that exact MQTT client identifier may
        authenticate as this username (this is Mosquitto dynsec's actual
        behavior; implement any new broker to match). Passing None must
        leave this username usable from any client_id - see
        provision_reader() (pins one client_id per reader) vs.
        provision_broad_read_consumer() (deliberately leaves it unset, to
        allow more than one simultaneous connection under one shared
        identity - e.g. multiple rfid-middleware replicas) for why this
        distinction matters to callers.
        """

    @abstractmethod
    def set_client_password(self, username: str, password: str) -> None:
        """Rotate an existing client's password."""

    @abstractmethod
    def delete_client(self, username: str) -> None:
        """Delete a client/credential. Must be idempotent: deleting a client that doesn't exist must not raise."""

    @abstractmethod
    def role_exists(self, role_name: str) -> bool:
        """Whether a role with this name already exists."""

    @abstractmethod
    def create_role(self, role_name: str) -> None:
        """Create a new, empty role. Must be idempotent."""

    @abstractmethod
    def delete_role(self, role_name: str) -> None:
        """Delete a role. Must be idempotent."""

    @abstractmethod
    def add_role_acl(self, role_name: str, acl: ACLRule) -> None:
        """Grant one ACL rule to a role."""

    @abstractmethod
    def remove_role_acl(self, role_name: str, acl: ACLRule) -> None:
        """Revoke one ACL rule from a role."""

    @abstractmethod
    def assign_role_to_client(self, username: str, role_name: str, priority: int = 1) -> None:
        """Attach a role directly to one client."""

    @abstractmethod
    def remove_role_from_client(self, username: str, role_name: str) -> None:
        """Detach a role from one client."""

    @abstractmethod
    def group_exists(self, group_name: str) -> bool:
        """Whether a group with this name already exists."""

    @abstractmethod
    def create_group(self, group_name: str) -> None:
        """Create a new, empty group. Must be idempotent."""

    @abstractmethod
    def delete_group(self, group_name: str) -> None:
        """Delete a group. Must be idempotent."""

    @abstractmethod
    def add_client_to_group(self, username: str, group_name: str, priority: int = 1) -> None:
        """Add a client to a group (bookkeeping - see ensure_tenant_group)."""

    @abstractmethod
    def remove_client_from_group(self, username: str, group_name: str) -> None:
        """Remove a client from a group."""

    @abstractmethod
    def add_role_to_group(self, group_name: str, role_name: str, priority: int = 1) -> None:
        """
        Attach a role directly to a group - every client that's a member of
        the group inherits it (distinct from add_client_to_group(), which
        adds a *client* to a group; this adds a *role*). Must be idempotent:
        calling this when the role is already attached must not raise.
        """

    @abstractmethod
    def remove_role_from_group(self, group_name: str, role_name: str) -> None:
        """Detach a role from a group. Must be idempotent: removing a role that isn't attached must not raise."""

    # ------------------------------------------------------------------
    # Template methods - broker-agnostic orchestration built entirely out of
    # the primitives and naming helpers above. This is the actual "utils for
    # creating user creds, defining roles, ACL etc." surface callers use.
    # ------------------------------------------------------------------

    def ensure_tenant_group(self, tenant_id: str) -> str:
        """
        Create the tenant's group if it doesn't already exist. Idempotent.

        Returns:
            The group's broker name.
        """
        group_name = self.tenant_group_name(tenant_id)
        if not self.group_exists(group_name):
            self.create_group(group_name)
        return group_name

    def provision_reader(
        self,
        tenant_id: str,
        device_id: str,
        password: str,
    ) -> ReaderCredential:
        """
        Provision one reader: its own dedicated role (scoped to exactly its
        scan topic and reply topic) and a fresh client credential, plus
        membership in its tenant's group.

        One role per reader rather than one shared role across all readers:
        a broker's %c/%u-style substitution can only swap in a SINGLE
        identity value per topic level, and a reader's topic
        (ams/t/{tenant}/r/{device}) needs two independent dynamic values
        (tenant AND device) that no single client identity encodes
        positionally - see README.md for the full reasoning. Baking both
        literal values into a role created just for this reader is what
        makes a compromised reader credential only ever able to publish as
        itself.

        The role is idempotent (only created/ACL'd once, recomputable from
        tenant_id/device_id via reader_role_name()) - but the client's
        username/client_id are freshly, randomly generated on EVERY call
        (see generate_reader_username()/generate_reader_client_id()), so
        calling this again does NOT rotate an existing client's password in
        place; it creates an entirely new client under a new username,
        leaving any previous one untouched on the broker. Callers that want
        exactly one active credential per reader (not an accumulating pile)
        must revoke_reader() the previous credential themselves first - see
        apps.rfid.services.reader_mqtt_credential_service.
        ReaderMqttCredentialService.generate_credentials() for that pattern.

        Args:
            tenant_id: The reader's tenant (ClientOrganization.id).
            device_id: The reader's short device id (Reader.device_id).
            password: Password for the client credential. Callers own
                      generating this (e.g. secrets.token_hex) - this method
                      never invents or logs one.

        Returns:
            The provisioned credential and topics, for the caller to hand
            off to the device or a secrets manager. Never persisted here.
        """
        self.ensure_tenant_group(tenant_id)

        role_name = self.reader_role_name(tenant_id, device_id)
        publish_topic = self.reader_topic(tenant_id, device_id)
        reply_topic = self.reader_reply_topic(tenant_id, device_id)

        if not self.role_exists(role_name):
            self.create_role(role_name)
            self.add_role_acl(role_name, ACLRule(ACLType.PUBLISH_SEND, publish_topic, allow=True))
            self.add_role_acl(role_name, ACLRule(ACLType.SUBSCRIBE_LITERAL, reply_topic, allow=True))

        username = self.generate_reader_username(device_id)
        client_id = self.generate_reader_client_id(device_id)
        self.create_client(username, password, client_id=client_id)
        self.assign_role_to_client(username, role_name)
        self.add_client_to_group(username, self.tenant_group_name(tenant_id))

        return ReaderCredential(
            tenant_id=tenant_id,
            device_id=device_id,
            username=username,
            password=password,
            client_id=client_id,
            role_name=role_name,
            publish_topic=publish_topic,
            reply_topic=reply_topic,
        )

    def revoke_reader(self, tenant_id: str, device_id: str, username: str) -> None:
        """
        Remove a specific reader credential and the reader's role. Deleting
        only the client and leaving the role behind is the one mistake that
        matters here - it silently accumulates orphaned per-reader roles -
        so this always deletes both.

        Args:
            username: The exact username to revoke. There is no way to
                      recompute this - generate_reader_username() is random,
                      not derived (see its docstring) - so the caller must
                      have it on hand, e.g. read back from wherever it
                      persisted the last provision_reader() result. Do not
                      call this with an empty/unknown username "just in
                      case": there is nothing to safely no-op against - only
                      call it when a credential actually exists to revoke.
        """
        self.delete_client(username)
        self.delete_role(self.reader_role_name(tenant_id, device_id))

    def provision_consumer(
        self,
        name: str,
        password: str,
        topic_pattern: Optional[str] = None,
    ) -> ConsumerCredential:
        """
        Provision a cross-tenant subscriber service (e.g. rfid-middleware),
        granted read-only access (subscribe + receive) across every tenant's
        scan topics rather than one reader's own. Unlike readers, this is a
        single shared identity, not one per something - a wildcard role fits
        because there's only ever one legitimate holder of it.

        Args:
            name: Short identifier for the service, e.g. "rfid-middleware" -
                  becomes part of the client username and role name.
            password: Password for the client credential.
            topic_pattern: Wildcard topic filter to grant; defaults to every
                           tenant's scan topic (consumer_topic_pattern()).

        Returns:
            The provisioned credential, for the caller to hand off to the
            consuming service's own configuration (e.g. rfid-middleware/.env).
        """
        topic_pattern = topic_pattern or self.consumer_topic_pattern()
        role_name = self.consumer_role_name(name)
        username = self.consumer_username(name)

        if not self.role_exists(role_name):
            self.create_role(role_name)
            self.add_role_acl(role_name, ACLRule(ACLType.SUBSCRIBE_PATTERN, topic_pattern, allow=True))
            self.add_role_acl(role_name, ACLRule(ACLType.PUBLISH_RECEIVE, topic_pattern, allow=True))

        if not self.client_exists(username):
            self.create_client(username, password, client_id=username)
        else:
            self.set_client_password(username, password)

        self.assign_role_to_client(username, role_name)

        return ConsumerCredential(
            name=name,
            username=username,
            password=password,
            role_name=role_name,
            topic_pattern=topic_pattern,
        )

    def revoke_consumer(self, name: str) -> None:
        """Remove a consumer service's client and its dedicated role. Idempotent."""
        self.delete_client(self.consumer_username(name))
        self.delete_role(self.consumer_role_name(name))

    def provision_broad_read_consumer(
        self,
        name: str,
        password: str,
    ) -> ConsumerCredential:
        """
        Provision a cross-tenant subscriber service that needs read-only
        visibility across every topic except broker system topics - e.g.
        rfid-middleware, if its subscription ever needs to broaden beyond
        just ams/t/+/r/+ (see provision_consumer() for that narrower,
        topic_pattern-scoped case; this is a separate method rather than a
        variant of it, so the narrower default stays untouched).

        Grants "#" - the broker's own bare-wildcard semantics already
        exclude "$"-prefixed topics (including $SYS/#) from a subscription
        to "#" at the core pub/sub matching level, independent of any ACL
        plugin (MQTT v3.1.1/v5 spec, section 4.7.2) - so this genuinely
        cannot see system topics without a separate, explicit grant for
        them, with no extra deny rule needed here to enforce that.

        role_name is set equal to username here (both "{name}-svc"), unlike
        consumer_role_name()'s "{name}-consumer-role" used by
        provision_consumer() - by request, to keep this identity trivially
        recognizable in dynsec state (one name, not two to cross-reference).

        Read-only by ACL type (SUBSCRIBE_PATTERN + PUBLISH_RECEIVE only, no
        PUBLISH_SEND) - this identity can receive messages on any non-system
        topic, never publish to one.

        Does not set client_id, same reasoning as provision_reader() vs.
        provision_consumer() in create_client()'s docstring: Mosquitto
        dynsec enforces a stored clientid strictly, which would prevent more
        than one simultaneous connection (e.g. multiple replicas of the same
        service) from ever authenticating under this one identity.

        Args:
            name: Short identifier for the service, e.g. "rfid-middleware" -
                  becomes "{name}-svc" as both username and role_name.
            password: Password for the client credential. Also what to call
                      this again with to rotate an existing consumer's
                      password (see apps.rfid.management.commands.
                      rotate_mqtt_consumer_password) - safe to call
                      repeatedly, the role/ACLs are only (re-)created if
                      missing.

        Returns:
            The provisioned credential, for the caller to hand off to the
            consuming service's own configuration.
        """
        topic_pattern = "#"
        username = self.consumer_username(name)
        role_name = username

        if not self.role_exists(role_name):
            self.create_role(role_name)
            self.add_role_acl(role_name, ACLRule(ACLType.SUBSCRIBE_PATTERN, topic_pattern, allow=True))
            self.add_role_acl(role_name, ACLRule(ACLType.PUBLISH_RECEIVE, topic_pattern, allow=True))

        if not self.client_exists(username):
            self.create_client(username, password)
        else:
            self.set_client_password(username, password)

        self.assign_role_to_client(username, role_name)

        return ConsumerCredential(
            name=name,
            username=username,
            password=password,
            role_name=role_name,
            topic_pattern=topic_pattern,
        )

    def revoke_broad_read_consumer(self, name: str) -> None:
        """
        Remove a provision_broad_read_consumer() identity's client and role.
        Idempotent. Not the same as revoke_consumer(): that computes
        role_name via consumer_role_name() ("{name}-consumer-role"), which is
        the wrong name here (this identity's role_name is its username - see
        provision_broad_read_consumer()) and would silently fail to delete
        the actual role if used instead.
        """
        username = self.consumer_username(name)
        self.delete_client(username)
        self.delete_role(username)
