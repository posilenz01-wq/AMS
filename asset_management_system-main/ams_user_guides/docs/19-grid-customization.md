# Grid & Table Customization

**Module:** Shared UI Pattern &nbsp;|&nbsp; **Audience:** All Users

---

## Table of Contents

- [Overview](#overview)
- [Where It Appears](#where-it-appears)
- [Customizing Columns](#customizing-columns)
  - [Show / Hide Columns](#show-hide-columns)
  - [Reorder Columns](#reorder-columns)
  - [Resize Columns](#resize-columns)
- [Saving & Switching Views](#saving-switching-views)
  - [Creating a View](#creating-a-view)
  - [Switching Views](#switching-views)
  - [Deleting a View](#deleting-a-view)
- [Resetting to Defaults](#resetting-to-defaults)
- [Custom Fields as Columns](#custom-fields-as-columns)
- [Filtering, Sorting and Paging](#filtering-sorting-and-paging)
- [Row Actions](#row-actions)
- [Per-User & Per-Platform Behavior](#per-user-per-platform-behavior)

---

## Overview

Most list screens in AMS (Assets, Transfers, Disposals, Audits, Activities, Schedules, Master Data, Users, Roles, Workflow, Floor Plans, Reports, Bulk Upload, and more) share the same **grid**. Its columns, labels and filters are defined centrally by the system, and **you** can then adapt the layout to your own work: show or hide columns, reorder them, resize them, and save the result as a named **view** so you can switch between different column arrangements for the same list.

**Why it exists:** different roles care about different columns. A finance user wants purchase cost and cost center on the Assets list; a warehouse user wants location and status. Instead of one fixed table, everyone keeps their own layout without affecting anyone else.

There is no separate "grid settings" page; everything is controlled from a toolbar built into each grid.

> **Not every table is a grid.** Small tables inside detail pages and dialogs (for example the **Roles** and **Permissions** tabs on a user, the tabs on a role, the Notification Preferences table or dashboard widgets) are simple tables without these controls.

---

## Where It Appears

**Path:** Any list screen (e.g. Sidebar → **Assets Listing**) &nbsp;|&nbsp; **URL:** any list route, e.g. `/assets`

At the **top right of the table**, above the column headers, you will find:

| Control | Icon | Purpose |
|---|---|---|
| **Active View** drop-down | — | Switch between **Default View** and your saved views for this list |
| **Create New View** | **+** (tooltip *Create New View*) | Saves the current layout as a new named view |
| **Manage Views** | Settings icon (tooltip *Manage Views*; greyed out and tooltip *No custom views available to manage* until you have created one) | Lists your views so you can delete them |
| **Customize Columns** | Columns icon (tooltip *Customize Columns*) | Opens the side drawer to show/hide and reorder columns |

While the grid is still fetching its configuration you see a spinner; if it cannot be loaded, an error banner reads "Failed to load table configuration. Please try again later."

---

## Customizing Columns

Open the **Customize Columns** drawer from the columns icon in the grid toolbar. It slides in from the right and lists every available column for that list, in the order they are currently shown.

### Show / Hide Columns

Tick or untick a column's checkbox in the drawer to add or remove it from the grid. Hidden columns are removed from the table entirely (not just visually collapsed), so hiding unused columns also makes wide tables easier to scan. Many lists intentionally start with only the most useful columns visible (for example on the User List, *Employee ID* and *Invitation Sent At* are available but hidden until you turn them on).

### Reorder Columns

Use the **up/down arrows** next to each column in the drawer to move it earlier or later in the grid. The up arrow is disabled for the first column and the down arrow for the last.

### Resize Columns

Drag the divider at the edge of a column header (tooltip *Drag to resize column*) to widen or narrow it. Widths are kept between **80 and 500 pixels**. There is no width field in the drawer; width is set directly on the table.

> **Note:** column width changes are saved **automatically** about a second after you stop dragging; you do not need to click Save for resizing. Show/hide and reorder changes, by contrast, are **only kept when you click Save Preference**. If you hide columns and navigate away without saving, the change is lost.

---

## Saving & Switching Views

A **view** is a named, saved column layout (which columns are visible, their order, and their widths) for a given list. Every list always has a built-in **Default View** that can't be renamed or deleted.

### Creating a View

1. Arrange the columns the way you want them.
2. Click the **+** (*Create New View*) button. A dialog titled **Create New View** says "Save the current column configuration as a new named view."
3. Type a **View Name** and click **Create** (disabled until the name is not empty). A toast confirms `View "<name>" created successfully` and the new view becomes the active one.

Creating a view **clones the layout of whichever view is currently active**, so you start from your existing setup rather than from the system default.

To save changes you make to a view that already exists, open the **Customize Columns** drawer and click **Save Preference**. A toast reads "Column preferences saved successfully" and the drawer closes. Changes apply to the **active** view only.

### Switching Views

Use the **Active View** drop-down to move between **Default View** and any views you have created. The grid reloads with that view's saved columns, order and widths.

> **Good to know:** AMS does **not** remember which view you used last. Each time you open a list it starts on the Default View again, so choose your view from the drop-down at the start of a session.

### Deleting a View

Click **Manage Views**. The dialog lists **Default View** (always first; its delete icon is disabled and the text reads "Default view cannot be deleted") followed by each of your views, each with a red delete icon. Click **Close** when done. Deleting the view you are currently using returns you to the Default View. A toast confirms `View "<name>" deleted successfully`.

---

## Resetting to Defaults

There are two different resets in the **Customize Columns** drawer. They are not the same action:

| Action | Where | Effect |
|---|---|---|
| **Reset to default** | Circular-arrow icon at the top right of the drawer | Reverts the columns shown on screen to the system default. This is **local only**: nothing is saved until you also click **Save Preference**, and reloading the page brings your saved layout back. |
| **Restore to Defaults** | Button at the bottom of the drawer, below **Save Preference** | Deletes your saved layout for the **current view** on the server and returns to the system default. A toast reads "Column preferences reset to default". |

> **Tip:** if you just want to preview the default layout without losing your saved setup, use the icon and close the drawer without saving. Use **Restore to Defaults** only when you want to permanently discard your saved customization for that view. If someone reports "reset did not stick", they used the icon rather than the button.

---

## Custom Fields as Columns

Any custom field defined for the record type (and not marked hidden) automatically appears as an available column in the **Customize Columns** drawer; no separate setup is needed to make a custom field visible in a grid. Toggle it, reorder it and resize it the same way as any built-in column. Custom fields are defined in [Custom Forms & Fields](19-custom-forms.md).

---

## Filtering, Sorting and Paging

These controls live in the column headers and under the grid. What you can filter by comes from the system's definition of the list, and it differs by column type:

| Header icon | Column kind | How it works |
|---|---|---|
| **Magnifier** | Text | Click it and the header turns into a search box. Type; the list updates after a brief pause. Click the **×** to clear it. |
| **Funnel** | Choice (drop-down), tree (categories/locations), yes/no | Pick one or several values; searchable lists load more options as you scroll. |
| **Funnel** (number) | Number | Choose an operator (**Equals**, **Greater than or equal**, **Less than or equal**, **Greater than**, **Less than**) and type a **Value** |
| **Calendar** | Date | Opens **Filter by <column>** with **From Date** and **To Date**, buttons **Clear** and **Apply** |
| **Funnel** (range) | Number range (used where a column offers a from/to range) | Opens **Filter by <column>** with **From** ("Enter minimum value") and **To**; **Clear** and **Apply** |

A column with an active filter has its icon highlighted. Several filters can be combined (they narrow each other). The **Clear Filters** button found at the top-left of many lists removes all of them.

- **Sorting:** click a column title to sort ascending; click again to reverse. Titles shown as plain text (no sort arrow) cannot be sorted. Sorting also returns you to page 1.
- **Paging:** the pager at the bottom right offers **5, 10, 25, 50 or 100** rows per page. Filtering resets you to page 1, so you never land on an empty page.
- **Your place is kept in the address bar:** page, rows per page, sort and filters are part of the URL, so refreshing the page, pressing Back from a detail page, or sharing the link reopens the same filtered view.
- If nothing matches, the grid says **No records found**.

> **Reports:** the report screens export exactly the columns you currently have visible, in the order you arranged them (including unsaved changes in the drawer). Customize the columns first, then export.

---

## Row Actions

Where a list supports it, the last column, **Actions**, stays pinned to the right edge while you scroll sideways and shows icons for what **your role** permits:

| Icon (tooltip) | Opens |
|---|---|
| **View** | The record's detail page (needs View permission for that module) |
| **Edit** | The edit form (needs Edit permission). On some records it is dimmed with the tooltip **Cannot edit** when the record's state forbids editing |
| **Approvals** | The related approval information, where available |
| **Delete** | A **Confirm Deletion** dialog (shows what will be deleted and cannot be undone), then removes the record |

Some lists add their own icons, for example **Resend Invitation** on the User List. If an icon you expect is missing, your role lacks the matching permission (see [User & Role Management](14-user-role-management.md#permission-configuration)).

---

## Per-User & Per-Platform Behavior

Grid customization is personal to you:

- **Per user:** Your column choices, view names, and layouts are yours alone. Other users on the same list see their own saved layout (or the system default if they haven't customized anything). Nothing you change is shared or applied organization-wide.
- **Per platform:** Web and mobile are tracked separately. If you customize a list's columns on desktop, your mobile layout for that same list is unaffected, and vice versa.
- **Per view:** Preferences (columns, order, width) are stored separately for each view you create, so different views on the same list can look completely different from one another.

---

**Related:** [Getting Started & Navigation](01-getting-started.md) · [Reports](12-reports.md)
