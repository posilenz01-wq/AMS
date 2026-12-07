# Observability Stack — Deployment Checklist

**Environment:** `[ ] production   [ ] uat`
**Cluster:**  ___________________________
**Deployed by:** ___________________________   **Date:** ___________

---

## Phase 0 — Pre-deployment

### Infrastructure
- [ ] AKS cluster is running and kubectl is connected
  ```bash
  kubectl cluster-info
  kubectl get nodes
  ```
- [ ] AKS Secrets Store CSI Driver add-on is enabled
  ```bash
  az aks show --name <cluster> --resource-group <rg> \
    --query addonProfiles.azureKeyvaultSecretsProvider.enabled
  ```
- [ ] Managed Identity has `Key Vault Secrets User` role on `gwc-asset-keyvault`
- [ ] cert-manager is installed and ClusterIssuer exists
  ```bash
  kubectl get clusterissuer letsencrypt-prod    # production
  kubectl get clusterissuer letsencrypt-staging  # uat
  ```
- [ ] NGINX Ingress Controller is installed
  ```bash
  kubectl get ingressclass nginx
  ```
- [ ] Sufficient storage capacity available
  - Production: 145Gi required
  - UAT: 55Gi required

---

## Phase 1 — Secrets Setup

- [ ] `scripts/application_observability.sh` filled with real values (never committed)
- [ ] All placeholder values replaced:
  - [ ] `GRAFANA_ADMIN_PASSWORD`
  - [ ] `OBS_BASIC_AUTH_PASSWORD`
  - [ ] `ALERTMANAGER_SMTP_PASSWORD`, `ALERTMANAGER_SMTP_FROM`, `ALERTMANAGER_SMTP_USERNAME`
  - [ ] Production DB: `PROD_POSTGRES_DSN`, `PROD_REDIS_PASSWORD`
  - [ ] UAT DB: `UAT_POSTGRES_DSN`, `UAT_REDIS_PASSWORD`

- [ ] Secrets pushed to Azure Key Vault
  ```bash
  source scripts/application_observability.sh
  push_secrets_to_keyvault production   # or: uat
  ```
- [ ] Verify secrets in AKV
  ```bash
  list_keyvault_secrets
  ```

---

## Phase 2 — SecretProviderClass Configuration

- [ ] Edit `overlays/<env>/secrets/secret-provider-class.yaml`
  - [ ] `keyvaultName` set to your AKV name
  - [ ] `tenantId` set to your Azure Tenant ID
  - [ ] `userAssignedIdentityID` set (if not using kubelet identity)

---

## Phase 3 — Dry-run Validation

- [ ] Kustomize renders without errors
  ```bash
  ./scripts/deploy-observability.sh <env> --dry-run
  ```
- [ ] Review rendered output — verify:
  - [ ] No secret values appear in rendered manifests
  - [ ] Correct Grafana `GF_SERVER_ROOT_URL` for the environment
  - [ ] Correct ingress host for the environment
  - [ ] Correct cert-manager cluster-issuer annotation
  - [ ] Correct Prometheus `external_labels` (cluster, environment)
  - [ ] Correct Promtail `tenant_id`

---

## Phase 4 — Deployment

- [ ] Deploy the stack
  ```bash
  ./scripts/deploy-observability.sh <env>
  ```
- [ ] All pods Running
  ```bash
  kubectl get pods -n observability
  ```
  Expected: grafana, prometheus, loki, tempo, alertmanager, kube-state-metrics,
  postgres-exporter, redis-exporter, promtail (DaemonSet)

- [ ] All PVCs Bound
  ```bash
  kubectl get pvc -n observability
  ```

- [ ] K8s Secrets synced from AKV (triggered when Grafana pod starts)
  ```bash
  kubectl get secrets -n observability | grep -E "grafana|alertmanager|exporter|basic-auth"
  ```
  Expected: grafana-admin-secret, alertmanager-smtp-secret, observability-basic-auth,
  postgres-exporter-secret, redis-exporter-secret

---

## Phase 5 — Verification

### Ingress & TLS
- [ ] Ingress created
  ```bash
  kubectl get ingress -n observability
  ```
- [ ] TLS certificate issued
  ```bash
  kubectl get certificate -n observability
  kubectl describe certificate observability-tls -n observability
  ```

