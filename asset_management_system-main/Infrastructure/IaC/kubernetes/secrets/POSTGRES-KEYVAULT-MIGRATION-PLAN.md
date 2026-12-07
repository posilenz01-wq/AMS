# PostgreSQL Credentials Migration to Azure Key Vault - Implementation Plan

## Executive Summary

This document outlines the zero-downtime migration strategy for moving PostgreSQL database credentials from Kubernetes Secrets to Azure Key Vault using the CSI Secret Store driver. The migration follows the same pattern successfully implemented for Auth0 credentials.

## Current State Analysis

### Existing Configuration

**Key Vault**: `kv-assetmgmt-8wiskw`  
**Managed Identity**: `acfd2886-b345-4b7a-a674-ab1b83980d29`  
**Tenant ID**: `76015437-c81b-4212-bb16-d81ed693aa5f`

### Current PostgreSQL Credentials Location

#### Development Environment
- **File**: `Infrastructure/IaC/kubernetes/secrets/secrets-development.yaml`
- **Secret Name**: `database-secret`
- **Namespace**: `development`
- **Current Values**:
  - `host`: postgres-service.development.svc.cluster.local
  - `database`: asset_management
  - `username`: postgres
  - `password`: postgres

#### Production Environment
- **File**: `Infrastructure/IaC/kubernetes/secrets/secrets-production.yaml`
- **Secret Name**: `database-secret`
- **Namespace**: `production`
- **Current Values**:
  - `host`: postgres-service.production.svc.cluster.local
  - `database`: asset_management
  - `username`: postgres
  - `password`: postgres

### Components Consuming PostgreSQL Credentials

Both environments have identical component structure:

1. **Backend Deployment** (`backend-deployment`)
   - InitContainer: `migration` (lines 71-92 dev, 71-92 prod)
   - Main Container: `backend` (lines 150-170 dev, 204-224 prod)

2. **Celery Worker Deployment** (`celery-worker-deployment`)
   - Container: `celery-worker` (lines 405-426 dev, 459-480 prod)

3. **Celery Beat Deployment** (`celery-beat-deployment`)
   - Container: `celery-beat` (lines 595-616 dev, 669-690 prod)

4. **PostgreSQL Deployment** (`postgres`)
   - Container: `postgres` (lines 44-53 in postgres-{env}.yaml)

## Migration Strategy

### Phase 1: Preparation (No Impact)

#### 1.1 Create Azure Key Vault Secrets

Execute the following Azure CLI commands to store PostgreSQL credentials in Key Vault:

```bash
# Set variables
KEY_VAULT_NAME="kv-assetmgmt-8wiskw"

# Development Environment Secrets
az keyvault secret set \
  --vault-name $KEY_VAULT_NAME \
  --name postgres-host-development \
  --value "postgres-service.development.svc.cluster.local"

az keyvault secret set \
  --vault-name $KEY_VAULT_NAME \
  --name postgres-database-development \
  --value "asset_management"

az keyvault secret set \
  --vault-name $KEY_VAULT_NAME \
  --name postgres-username-development \
  --value "postgres"

az keyvault secret set \
  --vault-name $KEY_VAULT_NAME \
  --name postgres-password-development \
  --value "postgres"

# Production Environment Secrets
az keyvault secret set \
  --vault-name $KEY_VAULT_NAME \
  --name postgres-host-production \
  --value "postgres-service.production.svc.cluster.local"

az keyvault secret set \
  --vault-name $KEY_VAULT_NAME \
  --name postgres-database-production \
  --value "asset_management"

az keyvault secret set \
  --vault-name $KEY_VAULT_NAME \
  --name postgres-username-production \
  --value "postgres"

az keyvault secret set \
  --vault-name $KEY_VAULT_NAME \
  --name postgres-password-production \
  --value "postgres"
```

#### 1.2 Verify Key Vault Access

```bash
# Verify secrets are created
az keyvault secret list --vault-name $KEY_VAULT_NAME --query "[?contains(name, 'postgres')].name" -o table

# Verify Managed Identity has access
az keyvault show --name $KEY_VAULT_NAME --query "properties.accessPolicies[?objectId=='acfd2886-b345-4b7a-a674-ab1b83980d29']"
```

#### 1.3 Create SecretProviderClass Resources

Create two new files for PostgreSQL SecretProviderClass:

**File**: `Infrastructure/IaC/kubernetes/secrets/secret-provider-class-postgres-development.yaml`
**File**: `Infrastructure/IaC/kubernetes/secrets/secret-provider-class-postgres-production.yaml`

These files will define how the CSI driver maps Key Vault secrets to Kubernetes secrets.

### Phase 2: Parallel Configuration (No Impact)

#### 2.1 Deploy SecretProviderClass

Apply the new SecretProviderClass resources:

