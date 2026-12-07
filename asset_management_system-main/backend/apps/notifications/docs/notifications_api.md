# Notifications API — Frontend Integration Guide

## Overview

The Notifications API provides endpoints for:
- Listing and reading in-app notifications
- Managing per-type notification preferences (channels, frequency, enabled/disabled)
- Toggling individual delivery channels per preference
- Querying the global channel state and bulk-toggling channels across all notification types

---

## Base URL

```
/api/v1/notifications/api/
```

All paths in this document are relative to the base URL.

---

## Authentication

Every endpoint requires a valid session token. Include the `Authorization` header on all requests:

```
Authorization: Token <token>
```

Unauthenticated requests return `401 Unauthorized`.

---

## Enumerations

### `NotificationType`

| Value | Label |
|-------|-------|
| `task_assignment` | Task Assignment |
| `task_assignment_sso` | Task Assignment (SSO) |
| `task_reminder` | Task Reminder |
| `task_escalation` | Task Escalation |
| `task_completion` | Task Completion |
| `workflow_approval` | Workflow Approved |
| `workflow_rejection` | Workflow Rejected |
| `workflow_completion` | Workflow Completed |
| `workflow_cancellation` | Workflow Cancelled |
| `comment_added` | Comment Added |
| `sla_breach` | SLA Breach |
| `delegation` | Delegation |
| `schedule_activity_generated` | Schedule Activity Generated |
| `schedule_activity_due` | Schedule Activity Due |
| `schedule_activity_overdue` | Schedule Activity Overdue |
| `one_off_activity_created` | One-off Activity Created |
| `document_download` | Document Download |
| `report_download` | Report Download |
| `report_generation_failed` | Report Generation Failed |
| `custom` | Custom |

### `NotificationChannel`

| Value | Description |
|-------|-------------|
| `in_app` | In-app bell/feed notification |
| `email` | Email delivery |
| `sms` | SMS delivery |
| `push` | Push notification |

### `NotificationFrequency`

| Value | Description |
|-------|-------------|
| `immediate` | Deliver as soon as triggered |
| `hourly` | Batch and deliver once per hour |
| `daily` | Batch and deliver once per day |
| `weekly` | Batch and deliver once per week |

### Aggregate state values

Used in `GlobalStatusResponse.status` and in each entry of `GlobalStatusResponse.channels`:

| Value | Meaning |
|-------|---------|
| `enabled` | All records in scope have this flag active |
| `disabled` | No records in scope have this flag active |
| `partial` | Some records have it active, others do not |

> `partial` is always **read-only** — it is a computed observation, never a valid input.

---

## Data Types (TypeScript)

```ts
type NotificationType =
  | 'task_assignment' | 'task_assignment_sso' | 'task_reminder'
  | 'task_escalation' | 'task_completion'
  | 'workflow_approval' | 'workflow_rejection'
  | 'workflow_completion' | 'workflow_cancellation'
  | 'comment_added' | 'sla_breach' | 'delegation'
  | 'schedule_activity_generated' | 'schedule_activity_due'
  | 'schedule_activity_overdue' | 'one_off_activity_created'
  | 'document_download' | 'report_download'
  | 'report_generation_failed' | 'custom';

type NotificationFrequency = 'immediate' | 'hourly' | 'daily' | 'weekly';

/** Computed aggregate — always read-only */
type AggregateState = 'enabled' | 'disabled' | 'partial';

interface ChannelFlags {
  in_app: boolean;
  email:  boolean;
  sms:    boolean;
  push:   boolean;
}

/** Partial version used for channel update requests — all fields optional */
type ChannelFlagsPartial = Partial<ChannelFlags>;

// A single notification item (read-only)
interface Notification {
  id: string;                        // UUID
  user: string;                      // User UUID
  title: string;
  message: string;
  notification_type: NotificationType;
  created_at: string;                // ISO 8601
  read: boolean;
  related_entity_type: string | null;
  related_entity_id: string | null;
  metadata: Record<string, unknown> | null;
}

// A single preference record
interface NotificationPreference {
  id: string;                        // UUID
  user: string;                      // User UUID
  notification_type: NotificationType;
  channels: ChannelFlags;
  frequency: NotificationFrequency;
  enabled: boolean;
}

interface GlobalStatusResponse {
  /** Aggregate of the preference.enabled field across all types */
  status: AggregateState;
  total: number;
  enabled_count: number;
  /** Per-channel aggregate — whether each channel is on across all preference types */
  channels: {
    in_app: AggregateState;
    email:  AggregateState;
    sms:    AggregateState;
    push:   AggregateState;
  };
}
```

