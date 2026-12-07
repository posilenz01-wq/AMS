# GWC Asset Vision — Observability Stack

Production-grade observability for the Asset Management System on Azure Kubernetes Service (AKS).
Covers the full three pillars: **Metrics** (Prometheus), **Logs** (Loki + Promtail), **Traces** (Tempo),
with **Grafana** dashboards and **Alertmanager** routing.

---

## Directory Structure

```
observability/
├── base/                          ← Shared Kubernetes manifests (no env-specific values)
│   ├── kustomization.yaml
│   ├── namespace.yaml
│   ├── alertmanager/
│   ├── exporters/
│   ├── grafana/
│   ├── ingress/
│   ├── loki/
│   ├── prometheus/
│   └── tempo/
├── overlays/
│   ├── production/                ← Production-specific config
│   │   ├── kustomization.yaml
│   │   ├── configs/               ← env-specific prometheus, promtail, alertmanager, tempo configs
│   │   └── secrets/
│   │       └── secret-provider-class.yaml   ← AKV → K8s Secret sync
│   └── uat/                       ← UAT-specific config (smaller resources, staging TLS, uat tenant)
│       ├── kustomization.yaml
│       ├── configs/
│       └── secrets/
│           └── secret-provider-class.yaml
├── scripts/
│   ├── deploy-observability.sh    ← Kustomize-based deploy script
│   └── application_observability.sh  ← LOCAL ONLY (gitignored) — AKV secret values
├── .gitignore
├── README.md
├── QUICK_START.md
└── DEPLOYMENT_CHECKLIST.md
```

---

## Stack Components

| Component | Version | Role |
|-----------|---------|------|
| Prometheus | v2.48.0 | Metrics collection & alerting |
| Grafana | v10.2.2 | Dashboards & visualization |
| Loki | v2.9.3 | Log aggregation |
| Promtail | v2.9.3 | Log collection (DaemonSet) |
| Tempo | v2.3.1 | Distributed tracing |
| Alertmanager | v0.26.0 | Alert routing & notifications |
| kube-state-metrics | v2.10.1 | Kubernetes object metrics |
| postgres-exporter | v0.15.0 | PostgreSQL metrics |
| redis-exporter | v1.55.0 | Redis metrics |

---

## What Changes Per Environment

| Data Point | Production | UAT |
|---|---|---|
| Prometheus `external_labels` | `environment: production` | `environment: uat` |
| Prometheus scrape interval | 15s | 30s |
| Prometheus retention | 30d / 45GB | 7d / 10GB |
| Promtail `tenant_id` | `production` | `uat` |
| Grafana `GF_SERVER_ROOT_URL` | `https://gwcassetvision.com/grafana` | `https://grafana.uat.gwcassetvision.com` |
| Ingress host | `gwcassetvision.com` | `uat.gwcassetvision.com` |
| Ingress TLS cert-manager issuer | `letsencrypt-prod` | `letsencrypt-staging` |
| Alertmanager recipients | `ops@`, `oncall@`, `dba@`, `dev@` (prod) | `dev@` only |
| Alertmanager repeat interval | 5m (critical) | 1h (critical) |
| DB exporter secrets (AKV) | `obs-*-production` | `obs-*-uat` |
| PVC storage (Prometheus) | 50Gi | 15Gi |
| PVC storage (Loki) | 50Gi | 15Gi |
| PVC storage (Tempo) | 30Gi | 10Gi |
| Tempo trace retention | 720h (30d) | 168h (7d) |

---

## Security Model — Secrets

All secrets are stored in **Azure Key Vault** and synced to Kubernetes Secrets via
the **Secrets Store CSI Driver** (`SecretProviderClass`). No secret values are
committed to Git.

### AKV Secret Names

| AKV Secret Name | Used By | Scoped |
|---|---|---|
| `obs-grafana-admin-password` | Grafana | Both envs |
| `obs-basic-auth-htpasswd` | Ingress basic auth | Both envs |
| `obs-smtp-from` | Alertmanager | Both envs |
| `obs-smtp-username` | Alertmanager | Both envs |
| `obs-smtp-password` | Alertmanager | Both envs |
| `obs-postgres-dsn-production` | postgres-exporter | Production only |
| `obs-redis-password-production` | redis-exporter | Production only |
| `obs-postgres-dsn-uat` | postgres-exporter | UAT only |
| `obs-redis-password-uat` | redis-exporter | UAT only |

### How the sync works

1. `SecretProviderClass` (in `overlays/<env>/secrets/`) defines which AKV secrets to fetch.
2. The **Grafana pod** mounts it as a CSI volume → triggers AKV → K8s Secret sync.
3. Synced K8s Secrets: `grafana-admin-secret`, `alertmanager-smtp-secret`,
   `observability-basic-auth`, `postgres-exporter-secret`, `redis-exporter-secret`.
4. All other pods reference these K8s Secrets via `secretKeyRef`.

---

## Deployment

### Prerequisites

- AKS cluster with kubectl configured
- AKS **Secrets Store CSI Driver** add-on enabled:
  ```bash
  az aks enable-addons --addons azure-keyvault-secrets-provider \
    --name <cluster-name> --resource-group <rg>
  ```
- Managed Identity has **Key Vault Secrets User** role on `gwc-asset-keyvault`
- cert-manager installed (for TLS)
- NGINX Ingress Controller installed

### Step 1 — Fill and push secrets to AKV

```bash
# Copy the template (gitignored) and fill in real values
cp scripts/application_observability.sh.example scripts/application_observability.sh
# Edit scripts/application_observability.sh with real credentials

# Load into shell
source scripts/application_observability.sh

# Push secrets to Key Vault
push_secrets_to_keyvault production   # for production cluster
push_secrets_to_keyvault uat          # for UAT cluster
```