```bash
# Development
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secret-provider-class-postgres-development.yaml

# Production
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secret-provider-class-postgres-production.yaml
```

#### 2.2 Verify SecretProviderClass

```bash
# Development
kubectl get secretproviderclass -n development
kubectl describe secretproviderclass azure-postgres-secrets -n development

# Production
kubectl get secretproviderclass -n production
kubectl describe secretproviderclass azure-postgres-secrets -n production
```

### Phase 3: Backend Deployment Update (Rolling Update - Zero Downtime)

#### 3.1 Update Backend Deployments

Modify the following files to add CSI volume mounts:
- `Infrastructure/IaC/kubernetes/backend/backend-development.yaml`
- `Infrastructure/IaC/kubernetes/backend/backend-production.yaml`

**Changes Required**:

1. Add volume definition for postgres-secrets-store (similar to auth0-secrets-store)
2. Add volumeMount to all containers (migration initContainer, backend, celery-worker, celery-beat)
3. Update secretKeyRef to reference the new `database-secret` created by CSI driver

#### 3.2 Apply Backend Changes

```bash
# Development - Rolling update (zero downtime)
kubectl apply -f Infrastructure/IaC/kubernetes/backend/backend-development.yaml

# Monitor rollout
kubectl rollout status deployment/backend-deployment -n development
kubectl rollout status deployment/celery-worker-deployment -n development
kubectl rollout status deployment/celery-beat-deployment -n development

# Production - Rolling update (zero downtime)
kubectl apply -f Infrastructure/IaC/kubernetes/backend/backend-production.yaml

# Monitor rollout
kubectl rollout status deployment/backend-deployment -n production
kubectl rollout status deployment/celery-worker-deployment -n production
kubectl rollout status deployment/celery-beat-deployment -n production
```

#### 3.3 Verify Backend Connectivity

```bash
# Development
kubectl logs -n development deployment/backend-deployment --tail=50
kubectl exec -n development deployment/backend-deployment -- env | grep POSTGRES

# Production
kubectl logs -n production deployment/backend-deployment --tail=50
kubectl exec -n production deployment/backend-deployment -- env | grep POSTGRES
```

### Phase 4: PostgreSQL Deployment Update (Brief Downtime)

**Note**: PostgreSQL deployment update will cause a brief interruption (30-60 seconds) as it's a single replica StatefulSet-like deployment.

#### 4.1 Schedule Maintenance Window

Recommended: Low-traffic period (e.g., late night/early morning)

#### 4.2 Update PostgreSQL Deployments

Modify:
- `Infrastructure/IaC/kubernetes/databases/postgres-development.yaml`
- `Infrastructure/IaC/kubernetes/databases/postgres-production.yaml`

**Changes Required**:
1. Add CSI volume mount for postgres-secrets-store
2. Update environment variable references to use CSI-provided secrets

#### 4.3 Apply PostgreSQL Changes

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

### Phase 5: Cleanup (No Impact)

#### 5.1 Remove Old Kubernetes Secrets

After successful migration and verification (recommend waiting 24-48 hours):

```bash
# Backup current secrets before deletion
kubectl get secret database-secret -n development -o yaml > backup-database-secret-development.yaml
kubectl get secret database-secret -n production -o yaml > backup-database-secret-production.yaml

# Remove database-secret from secrets YAML files
# Edit: Infrastructure/IaC/kubernetes/secrets/secrets-development.yaml
# Edit: Infrastructure/IaC/kubernetes/secrets/secrets-production.yaml
# Remove lines 1-16 (database-secret section)
```

#### 5.2 Update Documentation

Update the following files:
- `Infrastructure/IaC/kubernetes/secrets/README.md` (if exists)
- `Infrastructure/README.md`
- Add migration completion notes

## Risk Assessment & Mitigation

### Risks

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| CSI driver failure | High | Low | Keep old secrets in place during migration |
| Key Vault access issues | High | Low | Verify Managed Identity permissions before migration |
| Pod restart during migration | Medium | Medium | Use rolling updates with maxUnavailable: 0 |
| PostgreSQL downtime | Medium | High | Schedule maintenance window, communicate to users |
| Incorrect secret mapping | High | Low | Test in development first, verify with test pods |

### Rollback Plan

If issues occur during migration:

```bash
# Immediate rollback - revert to previous deployment
kubectl rollout undo deployment/backend-deployment -n {namespace}
kubectl rollout undo deployment/celery-worker-deployment -n {namespace}
kubectl rollout undo deployment/celery-beat-deployment -n {namespace}

# For PostgreSQL (if needed)
kubectl rollout undo deployment/postgres -n {namespace}

# Verify rollback
kubectl rollout status deployment/backend-deployment -n {namespace}
```

## Testing Strategy

