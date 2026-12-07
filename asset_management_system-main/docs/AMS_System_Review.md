# GWC Asset Management System — System Review

_Reviewed 2026-12-02 from the source tree (`asset_management_system-main`) and `GWC_Observability_Playbook.docx` v1.0._
_Scope: architecture, workflows, code structure, backend, frontends, connectivity, deployment, observability, and review findings. Nothing was executed or changed._

---

## 1. System at a glance

A **multi-tenant, database-per-tenant** asset lifecycle platform with an RFID tracking pipeline and an AI (MCP) interface.

| Layer | Technology | Location |
|---|---|---|
| User web app | React 19 + TypeScript, Vite 6, MUI 7, Redux Toolkit / RTK Query, react-router 7 | `frontend/` (~918 files) |
| Admin portal (SaaS operator) | Same stack, organization/tenant management | `admin_frontend/` (~274 files) |
| API | Django 4.2 + DRF 3.14, drf-yasg (Swagger), django-filter, simple_history, mptt | `backend/` (~1,238 files) |
| Real-time | Django Channels 4 + Daphne (ASGI), Redis channel layer | `backend/asset_management_system/asgi.py` |
| Background jobs | Celery 5.3 worker + beat, Redis broker | `backend/asset_management_system/celery_app.py`, `settings/celery_beat.py` |
| RFID edge | Python desktop app (FastAPI + pywebview, pythonnet reader drivers, Windows service) | `rfid-edge-app/` |
| RFID ingestion | Python service: MQTT → RabbitMQ (msgpack) | `rfid-middleware/` |
| RFID consumer | Django management command `consume_rfid_scans` (pika) | `backend/apps/rfid/middleware/async_worker.py` |
| AI / MCP | `fastmcp` ASGI server, OAuth resource server (Auth0) | `backend/apps/mcp_server/`, `backend/mcp_server_asgi.py`, `ai-integrations/` |
| Databases | PostgreSQL (1 admin DB + 1 DB per tenant) | Azure PG Flexible Server / on-prem Postgres 16 |
| Identity | Auth0 (cloud) **or** Authentik OIDC (on-prem), plus app-issued HS256 "extended" token | `backend/middleware/` |
| Storage | Azure Blob (cloud), MinIO/S3 (on-prem) | `apps/core/storage`, `settings/s3_storage.py` |
| Secrets | Azure Key Vault (CSI driver) / HashiCorp Vault (on-prem) | `apps/core/vault`, `Infrastructure/` |
| Platform | AKS (West Europe) via Terraform + K8s manifests; on-prem/DKB via RKE2/Rancher + Harbor | `Infrastructure/IaC`, `Infrastructure/onprem-poc*` |
| CI/CD | GitLab CI (primary, ~93 KB), GitHub Actions (path filters) | `.gitlab-ci.yml`, `.github/workflows` |
| Observability | Prometheus, Loki, Tempo, Grafana, Alertmanager, Promtail; OTel SDK in Django | `Infrastructure/IaC/kubernetes/observability` |
| Docs | MkDocs Material (`docs/`), user guides (`ams_user_guides/`) | served as `docs-service` |

### Deployment targets
`dev`, `uat`, `prod` (Azure AKS, Auth0) · `onprem` (Authentik, MinIO, Vault, Harbor) · `dkb` (client variant). The switch is the `INFRA_PROVIDER` env var (`azure` default, `onpremise`).

---

## 2. High-level architecture & connectivity

