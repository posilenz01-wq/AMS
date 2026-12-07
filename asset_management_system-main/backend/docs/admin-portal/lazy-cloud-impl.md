# Admin-Portal — Cloud (Azure) Implementation & Flows

This document explains **how the admin-portal works in a cloud deployment** (IdP = Auth0,
vault = Azure Key Vault, per-tenant infra = Azure). It focuses on what differs from on-prem;
the tenant lifecycle, task chain, signals, and runtime connection machinery are **identical**
and are documented in full in [`lazy-onprem-impl.md`](./lazy-onprem-impl.md). Read that first
for the shared parts; this file covers the cloud-specific branches.

---

## 1. What "cloud" means here

| Switch | Cloud value |
|--------|-------------|
| `settings.INFRA_PROVIDER` | `azure` |
| IdP / auth | **Auth0** (`get_management_client()` → Auth0 management client) |
| Vault backend | **Azure Key Vault** |
| Per-tenant `InfraProvider.provider` | `azure` (`CloudProvider.AZURE`) |

Only `azure` is implemented on the cloud side; `aws`/`google` fall through to
`NotImplementedError`. Unlike on-prem — which *binds* to admin-supplied infrastructure — the
cloud path **provisions real Azure infrastructure via Terraform** (a PostgreSQL Flexible
Server and a Storage Account/blob container) for each tenant.

