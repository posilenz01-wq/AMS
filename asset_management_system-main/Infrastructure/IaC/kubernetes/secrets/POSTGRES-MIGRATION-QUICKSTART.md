# PostgreSQL to Key Vault Migration - Quick Start Guide

This is a condensed version of the full migration plan for quick reference during implementation.

## Prerequisites Checklist

- [ ] Azure CLI installed and authenticated
- [ ] kubectl configured for the cluster
- [ ] Access to Key Vault: `kv-assetmgmt-8wiskw`
- [ ] CSI Secret Store driver already enabled (confirmed)
- [ ] Backup of current secrets taken

## Quick Implementation Steps

### Step 1: Populate Key Vault (5 minutes)

```bash
# Make script executable
chmod +x Infrastructure/IaC/scripts/populate-postgres-secrets.sh

# Run the script
./Infrastructure/IaC/scripts/populate-postgres-secrets.sh

# Verify secrets in Key Vault
az keyvault secret list --vault-name kv-assetmgmt-8wiskw --query "[?contains(name, 'postgres')].name" -o table
```

### Step 2: Deploy SecretProviderClass (2 minutes)

```bash
# Development
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secret-provider-class-postgres-development.yaml

# Production
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secret-provider-class-postgres-production.yaml

# Verify
kubectl get secretproviderclass -n development
kubectl get secretproviderclass -n production
```

### Step 3: Test with Test Pods (5 minutes)

```bash
# Deploy test pod in development
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/test-pod-postgres-development.yaml

# Wait for pod to be ready
kubectl wait --for=condition=ready pod/test-postgres-secrets -n development --timeout=60s

# Check if secrets are mounted
kubectl exec -n development test-postgres-secrets -- ls -la /mnt/secrets-store

# Verify environment variables
kubectl exec -n development test-postgres-secrets -- env | grep POSTGRES

# Check logs
kubectl logs -n development test-postgres-secrets

# Cleanup test pod
kubectl delete pod test-postgres-secrets -n development
```

### Step 4: Update Backend Deployments (Zero Downtime)

**Files to modify:**
- `Infrastructure/IaC/kubernetes/backend/backend-development.yaml`
- `Infrastructure/IaC/kubernetes/backend/backend-production.yaml`

**Changes needed in each file:**

1. **Add volume to all three deployments** (backend, celery-worker, celery-beat):

```yaml
volumes:
- name: postgres-secrets-store
  csi:
    driver: secrets-store.csi.k8s.io
    readOnly: true
    volumeAttributes:
      secretProviderClass: "azure-postgres-secrets"
```

2. **Add volumeMount to all containers**:

```yaml
volumeMounts:
- name: postgres-secrets-store
  mountPath: "/mnt/secrets-store-postgres"
  readOnly: true
```

**Apply changes:**

```bash
# Development (rolling update - zero downtime)
kubectl apply -f Infrastructure/IaC/kubernetes/backend/backend-development.yaml

# Monitor rollout
kubectl rollout status deployment/backend-deployment -n development
kubectl rollout status deployment/celery-worker-deployment -n development
kubectl rollout status deployment/celery-beat-deployment -n development

# Verify pods are running
kubectl get pods -n development

# Check logs for any errors
kubectl logs -n development deployment/backend-deployment --tail=50

# Production (after development is stable)
kubectl apply -f Infrastructure/IaC/kubernetes/backend/backend-production.yaml

# Monitor rollout
kubectl rollout status deployment/backend-deployment -n production
kubectl rollout status deployment/celery-worker-deployment -n production
kubectl rollout status deployment/celery-beat-deployment -n production
```

### Step 5: Update PostgreSQL Deployments (Brief Downtime)

**Schedule maintenance window for production!**

**Files to modify:**
- `Infrastructure/IaC/kubernetes/databases/postgres-development.yaml`
- `Infrastructure/IaC/kubernetes/databases/postgres-production.yaml`

**Changes needed:**

1. **Add volume**:

```yaml
volumes:
- name: postgres-secrets-store
  csi:
    driver: secrets-store.csi.k8s.io
    readOnly: true
    volumeAttributes:
      secretProviderClass: "azure-postgres-secrets"
```

2. **Add volumeMount**:

```yaml
volumeMounts:
- name: postgres-secrets-store
  mountPath: "/mnt/secrets-store"
  readOnly: true
```

**Apply changes:**