```
                         ┌───────────────────────── Browser ─────────────────────────┐
                         │  frontend (React)              admin_frontend (React)     │
                         │  dev.gwcassetvision.com        admin.<env>.gwcassetvision │
                         └──────┬───────────────▲──────────────────┬─────────────────┘
          1. OIDC login         │ HTTPS REST    │ WSS /ws/events/  │ HTTPS REST
          (Auth0 / Authentik)   │ Bearer token  │ ?token=…         │ /admin-portal/api/v1/
                                ▼               │                  ▼
               ┌──────────── NGINX Ingress (TLS termination, host routing) ───────────┐
               │  api.<env>  → backend-service   /mcp → mcp-service   docs.<env> → docs │
               └────────┬───────────────────────────────────────┬──────────────────────┘
                        ▼                                       ▼
        ┌──────── Django (Daphne/Gunicorn, ASGI) ────────┐   ┌── MCP server (fastmcp) ──┐
        │ middleware chain → DRF views → services → ORM  │   │ Auth0 RS256 only,        │
        │ Channels consumers (events, rfid-scans)        │   │ rest_bridge → DRF views  │
        └──┬──────────────┬─────────────┬────────────┬───┘   └──────────────────────────┘
           │              │             │            │
     admin DB      tenant DB 1..N    Redis        Blob / MinIO     Key Vault / Vault
   (ClientOrg,    (assets, users,  (cache, Celery  (documents,     (DB creds, secrets)
   ConnConfig)     workflows …)     broker, WS)     floor plans)
           ▲              ▲             ▲
           │              │             │
     Celery worker + beat ┘─────────────┘  (same image, different command)

  RFID path:
  Reader ──► rfid-edge-app ──MQTT 1883──► Mosquitto ──► rfid-middleware ──AMQP 5672──►
             (device-code auth,           (dynsec ACL,   (topic ams/t/{tenant}/r/{reader})
              per-reader creds)            per reader)          │
                                                                ▼
                       RabbitMQ queue rfid_scans.{tenant_id} (msgpack envelope)
                                                                │
                       Django `consume_rfid_scans` (dedup → batch bulk_create RFIDTransaction)
                                ├─► Celery rfid.match_gate_scans_immediate (Entry/Exit readers)
                                └─► WebSocket push /ws/rfid-scans/ → live scanner UI
```

### Ports & protocols

| Link | Protocol | Port | Auth | TLS |
|---|---|---|---|---|
| Browser → Ingress | HTTPS / WSS | 443 | Bearer JWT (header) / `?token=` (WS) | Yes (ingress) |
| Ingress → backend | HTTP | 8000 | passthrough | No (in-cluster) |
| Backend → PostgreSQL | libpq | 5432 (admin DB 5433 on-prem compose) | per-tenant creds from `ConnectionConfiguration`/Vault | Azure: enforced; on-prem: depends |
| Backend/Celery → Redis | RESP | 6379 | password (env) | env-dependent |
| Edge app → Mosquitto | MQTT | 1883 (TCP via ingress `mqtt-tcp-*.yaml`) | per-reader user/pass (Dynamic Security) | **No — by design (comment in compose)** |
| rfid-middleware → RabbitMQ | AMQP | 5672 | user/pass | **No — by design** |
| RabbitMQ mgmt UI | HTTP | 15672 | user/pass | No |
| Backend → Tempo | OTLP/gRPC | 4317 | none | No (in-cluster) |
| Prometheus → backend | HTTP `/metrics` | 8000 | none | No |

---

## 3. Backend (Django)

### 3.1 Project layout

```
backend/
├── asset_management_system/   urls.py, asgi.py (Channels router), wsgi.py, celery_app.py
├── settings/                  base.py (802 lines) · development · production · test · celery_beat · channels · s3_storage
├── middleware/                auth0.py, authentik.py, token_validation.py (HS256 extended token),
│                              company_filter.py, file_upload_middleware.py, request_logging.py,
│                              observability_middleware.py, application_flag.py, debug_auth.py
├── apps/                      24 Django apps (below)
├── mcp_server_asgi.py         separate ASGI process for MCP
├── observability_config.py    OTel bootstrap
└── scripts/, fixtures/, docker/, terraform/
```

### 3.2 Apps (domain modules) and models