The **"lazy"** tenant-DB connection mechanism ([§8 of the on-prem doc](./lazy-onprem-impl.md#8-runtime--lazy-tenant-database-connection))
is shared verbatim: connections are built on demand from vault-stored credentials and cached.

---

## 2. Where state lives — admin DB vs Vault (cloud)

Same split as on-prem: non-secret metadata in the admin DB, secrets in the vault. The
differences:

- **No `tenant-provisioning-input-<id>` secret.** That transient secret is on-prem-only
  (used to carry admin-supplied connection secrets to the tasks). On cloud there is nothing
  to carry — Terraform *generates* the credentials.
- The create form's raw resource config is persisted directly into
  `InfraProvider.resources` (there are no user-supplied infra secrets to keep out).
- **Extra vault secrets — Terraform state**, one per resource:
  `tenant-tfstate-database-<id>` and `tenant-tfstate-storage-<id>`.

| Secret name | Written by | Contents |
|-------------|-----------|----------|
| `tenant-django-database-<org_id>` | `database_creation` (Azure branch) | Canonical per-tenant DB creds (`DjangoDatabaseConfig`). Same name/shape as on-prem. |
| `tenant-azure-storage-<org_id>` | `storage_creation` (Azure branch) | Per-tenant storage account creds. |
| `tenant-tfstate-database-<org_id>` | `database_creation` | Terraform state for the DB module. |
| `tenant-tfstate-storage-<org_id>` | `storage_creation` | Terraform state for the storage module. |

---

## 3. Flow — organization + admin-user creation (cloud)

**Endpoint:** `POST admin-portal/api/v1/auth0/organizations/create-with-admin/`
→ `Auth0OrganizationWithAdminView.post`. Identical structure to on-prem
([§3 there](./lazy-onprem-impl.md#3-flow--organization--admin-user-creation)), with these
cloud specifics:

1. **SSO is available** (it is force-disabled only on-prem). If `sso_enabled`, the enterprise
   Azure AD (WAAD) connection is created in Auth0 from the submitted `sso_settings`
   (connection name, tenant domain, client id/secret, identity API version).
2. The IdP org/user are created in **Auth0** (`create_auth0_organization`,
   `create_auth0_user`).
3. In the `transaction.atomic()` block, `InfraProvider.resources` is written from the **raw**
   submitted resource config (no on-prem non-secret filtering).
4. There is **no** `store_provisioning_input` step.
5. `auto_tenant_provisioning.delay(...)` is triggered exactly as on-prem.

Create-time validation still runs `validate_infra_config(provider, resources,
enforce_required=True)` and `sanitize_infra_config` — the Azure schema
(`AzureInfraDatabaseConstants` etc.) defines the required fields (e.g. compute SKU/region),
not DB connection strings.

---

## 4. Flow — the provisioning task chain (cloud branches)

The chain is the same six steps in the same order
([§4 of the on-prem doc](./lazy-onprem-impl.md#4-flow--the-provisioning-task-chain)). The
provider-agnostic steps (`database_schema_setup`, `tenant_setup`, `post_tenant_setup_jobs`)
behave identically. The provider-specific branches:

- **`ap_tenant_creation`** — `AzureManagementService.create_resource_group` creates a **real
  Azure resource group** named from the identifier `azure-<slug>-<id>`, and records it on the
  `InfraProvider`. (On-prem this step is a no-op.)
- **`database_creation`** (Azure branch) — see [§5](#5-flow--azure-database-provisioning).
- **`storage_creation`** (Azure branch) — see [§6](#6-flow--azure-storage-provisioning).

Any non-`onpremise`, non-`azure` provider raises `"Unsupported infra provider"`.

---

## 5. Flow — Azure database provisioning

`database_creation` (`tasks.py`), Azure branch (`provider == CloudProvider.AZURE`):

1. Smoke-test the vault (`get_vault()`).
2. `TerraformService.get_terraform_config(client_org, infra_provider, "database")`
   (`services/terraform.py`) builds a `TerraformConfig` with variables: tenant id/slug,
   identifier, region, compute SKU, backup/storage settings, `database_name="asset_management"`,
   environment. If a prior tfstate exists in the vault it is restored so Terraform runs
   incrementally.
3. `TerraformManager(config).provision()` runs `init → validate → plan → apply → get_outputs
   → get_state`. The Azure service-principal credentials come from settings
   (`ARM_SUBSCRIPTION_ID/CLIENT_ID/CLIENT_SECRET/TENANT_ID`). On failure the `finally` block
   attempts a `destroy()` rollback and raises.
4. Parse the outputs into a `DatabaseOutput` (server id/FQDN, admin creds). Store:
   - the **tfstate** → vault `tenant-tfstate-database-<id>`;
   - non-secret DB metadata (`server_id`, `database_name`, `server_fqdn`, `provisioned=True`)
     → `InfraProvider.resources["database"]`;
   - a `DjangoDatabaseConfig` → vault `tenant-django-database-<id>`; its URI →
     `conn_config.database_key_vault_uri`.
5. Verify with `setup_tenant_database(client_org)`.

The end state matches on-prem — `tenant-django-database-<id>` populated and
`database_key_vault_uri` set — so all downstream steps and the runtime lazy-connection path
are provider-agnostic from here on.

> A Terraform run emits a `terraform_manager` signal that is turned into an audit-log entry
> (`AuditLogService.log_terraform_event`).

---

## 6. Flow — Azure storage provisioning

`storage_creation` (`tasks.py`), Azure branch:

1. If the org has no storage resource configured, mark the step **SKIPPED**.
2. `TerraformService.get_terraform_config(..., "storage")` → `TerraformManager.provision()`,
   creating a Storage Account + blob container.
3. Store the **tfstate** → `tenant-tfstate-storage-<id>`; parse an `AzureStorageOutput`; merge
   into the existing storage-connections dict; write creds → `tenant-azure-storage-<id>`; save
   the URI → `conn_config.storage_key_vault_uri`.
4. Persist non-secret storage metadata to `InfraProvider.resources["storage"]`.

---

## 7. Shared flows (identical to on-prem)

The following are **not** provider-specific — see the on-prem doc for full detail:

- **Schema setup / tenant setup / post-setup jobs** — [§7](./lazy-onprem-impl.md#7-flow--schema-setup-tenant-setup-post-setup).
- **Runtime lazy tenant DB connection** (middleware, `setup_tenant_database`, connection
  cache, router) — [§8](./lazy-onprem-impl.md#8-runtime--lazy-tenant-database-connection).
  The only cloud difference is the JWT org-id claim (`org_id` on cloud vs `current_org_pk`
  on-prem) and that credentials are read from Azure Key Vault.
- **Provisioning status, signals & audit; migration locks** — [§10](./lazy-onprem-impl.md#10-provisioning-status-signals--audit).
- **`infra_config` form-builder schema & editability** — [§11](./lazy-onprem-impl.md#11-infra_config-form-builder-schema),
  but with `?provider=azure` returning the Azure schema (compute SKU, region, storage tier,
  …) instead of the DB-connection schema.
- **Validation modes** (`enforce_required` on create vs edit) — [§12](./lazy-onprem-impl.md#12-validation-rules).
- **Endpoint reference** — [§13](./lazy-onprem-impl.md#13-endpoint-reference-on-prem-relevant).

---

## 8. Flow — edit / re-provision (cloud)

Same endpoint and machinery as on-prem
([§9](./lazy-onprem-impl.md#9-flow--edit--re-provision)), with these differences:

- The "infra edits require the org disabled" guard is an on-prem rule; on cloud the
  provisioned-field-change protection still applies (`OrganizationEditSerializer` forbids
  changing a `provisioned` resource's fields), and `validate_infra_config` runs with
  `enforce_required=False`.
- There is no `store_provisioning_input` re-write (no transient input secret on cloud).
- Selective step reset works the same way: changing the `database` resource resets
  `DB_CREATION`, changing `storage` resets `STORAGE_CREATION`; the admin re-runs
  provisioning, which re-runs Terraform incrementally from the restored tfstate.

---

## Appendix — cloud-specific file / symbol index

| Concern | Location |
|---------|----------|
| Terraform driver | `apps/multi_tenancy/services/terraform.py` → `TerraformManager`, `TerraformService` (`get_terraform_config`, `get_azure_terraform_config`), `provision()` |
| Azure resource-group management | `apps/multi_tenancy/services/infra.py` → `AzureManagementService` |
| Azure DB/storage output dataclasses | `apps/multi_tenancy/enums.py` / `models.py` → `AzureDatabaseResource`, `DatabaseOutput`, `AzureStorageOutput` |
| Auth0 IdP client | `get_management_client()` (cloud → Auth0) |
| Azure Key Vault backend | `apps/core/vault/` |
| Shared everything else | see [`lazy-onprem-impl.md`](./lazy-onprem-impl.md) appendix |