### Step 2 — Configure SecretProviderClass

Edit `overlays/<env>/secrets/secret-provider-class.yaml`:
```yaml
parameters:
  keyvaultName: "gwc-asset-keyvault"   # your Key Vault name
  tenantId: "<your-azure-tenant-id>"
  userAssignedIdentityID: ""           # AKS node managed identity client ID
```

### Step 3 — Deploy

```bash
# Dry-run (preview rendered manifests)
./scripts/deploy-observability.sh production --dry-run

# Apply to production
./scripts/deploy-observability.sh production

# Apply to UAT
./scripts/deploy-observability.sh uat
```

### Deploying to a new environment

To add a new environment (e.g., `dev`):
1. Copy `overlays/uat/` → `overlays/dev/`
2. Update all `configs/*.yml` files with dev-specific values
3. Update `secrets/secret-provider-class.yaml` with dev AKV secret names
4. Push dev secrets via `push_secrets_to_keyvault dev`
5. Run `./scripts/deploy-observability.sh dev`

---

## Ingress Access

All three tools are served on the same domain under sub-paths (same pattern as production app ingress):

| Tool | Production URL | UAT URL |
|------|---------------|---------|
| Grafana | `https://gwcassetvision.com/grafana` | `https://grafana.uat.gwcassetvision.com` |
| Prometheus | `https://gwcassetvision.com/prometheus` | `https://prometheus.uat.gwcassetvision.com` |
| Alertmanager | `https://gwcassetvision.com/alertmanager` | `https://alerts.uat.gwcassetvision.com` |

All routes are **basic-auth protected** (htpasswd, stored in AKV as `obs-basic-auth-htpasswd`).

---

## Application Instrumentation (Django Backend)

Add to `backend` deployment:
```yaml
env:
  - name: OTEL_EXPORTER_OTLP_ENDPOINT
    value: "http://tempo.observability.svc.cluster.local:4317"
  - name: OTEL_SERVICE_NAME
    value: "asset-management-backend"
annotations:
  prometheus.io/scrape: "true"
  prometheus.io/port: "8000"
  prometheus.io/path: "/metrics"
```

---

## Grafana Dashboards

Import from Grafana → Dashboards → Import:

| Dashboard | ID |
|---|---|
| Node Exporter Full | 1860 |
| Kubernetes Cluster Monitoring | 6417 |
| PostgreSQL Database | 7362 |
| Redis Dashboard | 763 |

Custom dashboard: `base/grafana/dashboards/asset-management-overview.json`

---

## Log Queries (Loki / LogQL)

```logql
# All production app logs
{namespace="production"}

# Filter by severity
{namespace="production"} |= "ERROR"

# Backend logs only
{namespace="production", app="asset-mgmt-backend"}

# Error rate
rate({namespace="production"} |= "ERROR" [5m])
```

For UAT, substitute `namespace="uat"`.

---

## Alert Rules

Configured in `base/prometheus/prometheus-rules.yaml`.

**Critical (page immediately):** Pod crash loop, high error rate, DB/Redis down,
Celery worker down, ingress 5xx spike, DB connection exhaustion.

**Warning (group & notify):** High CPU/Memory, high latency, disk space low,
replica mismatch, PV usage high, Celery backlog.

Alert rules use namespace exclusion (`namespace!~"kube-system|observability|ingress-nginx"`)
so they fire on **any app namespace** in the cluster, not just `production`.

---

## Storage Requirements

| Component | Production | UAT | Storage Class |
|---|---|---|---|
| Prometheus | 50Gi | 15Gi | `managed-csi` |
| Grafana | 10Gi | 10Gi | `managed-csi` |
| Loki | 50Gi | 15Gi | `managed-csi` |
| Tempo | 30Gi | 10Gi | `managed-csi` |
| Alertmanager | 5Gi | 5Gi | `managed-csi` |
| **Total** | **145Gi** | **55Gi** | |

---

## Maintenance

### Backup Grafana Dashboards
```bash
kubectl exec -n observability deployment/grafana -- \
  grafana-cli admin export-dashboard > dashboards-backup.json
```

### Reload Prometheus config (no restart needed)
```bash
curl -X POST https://gwcassetvision.com/prometheus/-/reload
```

### Restart a component
```bash
kubectl rollout restart deployment/grafana -n observability
kubectl rollout restart deployment/alertmanager -n observability
```

---

## Troubleshooting

### Secrets not syncing
```bash
# Check SecretProviderClass status
kubectl describe secretproviderclass observability-secrets -n observability

# Check Grafana pod (it mounts the CSI volume that triggers sync)
kubectl describe pod -l app=grafana -n observability | grep -A5 "Volumes\|Events"
```

### Prometheus not scraping targets
```bash
kubectl port-forward -n observability svc/prometheus 9090:9090
# Visit http://localhost:9090/targets
```

### Loki not receiving logs
```bash
kubectl logs -n observability daemonset/promtail --tail=50
kubectl exec -n observability deployment/loki -- wget -O- http://localhost:3100/ready
```

### General health check
```bash
kubectl get pods    -n observability
kubectl get pvc     -n observability
kubectl get ingress -n observability
kubectl top pods    -n observability
```

---

## Resources

- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [Loki Documentation](https://grafana.com/docs/loki/)
- [Tempo Documentation](https://grafana.com/docs/tempo/)
- [Kustomize Reference](https://kubectl.docs.kubernetes.io/references/kustomize/)
- [AKS Secrets Store CSI](https://learn.microsoft.com/en-us/azure/aks/csi-secrets-store-driver)