| App | LOC* | Key models | Role |
|---|---|---|---|
| `multi_tenancy` (**admin DB only**) | 17k | AdminUser, ClientOrganization, InfraProvider, ConnectionConfiguration, ProvisioningStep, ClientAdminUser, AuditLog, GlobalConfig | Tenant registry, DB routing, provisioning (Terraform/on-prem), email/storage/env config |
| `assets` (+11 sub-apps) | 27k | Asset, AssetCategory, Manufacturer, Warranty, Insurance, Purchase/FinancialInfo, Maintenance/RepairHistory, Transfer\*, Disposal\*, Depreciation\*/NBVHistory, AssetTagTemplate | Core asset lifecycle |
| `workflows` | 21k | WorkflowTemplate, WorkflowCondition, ApprovalLevel, ApprovalDelegation, ApprovalEscalation, WorkflowRoleAssignment | Configurable multi-level/parallel approvals, SLA, escalation, email approval tokens |
| `core` | 15k | BaseModel, PhoneNumberField | Shared base, permissions, filters, pagination, storage, vault, MQTT security, WebSocket, Swagger |
| `users` | 13k | User, Role, Permission, RolePermission, Role{Category,Location,Status,Department}Access, UserProfile, DeviceRegistration | RBAC + data-scope rules, IdP integration, invites |
| `master` | 8k | Country, State, Site, Location (tree), LocationType, Model, AssetStatus, AssetCondition, ActivityType | Reference data |
| `schedule` | 7k | Schedule, Activity, UserGroup, Cost/ChecklistTemplate(+Items), ActivityCost/Checklist/StatusHistory | Preventive maintenance & activity SLAs |
| `custom_forms` | 7k | CustomSection, CustomFieldDefinition, ListMaster(+Option), SystemFieldVisibility | Tenant-defined fields |
| `table_config` | 7k | UserTablePreference | Server-driven table schemas (also used by MCP) |
| `rfid` | 7k | Reader, Vehicle, RFIDTransaction, MovementSession, MovementTracking, RFIDDetectionRule | RFID readers, scans, gate matching |
| `reporting` / `dashboard` | 6k / 3k | DashboardChartConfig, UserDashboard, DashboardWidget | Reports (xlsx/pdf), configurable widgets |
| `audits` | 6k | AuditRequest, AuditAsset, DetailedAuditConfig, AuditStatusHistory | Physical verification (manual/RFID) |
| `floor_plans` | 6k | FloorPlan, FloorPlanTile, FloorPlanPolygon, FloorPlanAssetPosition, AssetMislocationEvent | Floor plan upload/tiling, asset positioning |
| `bulk_uploads` | 5k | BulkUpload | Excel import (Celery) |
| `mcp_server` | 4k | — | AI tool surface |
| `company`, `documents`, `notifications`, `transactions`, `suppliers`, `permits`, `tenants`, `observability` | small | Company, Department, AssetIDConfiguration, Document, Notification(+Template/Preference), Transaction, Supplier, Permit | Supporting domains |

\*LOC = non-migration Python lines, approximate.

**Model conventions** (from `.claude/rules/backend-django.md`): UUID PK, `company` FK, `CompanyManager()` default manager, `simple_history` audit tables; soft delete via `is_deleted`.

### 3.3 Multi-tenancy model

- `SHARED_APPS` + `ADMIN_SPECIFIC_APPS` (`apps.multi_tenancy`) live in the **admin DB** (`DATABASES["default"]`).
- `TENANT_SPECIFIC_APPS` live in **one Postgres database per tenant**; aliases are added to `connections.databases` at runtime (`setup_tenant_database`, cached in `connection_cache.py`).
- `TenantDatabaseRouter` (`apps/multi_tenancy/db_router.py`) routes by the **thread-local tenant id**: admin apps → `default`; tenant apps → `tenant_<uuid>`; no tenant set → `TenantNotAvailableError` (fail-closed).
- Inside a tenant DB, rows are additionally scoped by `company` (`CompanyFilterMiddleware`, `CompanyFilterBackend`) and by role data-scopes (`RoleLocationAccessFilterBackend`, category/status/department access).
- Tenant provisioning (admin portal): `ClientOrganization` → `ProvisioningStep` DAG (create DB via Terraform module `tenant-database` or on-prem service, store creds in Key Vault/Vault, run migrations with `acquire_migration_lock`, create IdP org/admin user, send invite).

### 3.4 Request lifecycle (HTTP)

Middleware order (`settings/base.py:136`):

1. `PrometheusBeforeMiddleware`
2. `DebugAuthMiddleware`, `ApplicationFlagMiddleware` (sets `request.is_admin_portal` from path `/admin-portal/…`)
3. **`TenantMiddleware`** — decode token → `org_id` → `ClientOrganization(is_active)` → `set_current_tenant_id` + `setup_tenant_database`; always cleans up on exit
4. `RequestLoggingMiddleware`, Security, Session, **CORS**, Common, CSRF
5. **`Auth0Middleware` / `AuthentikMiddleware`** (selected by `INFRA_PROVIDER`)
6. **`TokenValidationMiddleware`** — accepts the app's HS256 *extended token* for all endpoints except `/auth0/me/`
7. `TenantAwareAuthenticationMiddleware` → `request.user` = tenant `User` or `AdminUser`
8. Auth, Messages, XFrame, `SecurityHeadersMiddleware`, `HistoryRequestMiddleware`
9. `CompanyFilterMiddleware`, `FileUploadMiddleware`, `ObservabilityMiddleware` (tenant/trace labels)
10. `PrometheusAfterMiddleware`

