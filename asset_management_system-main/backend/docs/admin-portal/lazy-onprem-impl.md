# Admin-Portal — On-Prem Implementation & Flows

This document explains **how the admin-portal works in an on-prem deployment**: every
tenant lifecycle flow, from creating an organization to serving requests against its
database, and where each piece of state lives.

For the cloud/Azure equivalent see [`lazy-cloud-impl.md`](./lazy-cloud-impl.md). The two
share the same task chain, signals, and runtime connection machinery; they differ only in
how a tenant's database and storage are provisioned.

---

## 1. Concepts

**Admin-portal** is the control plane in `apps/multi_tenancy`. It manages tenants
(`ClientOrganization`), their infrastructure binding, provisioning, and the on-demand
routing of application requests to the correct tenant database. All its routes are mounted
under `admin-portal/api/v1/` (`asset_management_system/urls.py`).

**Deployment mode vs per-tenant provider — two different switches:**

| Switch | Set by | Controls |
|--------|--------|----------|
| `settings.INFRA_PROVIDER` (`onpremise` \| `azure` \| …) | env at boot | Which vault backend, IdP, and auth stack the whole app uses. `is_onprem()` in `apps/core/infrastructure/utils.py`. |
| `InfraProvider.provider` (`CloudProvider` enum) | per organization | How *that tenant's* DB/storage are provisioned. Only `onpremise` and `azure` are implemented. |

In an on-prem deployment `INFRA_PROVIDER=onpremise`, the IdP is **Authentik** (not Auth0),
and the vault backend is **HashiCorp Vault**. Every tenant is `provider=onpremise`.