---

## Endpoint Reference

---

### Notifications

---

#### `GET /`
**List notifications for the current user.**

Supports pagination and filtering by `notification_type`.

**Query parameters**

| Param | Type | Description |
|-------|------|-------------|
| `notification_type` | `NotificationType` | Filter by type |
| `page` | `number` | Page number |
| `page_size` | `number` | Items per page |

**Response `200 OK`**
```json
{
  "count": 42,
  "next": "/api/v1/notifications/api/?page=2",
  "previous": null,
  "results": [
    {
      "id": "b1c2d3e4-...",
      "user": "a0b1c2d3-...",
      "title": "Task assigned to you",
      "message": "You have been assigned to approve Asset Transfer #1234.",
      "notification_type": "task_assignment",
      "created_at": "2026-06-04T10:30:00Z",
      "read": false,
      "related_entity_type": "workflow_transaction",
      "related_entity_id": "f1e2d3c4-...",
      "metadata": { "workflow_id": "f1e2d3c4-..." }
    }
  ]
}
```

---

#### `GET /unread/`
**List unread notifications.**

Same shape as `GET /` but only returns notifications with status `delivered` (not yet read). Supports the same query params.

---

#### `GET /unread/count/`
**Get the unread notification count.**

Optionally filtered by type. Uses a single optimised DB query for type breakdown.

**Query parameters**

| Param | Type | Description |
|-------|------|-------------|
| `notification_type` | `NotificationType` | Scope count to a single type |

**Response `200 OK` — without filter**
```json
{
  "count": 7,
  "type_breakdown": {
    "task_assignment": 3,
    "workflow_approval": 2,
    "comment_added": 2
  }
}
```

**Response `200 OK` — with `?notification_type=task_assignment`**
```json
{
  "count": 3,
  "type_breakdown": {}
}
```

---

#### `PUT /<uuid:pk>/read/`
**Mark a single notification as read.**

**Response `204 No Content`** — success.  
**Response `404 Not Found`** — notification does not exist or belongs to another user.

---

#### `PUT /read-all/`
**Mark all of the current user's notifications as read.**

**Response `200 OK`**
```json
{ "count": 7 }
```
`count` is the number of notifications that were updated.

---

### Preferences

Preferences are automatically created for every `NotificationType` the first time `GET preferences/` is called. There is always exactly one preference record per notification type per user.

---

#### `GET /preferences/`
**List all notification preferences for the current user.**

Auto-creates any missing preference records with defaults (`in_app + email`, `immediate`, `enabled: true`) before responding.

**Response `200 OK`**
```json
[
  {
    "id": "c3d4e5f6-...",
    "user": "a0b1c2d3-...",
    "notification_type": "task_assignment",
    "channels": {
      "in_app": true,
      "email": true,
      "sms": false,
      "push": false
    },
    "frequency": "immediate",
    "enabled": true
  },
  {
    "id": "d4e5f6a7-...",
    "user": "a0b1c2d3-...",
    "notification_type": "workflow_approval",
    "channels": {
      "in_app": true,
      "email": false,
      "sms": false,
      "push": false
    },
    "frequency": "daily",
    "enabled": true
  }
]
```

---

#### `GET /preferences/<uuid:pk>/`
**Retrieve a single preference by ID.**

**Response `200 OK`** — single `NotificationPreference` object (same shape as above).  
**Response `404 Not Found`** — unknown ID or belongs to another user.

---

#### `PUT /preferences/<uuid:pk>/`
**Full update of a preference.**

All fields (`channels`, `frequency`, `enabled`) are optional in the body — any field omitted keeps its current value. `id`, `user`, and `notification_type` are always read-only and ignored if sent.