Then DRF: authentication classes `AdminPortalAuthentication` → `Auth0Authentication`/`AuthentikAuthentication` → `ExtendedTokenAuthentication`; default filter backends (`DisposedAssetFilterBackend`, company, role scope); `StandardResultsSetPagination`; `custom_exception_handler` (JSON error shape `{detail, error_type, status_code}`).

### 3.5 Authentication flow (login → API)

```
1. SPA → IdP (Auth0 Universal Login / Authentik OIDC) → IdP access token (RS256, carries org_id / current_org_pk)
2. SPA → GET /api/v1/users/auth0/me/  (IdP token)
      backend validates RS256 via JWKS, finds User by idp user id + company.organization_id + is_active
      returns profile + *extended token* (HS256, signed with SECRET_KEY, contains org_id, company, perms)
3. SPA stores extended token in localStorage (ACCESS_TOKEN, TOKEN_EXPIRES_AT)
4. All REST calls: Authorization: Bearer <extended token>   (RTK Query baseQuery / axios interceptor)
5. On 401 → renewExtendedToken() (re-calls /me with a fresh IdP token), throttled by a cooldown
6. WebSocket: wss://…/ws/events/?token=<token>  (JWTWebSocketAuthMiddleware), mobile uses app_token
```

### 3.6 API surface (`asset_management_system/urls.py`)

All under `/api/v1/`: `assets/`, `asset-tag-template/`, `company/`, `suppliers/`, `documents/`, `users/`, `reporting/`, `dashboard/`, `notifications/`, `transactions/`, `rfid/`, `master/`, `schedule/`, `workflows/`, `workflows/approvals/`, `audits/`, `roles/`, `approval-modes/`, `floor-plans/`, `custom-forms/`, `table-config/`, bulk uploads.
Plus: `/admin-portal/api/v1/` (tenant management), `/health/`, `/metrics` (django-prometheus, mounted at root), `/admin/`, Swagger (`get_swagger_urls`), `/runner/tasks/<id>/` (Celery task status), WebSockets `ws/events/`, `ws/rfid-scans/`.

### 3.7 Background processing (Celery beat schedule)

| Task | Schedule |
|---|---|
| `schedule.generate_activities_job` | 00:00 daily |
| `schedule.check_expired_schedules_job` | 00:30 daily |
| `audits.check_for_expired_audits` | 01:00 daily |
| `schedule.check_breached_activities_job` | 01:30 daily |
| `depreciations.generate_depreciation_analytics_dashboard_daily` | 00:01 daily (comment wrongly says "every 15 minutes") |
| `rfid.cleanup_warehouse_transactions_daily` | 02:00 daily |
| `audits.send_audit_reminders` | 09:00 daily |
| `documents.periodic_orphaned_document_cleanup` | every 2 h |
| `notifications.process_pending_notifications_job` | every 30 min (safety net) |
| `rfid.process_warehouse_scans`, `rfid.process_gate_scans` | every 5 min, fan-out per tenant |

Task limits: soft 900 s, hard 1200 s; Redis visibility timeout 5850 s. Each task that touches tenant data must set/clean tenant context itself.

---

## 4. Frontends

### 4.1 User app (`frontend/`)

```
src/
├── main.tsx → App.tsx → AppContent.tsx → routes.tsx (2.5k lines, lazy-loaded pages)
├── config/        api.config.ts (VITE_API_BASE_URL → /api/v1, WS URLs), axiosConfig.ts (interceptors)
├── store/         Redux store; api/ (≈40 RTK Query slices: assetApi, workflow*Api, scheduleApi, floorPlanApi…)
│                  baseQuery.ts (extended-token injection, wait-for-token, 401 renewal); slices/ (auth, assetCreate,
│                  assetTransfer, assetDisposal, rfidScanner); middleware/ (error middleware with strike limit)
├── services/      axios-based services (legacy alongside RTK Query), appAuthService (token exchange),
│                  websocketService, readerLiveConsoleService
├── contexts/      AuthReadinessContext, CompanyContext, PermissionsContext
├── hooks/         useAuth (switches Auth0 vs Authentik at build time), usePermissions,
│                  useNotificationWebSocket, useRFIDScanNotifications
├── pages/         ~35 feature areas (AssetManagement, AssetTransfer, AssetDisposal, AuditManagement, RFID,
│                  ScheduleManagement, WorkflowManagement, FloorPlanManagement, Reports, Dashboard, masters…)
├── components/    feature components + common (CustomGrid, filters, guards)
└── mocks/ (MSW), tests (vitest + Testing Library)
```

