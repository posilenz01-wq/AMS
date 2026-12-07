# Quick Start — Observability Stack

## Prerequisites

- `kubectl` connected to the target cluster
- AKS Secrets Store CSI Driver add-on enabled
- Managed Identity has Key Vault Secrets User role
- Secrets pushed to Azure Key Vault (see Step 1)

---

## Deploy in 4 Steps

### Step 1 — Push secrets to Azure Key Vault

```bash
# source the local secrets file (fill in values first — it is gitignored)
source scripts/application_observability.sh

# Push secrets for the target environment
push_secrets_to_keyvault production   # or: push_secrets_to_keyvault uat
```

### Step 2 — Configure SecretProviderClass

Edit `overlays/<env>/secrets/secret-provider-class.yaml` and set:
```yaml
parameters:
  keyvaultName: "gwc-asset-keyvault"
  tenantId: "<your-azure-tenant-id>"
```

### Step 3 — Preview (optional)

```bash
./scripts/deploy-observability.sh production --dry-run
```

### Step 4 — Deploy

```bash
./scripts/deploy-observability.sh production
# or
./scripts/deploy-observability.sh uat
```

---

## Access Services

### Via Ingress (after deployment)

| Tool | Production | UAT |
|------|-----------|-----|
| Grafana | https://gwcassetvision.com/grafana | https://grafana.uat.gwcassetvision.com|
| Prometheus | https://gwcassetvision.com/prometheus | https://prometheus.uat.gwcassetvision.com|
| Alertmanager | https://gwcassetvision.com/alertmanager | https://alerts.uat.gwcassetvision.com |

### Via Port-Forward (local access / debugging)

```bash
kubectl port-forward -n observability svc/grafana      3000:3000
kubectl port-forward -n observability svc/prometheus   9090:9090
kubectl port-forward -n observability svc/alertmanager 9093:9093
kubectl port-forward -n observability svc/loki         3100:3100
```

---

## Status Commands

```bash
# All observability pods
kubectl get pods -n observability

# Storage
kubectl get pvc -n observability

# Ingress
kubectl get ingress -n observability

# Secrets synced from AKV
kubectl get secrets -n observability

# Resource usage
kubectl top pods -n observability
```

---

## First Queries

### Metrics (Prometheus / Grafana Explore)
```promql
# All pods up/down
up{namespace="production"}

# Backend request rate
sum(rate(django_http_requests_total[5m])) by (status)

# CPU usage
100 - (avg by(instance)(irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)
```

### Logs (Loki / Grafana Explore)
```logql
# All app logs (production)
{namespace="production"}

# Errors only
{namespace="production"} |= "ERROR"

# Backend app
{namespace="production", app="asset-mgmt-backend"}

# UAT logs
{namespace="uat"}
```

---

## Quick Fixes

### Pods not starting?
```bash
kubectl get events -n observability --sort-by='.lastTimestamp' | tail -20
kubectl describe pod <pod-name> -n observability
```

### Secrets not available?
```bash
# Check SecretProviderClass
kubectl describe secretproviderclass observability-secrets -n observability

# Re-check AKV secret names
source scripts/application_observability.sh
list_keyvault_secrets
```

### Ingress not serving?
```bash
kubectl describe ingress observability-ingress -n observability
kubectl get certificate -n observability     # check TLS cert status
```

### Grafana datasource errors?
```bash
kubectl exec -n observability deployment/grafana -- wget -O- http://prometheus:9090/-/healthy
kubectl exec -n observability deployment/grafana -- wget -O- http://loki:3100/ready
kubectl exec -n observability deployment/grafana -- wget -O- http://tempo:3200/ready
```

---

## Import Grafana Dashboards

Grafana → Dashboards → Import:

| Dashboard | ID |
|---|---|
| Node Exporter Full | 1860 |
| Kubernetes Cluster Monitoring | 6417 |
| PostgreSQL Database | 7362 |
| Redis Dashboard | 763 |

Custom: `base/grafana/dashboards/asset-management-overview.json`

---

See [README.md](README.md) for full documentation.