### Component Health
- [ ] Prometheus accessible and scraping targets
  ```bash
  kubectl port-forward -n observability svc/prometheus 9090:9090
  # Visit: http://localhost:9090/targets — all targets should be UP
  ```
- [ ] Grafana accessible, datasources connected
  ```bash
  kubectl port-forward -n observability svc/grafana 3000:3000
  # Login, go to Configuration → Data Sources
  # Test Prometheus, Loki, Tempo — all should show green
  ```
- [ ] Loki receiving logs
  ```bash
  kubectl port-forward -n observability svc/loki 3100:3100
  # curl http://localhost:3100/ready  → should return "ready"
  # In Grafana Explore → Loki → {namespace="production"} — should show logs
  ```
- [ ] Alertmanager accessible
  ```bash
  kubectl port-forward -n observability svc/alertmanager 9093:9093
  # Visit: http://localhost:9093
  ```
- [ ] Tempo receiving traces (requires instrumented backend)
  ```bash
  kubectl logs -n observability deployment/tempo --tail=20
  ```

### Prometheus Scrape Targets
- [ ] `backend-service` target UP
- [ ] `postgresql` target UP
- [ ] `redis` target UP
- [ ] `kube-state-metrics` target UP
- [ ] `kubernetes-nodes` targets UP
- [ ] `nginx-ingress` target UP

---

## Phase 6 — Post-Deployment Configuration

### Grafana
- [ ] Import community dashboards (Grafana → Dashboards → Import):
  - [ ] Node Exporter Full (ID: 1860)
  - [ ] Kubernetes Cluster Monitoring (ID: 6417)
  - [ ] PostgreSQL Database (ID: 7362)
  - [ ] Redis Dashboard (ID: 763)
- [ ] Import custom dashboard: `base/grafana/dashboards/asset-management-overview.json`
- [ ] Verify all panels show data

### Alertmanager
- [ ] Send a test alert
  ```bash
  kubectl port-forward -n observability svc/alertmanager 9093:9093 &
  curl -X POST http://localhost:9093/api/v1/alerts \
    -H 'Content-Type: application/json' \
    -d '[{"labels":{"alertname":"TestAlert","severity":"warning"}}]'
  ```
- [ ] Verify email notification received at ops@gwcassetvision.com
- [ ] Verify correct subject prefix: `[PROD]` or `[UAT]`

### Backend Instrumentation
- [ ] Backend deployment has Prometheus scrape annotations:
  ```yaml
  annotations:
    prometheus.io/scrape: "true"
    prometheus.io/port: "8000"
    prometheus.io/path: "/metrics"
  ```
- [ ] Backend deployment has OTEL env vars:
  ```yaml
  - name: OTEL_EXPORTER_OTLP_ENDPOINT
    value: "http://tempo.observability.svc.cluster.local:4317"
  - name: OTEL_SERVICE_NAME
    value: "asset-management-backend"
  ```
- [ ] Backend metrics visible in Prometheus (`django_http_requests_total`)
- [ ] Backend traces visible in Tempo (Grafana → Explore → Tempo)
- [ ] Trace-to-log correlation working in Grafana

---

## Phase 7 — Alert Validation

- [ ] `PodCrashLooping` alert fires correctly (test by scaling down a deployment)
- [ ] `PostgreSQLDown` alert fires when exporter is unreachable
- [ ] `HighCPUUsage` threshold appropriate for environment
- [ ] Alert emails have correct `[PROD]` or `[UAT]` prefix

---

## Sign-off

- [ ] **DevOps Lead:** ___________________________ Date: ___________
- [ ] **Platform Engineer:** ___________________________ Date: ___________
- [ ] **Security Review:** ___________________________ Date: ___________

---

## Rollback

If issues are encountered:

```bash
# Remove the entire observability stack
kubectl delete namespace observability

# Re-deploy from scratch
./scripts/deploy-observability.sh <env>
```

> **Note:** Deleting the namespace also deletes all PVCs and stored data.
> For production, consider using `kubectl delete deployment --all -n observability` first
> and investigate before deleting the namespace.

---

## Notes

```
(Document any deployment-specific issues, customizations, or deviations here)




```