```bash
# Development
kubectl apply -f Infrastructure/IaC/kubernetes/databases/postgres-development.yaml

# Wait for pod to be ready
kubectl wait --for=condition=ready pod -l app=postgres -n development --timeout=120s

# Verify
kubectl logs -n development deployment/postgres --tail=20

# Production (during maintenance window)
kubectl apply -f Infrastructure/IaC/kubernetes/databases/postgres-production.yaml

# Wait for pod to be ready
kubectl wait --for=condition=ready pod -l app=postgres -n production --timeout=120s

# Verify
kubectl logs -n production deployment/postgres --tail=20
```

### Step 6: Validation (10 minutes)

```bash
# Check all pods are running
kubectl get pods -n development
kubectl get pods -n production

# Check backend health
curl https://assetmgmt.duckdns.org/health/live/
curl https://gwcassetmgmt.duckdns.org/health/live/

# Check database connectivity from backend
kubectl exec -n development deployment/backend-deployment -- env | grep POSTGRES
kubectl exec -n production deployment/backend-deployment -- env | grep POSTGRES

# Test database connection
kubectl run -n development postgres-test --rm -it --restart=Never \
  --image=postgres:16-alpine -- \
  psql -h postgres-service.development.svc.cluster.local \
       -U postgres -d asset_management -c "SELECT version();"
```

### Step 7: Cleanup (After 48 hours of stability)

```bash
# Backup current secrets
kubectl get secret database-secret -n development -o yaml > backup-database-secret-development.yaml
kubectl get secret database-secret -n production -o yaml > backup-database-secret-production.yaml

# Remove database-secret sections from:
# - Infrastructure/IaC/kubernetes/secrets/secrets-development.yaml (lines 1-16)
# - Infrastructure/IaC/kubernetes/secrets/secrets-production.yaml (lines 1-16)

# Note: The CSI driver will continue to create the database-secret automatically
```

## Rollback Procedure

If issues occur:

```bash
# Rollback backend deployments
kubectl rollout undo deployment/backend-deployment -n {namespace}
kubectl rollout undo deployment/celery-worker-deployment -n {namespace}
kubectl rollout undo deployment/celery-beat-deployment -n {namespace}

# Rollback PostgreSQL (if needed)
kubectl rollout undo deployment/postgres -n {namespace}

# Verify rollback
kubectl rollout status deployment/backend-deployment -n {namespace}
```

## Troubleshooting

### Issue: Pods not starting

```bash
# Check pod events
kubectl describe pod <pod-name> -n <namespace>

# Check CSI driver logs
kubectl logs -n kube-system -l app=secrets-store-csi-driver

# Check SecretProviderClass
kubectl describe secretproviderclass azure-postgres-secrets -n <namespace>
```

### Issue: Secrets not mounting

```bash
# Verify Key Vault access
az keyvault secret show --vault-name kv-assetmgmt-8wiskw --name postgres-host-development

# Check Managed Identity permissions
az keyvault show --name kv-assetmgmt-8wiskw --query "properties.accessPolicies[?objectId=='acfd2886-b345-4b7a-a674-ab1b83980d29']"

# Check CSI driver status
kubectl get pods -n kube-system | grep csi
```

### Issue: Database connection failures

```bash
# Check environment variables in pod
kubectl exec -n <namespace> deployment/backend-deployment -- env | grep POSTGRES

# Check mounted secrets
kubectl exec -n <namespace> deployment/backend-deployment -- ls -la /mnt/secrets-store-postgres

# Check Kubernetes secret created by CSI
kubectl get secret database-secret -n <namespace> -o yaml
```

## Important Notes

1. **Zero Downtime**: Backend deployments use rolling updates (maxUnavailable: 0)
2. **Brief Downtime**: PostgreSQL deployment will have 30-60 seconds downtime
3. **Production**: Schedule PostgreSQL update during maintenance window
4. **Security**: Update production passwords after initial setup
5. **Monitoring**: Watch logs for 24-48 hours before cleanup

## Success Criteria

- ✅ All pods running and healthy
- ✅ Backend health checks passing
- ✅ Database connections working
- ✅ Celery tasks processing
- ✅ No errors in application logs
- ✅ Secrets mounted in all pods

## Support

For detailed information, see:
- Full migration plan: `POSTGRES-KEYVAULT-MIGRATION-PLAN.md`
- Auth0 reference: `secret-provider-class-auth0-{env}.yaml`

---

**Last Updated**: 2025-10-22  
**Status**: Ready for Implementation