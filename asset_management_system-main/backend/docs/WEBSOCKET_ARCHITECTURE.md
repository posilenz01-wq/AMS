# WebSocket Architecture & Integration Guide

Real-time delivery for the Asset Management System is built on **Django Channels** with a
**Redis-backed channel layer**. This document explains how the system is wired together,
how a business event turns into a frame on a socket, and how to connect a new client
(web or mobile) to it.

> Scope: this doc covers the two WebSocket subsystems that exist today —
> **in-app/push notifications** (`apps/notifications`) and **RFID reader scanning**
> (`apps/rfid`) — with primary focus on notifications, since that's the one intended for
> general client (including mobile) integration.
>
> For a flat request/response schema reference (endpoints, JSON shapes, status codes,
> enum values) without the design narrative, see
> [`NOTIFICATIONS_API_REFERENCE.md`](./NOTIFICATIONS_API_REFERENCE.md).

## Table of Contents

1. [Overview](#1-overview)
2. [Architecture](#2-architecture)
3. [Endpoints](#3-endpoints)
4. [Authentication](#4-authentication)
5. [Groups & Topics](#5-groups--topics)
6. [The Consumer](#6-the-consumer)
7. [Push / Delivery Pipeline](#7-push--delivery-pipeline)
8. [Sequence Flows](#8-sequence-flows)
9. [Frame & Close-Code Reference](#9-frame--close-code-reference)
10. [Web Integration (existing reference implementation)](#10-web-integration-existing-reference-implementation)
11. [Mobile Integration Guide](#11-mobile-integration-guide)
12. [Environment Variables](#12-environment-variables)
13. [Local Development & Manual Testing](#13-local-development--manual-testing)
14. [Known Limitations & Gotchas](#14-known-limitations--gotchas)

---

## 1. Overview

- Transport: WebSocket, served by [Django Channels](https://channels.readthedocs.io/) 4.x.
- Fan-out: a Redis-backed channel layer (`channels_redis`) so any process (web request,
  Celery worker, another WS pod) can push a frame to any connected client, on any pod.
- Auth: a credential passed as a **query-string parameter** (not a header — the browser
  `WebSocket` API cannot set custom headers on the handshake) — either a JWT or a
  self-contained device token; see [§4](#4-authentication).
- Delivery model: **the database is the source of truth**. A `Notification` row is
  always persisted first; the WebSocket push is a best-effort, real-time nudge on top of
  it. If no client is connected, the notification is simply picked up the next time the
  client connects (or via the existing REST polling endpoints).
- Two consumers exist:
  - `EventConsumer` — `ws/events/` — **the one endpoint for every client,
    web or mobile.** There is no separate mobile route: a connection's credential
    (plain JWT vs. a registered device's `app_token`) is what determines its platform
    and payload shape, not its URL — see [§4](#4-authentication) and
    [§6.3](#63-server--client-frames).
  - `RFIDReaderConsumer` — `ws/rfid/reader/<reader_id>/` — RFID hardware/reader
    integration, unrelated to the notification pipeline.

---

## 2. Architecture

### 2.1 Component diagram

```mermaid
flowchart LR
    subgraph Clients
        Web[Web app]
        Mobile[Mobile app]
        Reader[RFID Reader]
    end

    subgraph ASGI["ASGI app (asgi.py)"]
        PTR["ProtocolTypeRouter"]
        JWTMW["JWTWebSocketAuthMiddleware"]
        AuthStack["Channels AuthMiddlewareStack"]
        URLR["URLRouter"]
        NC["EventConsumer"]
        RC["RFIDReaderConsumer"]
    end

    subgraph Backend["Django business logic"]
        API["REST API views"]
        Signals["Django signals (post_save)"]
        Celery["Celery tasks"]
        Service["NotificationService"]
    end

    Redis[(Redis\nchannel layer)]
    DB[(PostgreSQL)]

    Web -- "wss://.../ws/events/?token=JWT" --> PTR
    Mobile -- "wss://.../ws/events/?access_token=JWT|app_token=..." --> PTR
    Reader -- "ws://.../ws/rfid/reader/<id>/" --> PTR

    PTR --> JWTMW --> AuthStack --> URLR
    URLR --> NC
    URLR --> RC

    NC <-- "group_add / group_send" --> Redis
    RC <-- "group_add / group_send" --> Redis

    API --> Service --> DB
    Service --> Signals
    Signals -- "push_to_tenant_user / push_to_tenant / push_to_user_only" --> Redis
    Celery --> Service
```

### 2.2 ASGI stack & middleware order

`backend/asset_management_system/asgi.py` builds one `ProtocolTypeRouter` for the whole
project:

```python
application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": JWTWebSocketAuthMiddleware(
        AuthMiddlewareStack(
            URLRouter(all_ws_urlpatterns)   # rfid + notifications + app_registration
        )
    ),
})
```

Key points:

- `JWTWebSocketAuthMiddleware` wraps **every** WS route — notifications (web and mobile
  alike), RFID, and app registration — so there is exactly one auth middleware in the
  whole app. It accepts `token`/`access_token` (JWT, two historical query-param names for
  the same credential) or `app_token` (a device credential — see
  [§4](#4-authentication)) and populates `scope["user"]` / `scope["company_id"]` /
  `scope["platform"]` once, before any consumer code runs.
- Channels' own `AuthMiddlewareStack` (session/cookie auth) is kept underneath for
  backward compatibility with the RFID reader flow, which historically didn't carry a
  JWT. It never overwrites what `JWTWebSocketAuthMiddleware` already resolved: Channels'
  `AuthMiddleware.populate_scope` only assigns `scope["user"]` when the key is absent,
  and by the time it runs, `JWTWebSocketAuthMiddleware` (the outer layer) has already set it.
- Route lists from each app are merged in one place:
  `all_ws_urlpatterns = rfid_ws_urlpatterns + event_ws_urlpatterns`. Device registration
  has no WS route at all — it's REST, see [§3](#3-endpoints).
- In **development**, `daphne` is added as the first entry in `INSTALLED_APPS`
  (`backend/settings/base.py`). This is what makes `manage.py runserver` ASGI/WebSocket
  aware — without it, `runserver` is a plain WSGI server and the `ws/events/`
  route 404s instead of upgrading the connection. `INSTALLED_APPS` is built with
  `dict.fromkeys(...)` rather than `set(...)` specifically to keep `daphne` first
  deterministically (a `set()` would shuffle app order per-process due to hash
  randomization, which can silently break the WS upgrade).

### 2.3 Deployment topology — split web/ws roles (production)

In production the same Docker image is deployed as **two separate
Deployments/Services**, controlled by the `SERVER_ROLE` env var
(`backend/docker/run.sh`):

| `SERVER_ROLE` | Server | Serves | Notes |
|---|---|---|---|
| `web` (default) | `gunicorn asset_management_system.wsgi:application` | HTTP/REST API | Owns migrations, `collectstatic`, and first-boot admin bootstrap |
| `ws` | `daphne asset_management_system.asgi:application` | `ws/events/`, `ws/rfid/reader/<id>/` | Stateless — never runs migrations/bootstrap |

The ingress/load balancer routes `/ws/*` to the `ws` deployment and everything else to
`web`. The two roles **never talk to each other directly** — they're only coupled
through Redis:

```mermaid
flowchart LR
    subgraph "web Deployment (gunicorn)"
        W1[pod 1]
        W2[pod 2]
    end
    subgraph "ws Deployment (daphne)"
        S1[pod 1]
        S2[pod 2]
    end
    Celery[Celery workers]

    W1 & W2 & Celery -- "group_send()" --> Redis[(Redis\nchannel layer, DB 2)]
    Redis -- "pub/sub fan-out" --> S1 & S2
    S1 & S2 -- "WS frame" --> Client1[Connected clients]
```

Because delivery is decoupled through Redis pub/sub, a notification created by a REST
request on a `web` pod (or a Celery task) reaches a client connected to *any* `ws` pod,
with no sticky-session requirement beyond the initial WS handshake itself.

`docker-compose.admin.yml` includes an opt-in `backend_ws` service (behind the
`prod-split-test` Compose profile) that exercises this exact `run.sh` code path locally
for testing the production topology — see [§13](#13-local-development--manual-testing).

### 2.4 Channel layer configuration

`backend/settings/channels.py` is a small factory, controlled by one env var:

| `WS_TRANSPORT` | Backend | Use case |
|---|---|---|
| `redis` (default) | `channels_redis.core.RedisChannelLayer` | Cloud / scaled on-prem — required whenever there is more than one process/pod |
| `memory` | `channels.layers.InMemoryChannelLayer` | Single-process local dev or CI only |

Redis connection reuses the same `WS_REDIS_URL` / `REDIS_URL` env vars already used for
Celery/cache (defaulting to `redis://redis_ams_instance:6379/2`, i.e. **logical DB 2**,
separate from the cache DB). Capacity and expiry are tunable via `WS_CHANNEL_CAPACITY`
and `WS_CHANNEL_EXPIRY`.

> ⚠️ `WS_TRANSPORT=memory` only works within a single OS process. In any multi-pod or
> multi-worker deployment it will silently break cross-pod delivery (a notification
> created on pod A will never reach a client connected to pod B). Production and any
> multi-replica environment must use `redis`.

`settings/production.py` also defines a `CHANNEL_LAYERS` block directly (same Redis
backend) — the `settings/channels.py` factory is the newer, env-driven mechanism, and
takes precedence since it's imported after in `settings/base.py`.

---

## 3. Endpoints

**WebSocket:**

| Path | Consumer | Auth | Purpose |
|---|---|---|---|
| `ws/events/` | `EventConsumer` | `token`/`access_token` (JWT) or `app_token` (device credential) | The one real-time socket for both web and mobile clients. Currently carries notification delivery + read receipts; purpose is carried by message `type`/`payload`, not the path, so new event types (see [§14](#14-known-limitations--gotchas) on RFID) don't need a new socket |
| `ws/rfid/reader/(?P<reader_id>\w+)/` | `RFIDReaderConsumer` | none (relies on `AuthMiddlewareStack`, historically network-trusted) | RFID reader hardware pushes tag scans; broadcasts to all subscribers of the global `asset_updates` group |

**REST:**

| Path | View | Auth | Purpose |
|---|---|---|---|
| `POST /api/v1/users/devices/` | `DeviceRegistrationView` | Standard REST auth (`IsAuthenticated`) | Register a device, mints an `app_token` — see [§4.6](#46-the-app_token-device-credential) |
| `DELETE /api/v1/users/devices/<device_id>/` | `DeviceRegistrationView` | Standard REST auth (`IsAuthenticated`) | De-register a device, revokes its `app_token` |

Device registration is deliberately **not** a socket: it's a single request/response
(`device_id` + `platform` → `app_token`), not something long-lived or server-push, so it's
plain REST. Sockets are reserved for what's genuinely long-lived — see
[§4.6](#46-the-app_token-device-credential).

Both web and mobile clients target `ws/events/`. A mobile client that wants lighter
reconnects (no need to keep a fresh JWT around) can first register a device via the REST
endpoint above to get an `app_token`, then connect to `ws/events/` with that instead of a
JWT — see [§11](#11-mobile-integration-guide).

---

## 4. Authentication

`backend/apps/core/middleware/ws_auth.py` — `JWTWebSocketAuthMiddleware`. One middleware
instance, wrapping every WS route in the app (see [§2.2](#22-asgi-stack--middleware-order)) —
there is no second/separate auth middleware for mobile.

### 4.1 Why the credential is a query-string parameter

The browser/native `WebSocket` API has no mechanism to attach custom headers to the
handshake request (unlike `fetch`/`XMLHttpRequest`). To keep auth consistent with the
existing Auth0/JWT scheme used by the REST API, the credential is instead passed as a
query-string parameter on the connection URL:

```
wss://<host>/ws/events/?token=<JWT>
```

The parameter name defaults to `token` (configurable via `WS_AUTH_TOKEN_PARAM`).
`access_token` is accepted as an alias for the exact same JWT credential — a second
historical query-param name, not a second credential type. `app_token` is a distinct
credential — see [§4.6](#46-the-app_token-device-credential).

### 4.2 What the middleware does

```python
async def __call__(self, scope, receive, send):
    token, app_token = self._extract_tokens(scope)   # parse query_string
    if token:
        user, company_id = await self._authenticate(token)
        platform = None
    elif app_token:
        user, company_id, platform = self._authenticate_device(app_token)
    else:
        user, company_id, platform = AnonymousUser(), None, None

    scope["user"] = user
    scope["company_id"] = company_id
    scope["platform"] = platform
    return await super().__call__(scope, receive, send)
```

This runs **once per connection**, before the consumer's `connect()` is ever invoked, so
consumers never touch tokens directly — they only read `scope["user"]` /
`scope["company_id"]` / `scope["platform"]`. `_authenticate_device()` is the only branch
that skips a DB read entirely — see [§4.6](#46-the-app_token-device-credential).

### 4.3 Supported JWT types

`_authenticate()` delegates to the same `validate_jwt()` function used by the HTTP API
(`backend/middleware/auth0.py`), so WS and REST auth are always in lock-step:

- **Auth0 RS256** — the normal production case. Validated against the tenant's Auth0
  JWKS endpoint (cached 1 hour via `connection_string_cache`), checking `audience` and
  `issuer`.
- **Custom HS256** — internally-issued tokens (e.g. for service accounts / testing, and
  the `app_token` credential below), signed with `settings.SECRET_KEY`. Detected by
  inspecting the unverified JWT header's `alg` claim.

### 4.4 Resolving the user and company from a JWT

1. `sub` claim → looked up against `User.auth0_user_id`.
2. If no match, falls back to looking up by the token's `email` claim.
3. `org_id` claim → resolved to a `Company` via `Company.objects.filter(organization_id=org_id, is_active=True)`, giving `company_id`. Falls back to the resolved user's own `company_id` if `org_id` is absent or unmatched.
4. Any failure (expired token, no local user, JWKS lookup failure) resolves to
   `AnonymousUser(), None` — it never raises out of the middleware.

### 4.5 Rejection at connect-time

`EventConsumer.connect()` is the enforcement point:

```python
if not user or not user.is_authenticated:
    await self.close(code=WS_CLOSE_UNAUTHORIZED)   # 4001
    return
```

| Close code | Meaning |
|---|---|
| `4001` | Unauthenticated — missing token, invalid token, expired token, revoked app_token, or no matching local user |
| `4002` | This connection's device was just de-registered (see [§4.6](#46-the-app_token-device-credential)) — a forced close, not a rejection at connect-time |
| `4500` | Reserved for unexpected server-side errors (defined, not currently raised explicitly — errors otherwise propagate as an ASGI-level close) |

A client should treat `4001` as "go refresh the credential and reconnect", not as a
fatal, non-retryable error. `4002` means this specific connection was deliberately
revoked — do not silently reconnect with the same (now-invalid) `app_token`.

### 4.6 The `app_token` device credential

A mobile (or web-push) client registers a device over plain REST —
`apps.users.views.DeviceRegistrationView` — not a socket: registration is one
request/response (`device_id` + `platform` → `app_token`), nothing long-lived or
server-push, so it doesn't belong on `ws/events/` or any socket at all.

**`POST /api/v1/users/devices/`** (standard REST auth, e.g. `Authorization: Bearer <JWT>`)
```json
// Request
{"device_id": "...", "platform": "android|ios|web"}

// 200 OK
{"id": "...", "device_id": "...", "app_token": "..."}

// 400 Bad Request
{"error": "device_id and a valid platform (android|ios|web) are required"}
```

**`DELETE /api/v1/users/devices/<device_id>/`**
```json
// 204 No Content on success
// 404 Not Found
{"error": "not_found"}
```

The client never generates or supplies `app_token` — the server mints it on register
(`apps.core.token_utils.create_app_token`), a signed (HS256, `settings.SECRET_KEY`) token
carrying `sub` (auth0 id), `user_id`, `company_id`, `device_id` and `platform`. It's
deliberately long-lived (no `exp` claim) — a client stores it and reuses it until it
re-registers (rotation, reinstall), not on a refresh timer.

This is a normal Django REST request, so — unlike the WS auth path below — tenant
context is already established by the time this view runs (`TenantMiddleware`, part of
the HTTP `MIDDLEWARE` chain), so `DeviceRegistration.objects.update_or_create(...)` here
is a completely ordinary DB call.

Backed by `DeviceRegistration` (`apps/users/models.py`) — one row per device,
`unique_together` on `(user, device_id)`. Re-registering the same `device_id`
**updates the existing row in place** (`update_or_create`) rather than creating a
duplicate, and mints a fresh `app_token`. De-registration is matched on `device_id`,
scoped to the authenticated user.

Connecting to `ws/events/` with `?app_token=<token>` is resolved by
`_authenticate_device()` **straight from the token's own claims — no DB read**:
`validate_jwt()` verifies the signature, then `user_id`/`company_id`/`platform`/`device_id`
are read off the payload directly. `user` is a lightweight stand-in (just
`.id`/`.is_authenticated`), not a real `User` instance — building one would require a
tenant-scoped DB lookup this credential is specifically meant to avoid. `platform` is
what tells the consumer to use the lean push-tray payload shape instead of the rich
in-app one — see [§6.3](#63-server--client-frames).

`DeviceRegistration` is deliberately **not** a `BaseModel` subclass — it's a disposable
control-plane record (hard insert on register, hard delete on de-register), not an
auditable one, so the soft-delete-aware `CompanyManager` and `created_by`/`updated_by`
fields `BaseModel` provides don't apply.

#### Revoking a device on de-register

De-registering a device does more than delete its `DeviceRegistration` row — it also
stops that device's `app_token` from authenticating at all, via
`apps/core/device_revocation.py`:

1. `mark_device_revoked(device_id)` sets a marker in Django's cache (Redis-backed here,
   `settings.CACHES["default"]`) — deliberately the cache, not the DB: revocation has to
   be checkable from `_authenticate_device()`, which by design never does a DB read.
   `django_redis` isn't subject to the tenant DB router, so this is safe there. No
   timeout — the marker persists as long as the `app_token` itself would otherwise be
   valid (which is to say, indefinitely; see above).
2. `_authenticate_device()` checks `is_device_revoked(device_id)` on every subsequent
   connect attempt, right after signature verification — a revoked token resolves to
   `AnonymousUser()` just like an invalid one (close `4001`).
3. `send_device_revocation(device_id)` (`apps/core/websocket/transport.py` — generic
   connection-closing transport, not notification-specific) immediately force-closes any
   **currently open** connection for that device (close `4002`), rather than leaving it
   connected until it happens to reconnect. Every app_token connection joins
   `build_device_group(device_id)` on connect specifically so this can target that one
   connection — and only that one;
   the same user's other devices/tabs are untouched. The consumer's `device_revoked`
   handler is the receiving end.

Re-registering the same `device_id` (`clear_device_revoked`) clears a stale revoked
marker, so a legitimately reinstalled/rotated device becomes valid again.

---

## 5. Groups & Topics

Django Channels' "groups" are the pub/sub topics of this system — a channel-layer
concept, not a Redis primitive directly (though backed by Redis). A consumer instance
joins one or more groups on connect; anything sent to a group is fanned out to every
channel currently in it, across every pod.

### 5.1 Naming convention

Defined centrally in `backend/apps/core/websocket/transport.py` — generic, tenant/user/
device-keyed group naming with no notion of "notification" at all — so producers and the
consumer never hardcode the format. This is one scheme for every `EventConsumer`
connection, web or mobile — there is no separate scheme per platform:

| Group | Builder | Joined by | Purpose |
|---|---|---|---|
| `ten_<tenant_id>_u_<user_id>` | `build_tenant_user_group(tenant_id, user_id)` | Connections with a resolvable `company_id` | Targeted delivery to one user within one tenant |
| `ten_<tenant_id>` | `build_tenant_group(tenant_id)` | Same | Broadcast to every connection in a tenant |
| `u_<user_id>` | `build_user_only_group(user_id)` | Connections where `company_id` can't be resolved | Fallback — delivery still happens, just without tenant scoping |
| `device_<device_id>` | `build_device_group(device_id)` | app_token connections only | Not a delivery group — lets de-registering one device force-close just that connection; see [§4.6](#46-the-app_token-device-credential) |
| `rfid_reader_<reader_id>` | inline in `rfid/consumers.py` | RFID reader connections | Reserved for reader-specific commands (not currently used for outbound push) |
| `asset_updates` | inline in `rfid/consumers.py` | Every RFID reader connection | Broadcasts every tag scan to all connected readers/dashboards |

`tenant_id` here is exactly `scope["company_id"]` — this app's multi-tenancy is
DB-per-tenant, and `Company` is the same concept used throughout this doc; no separate
resolution mechanism exists for it.

### 5.2 Join/leave lifecycle (`EventConsumer`)

```python
# connect()
tenant_id = self.scope.get("company_id") or (
    str(user.company_id) if getattr(user, "company_id", None) else None
)
if tenant_id:
    self.tenant_group = build_tenant_group(tenant_id)
    self.tenant_user_group = build_tenant_user_group(tenant_id, self.user_id)
    await self.channel_layer.group_add(self.tenant_group, self.channel_name)
    await self.channel_layer.group_add(self.tenant_user_group, self.channel_name)
else:
    self.fallback_group = build_user_only_group(self.user_id)
    await self.channel_layer.group_add(self.fallback_group, self.channel_name)

# disconnect() leaves whichever of the above were joined
```

A user can have many simultaneous connections (multiple tabs, web + mobile) — all of
them join the same `ten_<tenant>_u_<user>` group (or the same fallback group), so a
single push reaches every one of them.

### 5.3 The routing primitive: `group_send`

`group_send` itself is generic (`apps/core/websocket/transport.py`) — it relays a payload
under a caller-supplied message type, with no notion of "notification":

```python
def group_send(group: str, message_type: str, payload: dict) -> bool:
    layer = get_channel_layer()
    if layer is None:
        return False
    async_to_sync(layer.group_send)(
        group,
        {"type": message_type, "payload": payload},
    )
    return True
```

`apps/notifications/transport.py` supplies the notification-specific message type on top
of this generic primitive:

```python
_NOTIFICATION_MESSAGE_TYPE = "notification.message"

def push_to_tenant_user_group(tenant_id, user_id, payload):
    return group_send(build_tenant_user_group(tenant_id, user_id), _NOTIFICATION_MESSAGE_TYPE, payload)
```

`"notification.message"` is Channels' dispatch key — Channels converts dots to
underscores and calls the matching **consumer method**, i.e. `notification_message()` on
`EventConsumer`. This is why the consumer defines a method with that exact name —
it's the receiving end of every `group_send` targeting a notification group. A future
non-notification event source would supply its own message type and consumer handler
method the same way, without touching `group_send` itself.

### 5.4 `push_to_tenant_user` / `push_to_tenant` / `push_to_user_only`

All three are thin wrappers in `apps/notifications/push.py` — the **only** functions the
rest of the app should call to deliver a real-time frame:

```python
push_to_tenant_user(tenant_id, user_id, payload)  # -> group_send(f"ten_{tenant_id}_u_{user_id}", "notification.message", payload)
push_to_tenant(tenant_id, payload)                # -> group_send(f"ten_{tenant_id}", "notification.message", payload)
push_to_user_only(user_id, payload)               # -> group_send(f"u_{user_id}", "notification.message", payload)
```

Guidance: prefer `push_to_tenant_user` for targeted delivery to one user;
`push_to_user_only` is the fallback when a user's company/tenant can't be resolved (see
[§7.4](#74-signalspy--the-trigger-path)); use `push_to_tenant` sparingly — it fans out to
every connection in a tenant. **Currently, `push_to_tenant` has no caller in the
codebase** — real-time delivery today goes through `push_to_tenant_user`/`push_to_user_only`,
driven by the `Notification` model's `post_save` signal (see
[§7](#7-push--delivery-pipeline)). The `ten_<tenant_id>` group exists and is joined by
every tenant-resolvable connection, ready for future tenant-wide broadcast use cases
(e.g. system-wide announcements), but nothing currently publishes to it.

### 5.5 RFID groups (separate subsystem)

`RFIDReaderConsumer` is self-contained: a reader connects, joins its own
`rfid_reader_<id>` group *and* the global `asset_updates` group, then posts scanned tag
IDs via `receive_json()`. The consumer itself re-broadcasts every scan to
`asset_updates`, which every other connected reader/dashboard also received. There is no
cross-wiring between this and the notification groups.

---

## 6. The Consumer

### 6.1 `EventConsumer` lifecycle

`backend/apps/core/websocket/consumers.py`

```mermaid
stateDiagram-v2
    [*] --> Connecting
    Connecting --> Rejected: unauthenticated (scope["user"])
    Rejected --> [*]: close(4001)
    Connecting --> Joined: join ten_<tenant>_u_<user> + ten_<tenant> [or fallback u_<user>]
    Joined --> Accepted: accept()
    Accepted --> Flushing: flush pending in-app notifications
    Flushing --> Open
    Open --> Open: receive() notification_ack/ping\ngroup event -> notification_message() -> reshape_for_platform()
    Open --> Disconnected: disconnect()
    Disconnected --> [*]: leave groups
```

All DB access (`_flush_pending_notifications`, `_mark_read`) is wrapped in
`@database_sync_to_async` so the async event loop is never blocked by a synchronous ORM
call.

### 6.2 Client → Server frames (`receive`)

| `type` | Fields | Effect |
|---|---|---|
| `notification_ack` | `notification_id` | Marks that notification `READ` **if and only if** it currently belongs to this user and is in `DELIVERED` status. No-op otherwise (already read, wrong owner, unknown id, or still `PENDING`). |
| `ping` | — | Server immediately replies `{"type": "pong"}`. Use this as an application-level heartbeat. |
| *(anything else / malformed JSON)* | — | Silently ignored (malformed JSON is logged at `WARNING`). |

### 6.3 Server → Client frames

All server-initiated frames share the outer shape:

```json
{ "type": "notification", "payload": { ... } }
```

or, for heartbeat replies:

```json
{ "type": "pong" }
```

**Payload shape is decided per connection, not per notification.** Every notification is
built once into one canonical shape (`transport.build_notification_payload`); each
connection then reshapes that same payload independently at delivery time, based on
`scope["platform"]` (`transport.reshape_for_platform`) — because a single `group_send`
can fan out to several connections for the same user (a browser tab *and* a phone at
once) that each want a different shape. This replaced an earlier design where the shape
was chosen once, from the notification's own `channel` field, before the merge of the
web and mobile consumers/endpoints.

**Rich shape** — `platform` is `None` (a plain `token`/`access_token` connection, no
device registration):

```json
{
  "id": "b1c2d3e4-...",
  "user": "a0b1c2d3-...",
  "title": "Task assigned to you",
  "message": "You have been assigned to approve Asset Transfer #1234.",
  "notification_type": "task_assignment",
  "created_at": "2026-07-23T10:30:00Z",
  "read": false,
  "related_entity_type": "workflow_transaction",
  "related_entity_id": "f1e2d3c4-...",
  "metadata": { "...": "..." },
  "badge_count": 3,
  "event": "new_notification",
  "channel": "in_app"
}
```

**Lean shape** — `platform` is set (an `app_token`/device connection — android, ios, or
even `web`, since a browser push subscription is still a push-tray recipient, not the
live in-app tab):

```json
{
  "id": "b1c2d3e4-...",
  "title": "Task assigned to you",
  "body": "You have been assigned to approve Asset Transfer #1234.",
  "notification_type": "task_assignment",
  "created_at": "2026-07-23T10:30:00Z",
  "badge_count": 3,
  "data": {
    "related_entity_type": "workflow_transaction",
    "related_entity_id": "f1e2d3c4-...",
    "metadata": { "...": "..." }
  },
  "event": "new_notification",
  "channel": "in_app"
}
```

Differences, and why:

| Field | Rich | Lean | Reason |
|---|---|---|---|
| `message` / `body` | `message` | renamed `body` | Matches push-tray terminology (FCM/APNs `body`, not `message`) |
| `user` | present | dropped | The recipient is implicit in the group it was delivered to — a lean payload doesn't need to restate it |
| `read` | present | dropped | The lean shape carries no read-state; read/unread is tracked per in-app `Notification` row, not per delivery |
| `related_entity_type`/`related_entity_id`/`metadata` | top-level | nested under `data` | Keeps the top level to display-ready fields only; `data` is the deep-link/context payload a native handler reads on tap |
| `badge_count` | present | present | Count of the user's `DELIVERED` (unread) notifications, computed once when the canonical payload is built, so a native client can update its app-icon badge without an extra `GET /unread/count/` call. Always included now (previously only for `channel=push`), so the reshape step never needs its own DB read. |

`event` distinguishes *why* this frame was sent:

| `event` | When |
|---|---|
| `new_notification` | An in-app (`channel=in_app`) `Notification` row was just created |
| `push_notification` | A push-channel (`channel=push`) `Notification` transitioned to `sent`/`delivered` |
| `pending_flush` | Sent right after connecting, for notifications that were created while the client was offline |

`channel` reflects the underlying `Notification.channel` value regardless of which shape
was applied — it's independent of the platform-based reshape.

### 6.4 Pending-notification flush semantics (on connect)

```python
pending = (
    Notification.objects.filter(user=user, status=NotificationStatus.DELIVERED, channel="in_app")
    .select_related("user")
    .order_by("created_date")[:50]
)
```

Each flushed notification is built via the same `build_notification_payload` +
`reshape_for_platform` pipeline as a live push, so a mobile connection reconnecting also
gets its pending notifications in the lean shape, not the rich one.

Important, non-obvious behavior to design a client around:

- Runs **on every successful connect**, including reconnects — not just "since last
  seen". A client should de-duplicate by `id` against what it already has locally.
- Ordered **ascending** by `created_date` and capped at **50** — i.e. this returns the
  **oldest** 50 unread in-app notifications, not the most recent 50. If a user has more
  than 50 unread, the newest ones will not appear in the flush until older ones are
  marked read (via `notification_ack` or the REST mark-read endpoints) and a reconnect
  happens again. This is a deliberate flood-prevention cap, not a "recent activity" feed —
  pair it with the REST `GET /unread/` endpoint (which supports normal pagination) if a
  client needs the full/most-recent picture.

### 6.5 Ack / mark-read semantics

Sending `{"type": "notification_ack", "notification_id": "<uuid>"}` is the WS-native
equivalent of `PUT /api/v1/notifications/api/<uuid>/read/` — both end up calling into the
same status transition (`DELIVERED → READ`). Prefer the WS `notification_ack` for
notifications the user is actively viewing in a live session (avoids a round-trip REST
call); use the REST endpoint for anything read outside of an active socket (e.g.
server-driven "mark all read").

### 6.6 `RFIDReaderConsumer` (secondary)

`backend/apps/rfid/consumers.py` — much simpler, no auth layer beyond
`AuthMiddlewareStack`, no JSON envelope beyond raw `receive_json`/`send_json`. Included
here for completeness; not part of the notification integration surface.

---

## 7. Push / Delivery Pipeline

### 7.1 Design principle

> "The caller must never let a push failure break the business operation — persistence
> (`Notification` model) is the source of truth, WebSocket delivery is best-effort."
> — `apps/notifications/push.py`

Concretely: **nothing in business logic calls `push.py` directly.** The only caller of
the `push_to_*` functions today is the `Notification` model's `post_save` signal handler.
This means the *only* supported way to trigger a real-time WS event is to create or
update a `Notification` row — there is no "fire and forget" WS-only notification path,
by design.

### 7.2 `push.py` — the public API

```python
def push_to_tenant_user(tenant_id, user_id, payload: dict) -> bool: ...
def push_to_tenant(tenant_id, payload: dict) -> bool: ...
def push_to_user_only(user_id, payload: dict) -> bool: ...
```

All return `True`/`False` for whether delivery was *attempted* (e.g. `False` if no
channel layer is configured) — never raise.

### 7.3 `transport.py` — internals, split by ownership

`apps/core/websocket/transport.py` (generic — no `Notification`/domain knowledge):

- `build_tenant_user_group` / `build_tenant_group` / `build_user_only_group` / `build_device_group` — group name builders (see [§5.1](#51-naming-convention)).
- `get_channel_layer()` — thin wrapper that logs a warning (not an exception) if no channel layer is configured, so WS delivery degrades gracefully in environments without Redis.
- `group_send(group, message_type, payload)` — the actual `async_to_sync(layer.group_send)` call, wrapped in try/except so a Redis hiccup never bubbles up into the request/signal that triggered it.
- `send_device_revocation(device_id)` — force-closes a live device connection (see [§4.6](#46-the-app_token-device-credential)).

`apps/notifications/transport.py` (notification-domain, built on the above):

- `build_notification_payload(notification, event)` — serializes a `Notification` into the one canonical (rich) shape, stamping `event`, `channel` and `badge_count`.
- `reshape_for_platform(payload, platform)` — pure reshape (no DB access) applied per-connection at delivery time; see [§6.3](#63-server--client-frames).
- `get_pending_notifications(user_id, limit=50)` — the connect-time flush query (see [§6.4](#64-pending-notification-flush-semantics-on-connect)); filters on `user_id`, not a `user` instance, since an app_token connection's `scope["user"]` is a lightweight stand-in, not a real `User` row.
- `mark_notification_read(user_id, notification_id)` — the `notification_ack` handler's status transition (see [§6.5](#65-ack--mark-read-semantics)).
- `push_to_tenant_user_group` / `push_to_tenant_group` / `push_to_user_only_group` — tag a payload with the `"notification.message"` type and hand off to the generic `group_send`.

### 7.4 `signals.py` — the trigger path

```python
def _dispatch(instance, payload):
    company_id = str(instance.user.company_id) if instance.user.company_id else None
    if company_id:
        push_to_tenant_user(company_id, str(instance.user_id), payload)
    else:
        push_to_user_only(str(instance.user_id), payload)


@receiver(post_save, sender=Notification)
def notification_realtime_push(sender, instance, created, update_fields=None, **kwargs):
    if instance.channel == NotificationChannel.IN_APP and created:
        if instance.status != NotificationStatus.DELIVERED:
            instance.mark_as_delivered()
        payload = build_notification_payload(instance, event="new_notification")
        transaction.on_commit(lambda: _dispatch(instance, payload))
        return

    if instance.channel == NotificationChannel.PUSH and instance.status in {SENT, DELIVERED}:
        if update_fields is not None and "status" not in update_fields:
            return
        payload = build_notification_payload(instance, event="push_notification")
        transaction.on_commit(lambda: _dispatch(instance, payload))
```

Three important details:

1. **`transaction.on_commit`** — the push is deferred until the enclosing DB transaction
   actually commits, so a client can never receive a WS frame for a `Notification` row
   that gets rolled back.
2. **`update_fields` guard** on the `PUSH` branch — avoids re-pushing on every unrelated
   field save; only fires when the save touched `status` specifically (or
   `update_fields` wasn't specified at all, e.g. a full `.save()`).
3. **Tenant resolution, not shape selection** — `_dispatch` only decides *which group* to
   push to (tenant-scoped vs. the tenant-less fallback), from `instance.user.company_id`.
   It has nothing to do with payload shape any more — that's decided per-connection at
   delivery time (see [§6.3](#63-server--client-frames)).

This signal is what "closes the gap where direct `Notification` inserts (outside
`NotificationService`) persisted rows but never pushed to connected clients" — i.e. it's
the model layer that guarantees WS delivery, not the service layer.

### 7.5 `services.py` — where the channel is chosen

`NotificationService.create_notification()` is the normal entry point business code
calls (e.g. from workflow approval signals, schedule activity generation, report-ready
handlers):

1. Look up the user's `NotificationPreference` for this `notification_type`.
2. If the preference exists and is disabled → no notifications created at all (explicit
   opt-out).
3. Otherwise, resolve which channels apply (`in_app`, `email`, `sms`, `push` — defaults
   to `[in_app, email]` if no preference row exists yet).
4. Create one `Notification` row **per channel**. `in_app` rows are immediately marked
   `DELIVERED` (which is what fires the WS push via the signal above); other channels
   are dispatched async via Celery (`send_notification_async`) unless there's no tenant
   context, in which case they're sent synchronously.

### 7.6 End-to-end flow

```mermaid
flowchart TB
    A["Business event\n(workflow approved, task assigned, report ready, ...)"] --> B["NotificationService.create_notification()"]
    B --> C{"NotificationPreference\nenabled + channels?"}
    C -- disabled --> Z["No notification created"]
    C -- enabled --> D["Notification.objects.create(channel=...)"]
    D --> E["post_save signal fires"]
    E --> F{"channel == in_app\nand created?"}
    F -- yes --> G["mark_as_delivered()"]
    G --> H["transaction.on_commit"]
    F -- no --> F2{"channel == push\nand status in SENT/DELIVERED?"}
    F2 -- yes --> H
    H --> I["_dispatch: push_to_tenant_user or push_to_user_only"]
    I --> J["channel_layer.group_send(ten_<tenant>_u_<user> or u_<user>, ...)"]
    J --> K["Redis pub/sub"]
    K --> L["Every EventConsumer instance\nin that group, on any pod"]
    L --> M["notification_message() -> reshape_for_platform() -> ws.send()"]
    M --> N["Client receives {type: notification, payload: {...}}"]
```

---

## 8. Sequence Flows

### 8.1 Connect & authenticate

```mermaid
sequenceDiagram
    participant C as Client (web/mobile)
    participant MW as JWTWebSocketAuthMiddleware
    participant NC as EventConsumer
    participant DB as PostgreSQL

    C->>MW: WS handshake ws/events/?token=JWT (or access_token=JWT / app_token=...)
    alt token or access_token
        MW->>MW: validate_jwt(token) (Auth0 RS256 or HS256)
        MW->>DB: resolve User by auth0_user_id / email
        MW->>DB: resolve Company by org_id claim
    else app_token
        MW->>MW: validate_jwt(app_token) + read user_id/company_id/platform off claims (no DB)
    end
    MW-->>NC: scope["user"], scope["company_id"], scope["platform"]
    alt authenticated
        NC->>NC: group_add(ten_<tenant>_u_<user> + ten_<tenant>) [or fallback u_<user>]
        NC-->>C: accept()
        NC->>DB: fetch up to 50 oldest unread in_app notifications
        NC-->>C: {type: notification, payload: {..., event: pending_flush}} (per item, reshaped per platform)
    else not authenticated
        NC-->>C: close(4001)
    end
```

### 8.2 New in-app notification while client is connected

```mermaid
sequenceDiagram
    participant App as Business logic
    participant Svc as NotificationService
    participant Model as Notification (post_save)
    participant Push as _dispatch
    participant Redis
    participant NC as EventConsumer
    participant C as Client

    App->>Svc: create_notification(user, type, context)
    Svc->>Model: Notification.objects.create(channel=in_app)
    Model->>Model: mark_as_delivered()
    Model->>Push: transaction.on_commit -> _dispatch(instance, payload)
    Push->>Redis: group_send("ten_<tenant>_u_<user>" or "u_<user>", {type: notification.message, payload})
    Redis->>NC: fan out to every channel in group
    NC->>NC: reshape_for_platform(payload, self.platform)
    NC-->>C: {type: notification, payload: {..., event: new_notification}}
    C->>NC: {type: notification_ack, notification_id} (when user views/dismisses it)
    NC->>Model: status DELIVERED -> READ
```

### 8.3 Reconnect after a dropped connection

```mermaid
sequenceDiagram
    participant C as Client
    participant NC as EventConsumer

    Note over C: connection drops (network blip, app backgrounded, server restart)
    C->>C: exponential backoff timer
    C->>NC: reconnect ws/events/?token=JWT (or access_token/app_token)
    alt credential still valid
        NC-->>C: accept() + pending flush (oldest 50 unread)
    else credential invalid/expired
        NC-->>C: close(4001)
        C->>C: refresh credential, then reconnect
    end
```

---

## 9. Frame & Close-Code Reference

**Client → Server**

| `type` | Payload | Notes |
|---|---|---|
| `notification_ack` | `{ "type": "notification_ack", "notification_id": "<uuid>" }` | Marks a `DELIVERED` notification `READ` |
| `ping` | `{ "type": "ping" }` | Heartbeat; server replies `pong` |

**Server → Client**

| `type` | Payload | Notes |
|---|---|---|
| `notification` | `{ "type": "notification", "payload": { ... } }` | Rich or lean shape depending on the connection's platform — see [§6.3](#63-server--client-frames) |
| `pong` | `{ "type": "pong" }` | Heartbeat reply |

**Close codes**

| Code | Meaning | Client action |
|---|---|---|
| `4001` | Unauthorized (missing/invalid/expired/revoked credential, no matching user) | Refresh credential, reconnect |
| `4002` | This device was just de-registered (app_token connections only) | Do not reconnect with the same app_token — re-register first |
| `4500` | Server error (reserved) | Backoff and retry |
| `1000` / `1001` | Normal closure (e.g. client navigated away, app closed) | Do not auto-reconnect |
| *(other)* | Abnormal closure (network drop, server restart, proxy timeout) | Reconnect with backoff |

---

## 10. Web Integration (existing reference implementation)

The frontend implements everything described above and (as of this revision) is wired
up in both `frontend/` and `admin_frontend/` — `NotificationWebSocketProvider` is
mounted near the app root in both `App.tsx` files, alongside the existing REST-polling
`NotificationCenter`, which remains as a fallback. Use it as the canonical reference
when building a new client, including mobile:

| File | Role |
|---|---|
| `frontend/src/config/api.config.ts` | Builds the WS URL (`buildWebSocketUrl`), reads `VITE_WS_BASE_URL` / `VITE_WS_NOTIFICATIONS_PATH` / `VITE_WS_AUTH_TOKEN_PARAM` |
| `frontend/src/services/websocketService.ts` | Singleton connection manager: connect/disconnect, typed message handler registry (`on(type, handler)`), status change events, auto-reconnect (5 attempts, 3s fixed interval) |
| `frontend/src/hooks/useNotificationWebSocket.ts` | React hook: connects on mount, dispatches RTK-Query cache invalidation on `notification` frames, requests browser notification permission, disconnects on unmount |
| `frontend/src/components/notifications/NotificationWebSocketProvider/NotificationWebSocketProvider.tsx` | Mounts the hook near the app root, surfaces connection status + new notifications as toasts |

The WS base URL defaults to same-origin (`wss://` if the page is `https://`, using
`window.location.host`) — overridable via `VITE_WS_BASE_URL` for split deployments
(e.g. pointing at the dedicated `ws`-role service from [§2.3](#23-deployment-topology--split-webws-roles-production)).

---

## 11. Mobile Integration Guide

### 11.1 Two ways to connect

Both connect to the same `ws/events/` endpoint — there is no separate mobile URL:

1. **Plain JWT** (`token` or `access_token`) — identical to the web flow. Simplest to
   integrate first; requires the client to keep a fresh JWT on hand for every
   (re)connect.
2. **Device credential** (`app_token`) — register once over REST (see
   [§4.6](#46-the-app_token-device-credential)), then reconnect with `?app_token=<token>`
   instead of a JWT. No DB read on the auth path, and the client no longer needs to keep
   a JWT around just to hold this WS connection open. Recommended for a mobile app once
   the registration flow is wired up; fall back to plain JWT for a quick first
   integration.

Either way, `EventConsumer` automatically renders the lean, push-tray-oriented
payload shape for an `app_token` connection and the rich in-app shape for a plain-JWT
one — see [§6.3](#63-server--client-frames). Nothing else about the protocol
(ping/pong, `notification_ack`, close codes) differs between the two.

### 11.2 Prerequisites

- A valid JWT for the user — obtained the same way the mobile app already authenticates
  against the REST API (Auth0 login flow, or whatever issues the app's access token
  today).
- The base WS URL for the target environment (`ws://` for local/plain HTTP, `wss://` for
  any TLS-terminated environment — production **must** use `wss://`).

### 11.3 Building the connection URL

```
{wss|ws}://<host>/ws/events/?token=<JWT>
```

or, after registering a device:

```
{wss|ws}://<host>/ws/events/?app_token=<device token>
```

- Use `wss://` whenever the corresponding REST API is `https://` — mixed content /
  cleartext WS from a TLS app will be blocked on most mobile platforms anyway.
- URL-encode the credential if your WebSocket client doesn't do it automatically (JWTs
  contain `.` and base64url characters, which are safe unencoded, but always encode
  defensively).
- If the deployment uses the split web/ws topology ([§2.3](#23-deployment-topology--split-webws-roles-production)), confirm with
  infra which hostname routes `/ws/*` — it is often (but not always) the same host as
  the REST API, fronted by ingress path-based routing.

### 11.4 Reference implementation — React Native

React Native's global `WebSocket` is API-compatible with the browser one, so this is
close to a direct port of `websocketService.ts`:

```ts
import { AppState, AppStateStatus } from 'react-native';

type ConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'reconnecting';

class NotificationSocket {
  private socket: WebSocket | null = null;
  private reconnectAttempts = 0;
  private readonly maxReconnectAttempts = 5;
  private readonly reconnectIntervalMs = 3000;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private heartbeatTimer: ReturnType<typeof setInterval> | null = null;
  private handlers = new Map<string, ((payload: unknown) => void)[]>();

  constructor(
    private readonly baseUrl: string,       // e.g. "wss://api.example.com"
    private readonly getToken: () => Promise<string | null>,
  ) {
    AppState.addEventListener('change', this.onAppStateChange);
  }

  async connect(): Promise<void> {
    const token = await this.getToken();
    if (!token) return; // not logged in yet

    const url = `${this.baseUrl}/ws/events/?token=${encodeURIComponent(token)}`;
    this.socket = new WebSocket(url);

    this.socket.onopen = () => {
      this.reconnectAttempts = 0;
      this.startHeartbeat();
    };

    this.socket.onmessage = (event) => {
      const message = JSON.parse(event.data as string);
      this.handlers.get(message.type)?.forEach((h) => h(message.payload));
    };

    this.socket.onclose = (event) => {
      this.stopHeartbeat();
      if (event.code === 4001) {
        // Token rejected/expired — force a refresh before reconnecting.
        this.getToken().then(() => this.scheduleReconnect());
        return;
      }
      if (event.code !== 1000 && event.code !== 1001) {
        this.scheduleReconnect();
      }
    };

    this.socket.onerror = () => this.socket?.close();
  }

  disconnect(): void {
    this.clearReconnect();
    this.stopHeartbeat();
    this.socket?.close(1000);
    this.socket = null;
  }

  on(type: string, handler: (payload: unknown) => void): () => void {
    const list = this.handlers.get(type) ?? [];
    list.push(handler);
    this.handlers.set(type, list);
    return () => this.handlers.set(type, list.filter((h) => h !== handler));
  }

  ack(notificationId: string): void {
    this.socket?.send(JSON.stringify({ type: 'notification_ack', notification_id: notificationId }));
  }

  private scheduleReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) return;
    this.reconnectAttempts += 1;
    this.reconnectTimer = setTimeout(() => this.connect(), this.reconnectIntervalMs);
  }

  private clearReconnect(): void {
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
    this.reconnectTimer = null;
  }

  private startHeartbeat(): void {
    // Mobile carriers/NAT gateways often kill idle sockets faster than browsers do —
    // ping periodically so the connection (and any middlebox) stays alive.
    this.heartbeatTimer = setInterval(() => {
      this.socket?.send(JSON.stringify({ type: 'ping' }));
    }, 25_000);
  }

  private stopHeartbeat(): void {
    if (this.heartbeatTimer) clearInterval(this.heartbeatTimer);
    this.heartbeatTimer = null;
  }

  private onAppStateChange = (state: AppStateStatus): void => {
    if (state === 'active') {
      if (!this.socket || this.socket.readyState > WebSocket.OPEN) this.connect();
    } else if (state === 'background') {
      // Optional: close on background to save battery/data; reconnect on foreground.
      // If you need to keep receiving push while backgrounded, rely on a native push
      // channel (APNs/FCM) instead — this WS is meant for "app is open" real-time UX.
    }
  };
}
```

Swap the `token` query param for `app_token` (and drop the JWT refresh dance in
`getToken`) once the device-registration flow is wired up — the rest of this client is
unchanged either way.

### 11.5 Reconnection & backoff

Mirror the web client's approach as a baseline (fixed 3s interval, capped at 5 attempts)
and treat it as a starting point, not a hard requirement — mobile networks drop far more
often than a desktop browser tab, so consider:

- Exponential backoff with jitter instead of a fixed interval, uncapped (or a much
  higher cap) attempts, since mobile connectivity gaps (tunnels, elevators, handoffs
  between WiFi/cellular) are routine, not exceptional.
- Reconnect immediately on `AppState` transitioning to `active` (see above) rather than
  waiting for a timer, since the OS may have suspended the socket outright while
  backgrounded.

### 11.6 Heartbeat / keep-alive

The consumer replies to `ping` with `pong` specifically so a client can detect a
half-dead connection (a socket that looks open locally but whose peer has vanished — a
common outcome of a network merely dropping in one direction). Send `ping` on an
interval shorter than your platform's NAT/carrier idle-timeout (25–30s is a safe
default); if you don't get a `pong` back within a few seconds, treat the connection as
dead and reconnect rather than trusting the native "readyState".

### 11.7 Handling `4001` (auth rejected)

Do **not** treat `4001` as fatal. It fires for both "never had a valid credential" and
"credential expired/invalidated mid-connection" — in both cases the correct client
behavior is: obtain a fresh credential (refresh the JWT, or re-register the device for a
new `app_token`), then reconnect with it in the query string. Avoid immediately retrying
with the *same* credential — you'll just get another `4001` in a tight loop.

### 11.8 Native iOS outline (Swift, `URLSessionWebSocketTask`)

```swift
var task: URLSessionWebSocketTask?

func connect(token: String) {
    var components = URLComponents(string: "wss://api.example.com/ws/events/")!
    components.queryItems = [URLQueryItem(name: "token", value: token)]
    task = URLSession.shared.webSocketTask(with: components.url!)
    task?.resume()
    receiveLoop()
    schedulePing()
}

func receiveLoop() {
    task?.receive { [weak self] result in
        switch result {
        case .success(.string(let text)):
            // decode JSON, dispatch on "type"
            self?.handle(text)
            self?.receiveLoop()
        case .success(.data(let data)):
            self?.receiveLoop()
        case .failure:
            self?.scheduleReconnect()
        default:
            self?.receiveLoop()
        }
    }
}

func schedulePing() {
    // URLSessionWebSocketTask has a built-in .sendPing, but the server protocol here
    // is an *application-level* {"type":"ping"} text frame, not a WS control-frame
    // ping — send a text frame on a timer instead of relying on task.sendPing().
    Timer.scheduledTimer(withTimeInterval: 25, repeats: true) { [weak self] _ in
        self?.task?.send(.string(#"{"type":"ping"}"#)) { _ in }
    }
}
```

Watch `task.closeCode` in the completion/delegate callback for `4001` the same way as
the RN example. Swap `token` for `app_token` in `queryItems` once registered, same as above.

### 11.9 Native Android outline (Kotlin, OkHttp)

```kotlin
val client = OkHttpClient()
val request = Request.Builder()
    .url("wss://api.example.com/ws/events/?token=$token")
    .build()

val listener = object : WebSocketListener() {
    override fun onMessage(webSocket: WebSocket, text: String) {
        // parse JSON, dispatch on "type"
    }
    override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
        if (code == 4001) refreshTokenThenReconnect() else scheduleReconnect()
    }
    override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
        scheduleReconnect()
    }
}
val socket = client.newWebSocket(request, listener)

// Heartbeat — application-level frame, same reasoning as iOS above.
socket.send("""{"type":"ping"}""")
```

### 11.10 Testing checklist for a new mobile client

- [ ] Connect with a valid `token` → receive `accept` and any `pending_flush` frames
      (rich shape) for existing unread in-app notifications.
- [ ] Register a device via `POST /api/v1/users/devices/`, then connect with
      the returned `app_token` → same `accept`/`pending_flush` behavior, but in the lean shape.
- [ ] Connect with an expired/garbage credential → observe close code `4001`.
- [ ] While connected with an `app_token`, de-register that same `device_id` via
      `DELETE /api/v1/users/devices/<device_id>/` → observe the connection
      force-close with code `4002`, and confirm a fresh connect attempt with the same
      (now-revoked) `app_token` gets `4001`.
- [ ] Create a notification via the REST test endpoint
      (`POST /api/v1/notifications/api/test/`) while connected → observe a
      `new_notification` frame arrive in real time, shaped per the connection's platform.
- [ ] Send `{"type": "notification_ack", "notification_id": "<id>"}` → confirm via
      `GET /unread/count/` that the count decremented.
- [ ] Force-kill the connection (airplane mode toggle) → confirm the client reconnects
      and re-flushes.
- [ ] Background the app for >60s, foreground it → confirm the client detects the dead
      socket (via missed `pong` or OS-level closure) and reconnects rather than sitting
      silently disconnected.
- [ ] Confirm behavior with >50 unread in-app notifications — only the oldest 50 flush
      (see [§6.4](#64-pending-notification-flush-semantics-on-connect)); pair with the
      REST `GET /unread/` endpoint if the client needs the full/most-recent list.

---

## 12. Environment Variables

| Variable | Default | Used by | Purpose |
|---|---|---|---|
| `WS_TRANSPORT` | `redis` | `settings/channels.py` | `redis` or `memory` channel layer backend |
| `WS_REDIS_URL` | falls back to `REDIS_URL`, then `redis://redis_ams_instance:6379/2` | `settings/channels.py` | Redis connection string for the channel layer specifically (separate DB index from cache) |
| `WS_CHANNEL_CAPACITY` | `1000` | `settings/channels.py` | Max messages buffered per channel before the layer starts dropping |
| `WS_CHANNEL_EXPIRY` | `60` (seconds) | `settings/channels.py` | TTL for buffered messages |
| `WS_AUTH_TOKEN_PARAM` | `token` | `apps/core/middleware/ws_auth.py` | Query-string parameter name carrying the JWT |
| `SERVER_ROLE` | `web` | `docker/run.sh` | `web` (gunicorn/WSGI) or `ws` (daphne/ASGI) — selects which server process starts |
| `VITE_WS_BASE_URL` | same-origin (`wss:`/`ws:` + `window.location.host`) | frontend `api.config.ts` | Override WS host for split deployments |
| `VITE_WS_NOTIFICATIONS_PATH` | `/ws/events/` | frontend `api.config.ts` | Path override |
| `VITE_WS_AUTH_TOKEN_PARAM` | `token` | frontend `api.config.ts` | Must match `WS_AUTH_TOKEN_PARAM` on the backend |

---

## 13. Local Development & Manual Testing

Standard `docker-compose.yml` `backend` service runs `manage.py runserver`, which is
WebSocket-capable purely because `daphne` sits first in `INSTALLED_APPS` (see
[§2.2](#22-asgi-stack--middleware-order)) — no separate `ws` service is needed for day-to-day local dev.

To specifically exercise the **production split topology** (the actual `run.sh` /
`SERVER_ROLE=ws` code path), `docker-compose.admin.yml` defines an opt-in
`backend_ws` service gated behind the `prod-split-test` Compose profile so it never
starts on a plain `docker-compose up`:

```bash
docker-compose -f docker-compose.admin.yml --profile prod-split-test up backend_ws
```

Then confirm the WS upgrade path is live (expect an auth rejection, since no token is
sent — the point is to verify daphne is handling the upgrade at all, not to complete a
real handshake):

```bash
curl -i -H "Connection: Upgrade" -H "Upgrade: websocket" \
     -H "Sec-WebSocket-Version: 13" \
     -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" \
     http://localhost:8003/ws/events/
```

For interactive testing of the full auth + frame protocol, a tool like
[`wscat`](https://github.com/websockets/wscat) is convenient:

```bash
wscat -c "ws://localhost:8000/ws/events/?token=<JWT>"
> {"type":"ping"}
< {"type":"pong"}
```

To trigger a real notification while connected, hit the test endpoint from the REST API
(see `apps/notifications/api/views.py::NotificationTestView`):

```bash
curl -X POST http://localhost:8000/api/v1/notifications/api/test/ \
     -H "Authorization: Bearer <JWT>" \
     -H "Content-Type: application/json" \
     -d '{"notification_type": "custom", "channel": "in_app"}'
```

---

## 14. Known Limitations & Gotchas

- **`WS_TRANSPORT=memory` is single-process only.** Never use it anywhere with more
  than one worker/pod — cross-pod delivery silently fails, with no error surfaced to
  the client or the caller (per the "best-effort" design in [§7.1](#71-design-principle)).
- **Pending flush is capped at 50, oldest-first** — see [§6.4](#64-pending-notification-flush-semantics-on-connect). Do not rely on it as a
  "recent activity" feed; use the paginated REST `GET /unread/` for that.
- **`push_to_tenant` is currently unused.** The `ten_<tenant_id>` group is joined by
  every tenant-resolvable connection and ready to use, but no code path publishes to it
  yet — if you add a tenant-wide broadcast feature, that's the entry point, but expect
  to write the first caller.
- **Revocation depends on the cache, not the DB.** De-registering a device marks it
  revoked in Django's cache (see [§4.6](#46-the-app_token-device-credential)) — if that
  cache is ever flushed/reset independently of the app (e.g. a Redis `FLUSHALL`), every
  previously-de-registered `app_token` would start authenticating again until
  re-revoked. This is a deliberate trade-off for keeping `_authenticate_device()` DB-free;
  it isn't persisted anywhere else.
- **RFID is not (yet) carried on `ws/events/`, despite the "one endpoint" design intent.**
  It's still `ws/rfid/reader/<reader_id>/`, a separate socket with its own auth model (no
  JWT — network-trusted), its own groups, and its own frame protocol (raw
  `receive_json`/`send_json`, not the `{"type", "payload"}` envelope). Folding it into
  `EventConsumer` as another `type` would need reconciling that auth/protocol mismatch
  first. **More fundamentally: `apps/rfid/routing.py` and `apps/rfid/consumers.py` don't
  currently exist in this codebase** — removed by an earlier, unrelated refactor
  (`eed8172b`, "Refactor RFID app...") without updating `asgi.py`'s import of them, so
  `all_ws_urlpatterns` currently fails to import and the ASGI app can't boot at all. This
  predates and is unrelated to the `ws/events/` work above; do not assume RFID-over-WS is
  currently functional.
- **`4500` is defined but not actively raised** by the consumer today — server-side
  exceptions otherwise surface as an ASGI-level abnormal closure. Treat any non-1000/1001
  closure as retryable.
- **No presence/typing-indicator concept exists** — groups model "who should receive
  this event," not "who is currently online." If a future feature needs online
  presence, it would need to be built on top of (not assumed from) group membership.