Key libs: MUI 7 (+ x-date-pickers, tree-view), antd (virtualized tree select only), react-hook-form + yup / formik, TanStack Table, recharts, monaco-editor (workflow conditions), jspdf/html2canvas/xlsx (exports), react-barcode/qrcode.react (tags), `@auth0/auth0-react` **and** `react-oidc-context` (Authentik).

Route map (main): `/dashboard`, `/assets` (list/create/:id/edit), `/assets/master`, `/asset-transfer` (+bulk), `/asset-disposal` (+bulk), `/asset-tag-template`, `/audit/*` (requests, pending, reverifier, rfid-scanner), masters (manufacturers, models, departments, categories (+hierarchy), statuses, conditions, locations, sites, suppliers), schedules, workflows, roles, users, user groups, floor plans, RFID, reports, profile; `/invite` (Auth0) or `/callback` (Authentik).

### 4.2 Admin portal (`admin_frontend/`)

Same stack/patterns. Pages: `OrganizationList/Creation/Details/Edit`, `OrganizationAdminUsers`, `GlobalConfiguration`; components for email, storage and environment config. RTK APIs: `organizationApi`, `emailConfigApi`, `storageConfigApi`, `environmentConfigApi`, `userApi`, `notificationApi` — all talk to `/admin-portal/api/v1/`.

---

## 5. End-to-end business workflows

### 5.1 Tenant onboarding
Admin portal → create ClientOrganization → provisioning steps (DB, storage container, secrets, migrations, IdP org, admin user) → invite email → client admin sets password (`/users/auth0/setup-password/`, exempt from tenant middleware) → logs in.

### 5.2 Asset lifecycle
```
Masters (site/location tree, category, model, manufacturer, supplier, status, condition, custom fields)
   → Asset create (single or bulk Excel → Celery) → Asset ID generated (AssetIDConfiguration) → tag printed (AssetTagTemplate, barcode/QR/RFID EPC)
   → Financial info + depreciation (daily analytics, NBV history)
   → Schedules → daily Activity generation → checklist/cost → SLA breach checks
   → Transfer request ─┐
   → Disposal request ─┼─► Workflow engine (template matched by conditions → approval levels → role/hierarchy approvers,
   → Edits/deletes  ───┘    parallel or sequential, delegation, escalation, reminders, email approve links)
                            → approved: entity_action_service applies change; history + Transaction recorded
   → Audits (manual or RFID scan) → verified/unverified/reverify → expiry & reminders
   → Disposal → asset excluded by DisposedAssetFilterBackend
```

### 5.3 RFID movement
Reader scan → edge app publishes `ams/t/{tenant}/r/{reader}` → middleware forwards raw to `rfid_scans.{tenant}` → consumer: heartbeat (`LIVE`) updates `Reader.last_seen`; otherwise per-reader debounce dedup (Redis) → per-tenant batch `bulk_create` → ack after persist → Entry/Exit readers trigger immediate gate matching against open transfer/activity requests (with lock for multi-replica) → warehouse readers synced every 5 min → WebSocket push to live console.

### 5.4 Notifications
Domain events → Notification rows (+templates, preferences, channels) → email (SMTP/SendGrid/Graph via MSAL) and WebSocket `/ws/events/`; 30-minute sweep retries pending.

### 5.5 AI / MCP
LLM client → `/mcp` with Auth0 token (`aud = MCP_RESOURCE_URL`) → `runtime.run_as_user` (scope check, rate limit, audit) → `rest_bridge.call_view` drives the real DRF view with the user's permissions → UUIDs masked as `ref_…` (AES-SIV) → bounded output (≤50 rows). Read-only tools today: assets, lifecycle, metrics, system.

---

## 6. Infrastructure, CI/CD