### Pre-Migration Testing

1. **Test Pod Verification** (Development)
   ```bash
   kubectl apply -f Infrastructure/IaC/kubernetes/secrets/test-pod-postgres-development.yaml
   kubectl logs -n development test-postgres-secrets
   kubectl exec -n development test-postgres-secrets -- env | grep POSTGRES
   ```

2. **Connection Test**
   ```bash
   kubectl run -n development postgres-test --rm -it --restart=Never \
     --image=postgres:16-alpine -- \
     psql -h postgres-service.development.svc.cluster.local \
          -U postgres -d asset_management -c "SELECT version();"
   ```

### Post-Migration Validation

1. **Application Health Checks**
   ```bash
   # Check all pods are running
   kubectl get pods -n development
   kubectl get pods -n production
   
   # Check backend health endpoints
   curl https://assetmgmt.duckdns.org/health/live/
   curl https://gwcassetmgmt.duckdns.org/health/live/
   ```

2. **Database Connectivity**
   ```bash
   # Check backend logs for successful DB connections
   kubectl logs -n development deployment/backend-deployment | grep -i "database\|postgres"
   kubectl logs -n production deployment/backend-deployment | grep -i "database\|postgres"
   ```

3. **Functional Testing**
   - Login to application
   - Create/read/update test asset
   - Verify Celery tasks execute
   - Check scheduled tasks (Celery Beat)

## Implementation Timeline

### Recommended Sequence

1. **Day 1 - Preparation**
   - Create Key Vault secrets (Phase 1.1)
   - Verify access (Phase 1.2)
   - Create SecretProviderClass files (Phase 1.3)

2. **Day 2 - Development Migration**
   - Deploy SecretProviderClass (Phase 2.1-2.2)
   - Update backend deployments (Phase 3.1-3.3)
   - Test thoroughly

3. **Day 3 - Development PostgreSQL**
   - Update PostgreSQL deployment (Phase 4.1-4.3)
   - Verify end-to-end functionality

4. **Day 4-5 - Monitoring**
   - Monitor development environment
   - Address any issues

5. **Day 6 - Production Migration**
   - Deploy SecretProviderClass (Phase 2.1-2.2)
   - Update backend deployments (Phase 3.1-3.3)
   - Schedule maintenance window for PostgreSQL

6. **Day 7 - Production PostgreSQL**
   - During maintenance window: Update PostgreSQL (Phase 4.1-4.3)
   - Verify end-to-end functionality

7. **Day 8-10 - Monitoring & Cleanup**
   - Monitor production environment
   - After 48 hours: Cleanup old secrets (Phase 5)

## Success Criteria

- ✅ All pods successfully mount CSI secrets
- ✅ Backend applications connect to PostgreSQL using Key Vault credentials
- ✅ Zero failed health checks during backend migration
- ✅ PostgreSQL downtime < 2 minutes during its migration
- ✅ All Celery tasks continue processing
- ✅ No application errors in logs related to database connectivity
- ✅ Old Kubernetes secrets removed after 48-hour stability period

## Communication Plan

### Stakeholders to Notify

1. **Development Team** - Before starting migration
2. **Operations Team** - For monitoring during migration
3. **End Users** - For PostgreSQL maintenance window (production only)

### Notification Template (Production PostgreSQL Update)

```
Subject: Scheduled Maintenance - Asset Management System Database

Dear Users,

We will be performing a brief database maintenance on [DATE] at [TIME].

Expected Duration: 2-5 minutes
Impact: Application will be temporarily unavailable
Reason: Security enhancement - migrating credentials to Azure Key Vault

We apologize for any inconvenience.

Best regards,
DevOps Team
```

## Appendix

### A. Key Vault Secret Naming Convention

```
Format: {service}-{property}-{environment}

Examples:
- postgres-host-development
- postgres-database-production
- postgres-username-development
- postgres-password-production
```

### B. Useful Commands

```bash
# Check CSI driver status
kubectl get pods -n kube-system | grep csi

# View SecretProviderClass
kubectl get secretproviderclass -A

# Check secret sync status
kubectl describe secretproviderclass azure-postgres-secrets -n development

# View mounted secrets in pod
kubectl exec -n development deployment/backend-deployment -- ls -la /mnt/secrets-store

# Check Kubernetes secret created by CSI
kubectl get secret database-secret -n development -o yaml
```

### C. Reference Files

- Auth0 SecretProviderClass (template): `secret-provider-class-auth0-{env}.yaml`
- Backend deployments: `backend-{env}.yaml`
- PostgreSQL deployments: `postgres-{env}.yaml`
- Secrets: `secrets-{env}.yaml`

---

**Document Version**: 1.0  
**Created**: 2025-10-22  
**Author**: DevOps Team  
**Status**: Ready for Review