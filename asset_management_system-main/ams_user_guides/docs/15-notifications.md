# Notifications

**Module:** Notifications &nbsp;|&nbsp; **Audience:** All Users

---

## Table of Contents

- [Overview](#overview)
- [Notification Center](#notification-center)
  - [The Bell Panel](#the-bell-panel)
  - [The Notifications Page](#the-notifications-page)
  - [What Happens When You Click a Notification](#what-happens-when-you-click-a-notification)
- [Notification Types](#notification-types)
- [Notification Preferences](#notification-preferences)
- [How Your Preferences Are Applied](#how-your-preferences-are-applied)
- [Delivery Channels](#delivery-channels)
- [Frequency Options](#frequency-options)

---

## Overview

AMS keeps users informed about workflow actions, task assignments, SLA breaches, audits, schedule activities, RFID movements and downloads. Each event produces a **notification** for the person it concerns. You control, **per notification type**, whether you want it and through which channels.

**Why it matters:** approvals and audits have deadlines (SLA, due dates). The bell and email are how the system tells the right person that something is waiting for them, so keeping at least *In-App* switched on for the types you act on avoids missed work.

---

## Notification Center

### The Bell Panel

**Path:** Click the **bell icon** in the header (tooltip *Notifications*)

The red badge on the bell is your **unread count**. It refreshes automatically every 30 seconds, so a new notification can take up to half a minute to appear without reloading the page. Clicking the bell opens a panel with:

| Element | Description |
|---|---|
| **Notifications** header | Two icons: **Mark all as read** and **Notification settings** (gear; opens [Notification Preferences](#notification-preferences)) |
| **Notification Summary** | Unread count per type (for example *Task Assignment 3*), shown when you have unread items |
| **List** | Your latest **unread** notifications (up to 10), newest first. Each shows an icon, a **title**, the **message** and how long ago it arrived (for example "5 minutes ago"). Unread items have a shaded background. |
| **View all notifications** | Opens the full page below |
| Empty / error states | "No new notifications" or "Unable to load notifications" |

### The Notifications Page

**Path:** Bell → **View all notifications** &nbsp;|&nbsp; **URL:** `/notifications`

The full history (read and unread), 10 per page with a page selector at the bottom.

| Element | Description |
|---|---|
| **Mark all as read** (icon, top right) | Marks every notification as read |
| **Filter by Type** | A drop-down listing **All Notifications** and each type you have unread items for, with a count. It is hidden when you only have one type. |
| **Summary cards** | **Total Unread**, plus cards for the first two types with unread items |
| **List** | Title (bold while unread), message, time ago. Icons: red for errors, amber for warnings, green for success, blue task icon for task assignment / reminder / escalation, blue info icon for the rest |
| Empty / error states | "No notifications found" or "Error loading notifications" |

> **Note:** the type breakdown and filter are based on your **unread** items. Once you read everything, the filter and summary cards disappear until new notifications arrive.

### What Happens When You Click a Notification

Clicking always marks it as **read**. Then, depending on its kind:

| Notification | Result |
|---|---|
| **Report Download** / **Document Download** | The file starts downloading from a secure (signed) link. If the download fails, request the report or document again. |
| Related to an **approval task**, **workflow transaction** or **workflow template** | Opens that item |
| Related to an **audit** (bell panel only) | Opens **Pending Audits** |
| Anything else | You stay on the current page; the message itself is the information |

---

## Notification Types

Names are as displayed in [Notification Preferences](#notification-preferences). Types the screen has no label for appear there in lowercase (for example "audit assignment").

| Type | Trigger Event |
|---|---|
| **Task Assignment** | An approval task is assigned to you |
| **Task Assignment (SSO)** | Same as above for organizations with SSO enabled; the email carries approve / decline links |
| **Task Reminder** | SLA reminder for a pending approval task |
| **Task Escalation** | A task is escalated to you due to SLA breach |
| **Task Completion** | An approval task you created is completed |
| **Workflow Approved** | A workflow item you submitted is approved |
| **Workflow Rejected** | A workflow item you submitted is rejected |
| **Workflow Completed** | An entire workflow you're involved in is completed |
| **Workflow Cancelled** | A workflow is cancelled |
| **Comment Added** | A comment is added to a workflow or task you're involved in |
| **SLA Breach** | An approval task has breached its SLA |
| **Delegation** | An approval delegation is created or expired that affects you |
| **Transfer Status Update** | The status of an asset transfer **you created** changes (for example when an RFID gate movement or an approval advances it) |
| **Audit Assignment** | You are assigned as **auditor** of an audit request (also when the auditor is changed to you). Complete it from Audit → Pending Audits. |
| **Audit Re-verification** | An audit moves to *Pending Re-verifier* and you are its re-verifier |
| **Schedule Activity Generated** | A new activity is generated from a schedule you're assigned to |
| **Schedule Activity Due** | An activity you're assigned to is approaching its due date |
| **Schedule Activity Overdue** | An activity you're assigned to is past its due date |
| **One-off Activity Created** | A one-off activity is assigned to you |
| **Document Download** | A document download you requested is ready |
| **Report Download** | A report export you requested is ready |
| **Report Generation Failed** | A report export you requested has failed |
| **Unauthorized Asset Movement** | An asset **assigned to you** was scanned at an RFID gate reader with no open Transfer/Activity expecting that movement |
| **Vehicle Movement Checkout** | A vehicle movement you are accountable for was matched and checked out at an RFID exit reader (the transfer's creator, or the user assigned to the activity) |
| **Vehicle Movement Checkin** | The same, matched and checked in at an RFID entry reader (also sent to the custodian the vehicle is handed to) |
| **Custom** | A generic message not tied to one of the specific events above |

For how the RFID events arise, see [RFID Management](09-rfid-management.md#rfid-driven-notifications).

---

## Notification Preferences

**Path:** Bell → gear icon (*Notification settings*) &nbsp;|&nbsp; **URL:** `/notification-preferences` (breadcrumb: Dashboard › Notification Preferences)

There is no menu entry in the sidebar for this page; reach it from the bell or the URL. The page header shows how many types are on (in the form "X/Y types enabled") and has two parts.

### 1. Delivery Channels (all notifications)

Four switches (**In-App**, **Email**, **SMS**, **Push**) that turn a channel on or off for **every** type at once. A channel showing a **Mixed** badge is on for some types and off for others; switching it on sets it for all. A toast confirms, for example "Email disabled for all notifications".

**Why:** a quick way to say "never email me" or "only tell me in the app" without visiting 20+ rows.

### 2. Notification Types

A table, sorted by name, with one row per type:

| Column | Control | Meaning |
|---|---|---|
| **Notification** | Name | The type (see [Notification Types](#notification-types)) |
| **In-App / Email / SMS / Push** | Checkbox each | Channels used for this type |
| **Frequency** | Drop-down | Immediate, Hourly, Daily, Weekly (see [Frequency Options](#frequency-options)) |
| **Enabled** | Switch | Master on/off for the type; disabled rows are dimmed |

Changes **save instantly** when you click (there is no Save button); an error toast ("Failed to update channel…") appears if saving fails. Use the pager at the bottom (10, 20 or 50 rows) to see all types.

**Defaults** for a type you have never changed: **Enabled**, channels **In-App + Email**, frequency **Immediate**.

---

## How Your Preferences Are Applied

Understanding what the switches really do prevents surprises:

1. **Enabled off = opt-out.** If you turn a type off, **no notification of that type is created for you at all**, not even in the bell. You will not be able to see it later either.
2. **Channels are created one by one.** If you un-tick **In-App** for a type (but leave Email), the item will **not** appear in the bell. Keep In-App on for anything you need to act on.
3. **In-App notifications appear immediately**, whatever the Frequency.
4. **Email** is sent in the background right after the event when Frequency is **Immediate**.
5. Preferences apply to you only; they never change what other users receive.

---

## Delivery Channels

| Channel | Description | Status in this release |
|---|---|---|
| **In-App** | Notification appears in the bell panel and on the Notifications page | Working |
| **Email** | Sent to the user's registered email address | Working |
| **SMS** | Intended as a text message to the user's phone | **Not yet delivered.** The system records the attempt but no SMS gateway is connected |
| **Push** | Intended as a device/browser push | **Not yet delivered.** The system records the attempt but no push service is connected |

> **Note:** you can still tick SMS and Push (so your choice is stored for when they are enabled), but today only **In-App** and **Email** reach you. Email delivery also depends on your organization's mail configuration and on your registered email address being correct.

---

## Frequency Options

| Frequency | Intended meaning |
|---|---|
| **Immediate** | Sent as soon as the event occurs |
| **Hourly** | Hourly digest |
| **Daily** | Daily digest |
| **Weekly** | Weekly digest |

**What actually happens today:** digest batching is **not implemented**. For Email, **Immediate** is dispatched straight away; for **Hourly / Daily / Weekly** the email is not sent immediately but is picked up by a background sweep that runs every 30 minutes and sends anything pending for more than 15 minutes, so it arrives about 15–45 minutes later, **individually, not combined into a digest**. In-App notifications are never delayed.

> **Tip:** use **Immediate** for time-critical types (task assignments, SLA breaches, audit assignments). Prefer switching a type's **Email** channel off over relying on Daily/Weekly if you want less mail.

---

**Related:** [Getting Started](01-getting-started.md) · [Workflow Management](11-workflow-management.md) · [Schedule & Activity Management](07-schedule-activity-management.md) · [RFID Management](09-rfid-management.md) · [Audit Management](06-audit-management.md)