**Request body**
```json
{
  "channels": {
    "in_app": true,
    "email": true,
    "sms": false,
    "push": false
  },
  "frequency": "daily",
  "enabled": true
}
```

**Response `200 OK`** — updated `NotificationPreference` object.

---

#### `PATCH /preferences/<uuid:pk>/`
**Partial update of a preference.**

Same as `PUT` but intended for single-field updates. Send only the fields you want to change.

**Example — disable a preference**
```json
{ "enabled": false }
```

**Example — change frequency only**
```json
{ "frequency": "weekly" }
```

**Response `200 OK`** — updated `NotificationPreference` object.

---

#### `PATCH /preferences/<uuid:pk>/channels/`
**Merge-patch channel flags for a single preference.**

Dedicated channel toggle endpoint. Send only the channel(s) you want to change — **unlisted channels are not modified**.

**Minimal example — turn off email only**
```json
{ "email": false }
```
`in_app`, `sms`, and `push` remain whatever they currently are.

**Full example**
```json
{
  "in_app": true,
  "email": false,
  "sms": false,
  "push": false
}
```

**Response `200 OK`** — full updated `NotificationPreference` object
```json
{
  "id": "c3d4e5f6-...",
  "user": "a0b1c2d3-...",
  "notification_type": "task_assignment",
  "channels": {
    "in_app": true,
    "email": false,
    "sms": false,
    "push": false
  },
  "frequency": "immediate",
  "enabled": true
}
```

**Validation error `400 Bad Request`**
```json
{ "email": ["Must be a valid boolean."] }
```

---

#### `GET /preferences/global-status/`
**Aggregate channel and enabled state across all preference types.**

Returns two layers of state:

1. **`status`** — aggregate of the `enabled` field across every preference type  
   - `enabled` → every type has `enabled: true`  
   - `disabled` → every type has `enabled: false`  
   - `partial` → some types are individually disabled (e.g. user toggled specific types off)

2. **`channels`** — per-channel aggregate: whether each channel is active across all preference types  
   - `enabled` → that channel is on for every notification type  
   - `disabled` → that channel is off for every notification type  
   - `partial` → that channel is on for some types and off for others

**Response `200 OK`**
```json
{
  "status": "partial",
  "total": 20,
  "enabled_count": 14,
  "channels": {
    "in_app": "enabled",
    "email": "partial",
    "sms": "disabled",
    "push": "disabled"
  }
}
```

**How to read this response on the settings page:**

| Field | UI meaning |
|-------|-----------|
| `status = "enabled"` | Master toggle → ON |
| `status = "disabled"` | Master toggle → OFF |
| `status = "partial"` | Master toggle → indeterminate (some types off individually) |
| `channels.email = "enabled"` | "Email" global switch → ON |
| `channels.email = "disabled"` | "Email" global switch → OFF |
| `channels.email = "partial"` | "Email" global switch → indeterminate |

---

#### `PUT /preferences/global-status/`
**Bulk-apply channel flags across all notification types.**

This is the **global channel toggle**. Each channel flag is optional — only the channels you include are updated. Unlisted channels are left exactly as they are (`null` / not sent = no change).

**Request body** — all fields optional
```json
{
  "in_app": true,
  "email": true,
  "sms": false,
  "push": false
}
```

**Minimal example — enable email globally**
```json
{ "email": true }
```
Every notification type will have `email` added to its channel list. `in_app`, `sms`, and `push` on each type remain unchanged.

**Minimal example — disable sms globally**
```json
{ "sms": false }
```

**Response `204 No Content`** — all matching preference records updated.

**Validation error `400 Bad Request`** — if a channel value is not a boolean:
```json
{ "email": ["Must be a valid boolean."] }
```

> **Note:** This endpoint updates only the `channels` list on each preference. It does **not** change the `enabled` field. To disable a specific notification type entirely, use `PATCH /preferences/<pk>/` with `{"enabled": false}`.

---

## How `status` vs `channels` relate

```
preferences/global-status/ response
├── status             ← aggregate of preference.enabled (one flag per type)
│   ├── "enabled"      all 20 types have enabled: true
│   ├── "disabled"     all 20 types have enabled: false
│   └── "partial"      some types disabled individually → drives the indeterminate master toggle
└── channels
    ├── in_app         ← aggregate of whether in_app is in each type's channels list
    ├── email          ← aggregate of email channel
    ├── sms            ← aggregate of sms channel
    └── push           ← aggregate of push channel
```

