# Appendix D — Glossary

**Reference Document** &nbsp;|&nbsp; **Audience:** All Users

---

## Terms & Definitions

| Term | Definition |
|---|---|
| **Active View** | The saved column layout currently applied to a list screen. **Default View** is always available and cannot be deleted; you can create more. See [Grid & Table Customization](19-grid-customization.md) |
| **AMC** | Annual Maintenance Contract — a service agreement for recurring asset maintenance by a vendor |
| **Application Access** | A per-user setting chosen when the user is created. **Enabled** means the user can log in; **Disabled** creates a profile-only user (for example a custodian or auditor name) with no login, invitation or password. Profile-only users cannot be a Reporting Manager |
| **Approval Level** | A stage in a workflow requiring one or more approvals before the workflow advances to the next stage |
| **Approval Task** | An individual approval assignment given to a specific user or role at a particular approval level |
| **Asset Location Mismatch Report** | A report of assets whose last RFID-scanned location does not match their expected (assigned) location. See [Reports](12-reports.md#asset-location-mismatch-report) |
| **Asset Tag** | A unique identifier assigned to each asset, used for physical labeling, barcode/QR code scanning, and system tracking |
| **Asset Tag Template** | A saved label layout (barcode/QR code, text fields, image, printer and sheet settings) designed in the template designer and used to print asset tags. See [Asset Tag Printing](18-asset-tag-printing.md) |
| **Auditor / Re-Verifier** | On an Aided Audit, the **auditor** (Assigned To) performs the verification and an optional **re-verifier** reviews it. Each receives a notification when assigned. See [Audit Management](06-audit-management.md) |
| **Auth0** | The third-party identity provider used by cloud AMS deployments for authentication, SSO, and invitation emails. On-premises deployments use Authentik instead |
| **Authentik** | The identity provider used by on-premises AMS deployments in place of Auth0. It handles sign-in; users are created directly with a password rather than by invitation |
| **Bulk Upload** | The process of importing multiple records simultaneously via a CSV or Excel file |
| **Change Reason** | A mandatory explanation requested when you save changes to some records (for example a user); stored in the record's history for audit |
| **Checklist Template** | A reusable set of questions/tasks that must be completed during activity execution |
| **Condition (Asset)** | A master data classification describing the physical state of an asset (e.g., New, Good, Fair, Poor) |
| **Cost Template** | A reusable set of cost line items used to track expenses during activity execution |
| **Credentials Spreadsheet** | A one-time downloaded file containing an organization name, email and a system-generated or admin-typed password, produced when a user is created directly or an administrator resets a password. It is the only time the password is visible |
| **Custodian** | The user currently responsible for an asset, recorded in the "Assigned To" field |
| **Custom Field** | An extra input added by an administrator to a built-in form (for example an asset's insurance number). Custom fields also appear as optional columns in list screens. See [Custom Forms & Fields](19-custom-forms.md) |
| **Custom Form** | The set of custom sections and fields an administrator defines for an entity such as Asset, Transfer, Disposal, Category, Location or Audit. See [Custom Forms & Fields](19-custom-forms.md) |
| **Custom Role** | A role created by an administrator with chosen permissions and data restrictions; it can be edited, unlike the four system roles (Owner, Admin, User, Member) |
| **Dashboard Widget** | A chart (bar, pie, line or area) that you add to one of your private dashboards, built from a data source, a metric and a grouping. See [Getting Started](01-getting-started.md#dashboard) |
| **Data Access Restriction** | A role setting (Categories, Locations, Status, Departments) that limits which assets a non-Owner/Admin user can see. Restrictions combine with AND, and an empty list hides everything for that dimension. See [User & Role Management](14-user-role-management.md#data-access-restrictions) |
| **Delegation** | The temporary transfer of approval authority from one user (delegator) to another (delegate) for a specified time period |
| **Detection Zone** | A polygon area on a floor plan associated with an RFID reader, used for mislocation detection |
| **EPC ID** | Electronic Product Code identifier — the unique hexadecimal code stored on an RFID tag (16–24 characters) |
| **Escalation** | The automatic re-routing of an approval task to a different user, role, or management level when the original approver does not act within the SLA window |
| **Floor Plan** | A visual representation of a physical space (building floor, warehouse, etc.) uploaded as an image and used for asset positioning |
| **Force-Closure** | Manually completing a Movement Session's checkout or check-in step (with a required comment) when the expected RFID gate scan never arrived |
| **Gate Reader** | An RFID Reader configured as Reader Type **Entry** or **Exit**, the two types that drive automated movement tracking on Transfers and Activities |
| **Grace Period** | A buffer time (in minutes) before an RFID mislocation detection is confirmed and an alert is raised |
| **Grid** | The shared list/table used by most screens, with column chooser, saved views, filters, sorting and paging. See [Grid & Table Customization](19-grid-customization.md) |
| **Invitation (User)** | An email link, valid for 7 days and usable once, that lets a newly added user set a password. Administrators can **Resend Invitation** while it is pending |
| **Last Seen** | The timestamp of the most recent heartbeat received from an RFID Reader; the only reader health indicator AMS tracks — there is no separate online/offline flag |
| **List Master** | A reusable list of options (for example a set of choices) that choice-type custom fields draw from. See [Custom Forms & Fields](19-custom-forms.md#list-masters) |
| **Location Hierarchy** | The structured tree of physical locations: Building → Block → Floor → Zone → Room → Sub Location |
| **Master Data** | Foundational reference data (categories, statuses, locations, departments, etc.) that operational modules depend on |
| **Mislocation** | The detection of an asset outside its expected RFID zone, identified through floor plan positioning and RFID reader data |
| **Movement Session** | A single recorded checkout or check-in step (real or force-closed) linking an RFID gate scan to the Transfer or Activity it advanced |
| **Movement Tracking** | The mode of an RFID-tracked Transfer or Activity: **Asset Tracking** (every asset must be scanned) or **Vehicle Tracking** (scanning the vehicle is enough). See [RFID Management](09-rfid-management.md) |
| **MPTT** | Modified Preorder Tree Traversal — the database technique used for efficient hierarchical data queries (categories, locations) |
| **Multi-Tenant** | An architecture where a single platform instance serves multiple organizations with complete data isolation between them |
| **NBV** | Net Book Value — the current value of an asset calculated as Purchase Value minus Accumulated Depreciation |
| **Notification Center** | The bell icon in the header (unread count, latest unread items, mark all as read, settings) plus the full Notifications page. See [Notifications](15-notifications.md) |
| **Notification Preference** | Your per-notification-type setting for Enabled, channels (In-App, Email, SMS, Push) and Frequency. Turning a type off means no notification of that type is created for you |
| **One-Off Activity** | A standalone activity created independently of a schedule, for non-recurring tasks |
| **Permission** | A single right made of an **action** (add, edit, delete, view, and for some entities execute, manage or override) on an **entity type**. Permissions are granted to roles, never directly to users |
| **Permit** | An official PDF generated automatically when a transfer or disposal is approved or a one-off activity is created, downloadable from the record's detail page. See [Permits](17-permits.md) |
| **RBAC** | Role-Based Access Control — a permission system where access rights are assigned to roles, and roles are assigned to users |
| **Reader-wise Asset Report** | A report showing the vehicles and assets scanned by each Entry/Exit RFID reader (authorized gate-scan movements). See [Reports](12-reports.md#reader-wise-asset-report) |
| **Reporting Manager** | The user's direct manager. Used to route and escalate approvals; the chain is followed up to 8 levels, and only users with application access can be chosen |
| **RFID** | Radio-Frequency Identification — wireless technology using electromagnetic fields to identify and track tags attached to assets |
| **RFID Reader** | A device that reads RFID tags and transmits the data to AMS for asset tracking and movement detection |
| **Role** | A named collection of permissions and data access restrictions assigned to users. Every organization has four system roles (Owner, Admin, User, Member) and may add custom roles |
| **Schedule** | A recurring plan that automatically generates activities at a defined frequency (e.g., every 30 days) |
| **SLA** | Service Level Agreement — the defined time window within which an action (approval, activity) must be completed |
| **Soft Delete** | A deletion method where records are flagged as deleted but retained in the database for historical reference |
| **SSO** | Single Sign-On — an authentication mechanism allowing users to log in once and access multiple systems |
| **Status (Asset)** | A master data classification describing the lifecycle state of an asset (e.g., Active, In Repair, Retired) |
| **Straight-Line Depreciation** | A depreciation method that spreads the depreciable amount (cost minus residual value) evenly over the asset's useful life |
| **Tenant** | An isolated data partition within the multi-tenant platform, typically representing a business unit or subsidiary |
| **Tile** | A small image segment of a floor plan generated for efficient rendering at different zoom levels |
| **Unauthorized Asset Movement** | A gate scan of an asset or vehicle with no open Transfer or Activity expecting that movement. It is recorded, shown in the Unregistered Asset Movement Report, and notifies the asset's assigned user. See [Reports](12-reports.md#unregistered-asset-movement-report) |
| **View (Saved View)** | A named column layout for a list (visible columns, order, widths) saved per user, per list. See **Active View** |
| **Workflow Condition** | A rule that determines whether a workflow template applies to a specific entity based on field values |
| **Workflow Template** | A reusable configuration defining when approvals are triggered, who approves, and what can be modified at each level |
| **Workflow Transaction** | A single running instance of a workflow for a specific entity (e.g., one asset creation going through approvals) |

---

**Back to:** [Index](index.md)
