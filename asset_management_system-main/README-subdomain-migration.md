# Subdomain Routing Migration — DEV / UAT Service & Domain Draft

Moving all services from shared-origin path-based routing to per-service subdomain
routing to eliminate cross-service cache/cookie/localStorage collisions (notably
login/session conflicts).

## Context confirmed from the code

- **New base domain:** `gwcassetvision.com` (already used by the observability stack — prod at `gwcassetvision.com`, UAT at `uat.gwcassetvision.com`).
- **Naming scheme:** `<service>.<env>.gwcassetvision.com` → `api.dev.gwcassetvision.com`, `api.uat.gwcassetvision.com`. Applied consistently below.
- **Key difference DEV/UAT vs on-prem:** DEV and UAT authenticate via **Auth0 (external SaaS)** — there is *no* self-hosted auth service to give a subdomain to. **Authentik** (`/auth`) only exists in the `onprem` overlay. So the `auth.*` subdomain applies to on-prem, not DEV/UAT.
- Everything today is single-origin path-based (`/`, `/admin`, `/backend`, `/docs`, `/grafana`…), which is exactly the collision source being eliminated.

---

## Public-facing services (get real internet A records + TLS)

| Service | K8s Service : Port | Current path | DEV subdomain | UAT subdomain |
|---|---|---|---|---|
| User frontend (web app) | `frontend-service:80` | `/` | `dev.gwcassetvision.com` | `uat.gwcassetvision.com` |
| Admin frontend | `admin-frontend-service:80` | `/admin` | `admin.dev.gwcassetvision.com` | `admin.uat.gwcassetvision.com` |
| Backend (Django REST API) | `backend-service:8000` | `/backend` | `api.dev.gwcassetvision.com` | `api.uat.gwcassetvision.com` |
| Docs (MkDocs) | `docs-service:80` | `/docs` | `docs.dev.gwcassetvision.com` | `docs.uat.gwcassetvision.com` |

---

## Restricted-access services (public DNS but locked down — basic-auth today, add IP allowlist/VPN)

The observability stack lives in a **shared `observability` namespace** (not per-env),
differentiated by host. It's already behind nginx basic-auth.

| Service | K8s Service : Port | Current path | DEV subdomain | UAT subdomain |
|---|---|---|---|---|
| Grafana | `grafana:3000` | `/grafana` | `grafana.dev.gwcassetvision.com` | `grafana.uat.gwcassetvision.com` |
| Prometheus | `prometheus:9090` | `/prometheus` | `prometheus.dev.gwcassetvision.com` | `prometheus.uat.gwcassetvision.com` |
| Alertmanager | `alertmanager:9093` | `/alertmanager` | `alerts.dev.gwcassetvision.com` | `alerts.uat.gwcassetvision.com` |

> ⚠️ Note: there's currently **no DEV observability overlay** — only `base`, `uat`, and `production` overlays exist. If DEV needs its own monitoring, that overlay has to be created; otherwise DEV shares UAT/prod monitoring and the `*.dev` rows above are aspirational.

---

## Internal-only services (inside the cluster — **no public A record**)

These are the ones flagged ("admin postgres db which lives inside the cluster").
Recommendation: give them names in a **private/internal DNS zone** (or split-horizon),
reachable only over VPN/bastion — never a public A record. A database or Vault
reachable from the internet is a serious exposure even with auth.

| Service | K8s Service : Port | DEV internal name | UAT internal name |
|---|---|---|---|
| PostgreSQL (admin DB) | `postgres-service:5432` | `postgres.dev.internal.gwcassetvision.com` | `postgres.uat.internal.gwcassetvision.com` |
| Redis (cache / Celery broker) | `redis-service:6379` | `redis.dev.internal.gwcassetvision.com` | `redis.uat.internal.gwcassetvision.com` |
| Loki (log store) | `loki:3100` | *(scrape-only, optional)* | *(scrape-only, optional)* |
| Tempo (trace store) | `tempo` | *(ingest-only, optional)* | *(ingest-only, optional)* |

The `.internal.` label keeps them clearly separated from public hosts and lets you put
them in a private zone with their own wildcard cert. Inside the cluster they keep
resolving via `*.svc.cluster.local` regardless — the friendly name is for humans/tools
reaching them through the bastion.

---

## Decisions to confirm before turning this into ingress/DNS/cert configs

1. **Internal services — real subdomain or just internal DNS?** Assumed *internal-only* (`*.<env>.internal.gwcassetvision.com`, private zone, VPN-reachable). Confirm Postgres / Redis should not be on public A records.
2. **Frontend host:** ✅ Decided — the user app sits on the **bare env apex** (`dev.gwcassetvision.com`, `uat.gwcassetvision.com`). See the cert plan below: the apex is **not** covered by a `*.<env>` wildcard and must be listed as its own SAN.
3. **PROD naming:** DEV/UAT get an env segment. For PROD, use a segment (`api.prod.gwcassetvision.com`) or the bare form (`api.gwcassetvision.com`)? Observability today uses the bare form for prod.

## Certificate / TLS plan (verified)

Wildcard certs match **exactly one label** and **do not match the bare apex**. Because the
frontend now lives on the bare env apex (`dev.gwcassetvision.com`), this matters:

- **`*.dev.gwcassetvision.com` does NOT cover `dev.gwcassetvision.com`.** The public cert for
  each env must therefore list the apex **and** the wildcard as SANs — e.g. cert-manager
  `dnsNames: ["dev.gwcassetvision.com", "*.dev.gwcassetvision.com"]` (same for `uat`).
- `*.dev.gwcassetvision.com` covers the single-label public hosts (`api.dev`, `admin.dev`,
  `docs.dev`, `grafana.dev`, `prometheus.dev`, `alerts.dev`) — but **not** the internal hosts
  `*.dev.internal.gwcassetvision.com` (an extra label deeper). Internal needs its own wildcard.
- **Plan 2 certs per env:**
  1. **Public** — SANs `dev.gwcassetvision.com` + `*.dev.gwcassetvision.com`; Let's Encrypt via
     cert-manager using a **DNS-01** solver (HTTP-01 cannot issue wildcards).
  2. **Internal** — SAN `*.dev.internal.gwcassetvision.com`; DNS-01 as well. If the internal
     zone isn't publicly resolvable, issue from a **private CA** rather than Let's Encrypt.
- Repeat identically for `uat`.

## Cutover watch-outs

- **UAT apex is already in use.** The observability `uat` overlay currently serves
  `uat.gwcassetvision.com/grafana|/prometheus|/alertmanager`. Moving the frontend onto the
  `uat.gwcassetvision.com` apex means observability must be retargeted to
  `grafana.uat…` / `prometheus.uat…` / `alerts.uat…` **first** — otherwise the frontend's
  catch-all `/` and the observability paths keep sharing an origin (the exact collision this
  migration removes). Same applies to `gwcassetvision.com` in prod.