**"Lazy" provisioning (the name of these files):** a tenant's Django database connection is
**never** configured at boot. It is built **on demand** the first time a request (or task)
needs it — credentials are fetched from the vault, cached, and registered as a dynamic
Django connection alias. See [§8](#8-runtime--lazy-tenant-database-connection).

**On-prem philosophy:** on-prem does **not** provision cloud infrastructure. The admin
supplies connection details for an **existing** PostgreSQL server and a MinIO/S3 bucket in
the create form. Provisioning then *binds* to that infrastructure: it **creates the
database if it does not exist**, verifies connectivity, and stores the credentials. Nothing
is torn down or spun up in a cloud.

---

## 2. Where state lives — admin DB vs Vault

A hard rule (`apps/multi_tenancy/services/onprem.py` module docstring): **no secret ever
touches the admin database.** Secrets live only in the vault.

**Admin (default) database** — non-secret metadata:

| Model | Holds |
|-------|-------|
| `AdminUser` | Portal admin identity, `auth0_user_id` (the IdP subject; named for legacy reasons, holds the Authentik id on-prem). |
| `ClientOrganization` | Tenant metadata: `name`, `slug`, `organization_id` (IdP org id), `is_active`, `provisioning_status`, timestamps, profile, logo metadata, migration-lock fields. |
| `InfraProvider` | One-to-one with the org. `provider`, `region`, and `resources` (JSON) holding **non-secret** DB/storage metadata: DB `host`/`port`/`database_name`/`engine`/`provisioned`; storage `endpoint`/`bucket_name`/`secure`/`region`/`provisioned`/`auto_provisioned`. |
| `ConnectionConfiguration` | One-to-one with the org. `database_key_vault_uri` and `storage_key_vault_uri` — pointers *into* the vault, not the creds themselves. |
| `ClientAdminUser` | Maps an `AdminUser` to a `ClientOrganization`. |
| `ProvisioningStep` | One row per provisioning step, with status/error/retry (see [§10](#10-provisioning-status-signals--audit)). |

**HashiCorp Vault** — all secrets, keyed by org id:

| Secret name | Written by | Contents |
|-------------|-----------|----------|
| `tenant-provisioning-input-<org_id>` | create/edit view (on-prem only) | **Transient.** The raw create-form `resources` dict **including the DB password and storage keys**. Consumed by the provisioning tasks. |
| `tenant-django-database-<org_id>` | `bind_onprem_database` | **Canonical** per-tenant DB creds (`DjangoDatabaseConfig`: `NAME/USER/PASSWORD/HOST/PORT/ENGINE`). Same name/shape as the cloud path. |
| `tenant-<provider>-storage-<org_id>` | `configure_onprem_storage` | Per-tenant storage creds (`MinioStorageConfig`). |

Helpers for the transient input secret live in `services/onprem.py`:
`provisioning_input_secret_name`, `store_provisioning_input`, `read_provisioning_input`,
`clear_provisioning_input`.

---

## 3. Flow — Organization + admin-user creation

**Endpoint:** `POST admin-portal/api/v1/auth0/organizations/create-with-admin/`
→ `Auth0OrganizationWithAdminView.post` (`views.py`). Permission `IsSuperAdminUser`,
throttled. Multipart body: `organization` (JSON), `admin` (JSON), optional `logo` file.

Serializers: `Auth0OrganizationWithAdminSerializer` → `OrganizationSerializer` +
`AdminSerializer`.

**Steps:**

1. Parse the `organization`/`admin` JSON parts; base64-encode the optional logo into a
   `custom_metadata` blob marked `status: 'pending'` (uploaded later, in [§7](#7-flow--schema-setup-tenant-setup-post-setup)).
2. **Validate.** Key checks:
   - `validate_slug` — slug is available in the IdP **and** unique in the admin DB.
   - `validate_infra_config` — runs `InfraProviderService.validate_infra_config(provider, resources, enforce_required=True)` then `sanitize_infra_config`. `enforce_required=True` means **every required field must be present and non-blank** (see [§12](#12-validation-rules)).
   - `AdminSerializer` — email unique in IdP + `AdminUser`; password complexity.
3. Create the IdP organization (`create_auth0_organization(slug, name)` → `organization_id`).
   SSO settings are **force-disabled on-prem** (on-prem uses the global Authentik OIDC).
4. Create the IdP admin user (`create_auth0_user(...)` → subject id).
5. **`transaction.atomic()`** — write the admin DB rows: `AdminUser`, `ClientOrganization`
   (**`is_active=False`** — new tenants start disabled), `InfraProvider`
   (on-prem stores **only** `onprem_metadata_resource(...)` non-secret metadata),
   `ConnectionConfiguration`, `ClientAdminUser`.
6. **On-prem, post-commit:** `store_provisioning_input(org_id, infra_resources)` writes the
   full input (**including secrets**) to `tenant-provisioning-input-<org_id>`.
7. **Trigger provisioning:** `auto_tenant_provisioning.delay(org_id, user_id)`.
8. Respond `201` with the serialized org and the Celery `task_id`.

The org create also fires signals that seed `ProvisioningStep` rows and an audit log (see
[§10](#10-provisioning-status-signals--audit)).

---

## 4. Flow — the provisioning task chain

**Entry:** `auto_tenant_provisioning(tenant_id, user_id)` (`tasks.py`) builds an immutable
Celery `chain` of `.si()` signatures, run in this order:

```
ap_tenant_creation
  → database_creation
    → storage_creation
      → database_schema_setup
        → tenant_setup
          → post_tenant_setup_jobs
```

(`database_migration` is **not** in the auto chain — it is used only by manual/re-provision
flows.)

**Common step envelope:** every step loads the org/step rows, returns early if the step is
already `COMPLETED`, checks `ProvisioningService.can_execute`, and runs its body inside
`with ProvisioningStepManager(step, user):` — which flips the step to `IN_PROGRESS` on
enter and `COMPLETED`/`FAILED` (recording the traceback) on exit.

| Step | On-prem behaviour |
|------|-------------------|
| `ap_tenant_creation` | Builds `IDENTIFIER = "<provider>-<slug>-<id>"`. On-prem `OnPremManagementService.create_resource_group` is a **no-op** (there is no cloud RG); it just records the identifier as a namespace. ⚠️ This step swallows its exceptions (does not re-raise), so a failure here is marked `FAILED` but the chain still continues. |
| `database_creation` | **Branches to `bind_onprem_database(...)` and returns** — see [§5](#5-flow--database-bind--auto-create). |
| `storage_creation` | If the org has no storage resource configured, the step is marked **SKIPPED**. Otherwise **branches to `configure_onprem_storage(...)`** — see [§6](#6-flow--storage-minio). |
| `database_schema_setup` | Provider-agnostic. `setup_tenant_database(org)` then `MigrationService.migrate(tenant=id)` (`call_command("ams_migrate", tenant=...)`) — runs Django migrations *inside* the tenant DB. |
| `tenant_setup` | Provider-agnostic. Inside `tenant_context`, seeds the tenant DB: `Company`, the admin `User`, the `Admin` `Role`, a `UserRoleAssignment`, and syncs permissions. |
| `post_tenant_setup_jobs` | Provider-agnostic. Runs `call_command('post_tenant_setup_jobs', tenant=id)`, then (on commit) queues the pending logo upload if one exists. |

When all required steps complete, a signal rolls the org's `provisioning_status` up to
`completed` (see [§10](#10-provisioning-status-signals--audit)). The org still starts
`is_active=False` and is enabled separately by an admin.

---

## 5. Flow — database bind + auto-create

`bind_onprem_database(client_org, infra_provider, conn_config, user)` in
`services/onprem.py`, called from `database_creation`.

1. Read `read_provisioning_input(org_id)["database"]` from the vault; extract
   `host`, `database_name`, `user`, `password`, `port` (port defaults to `5432`).
2. Raise `OnPremProvisioningError` if any of `host`/`database_name`/`user`/`password` is
   blank. (Given create-time validation this should not happen, but it is the last guard.)
3. **`ensure_onprem_database_exists(host, port, user, password, name)`** — creates the
   database if it does not exist:
   - Connect to the server's **maintenance DB `postgres`** with the supplied credentials in
     **autocommit** mode (`CREATE DATABASE` cannot run in a transaction).
   - `SELECT 1 FROM pg_database WHERE datname = %s`; if present, log and return (**no-op /
     idempotent**).
   - Otherwise `CREATE DATABASE "<name>"` (identifier safely quoted via
     `psycopg2.sql.Identifier`, so names with hyphens/mixed-case work). A concurrent create
     (`DuplicateDatabase`) is treated as success.
   - The connecting user must hold the **`CREATEDB`** privilege and becomes the **owner** of
     the new database (so it can create the schema/tables in later steps). Missing privilege
     → `OnPremProvisioningError` whose message names the `CREATEDB` requirement.
4. Build `DjangoDatabaseConfig` and write the canonical vault secret
   `tenant-django-database-<org_id>`; save its URI to
   `conn_config.database_key_vault_uri`.
5. **Verify connectivity** with `setup_tenant_database(client_org)` (raises, wrapped with
   host/port/name context, if the DB is unreachable).
6. Persist **non-secret** DB metadata to `InfraProvider.resources["database"]` with
   `provisioned=True`.

> **Why the DB may be auto-created:** originally the admin had to pre-create an empty
> database. The flow now creates it in-band, so the admin only needs to supply a reachable
> server and a user with `CREATEDB`. `database_name` remains **mandatory** (supplied by the
> admin) and **locked after provisioning** — repointing to a different database is a full
> manual re-provision.

---

## 6. Flow — storage (MinIO)

`configure_onprem_storage(...)` in `services/onprem.py`, called from `storage_creation`.

1. Read `read_provisioning_input(org_id)["storage"]`; extract `endpoint`, `bucket_name`,
   `secure`, `region`, `access_key`, `secret_key`, `auto_provisioned` (default **True**).
2. Blank endpoint → the system MinIO endpoint (`settings.AWS_S3_ENDPOINT_URL`); blank
   bucket → `ams-<slug>`.
3. **Branch on `auto_provisioned`:**
   - **True (auto-provision):** connect with the **system MinIO admin** credentials
     (user-supplied keys are ignored) and `make_bucket` if it does not already exist.
   - **False (bring-your-own):** require the supplied access/secret key; verify the bucket
     exists and is reachable, error otherwise.
4. Write the storage creds to `tenant-<provider>-storage-<org_id>` and save the URI to
   `conn_config.storage_key_vault_uri`.
5. Persist non-secret storage metadata (incl. `auto_provisioned`) to
   `InfraProvider.resources["storage"]` with `provisioned=True`. `auto_provisioned` drives
   which storage fields are locked on edit (see [§11](#11-infra_config-form-builder-schema)).

---

## 7. Flow — schema setup, tenant setup, post-setup

These three steps are provider-agnostic; they run against the already-bound tenant DB.

- **`database_schema_setup`** — establishes the tenant connection and runs Django
  migrations inside it (`ams_migrate`).
- **`tenant_setup`** — seeds baseline rows in the tenant DB (company, admin user, admin
  role + assignment, permissions). Retries once on failure.
- **`post_tenant_setup_jobs`** — runs the `post_tenant_setup_jobs` management command, then
  (on commit) queues `upload_organization_logo` if the create form included a logo.

---

## 8. Runtime — lazy tenant database connection

Establishing a tenant's DB connection **on demand** is the "lazy" core.

- **`get_tenant_db_alias(org)`** → the alias string `tenant_<id>`.
- **`setup_tenant_database(client_org)`** (`service.py`):
  1. If an alias connection already exists and is usable, reuse it; else reconnect.
  2. Read `conn_config.database_key_vault_uri`.
  3. `ConnectionService.get_database_connection_string(conn_config)` →
     `connection_string_cache.get_or_fetch(uri, …)` → the vault secret (provider-agnostic:
     HashiCorp on-prem, Azure Key Vault on cloud).
  4. Copy `settings.DATABASES['default']`, override `ENGINE/NAME/USER/PASSWORD/HOST/PORT`,
     set `CONN_MAX_AGE=600`, `ATOMIC_REQUESTS=False`.
  5. Inject into `connections.databases[tenant_<id>]` and `ensure_connection()`. On failure,
     invalidate the cache and raise.
- **`connection_string_cache`** (`connection_cache.py`) — thread-safe two-tier cache
  (in-memory + Redis, TTL 3600s) so vault reads are cheap and rare.
- **`TenantMiddleware`** (`middleware.py`) — per request: cleans up stale `tenant_*`
  connections; for non-admin-portal requests, reads the JWT, extracts the org id
  (`current_org_pk` on-prem), loads the active `ClientOrganization`, then
  `set_current_tenant_id` + `setup_tenant_database`. Tenant context is cleared on exit.
- **`TenantDatabaseRouter`** (`db_router.py`) — routes admin-scoped apps to `default` and
  tenant-scoped apps to `tenant_<id>` based on the current tenant context; raises
  `TenantNotAvailableError` if there is no tenant in context for a tenant-scoped model.

**Runtime summary:** request → middleware resolves org from JWT → `setup_tenant_database`
(cache/vault → register alias → connect) → router directs the ORM to `tenant_<id>` →
idle connections cleaned up later.

---

## 9. Flow — edit / re-provision

**Endpoint:** `PATCH admin-portal/api/v1/auth0/organizations/edit/{pk}/`
→ `Auth0OrganizationEditView.partial_update`. Serializer wraps `OrganizationEditSerializer`
+ `AdminEditSerializer`.

Rules specific to on-prem:

- **Editing infra requires the org DISABLED** (`is_active=False`); otherwise `400`.
- `OrganizationEditSerializer.validate_infra_config`:
  - Calls `validate_infra_config(provider, resources, **enforce_required=False**)` — the
    edit form does **not** resend vault-only secrets (DB `user`/`password`), so forcing them
    would wrongly reject valid edits. See [§12](#12-validation-rules).
  - **Forbids changing any field of an already-`provisioned` resource.**
- In the transaction, updates admin name/phone, org name/description/profile, and the
  non-secret infra metadata (`onprem_metadata_resource`).
- **Post-commit:** if on-prem infra changed, `store_provisioning_input(...)` **re-writes**
  the transient input secret.
- **Selective step reset:** `ProvisioningService.reset_steps_for_reprovision` flips only the
  changed resource's step back to `PENDING` (`DB_CREATION` if `database` changed,
  `STORAGE_CREATION` if `storage` changed). Downstream steps are intentionally *not* reset.
  The admin then re-runs provisioning.

**Manual (re-)provisioning:** `POST admin-portal/api/v1/client-organizations/{pk}/actions/`
with `{"action": "run_provisioning"}` → `manual_tenant_provisioning`. It rejects if
provisioning is already `IN_PROGRESS`, computes the set of not-yet-completed steps (plus
their unsolved dependencies), topologically orders them, resets `FAILED`→`PENDING`, and runs
them as a chain. A targeted single-step re-run is also supported.

---

## 10. Provisioning status, signals & audit

Signals are registered in `apps.py` `ready()` (`signals.py`):

- **`create_default_provisioning_steps`** (org post-create) — seeds all `ProvisioningStep`
  rows.
- **`ProvisioningStepManager`** (`service.py`) — the per-step status writer: `IN_PROGRESS`
  on enter, `COMPLETED`/`FAILED` (+ `error_message` traceback) on exit.
- **`track_organization_provisioning_status`** (`ProvisioningStep` post-save) — rolls the
  org's `provisioning_status` up over the required steps: any `IN_PROGRESS` → `in_progress`;
  all completed/skipped → `completed`; any `FAILED` → `failed`; else `pending`.
  (This is the source of the log lines like *"Updating provisioning status … to failed"*.)
- **`update_provisioning_timestamps`** — sets `provisioning_started_at`/`completed_at` on
  status transitions.
- **Audit logs** — `handle_organization_audit_log` / `handle_provisioning_step_audit_log`
  build diffs and write them **asynchronously** via the `create_audit_log_async` task.
- **Tenant sync** — on org/admin updates *after* `DB_SCHEMA_SETUP` is complete, changes are
  synced into the tenant DB (`sync_organization_to_tenant` / `sync_admin_to_tenant`).

**Migration locks** — `ClientOrganization` carries `migration_locked` /
`migration_locked_at` / `migration_lock_expires_at` with `acquire_migration_lock`
(select-for-update, default 30 min), `release_migration_lock`, and stale-lock cleanup, to
serialize migrations against a tenant DB.

`ProvisioningStep` definitions and ordering are in `enums.py`
(`ProvisioningStepName`, `PROVISIONING_STEPS`, `REQUIRED_TENANT_PROVISIONING_STEPS`).

---

## 11. `infra_config` form-builder schema

The create/edit forms are **schema-driven** — the admin portal renders whatever fields the
backend advertises.

- **Endpoint:** `GET admin-portal/api/v1/client-organizations/infra_config/?provider=onpremise`
  → `InfraProviderService.form_builder_schema_for("onpremise")`. With no org instance this
  is the **create** flow, so every field is editable.
- **On-prem DB schema** (`InfraProviderService.ONPREM_DATABASE_RESOURCE`):

  | Field | Type | Required | `editable_after_provision` |
  |-------|------|----------|----------------------------|
  | `host` | text | ✔ | ✔ |
  | `port` | text (default `5432`) | — | ✔ |
  | `database_name` | text | ✔ | ✖ (locked after provisioning) |
  | `user` | text | ✔ | ✔ |
  | `password` | password (vault-only) | ✔ | ✔ |

  `database_name` is **mandatory** and its value comes from the admin; it is created
  automatically if absent (see [§5](#5-flow--database-bind--auto-create)) and locked once
  provisioned.
- **On-prem storage schema** (`ONPREM_STORAGE_RESOURCE`): `auto_provisioned` (bool, locked
  after provision), `endpoint`, `region`, `bucket_name`, `secure`, `access_key`,
  `secret_key` — all optional.
- **Editability** is computed by `apply_infra_editability(schema, context)`: org enabled →
  all fields locked; resource not provisioned → all editable; provisioned → each field's
  `editable_after_provision`; auto-provisioned storage → additionally lock
  `endpoint`/`bucket_name`/`access_key`/`secret_key`.

---

## 12. Validation rules

`InfraProviderService.validate_infra_config(provider, config, enforce_required=False)`
(`service.py`) has two modes:

- **Create flow — `enforce_required=True`** (passed by `OrganizationSerializer`): every field
  in a resource's `required` list must be **present and non-blank** (whitespace-only text is
  rejected). This is what stops an empty `database_name` from reaching the provisioning task
  and failing deep in Celery.
- **Edit flow — `enforce_required=False`** (default, used by `OrganizationEditSerializer`):
  only the fields actually submitted are validated. The edit form does not resend the
  vault-only DB `user`/`password`, so presence is *not* forced — otherwise a simple rename of
  a provisioned org would be rejected. Data integrity on edit is instead protected by the
  "cannot change a provisioned resource's fields" check.

The admin portal (React) mirrors this: a pre-submit guard blocks the create form when a
required infra field is empty, and marks required fields with an asterisk.

---

## 13. Endpoint reference (on-prem-relevant)

All under `admin-portal/api/v1/`.

| Method & path | View | Purpose |
|---------------|------|---------|
| `POST auth0/organizations/create-with-admin/` | `Auth0OrganizationWithAdminView` | Create org + admin, trigger provisioning ([§3](#3-flow--organization--admin-user-creation)). |
| `GET  auth0/organizations/list/` | `Auth0OrganizationListView` | List orgs. |
| `GET  auth0/organizations/view/{pk}/` | `Auth0OrganizationListView` | Org detail (nested `infra_provider`, per-org form schema, migration-lock flags). |
| `PATCH auth0/organizations/edit/{pk}/` | `Auth0OrganizationEditView` | Edit / re-provision ([§9](#9-flow--edit--re-provision)). |
| `DELETE auth0/organizations/delete/{pk}/` | `Auth0OrganizationDeleteView` | Delete org. |
| `GET  client-organizations/infra_config/?provider=onpremise` | `ClientOrganizationViewSet.infra_config` | Form-builder schema ([§11](#11-infra_config-form-builder-schema)). |
| `POST client-organizations/{pk}/actions/` | `ClientOrganizationViewSet.actions` | `run_provisioning`, `run_migration`, step-level actions ([§9](#9-flow--edit--re-provision)). |
| `GET  client-organizations/{pk}/provisioning_details/` | `ClientOrganizationViewSet` | Per-step status. |
| `GET  connection-cache/metrics/` | — | Connection-string cache metrics. |

Router-registered ViewSets also expose `provisioning-steps/`, `connection-configurations/`,
`client-admin-users/`, and `audit-logs/`.

---

## Appendix — key file / symbol index

| Concern | Location |
|---------|----------|
| Create-with-admin view | `apps/multi_tenancy/views.py` → `Auth0OrganizationWithAdminView` |
| Edit / re-provision view | `apps/multi_tenancy/views.py` → `Auth0OrganizationEditView` |
| Provisioning chain | `apps/multi_tenancy/tasks.py` → `auto_tenant_provisioning`, `manual_tenant_provisioning`, `get_task_for_provisioning_step` |
| Step tasks | `tasks.py` → `ap_tenant_creation`, `database_creation`, `storage_creation`, `database_schema_setup`, `tenant_setup`, `post_tenant_setup_jobs`, `database_migration` |
| On-prem DB bind + auto-create | `apps/multi_tenancy/services/onprem.py` → `bind_onprem_database`, `ensure_onprem_database_exists` |
| On-prem storage | `services/onprem.py` → `configure_onprem_storage` |
| Provisioning-input vault helpers | `services/onprem.py` → `store_/read_/clear_provisioning_input` |
| Lazy connection | `service.py` → `setup_tenant_database`, `ConnectionService`; `connection_cache.py`; `middleware.py`; `db_router.py` |
| Validation / schema / editability | `service.py` → `validate_infra_config`, `sanitize_infra_config`, `form_builder_schema_for`, `apply_infra_editability`, `ONPREM_DATABASE_RESOURCE` |
| Signals & status rollup | `apps/multi_tenancy/signals.py`; `service.py` → `ProvisioningStepManager`, `ProvisioningService` |
| Models | `apps/multi_tenancy/models.py` → `ClientOrganization`, `InfraProvider`, `ConnectionConfiguration`, `ProvisioningStep`, `AdminUser`, `ClientAdminUser` |
| Enums / step config | `apps/multi_tenancy/enums.py` |
| Vault | `apps/core/vault/`, `apps/core/infrastructure/utils.py` (`get_vault`, `is_onprem`) |
| URL mount | `asset_management_system/urls.py` (`admin-portal/api/v1/`) |