- **Terraform** (`Infrastructure/IaC/terraform`): modules `kubernetes` (AKS), `networking`, `container-registry`, `key-vault`, `storage`, `tenant-database`, `baremetal-sim`; envs `prod`, `westeurope`, `tenant-provisioning`, `baremetal-poc`.
- **Kubernetes** (`Infrastructure/IaC/kubernetes`): per-env manifests for backend (API, celery worker, beat, rfid consumer share one image with different `command`), frontend, admin, docs, MCP, MQTT (TCP ingress), RabbitMQ, Redis, Authentik, cert-manager/TLS, RBAC, SecretProviderClass.
- **Ingress hosts**: `<env>.gwcassetvision.com` (frontend), `admin.<env>…`, `api.<env>…` (+`/mcp`), `docs.<env>…`.
- **GitLab CI**: `build-{frontend,admin-frontend,docs,backend,rfid-middleware}-{dev,uat,prod,onprem,dkb}` → `deploy-{dev,uat,prod,onprem}`, `deploy-ams-dkb`, `deploy-rfid-dkb`, `deploy-observability-{uat,prod}`, cleanup jobs; GitLab → Key Vault secret sync in dev/uat. On-prem images go to Harbor.
- **Local**: `docker-compose.yml` (backend, worker, beat, frontend, docs, postgres 13, redis 6); `docker-compose.onprem.yml` adds admin DB, MinIO, Vault, Authentik, Mosquitto, RabbitMQ, rfid-middleware, rfid async worker; `docker-compose.admin.yml` for the admin portal.

---

## 7. Observability (repo vs. Playbook)

The Playbook describes Prometheus (15 s scrape, 35 recording rules, 15 d), Loki 3.x (30 d, trace_id as structured metadata), Tempo (OTLP, 10 % sampling, 72 h), Grafana (RED, Celery, Tenant Overview, SLO dashboards), 8 alerts, runbooks and a deploy sequence.

| Playbook claim | Repo evidence | Status |
|---|---|---|
| Django → Tempo via OTLP, 10 % sample | `backend-production.yaml:345-348` `OTEL_TRACES_SAMPLER_ARG=0.1` | ✅ matches |
| `/metrics` on 8000 | `urls.py` mounts `django_prometheus.urls` at root | ✅ |
| tenant_id / trace_id in JSON logs | `ObservabilityJsonFormatter`, `set_log_context(tenant_id=…)` in TenantMiddleware | ✅ |
| Loki 3.x | `observability/loki/loki-deployment.yaml` = 3.3.2, **but `observability/base/loki/` = 2.9.3** | ⚠️ two trees, drift |
| Tempo | 2.3.1 in both trees | ✅ (old version) |
| Prod `DJANGO_SECRET_KEY` from Key Vault | `settings/production.py:9-23` refuses empty / `django-insecure-` keys | ✅ |
| MCP traces | rules say "MCP process does not init OTel for now" | ⚠️ gap — MCP invisible in Tempo |
| RFID consumer / middleware metrics | none found; middleware uses plain `logging.basicConfig` | ⚠️ gap — no queue lag / dedup / batch metrics |

---

## 8. Review findings

Severity: **High** = security or data-integrity risk; **Medium** = reliability/maintainability; **Low** = hygiene. Security-posture items are flagged for a human decision, not decided here.

### High
1. **App-issued HS256 token is the main API credential** and is signed with `SECRET_KEY` (`middleware/token_validation.py`). A leaked/rotated `SECRET_KEY` = forge any tenant user. Consider a dedicated signing key (or asymmetric key) with rotation and `kid`, short TTL, and audience claim.
2. **Tokens stored in `localStorage`** (`frontend/src/services/appAuthService.ts`) — any XSS exfiltrates them. Pair with a strict CSP (django-csp is installed; check it's enforced on the SPA's nginx) or move to in-memory + refresh flow.
3. **Token in WebSocket query string** (`?token=`, `ws_auth.py`) — ends up in ingress/access logs and Loki. Scrub query strings in ingress logging/Promtail, or use a short-lived one-time WS ticket.
4. **`simplejwt` login endpoint still routed** (`users/urls.py:32` `auth/login/`, `auth/refresh-token/`) alongside the IdP flow — a password login path that bypasses Auth0/Authentik policies (MFA, lockout). Confirm whether it's needed; if not, remove.
5. **MQTT 1883 and AMQP 5672 without TLS** (explicit "by design" comments). Reader credentials and scan data travel in clear; on cloud, MQTT is exposed via TCP ingress (`mqtt-tcp-production.yaml`). Needs a documented risk acceptance or 8883/5671.
6. **Silent tenant-resolution failure**: `TenantMiddleware.setup_tenant_context` logs and continues when the org is unknown or DB setup fails. The router then fails closed (`TenantNotAvailableError`), which is safe, but clients get a generic error instead of 401/403. Return an explicit auth error.