These two axes are independent. A type can have `enabled: true` but zero channels (receives nothing), or `enabled: false` with channels set (channels preserved but suppressed).

---

## Status Codes Reference

| Code | Meaning |
|------|---------|
| `200 OK` | Successful read or update returning a body |
| `204 No Content` | Successful update with no response body |
| `400 Bad Request` | Validation error — see response body for field-level detail |
| `401 Unauthorized` | Missing or invalid auth token |
| `404 Not Found` | Resource does not exist or is not owned by the caller |

---

## Integration Patterns

### Preferences settings page (initial load)

```ts
const [globalStatus, preferences] = await Promise.all([
  api.get<GlobalStatusResponse>('preferences/global-status/'),
  api.get<NotificationPreference[]>('preferences/'),
]);
```

### Global channel toggle (e.g. "Enable email for everything")

```ts
async function setChannelGlobally(channel: keyof ChannelFlags, value: boolean) {
  await api.put('preferences/global-status/', { [channel]: value });
}

// Turn email ON globally
await setChannelGlobally('email', true);

// Turn SMS OFF globally
await setChannelGlobally('sms', false);
```

### Render global channel toggle state

```ts
function channelToggleProps(channel: keyof ChannelFlags, status: GlobalStatusResponse) {
  const state = status.channels[channel];
  return {
    checked: state === 'enabled',
    indeterminate: state === 'partial',
    disabled: false,
  };
}
```

### Master enable/disable toggle (drives per-type `enabled` field, not channels)

The global `status` field reflects the `enabled` flag on each preference type. To disable all notifications for a user without touching their channel configuration:

```ts
async function disableAllTypes() {
  // PATCH each type's enabled flag — or use the individual preference endpoint
  const prefs = await api.get<NotificationPreference[]>('preferences/');
  await Promise.all(
    prefs.map(p => api.patch(`preferences/${p.id}/`, { enabled: false }))
  );
}
```

> There is intentionally no single-call "disable all types" endpoint — disabling by channel (`PUT global-status/`) is the preferred bulk action. Per-type `enabled` is meant for individual opt-outs.

### Per-row preference toggle (the `enabled` switch on a single row)

```ts
async function togglePreference(id: string, enabled: boolean) {
  return api.patch<NotificationPreference>(`preferences/${id}/`, { enabled });
}
```

After this call, re-fetch `global-status/` to refresh the top-level `status` indicator (it may have moved to `partial`).

### Per-channel checkbox in a preference row

```ts
async function setChannel(
  id: string,
  channel: keyof ChannelFlags,
  value: boolean,
) {
  return api.patch<NotificationPreference>(
    `preferences/${id}/channels/`,
    { [channel]: value },
  );
}
```

### Mark a notification read on click

```ts
async function markRead(notificationId: string) {
  await api.put(`${notificationId}/read/`);
}
```

### Polling the unread badge count

```ts
async function getUnreadCount(): Promise<number> {
  const data = await api.get<{ count: number }>('unread/count/');
  return data.count;
}
```

---

## Preference Defaults (auto-created)

When `GET preferences/` is first called for a user, the backend creates preference records for every notification type with these defaults:

| Field | Default |
|-------|---------|
| `channels.in_app` | `true` |
| `channels.email` | `true` |
| `channels.sms` | `false` |
| `channels.push` | `false` |
| `frequency` | `immediate` |
| `enabled` | `true` |

---

## Notes

- `notification_type`, `id`, and `user` are **always read-only** on preference objects — the backend ignores these if included in a write request.
- `PATCH /preferences/<pk>/channels/` and `PUT /preferences/global-status/` both use **merge-patch** semantics: channels you omit are never touched.
- `PUT /preferences/global-status/` uses Django `bulk_update` on the loaded queryset. Django model signals (`pre_save`, `post_save`) do **not** fire on these records.
- The `partial` state is a computed observation. It appears on both `status` (some types individually disabled) and on individual `channels` entries (channel active on some types but not all). It cannot be sent as input on any write endpoint.
