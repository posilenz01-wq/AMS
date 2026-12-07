# Notifications, Device Registration & WebSocket API Reference

A flat schema reference for every endpoint in the real-time notification surface: the
`ws/events/` WebSocket, device registration, and the notification REST API. For *why*
things are wired this way (auth design, delivery pipeline, sequence diagrams, mobile
integration guide), see [`WEBSOCKET_ARCHITECTURE.md`](./WEBSOCKET_ARCHITECTURE.md) — this
doc is the copy-paste-friendly companion: endpoints, request/response shapes, status
codes, enum values.

## Table of Contents

1. [Auth Summary](#1-auth-summary)
2. [WebSocket — `ws/events/`](#2-websocket--wsevents)
3. [Device Registration API](#3-device-registration-api)
4. [Notification REST API](#4-notification-rest-api)
5. [Notification Preferences API](#5-notification-preferences-api)
6. [Enum Reference](#6-enum-reference)

---

## 1. Auth Summary

| Surface | Credential | Where |
|---|---|---|
| REST (all endpoints below) | `Authorization: Bearer <JWT>` (Auth0 RS256 or internal HS256) | Standard header, validated by `middleware.auth0.Auth0Authentication` |
| WebSocket `ws/events/` | `token` / `access_token` (JWT) or `app_token` (device credential) | Query string on the connection URL — see [§2.1](#21-connecting) |

All endpoints in this doc require `IsAuthenticated` (or the WS equivalent — a resolvable
`scope["user"]`) unless noted otherwise.

---

## 2. WebSocket — `ws/events/`

The single real-time endpoint for both web and mobile clients — see
[`WEBSOCKET_ARCHITECTURE.md` §3](./WEBSOCKET_ARCHITECTURE.md#3-endpoints) for why there's
only one.

### 2.1 Connecting

```
{ws|wss}://<host>/ws/events/?token=<JWT>
{ws|wss}://<host>/ws/events/?access_token=<JWT>        # alias for `token`
{ws|wss}://<host>/ws/events/?app_token=<device token>  # from device registration, §3
```

Only one credential is read (first match wins): `token`/`access_token`, then `app_token`.
No credential → the connection is accepted at the protocol level but immediately closed
with `4001` (see below).

### 2.2 Close codes

| Code | Meaning | Client action |
|---|---|---|
| `4001` | Unauthenticated — missing/invalid/expired/revoked credential, or no matching local user | Refresh credential, reconnect |
| `4002` | This device was just de-registered (`DELETE` on the device registration endpoint) | Do **not** reconnect with the same `app_token` — re-register first |
| `4500` | Reserved for server-side errors | Defined, not currently raised explicitly |
| `1000` / `1001` | Normal closure | Do not auto-reconnect |
| *(other)* | Abnormal closure (network drop, restart, proxy timeout) | Reconnect with backoff |

### 2.3 Client → Server frames

| `type` | Fields | Effect |
|---|---|---|
| `ping` | — | Server replies `{"type": "pong"}`. Application-level heartbeat. |
| `notification_ack` | `notification_id` (uuid string) | Marks that notification `READ` **iff** it belongs to this user and is currently `DELIVERED`. No-op otherwise (wrong owner, unknown id, already read, still `PENDING`). |
| *(anything else / malformed JSON)* | — | Silently ignored. |

```json
{"type": "ping"}
{"type": "notification_ack", "notification_id": "b1c2d3e4-0000-0000-0000-000000000000"}
```

### 2.4 Server → Client frames

| `type` | Payload | When |
|---|---|---|
| `pong` | — | Reply to `ping` |
| `notification` | rich or lean shape (§2.5) | New/pending notification — see `event` field for which |

```json
{"type": "pong"}
{"type": "notification", "payload": { /* see §2.5 */ }}
```

`payload.event` distinguishes *why* the frame was sent:

| `event` | When |
|---|---|
| `new_notification` | An `in_app` `Notification` row was just created |
| `push_notification` | A `push`-channel `Notification` transitioned to `sent`/`delivered` |
| `pending_flush` | Sent right after connecting, for notifications created while offline (capped at the oldest 50 unread) |

### 2.5 Payload shape

Decided **per connection** by `scope["platform"]`, not per notification (a browser tab
and a phone can each want a different shape for the exact same push).

**Rich shape** — `platform` is `None` (plain `token`/`access_token` connection, no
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

**Lean shape** — `platform` is set (`android`/`ios`/`web` — any app_token/device
connection, including a web push subscription):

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

Differences: `message`→`body`; `user`/`read` dropped (recipient is implicit in delivery
group; lean shape carries no read-state); `related_entity_type`/`related_entity_id`/
`metadata` nest under `data`.

---

## 3. Device Registration API

Registers/de-registers a device for the `app_token` WS credential. Plain REST — one
round-trip, not a socket (`apps/users/views.py::DeviceRegistrationView`).

### `POST /api/v1/users/devices/`

Register a device (or re-register an existing `device_id` — updates in place and mints a
fresh token).

**Request**

```json
{ "device_id": "string", "platform": "android|ios|web" }
```

**Response `200 OK`**

```json
{ "id": "<uuid>", "device_id": "string", "app_token": "<token>" }
```

**Response `400 Bad Request`** — missing/invalid `device_id` or `platform`

```json
{ "error": "device_id and a valid platform (android|ios|web) are required" }
```

`app_token` is opaque, deliberately long-lived (no `exp` claim) — store it and reuse
until the device re-registers (reinstall/rotation), not on a refresh timer.

### `DELETE /api/v1/users/devices/<device_id>/`

De-register a device: deletes its `DeviceRegistration` row, revokes the `app_token` (it
stops authenticating on the next WS connect attempt), and force-closes any currently
open `ws/events/` connection for that device (close code `4002`).

`device_id` may also be supplied in the request body against `DELETE /api/v1/users/devices/`
(no path segment) — both forms are accepted.

**Response `204 No Content`** — success, empty body

**Response `400 Bad Request`** — `device_id` missing from both path and body

```json
{ "error": "device_id is required" }
```

**Response `404 Not Found`** — no matching registration for this user

```json
{ "error": "not_found" }
```

---

## 4. Notification REST API

Base path: `/api/v1/notifications/api/` (`apps/notifications/api/views.py`).

### `GET /` — list notifications

Paginated (see [pagination envelope](#pagination-envelope)). Query params:

| Param | Meaning |
|---|---|
| `notification_type` | Filter to one type (see [§6](#6-enum-reference)) |
| `limit` | Page size (default 10, max 100) |
| `paginate` | `false` to disable pagination and return a plain array |

**Response `200 OK`** (paginated envelope, `results` = array of):

```json
{
  "id": "<uuid>",
  "user": "<uuid>",
  "title": "string",
  "message": "string",
  "notification_type": "task_assignment",
  "created_at": "2026-07-23T10:30:00Z",
  "read": false,
  "related_entity_type": "workflow_transaction",
  "related_entity_id": "<uuid>",
  "metadata": {}
}
```

### `GET /unread/` — list unread notifications

Same shape and query params as above, filtered to `status=delivered` (i.e. not yet
read).

### `GET /unread/count/`

| Param | Meaning |
|---|---|
| `notification_type` | Optional — if given, `type_breakdown` is omitted and `count` is scoped to that type |

**Response `200 OK`**

```json
{
  "count": 7,
  "type_breakdown": { "task_assignment": 4, "workflow_approval": 3 }
}
```

### `PUT /<uuid:pk>/read/` — mark one notification read

**Response `204 No Content`** — success

**Response `404 Not Found`**

```json
{ "error": "Notification not found" }
```

### `PUT /read-all/` — mark all of the caller's notifications read

**Response `200 OK`**

```json
{ "count": 12 }
```

### `POST /test/` — send a test notification

**Request** (both fields optional)

```json
{ "notification_type": "custom", "channel": "in_app" }
```

**Response `200 OK`**

```json
{ "success": true, "notification_id": "<uuid>" }
```

---

## 5. Notification Preferences API

`NotificationPreferenceViewSet` — one row per `notification_type` per user, auto-created
on first access. Only `GET`/`PUT`/`PATCH` are allowed (no create/delete — rows are
managed implicitly).

> **Route ordering note**: `preferences/global-status/` is registered ahead of
> `preferences/<uuid:pk>/` in the urlconf specifically so `"global-status"` isn't parsed
> as a UUID.

### `GET /preferences/` — list all preference rows

Paginated. Auto-creates a default row (`channels: [in_app, email]`, `frequency:
immediate`, `enabled: true`) for any `notification_type` the user doesn't have yet.

**Response `200 OK`** (paginated envelope, `results` = array of):

```json
{
  "id": "<uuid>",
  "user": "<uuid>",
  "notification_type": "task_assignment",
  "channels": { "in_app": true, "email": true, "sms": false, "push": false },
  "frequency": "immediate",
  "enabled": true
}
```

### `GET /preferences/<uuid:pk>/` — retrieve one

Same shape as above, single object.

### `PUT`/`PATCH /preferences/<uuid:pk>/` — update one

**Request** (all fields optional; `channels` is a merge-patch — only listed keys change)

```json
{
  "channels": { "email": false },
  "frequency": "daily",
  "enabled": true
}
```

**Response `200 OK`** — the full updated preference object (same shape as GET)

### `PATCH /preferences/<uuid:pk>/channels/` — merge-patch just the channel flags

**Request** (all fields optional)

```json
{ "in_app": true, "email": false, "sms": false, "push": true }
```

**Response `200 OK`** — the full updated preference object

### `GET /preferences/global-status/` — aggregate status across all types

**Response `200 OK`**

```json
{
  "status": "partial",
  "total": 23,
  "enabled_count": 18,
  "channels": { "in_app": "enabled", "email": "partial", "sms": "disabled", "push": "disabled" }
}
```

`status`/per-channel status is `enabled` (all rows on), `disabled` (all rows off), or
`partial` (mixed).

### `PUT /preferences/global-status/` — bulk merge-patch channels across every type

**Request** (all fields optional — unlisted channels are left unchanged on every row)

```json
{ "in_app": true, "push": false }
```

**Response `204 No Content`** — success, empty body

---

## Pagination envelope

Every list endpoint above (unless `?paginate=false`) returns:

```json
{
  "count": 42,
  "limit": 20,
  "next": "http://.../?limit=20&page=2",
  "previous": null,
  "results": [ /* ... */ ]
}
```

---

## 6. Enum Reference

**`notification_type`** (`NotificationType`):
`task_assignment`, `task_assignment_sso`, `task_reminder`, `task_escalation`,
`task_completion`, `workflow_approval`, `workflow_rejection`, `workflow_completion`,
`workflow_cancellation`, `comment_added`, `sla_breach`, `delegation`,
`transfer_status_update`, `schedule_activity_generated`, `schedule_activity_due`,
`schedule_activity_overdue`, `one_off_activity_created`, `unauthorized_asset_movement`,
`vehicle_movement_checkout`, `vehicle_movement_checkin`, `document_download`,
`report_download`, `report_generation_failed`, `custom`

**`channel`** / preference channel keys (`NotificationChannel`): `in_app`, `email`,
`sms`, `push`

**`frequency`** (`NotificationFrequency`): `immediate`, `hourly`, `daily`, `weekly`

**Notification `status`** (`NotificationStatus`, internal — drives `read`/delivery
state, not directly settable via API): `pending`, `sent`, `delivered`, `read`, `failed`

**`platform`** (`DevicePlatform`, device registration): `android`, `ios`, `web`