### Medium
7. **Throttling effectively disabled**: `anon 1000000/day`, `user 10000000/day` (`settings/base.py:322`). Set realistic limits, especially on login, invite, password-reset and `/auth0/me/`.
8. **Thread-local tenant context under ASGI**. Context is thread-local (`apps/core/company_context.py`, `tenant_context.py`) while the app runs under Daphne/Channels. Sync views run in a thread pool so it mostly works, but async consumers and any `async` view can leak or miss context — prefer `contextvars`.
9. **Dual data-fetch layers** in the frontend: RTK Query (`store/api/*`) and ~30 axios services (`services/*.ts`) with separate interceptors/token handling. Two places for auth/401 logic → drift. Consolidate on RTK Query.
10. **`routes.tsx` is 2.5k lines**. Split per feature (route objects exported from each `pages/<Feature>/routes.ts`).
11. **Two observability manifest trees** (`observability/*` vs `observability/base|overlays`) with different Loki versions — pick one (kustomize overlays) and delete the other.
12. **No observability for RFID path or MCP** — add Prometheus counters (scans in, dupes dropped, batch flush latency, unacked msgs, per-tenant queue depth via RabbitMQ exporter) and OTel for MCP.
13. **Dependency hygiene**: `pandas` and `openpyxl` unpinned; `django-debug-toolbar` and pytest/black in prod `requirements.txt`; Django 4.2 LTS ends **April 2026** — already past EOL at review date → plan upgrade to 5.2 LTS. Postgres 13 in local compose (EOL Nov 2025) vs 16 on-prem.
14. **Mixed UI kits** (MUI + antd) and two form libs (react-hook-form + formik) increase bundle size and inconsistency.
15. **`tenants` app is 18 lines** and `permits` small — confirm they're live or remove from `TENANT_SPECIFIC_APPS`.

### Low
16. `README.md` describes only MkDocs, links to `CONTRIBUTING.md`/`LICENSE` that don't exist, and a placeholder git URL — replace with real onboarding (compose up, env files, tenant setup).
17. Beat-schedule comment for depreciation says "every 15 minutes" but runs daily at 00:01.
18. Base settings defaults: `ALLOWED_HOSTS` localhost only, CORS localhost only, `postgres/postgres` defaults — fine for dev, but make sure every env overrides them (production does for ALLOWED_HOSTS).
19. Emojis and `console.warn` in production frontend code paths (`baseQuery.ts`) — gate behind a debug flag.
20. Playbook runbook 5.4 suggests "Add Django query timeout via CONN_MAX_AGE" — `CONN_MAX_AGE` is connection reuse, not a query timeout; use `OPTIONS: {"options": "-c statement_timeout=…"}`.

---

## 9. Summary (Existing / New changes / Changes required / Suggested)

- **Existing** — Mature multi-tenant (DB-per-tenant) Django/DRF platform with two React/RTK frontends, Celery jobs, Channels real-time, a full RFID edge→MQTT→RabbitMQ→Django pipeline, a permission-respecting MCP server, Terraform/K8s for Azure plus on-prem/DKB variants, and a Prometheus/Loki/Tempo/Grafana stack documented by the Playbook.
- **New changes** — None (review only). This file is the only addition.
- **Changes required** — Items 1–7 (token signing key, token storage/CSP, WS token in URL, legacy password login, TLS on MQTT/AMQP or signed risk acceptance, explicit tenant-auth errors, real throttling), and Django 4.2 EOL upgrade (13). These are security-posture decisions for the team.
- **Suggested** — contextvars for tenant context (8), consolidate frontend API layer and split routes (9–10), single observability tree + RFID/MCP metrics (11–12), dependency/README cleanup (13–19), fix Playbook statement-timeout advice (20).
