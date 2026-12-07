# apps.core.mqtt_security

Broker-agnostic MQTT security administration: provisioning per-reader
credentials, roles, and ACLs, and per-tenant groups. One abstract interface
(`MQTTSecurityBroker`), multiple broker backends behind it.

## Why this exists

Every reader's scan traffic is tenant- and device-scoped
(`ams/t/{tenant_id}/r/{device_id}`, see `apps.rfid.models.Reader.mqtt_config`),
and the broker needs to enforce that scoping - a reader credential must only
ever be able to publish as itself, never as another tenant's or another
device's reader. That enforcement logic (who gets which credential, which
role, which ACL) shouldn't be reimplemented per broker vendor, and shouldn't
assume Mosquitto forever - hence one interface with swappable implementations.

## Domain model

```mermaid
graph LR
    subgraph AMS domain
        T[ClientOrganization<br/>tenant]
        R[Reader]
        C[Consumer service<br/>e.g. rfid-middleware]
    end

    subgraph Broker objects
        G[Group]
        RC[Client credential]
        RR[Dedicated Role]
        CC[Client credential]
        CR[Wildcard Role]
    end

    T -->|ensure_tenant_group| G
    R -->|provision_reader| RC
    R -->|provision_reader| RR
    RC -->|member of| G
    RC -->|assigned| RR
    RR -->|publishClientSend| PT["ams/t/{tenant}/r/{device}"]
    RR -->|subscribeLiteral| RY["ams/t/{tenant}/r/{device}/ry"]

    C -->|provision_consumer| CC
    C -->|provision_consumer| CR
    CC -->|assigned| CR
    CR -->|subscribePattern + publishClientReceive| WT["ams/t/+/r/+"]
```

| AMS concept | Broker object | Created by |
|---|---|---|
| `ClientOrganization` (tenant) | Group | `ensure_tenant_group()` |
| `Reader` | Client (credential) + its own dedicated Role | `provision_reader()` |
| Cross-tenant consumer, topic-scoped (e.g. a future service reading only reader scans) | Client (credential) + a wildcard-scoped Role | `provision_consumer()` |
| Cross-tenant consumer, broad read-only (e.g. `rfid-middleware`) | Client (credential) + a Role named the same as the client | `provision_broad_read_consumer()` |

## One consumer identity, many simultaneous connections

A reader is one physical device - one client_id is correct. A consumer service
like `rfid-middleware` is different: it may run several replicas, each its
own MQTT connection, all legitimately using the *same* broker identity. Mosquitto
dynsec enforces a client's stored `clientid` strictly - a connection is
rejected unless its own MQTT client identifier matches exactly (verified
against the plugin's actual auth callback in `auth.c`:
`if(client->clientid){ ... if(strcmp(...)) return MOSQ_ERR_AUTH; }`). So
`provision_reader()` and `provision_consumer()` both set one (correct for a
single device, or a single topic-scoped subscriber), while
`provision_broad_read_consumer()` deliberately leaves it unset, which skips
that check entirely and lets any number of connections authenticate under
one shared username/password - each with its own client_id
(`rfid-middleware`'s `MQTTSubscriber` already generates one per process via
`uuid.uuid4()` when none is given).

`provision_broad_read_consumer()` also grants `"#"` rather than a narrow
topic_pattern - read-only across every topic except broker system topics,
since `$`-prefixed topics (including `$SYS/#`) are excluded from a bare `#`
subscription by MQTT's own spec (independent of any ACL plugin), and sets
`role_name` equal to `username` (unlike `provision_consumer()`'s
`consumer_role_name()`), so the identity is trivially recognizable in dynsec
state without cross-referencing a second name. Use `revoke_broad_read_consumer()`
to remove one - `revoke_consumer()` computes the wrong role name for it.

`apps.rfid.management.commands.rotate_mqtt_consumer_password` (any consumer,
`name` is a CLI arg) and `generate_creds_mqtt_consumer` (hardcoded to
`name="rfid-middleware"`, no arg accepted - a typo-proof entry point for that
one consumer specifically) both generate/rotate a consumer's password via
this same `provision_broad_read_consumer()` call - safe to run repeatedly,
since role/ACLs are only (re-)created if missing.

## Why one role per reader, not one shared role

A broker's identity-substitution syntax (Mosquitto dynsec's `%c`/`%u`) can
only swap a client's *own* identity into a *single* topic level. A reader's
topic has **two** independent dynamic segments - `{tenant_id}` and
`{device_id}` - and no single client identity encodes both positionally
(`ams/t/%u/r/%c` would require the client's *username* to literally equal its
tenant_id, which collides the moment two readers share a tenant). So instead,
`provision_reader()` creates one role per reader with both values baked in as
literal strings. This is why `mosquitto/scripts/provision-reader.sh` was
changed to take `<reader-id> <tenant-uuid> <device-id>` instead of just a
reader id - see that script's own header comment for the same reasoning
applied to the (now legacy) shell-script provisioning path this package is
meant to eventually replace.

## Naming: what's deterministic, what's random

Two different schemes, deliberately:

- **Roles, groups, topics are deterministic**, derived through the naming
  helpers on `MQTTSecurityBroker` (`tenant_group_name`, `reader_role_name`,
  `reader_topic`, ...) - never constructed ad hoc by a caller or a concrete
  broker. `reader_role_name(tenant_id, device_id)` is namespaced by
  `tenant_id` even though `Reader.device_id` is already globally unique at
  the Django level (`apps.rfid.models`) - this layer doesn't assume that
  constraint holds forever, so a reader in tenant A can never collide with a
  reader in tenant B regardless of what the database enforces. This is what
  actually enforces topic-level access control - a role's ACLs reference the
  literal tenant+device topic strings.
- **A reader's username/client_id are randomly generated**
  (`generate_reader_username()`/`generate_reader_client_id()`), carry no
  tenant_id, and are NOT recomputable - there's no naming function that
  derives them, only a generator that mints a new one each call. They're
  pure opaque credential identities; the security boundary lives entirely in
  the role they get assigned to, not in the credential's own name. Because
  they're not recomputable, `revoke_reader()` takes the exact username to
  revoke as an explicit argument rather than deriving it - the caller
  (`ReaderMqttCredentialService`) is responsible for persisting whatever
  `provision_reader()` returns (see `apps/rfid/models.py`'s
  `Reader.config["mqtt"]`) so it has that username on hand later.

One consequence of the role being keyed by device_id rather than a reader's
own id: if a Reader row's device_id is edited after it's been provisioned,
the *old* device_id's role is orphaned on the broker unless something
explicitly revokes it first - see `provision_reader()`'s docstring.

## ACL types

`types.ACLType` is Mosquitto dynsec's own vocabulary, since it's the most
granular of the brokers targeted so far - other brokers collapse onto a
subset of it:

| `ACLType` | Meaning |
|---|---|
| `PUBLISH_SEND` | Client -> broker: allowed to publish to this topic |
| `PUBLISH_RECEIVE` | Broker -> client: allowed to receive a message matching this topic |
| `SUBSCRIBE_LITERAL` | Allowed to SUBSCRIBE using this exact (non-wildcard) filter |
| `SUBSCRIBE_PATTERN` | Allowed to SUBSCRIBE using a filter containing `+`/`#` |
| `UNSUBSCRIBE_LITERAL` / `UNSUBSCRIBE_PATTERN` | Same, for UNSUBSCRIBE |

## Implementations

| Broker | File | Status |
|---|---|---|
| Mosquitto (Dynamic Security plugin) | `mosquitto.py` | Working - talks directly to the plugin's MQTT control-topic API |
| EMQX | `emqx.py` | Structural stub - correct interface, `NotImplementedError` bodies (see its module docstring for why, and the intended HTTP API mapping) |

### Mosquitto: response-format caveat

Mosquitto's docs describe the raw `$CONTROL/dynamic-security/v1` topic as not
meant for direct use - only `mosquitto_ctrl` is documented end-to-end. The
*request* envelope is documented in the plugin's README; the *response*
envelope and any request/response correlation are not, with the same rigor.
`MosquittoDynSecBroker` compensates by treating every command's response as
provisional and following up with a read-back (`getClient`/`getRole`/
`getGroup`) before reporting success - see its module docstring for the full
reasoning. If you're ever debugging a `BrokerVerificationError`, that's this
safety net catching a real mismatch, not a bug to silence.

## Adding a new broker

1. Subclass `MQTTSecurityBroker`.
2. Implement `validate_config()`, `connect()`, `disconnect()`.
3. Implement every other `@abstractmethod` (see `base.py`) against that
   broker's own transport.
4. Register it in `manager.BROKER_TYPES` / `_get_broker_class()`.

Do **not** override `ensure_tenant_group()`, `provision_reader()`,
`provision_consumer()`, `provision_broad_read_consumer()`, `revoke_reader()`,
`revoke_consumer()`, or `revoke_broad_read_consumer()` - they're Template
Methods built entirely out of the primitives above and the naming helpers,
so every broker gets identical provisioning *behavior* for free. Only
override one if a broker genuinely can't express the operation as a
sequence of those primitives.

## What this package does not do (yet)

- **Not wired into `Reader` create/delete.** `apps.rfid.services.
  reader_mqtt_credential_service.ReaderMqttCredentialService` calls
  `provision_reader()`/`revoke_reader()` from an explicit "Revoke & Generate"
  API action (`ReaderViewSet.mqtt_credentials`), not automatically when a
  `Reader` row itself is created or deleted - a reader has no MQTT credential
  until someone (or something) actually asks for one.
- **No per-tenant broker resolution.** `manager.get_broker()` takes an
  explicit `config` dict; there's no `BrokerConfiguration` model resolving a
  broker + credentials per `ClientOrganization` the way
  `apps.core.storage.manager.StorageManager` resolves storage per tenant.
  Add that model and a `get_broker_for_tenant()` when multiple live brokers
  is an actual requirement, not speculatively now.
- **Credentials are never persisted by this package.** `provision_reader()`,
  `provision_consumer()`, and `provision_broad_read_consumer()` all return
  the generated credential to the caller; what happens to it (shown to an
  operator, written to a secrets manager, handed to a device provisioning
  flow) is the caller's responsibility.
