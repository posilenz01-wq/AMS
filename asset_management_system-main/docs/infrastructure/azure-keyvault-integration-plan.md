# ✅ IMPLEMENTATION STATUS UPDATE

## Auth0 Integration - COMPLETED ✅

**Implementation Date:** 2025-10-16  
**Status:** PRODUCTION READY  
**Environments:** Development and Production

### What Was Implemented

✅ **All Auth0 secrets migrated to Azure Key Vault**
- 12 secrets total (6 per environment)
- Stored in Key Vault: `kv-assetmgmt-8wiskw`
- Proper tagging and metadata applied
- 180-day rotation policy for client secrets

✅ **CSI Driver Integration Complete**
- SecretProviderClass resources deployed for both environments
- Kubernetes Secrets automatically synced from Key Vault
- Backend deployments updated to use Kubernetes Secrets
- Zero hardcoded credentials in deployment files

✅ **Testing and Verification Complete**
- Test pods validated secret mounting
- All backend pods successfully using Key Vault secrets
- Secret sync verified in both environments
- Application functionality confirmed

### Documentation Created

📚 **Comprehensive Documentation Suite:**
1. **[Setup Guide](./azure-keyvault-auth0-setup-guide.md)** - Complete implementation guide with architecture, step-by-step setup, and troubleshooting
2. **[Operations Runbook](./azure-keyvault-auth0-operations.md)** - Day-to-day operations, secret rotation, emergency procedures
3. **[Quick Reference Card](./azure-keyvault-auth0-quick-reference.md)** - Common commands, quick procedures, and emergency contacts
4. **[Implementation Summary](./azure-keyvault-auth0-implementation.md)** - Technical implementation details and verification

### Key Achievements

🎯 **Security Improvements:**
- Eliminated hardcoded Auth0 credentials from all deployment files
- Centralized secret management in Azure Key Vault
- Enabled audit logging for all secret access
- Implemented automated secret rotation capability

🎯 **Operational Benefits:**
- Secrets can be rotated without code changes
- Automatic sync to Kubernetes (every 2 minutes)
- Environment isolation maintained
- Emergency rollback procedures documented

### Next Steps for Other Services

The Auth0 implementation serves as a template for integrating other services:
- ✅ Auth0 (COMPLETED)
- ⏳ Database credentials (PostgreSQL)
- ⏳ Redis credentials
- ⏳ Azure Storage keys
- ⏳ Azure tenant provisioning credentials

---


# Azure Key Vault Integration Plan - Infrastructure Focus
## Asset Management System - DevOps Implementation Guide

**Document Version:** 1.0  
**Last Updated:** 2025-10-14  
**Scope:** Infrastructure/IaC folder only  
**Status:** Implementation Ready

---

## Executive Summary

This document provides a comprehensive Azure Key Vault integration plan focusing exclusively on infrastructure components that can be managed through the `Infrastructure/` folder. This approach enables secure secret management without requiring backend code changes, using Kubernetes CSI Driver to mount secrets as environment variables.

### Critical Security Issues (Infrastructure Level)

**Current State:**
- ✗ Secrets hardcoded in `Infrastructure/IaC/kubernetes/secrets/*.yaml`
- ✗ Auth0 secrets exposed in ConfigMaps (`configmap-production.yaml` lines 99, 110)
- ✗ Azure tenant provisioning credentials in plain text
- ✗ No secret rotation mechanism
- ✗ Secrets committed to Git repository

**Target State:**
- ✓ All secrets stored in Azure Key Vault
- ✓ AKS uses Managed Identity to access Key Vault
- ✓ CSI Driver mounts secrets as Kubernetes Secrets
- ✓ Zero secrets in YAML files (only references)
- ✓ Automated secret rotation capability

---

## 1. Secrets Inventory

### 1.1 Complete Secrets List

| Secret Name | Current Location | Environment | Priority |
|-------------|------------------|-------------|----------|
| **Database Secrets** |
| `database-postgres-host` | `secrets-{env}.yaml` | dev, prod | Critical |
| `database-postgres-username` | `secrets-{env}.yaml` | dev, prod | Critical |
| `database-postgres-password` | `secrets-{env}.yaml` | dev, prod | Critical |
| **Redis Secrets** |
| `redis-host` | `secrets-{env}.yaml` | dev, prod | High |
| `redis-url` | `secrets-{env}.yaml` | dev, prod | High |
| `redis-celery-broker-url` | `secrets-{env}.yaml` | dev, prod | High |
| `redis-celery-result-backend` | `secrets-{env}.yaml` | dev, prod | High |
| **Azure Storage Secrets** |
| `storage-account-name` | `secrets-{env}.yaml` | dev, prod | High |
| `storage-account-key` | `secrets-{env}.yaml` | dev, prod | High |
| `storage-default-container` | `secrets-{env}.yaml` | dev, prod | Medium |
| `storage-public-container` | `secrets-{env}.yaml` | dev, prod | Medium |
| **Auth0 Secrets (EXPOSED IN CONFIGMAP!)** |
| `auth0-client-secret` | `configmap-production.yaml:99` | dev, prod | **CRITICAL** |
| `auth0-management-client-secret` | `configmap-production.yaml:110` | dev, prod | **CRITICAL** |
| **Azure Tenant Provisioning** |
| `azure-subscription-id` | `azure-tenant-provisioning-secrets.yaml` | prod | High |
| `azure-tenant-id` | `azure-tenant-provisioning-secrets.yaml` | prod | High |
| `azure-client-id` | `azure-tenant-provisioning-secrets.yaml` | prod | High |
| `azure-client-secret` | `azure-tenant-provisioning-secrets.yaml` | prod | **CRITICAL** |
| `azure-keyvault-url` | `azure-tenant-provisioning-secrets.yaml` | prod | Medium |

**Total Secrets:** 20 across 2 environments = **40 secret values**

---

## 2. Azure Key Vault Architecture

### 2.1 Per-Environment Strategy

```
Azure Subscription
├── Development Environment
│   ├── Key Vault: kv-assetmgmt-dev-{random}
│   ├── AKS Cluster: aks-assetmgmt-dev
│   └── Managed Identity: (System-Assigned)
│
└── Production Environment
    ├── Key Vault: kv-assetmgmt-prod-{random}
    ├── AKS Cluster: aks-assetmgmt-prod
    └── Managed Identity: (System-Assigned)
```

**Benefits:**
- Complete environment isolation
- Independent access control
- Separate audit logs
- Different retention policies

### 2.2 Key Vault Configuration

#### Development
```yaml
Name: kv-assetmgmt-dev-{6-random-chars}
SKU: Standard
Soft Delete: 7 days
Purge Protection: Disabled
Public Access: Enabled (with IP restrictions)
Private Endpoint: Disabled
```

#### Production
```yaml
Name: kv-assetmgmt-prod-{6-random-chars}
SKU: Standard
Soft Delete: 90 days
Purge Protection: Enabled
Public Access: Disabled
Private Endpoint: Enabled
```

### 2.3 Access Control

| Principal | Permissions | Purpose |
|-----------|-------------|---------|
| DevOps Admin | Full Access | Management & troubleshooting |
| AKS Managed Identity | Get, List Secrets | Runtime access |
| Terraform SP | Set, Delete Secrets | Provisioning |
| CI/CD Pipeline | Get Secrets | Build-time config |

---

## 3. Secret Naming Convention

### 3.1 Standard Format

**Pattern:** `{category}-{service}-{attribute}-{environment}`

**Examples:**
```
database-postgres-password-dev
database-postgres-password-prod
auth0-backend-client-secret-prod
auth0-management-client-secret-prod
storage-azure-account-key-dev
redis-celery-broker-url-prod
azure-tenant-client-secret-prod
```

### 3.2 Secret Categories

| Category | Prefix | Examples |
|----------|--------|----------|
| Database | `database-` | `database-postgres-password-dev` |
| Authentication | `auth0-` | `auth0-client-secret-prod` |
| Storage | `storage-` | `storage-account-key-dev` |
| Cache | `redis-` | `redis-connection-string-dev` |
| Azure Services | `azure-` | `azure-client-secret-prod` |

---

## 4. Implementation Steps

### Phase 1: Enable CSI Driver (Week 1)

#### Step 1.1: Update Terraform Configuration

**File:** `Infrastructure/IaC/terraform/terraform.tfvars.development`
```hcl
# Line 93: Change from false to true
aks_key_vault_secrets_provider_enabled = true
```

**File:** `Infrastructure/IaC/terraform/terraform.tfvars.production`
```hcl
# Line 100: Change from false to true
aks_key_vault_secrets_provider_enabled = true
```

#### Step 1.2: Apply Terraform Changes

```bash
cd Infrastructure/IaC/terraform

# Development
terraform apply -var-file=terraform.tfvars.development

# Production
terraform apply -var-file=terraform.tfvars.production
```

#### Step 1.3: Verify CSI Driver Installation

```bash
# Check if CSI driver pods are running
kubectl get pods -n kube-system | grep csi

# Expected output:
# csi-secrets-store-provider-azure-xxxxx   1/1     Running
# csi-secrets-store-xxxxx                  3/3     Running
```

### Phase 2: Populate Key Vault (Week 1-2)

#### Step 2.1: Create Secret Population Script

**File:** `Infrastructure/IaC/scripts/populate-keyvault.sh` (NEW)

```bash
#!/bin/bash
# populate-keyvault.sh
# Populates Azure Key Vault with secrets from existing Kubernetes secrets

set -e

ENVIRONMENT=$1  # dev or prod
KEYVAULT_NAME=$2  # e.g., kv-assetmgmt-dev-abc123

if [ -z "$ENVIRONMENT" ] || [ -z "$KEYVAULT_NAME" ]; then
    echo "Usage: $0 <environment> <keyvault-name>"
    echo "Example: $0 dev kv-assetmgmt-dev-abc123"
    exit 1
fi

echo "Populating Key Vault: $KEYVAULT_NAME for environment: $ENVIRONMENT"

# Function to add secret to Key Vault
add_secret() {
    local secret_name=$1
    local secret_value=$2
    local category=$3
    local rotation_days=$4
    
    echo "Adding secret: $secret_name"
    az keyvault secret set \
        --vault-name "$KEYVAULT_NAME" \
        --name "$secret_name" \
        --value "$secret_value" \
        --tags \
            environment="$ENVIRONMENT" \
            category="$category" \
            rotation-policy="${rotation_days}-days" \
            created="$(date -u +%Y-%m-%d)" \
            managed-by="terraform" \
        --output none
}

# Database Secrets
echo "=== Database Secrets ==="
add_secret "database-postgres-host-${ENVIRONMENT}" "postgres-service" "database" "0"
add_secret "database-postgres-username-${ENVIRONMENT}" "postgres" "database" "0"
add_secret "database-postgres-password-${ENVIRONMENT}" "CHANGE_ME_SECURE_PASSWORD" "database" "90"
add_secret "database-postgres-database-${ENVIRONMENT}" "asset_management" "database" "0"

# Redis Secrets
echo "=== Redis Secrets ==="
add_secret "redis-host-${ENVIRONMENT}" "redis-service" "cache" "0"
add_secret "redis-port-${ENVIRONMENT}" "6379" "cache" "0"
add_secret "redis-url-${ENVIRONMENT}" "redis://redis-service:6379/1" "cache" "90"
add_secret "redis-celery-broker-url-${ENVIRONMENT}" "redis://redis-service:6379/2" "cache" "90"
add_secret "redis-celery-result-backend-${ENVIRONMENT}" "redis://redis-service:6379/2" "cache" "90"

# Azure Storage Secrets (from Terraform outputs)
echo "=== Azure Storage Secrets ==="
STORAGE_ACCOUNT_NAME=$(terraform output -raw storage_account_name 2>/dev/null || echo "stassetmgmt${ENVIRONMENT}xxxxxx")
STORAGE_ACCOUNT_KEY=$(terraform output -raw storage_account_key 2>/dev/null || echo "CHANGE_ME")

add_secret "storage-account-name-${ENVIRONMENT}" "$STORAGE_ACCOUNT_NAME" "storage" "0"
add_secret "storage-account-key-${ENVIRONMENT}" "$STORAGE_ACCOUNT_KEY" "storage" "90"
add_secret "storage-default-container-${ENVIRONMENT}" "media" "storage" "0"
add_secret "storage-public-container-${ENVIRONMENT}" "public" "storage" "0"

# Auth0 Secrets (CRITICAL - Currently in ConfigMap!)
echo "=== Auth0 Secrets ==="
echo "WARNING: Update these with actual values from Auth0 dashboard!"
add_secret "auth0-domain-${ENVIRONMENT}" "dev-1e3t2blzv1nutyh0.us.auth0.com" "authentication" "0"
add_secret "auth0-client-id-${ENVIRONMENT}" "nMiqNpr9wXDOJieBV5DLLhGGhqEVXtn0" "authentication" "0"
add_secret "auth0-client-secret-${ENVIRONMENT}" "CHANGE_ME_FROM_AUTH0" "authentication" "180"
add_secret "auth0-audience-${ENVIRONMENT}" "https://dev-1e3t2blzv1nutyh0.us.auth0.com/api/v2/" "authentication" "0"
add_secret "auth0-management-client-id-${ENVIRONMENT}" "vOLkzevF4NXJ822yNw6EYPN2nJbFjSjU" "authentication" "0"
add_secret "auth0-management-client-secret-${ENVIRONMENT}" "CHANGE_ME_FROM_AUTH0" "authentication" "180"

# Azure Tenant Provisioning Secrets
echo "=== Azure Tenant Provisioning Secrets ==="
add_secret "azure-subscription-id-${ENVIRONMENT}" "53f96efb-98b1-40eb-9e9b-c016b615c5a1" "azure-services" "0"
add_secret "azure-tenant-id-${ENVIRONMENT}" "76015437-c81b-4212-bb16-d81ed693aa5f" "azure-services" "0"
add_secret "azure-client-id-${ENVIRONMENT}" "c9e9678d-81b6-4bef-8ed1-5dbf30059407" "azure-services" "0"
add_secret "azure-client-secret-${ENVIRONMENT}" "CHANGE_ME_SECURE_SECRET" "azure-services" "90"
add_secret "azure-keyvault-url-${ENVIRONMENT}" "https://${KEYVAULT_NAME}.vault.azure.net/" "azure-services" "0"

echo ""
echo "✅ Key Vault populated successfully!"
echo ""
echo "⚠️  IMPORTANT: Update the following secrets with actual values:"
echo "  - database-postgres-password-${ENVIRONMENT}"
echo "  - storage-account-key-${ENVIRONMENT}"
echo "  - auth0-client-secret-${ENVIRONMENT}"
echo "  - auth0-management-client-secret-${ENVIRONMENT}"
echo "  - azure-client-secret-${ENVIRONMENT}"
echo ""
echo "Use: az keyvault secret set --vault-name $KEYVAULT_NAME --name <secret-name> --value <actual-value>"
```

#### Step 2.2: Execute Population Script

```bash
cd Infrastructure/IaC/scripts
chmod +x populate-keyvault.sh

# Get Key Vault name from Terraform output
cd ../terraform
KV_NAME_DEV=$(terraform output -raw key_vault_name)

# Populate development
cd ../scripts
./populate-keyvault.sh dev $KV_NAME_DEV

# Repeat for production
```

### Phase 3: Create SecretProviderClass (Week 2)

#### Step 3.1: Development SecretProviderClass

**File:** `Infrastructure/IaC/kubernetes/secrets/secret-provider-class-development.yaml` (NEW)

```yaml
apiVersion: secrets-store.csi.x-k8s.io/v1
kind: SecretProviderClass
metadata:
  name: azure-keyvault-secrets
  namespace: development
spec:
  provider: azure
  parameters:
    usePodIdentity: "false"
    useVMManagedIdentity: "true"
    userAssignedIdentityID: ""  # Empty for system-assigned MI
    keyvaultName: "KV_NAME_PLACEHOLDER"  # Replace with actual KV name
    cloudName: "AzurePublicCloud"
    tenantId: "76015437-c81b-4212-bb16-d81ed693aa5f"
    objects: |
      array:
        - |
          objectName: database-postgres-host-dev
          objectType: secret
        - |
          objectName: database-postgres-username-dev
          objectType: secret
        - |
          objectName: database-postgres-password-dev
          objectType: secret
        - |
          objectName: database-postgres-database-dev
          objectType: secret
        - |
          objectName: redis-host-dev
          objectType: secret
        - |
          objectName: redis-port-dev
          objectType: secret
        - |
          objectName: redis-url-dev
          objectType: secret
        - |
          objectName: redis-celery-broker-url-dev
          objectType: secret
        - |
          objectName: redis-celery-result-backend-dev
          objectType: secret
        - |
          objectName: storage-account-name-dev
          objectType: secret
        - |
          objectName: storage-account-key-dev
          objectType: secret
        - |
          objectName: storage-default-container-dev
          objectType: secret
        - |
          objectName: storage-public-container-dev
          objectType: secret
        - |
          objectName: auth0-domain-dev
          objectType: secret
        - |
          objectName: auth0-client-id-dev
          objectType: secret
        - |
          objectName: auth0-client-secret-dev
          objectType: secret
        - |
          objectName: auth0-audience-dev
          objectType: secret
        - |
          objectName: auth0-management-client-id-dev
          objectType: secret
        - |
          objectName: auth0-management-client-secret-dev
          objectType: secret
  secretObjects:
    - secretName: database-secret
      type: Opaque
      data:
        - objectName: database-postgres-host-dev
          key: host
        - objectName: database-postgres-username-dev
          key: username
        - objectName: database-postgres-password-dev
          key: password
        - objectName: database-postgres-database-dev
          key: database
    - secretName: redis-secret
      type: Opaque
      data:
        - objectName: redis-host-dev
          key: host
        - objectName: redis-port-dev
          key: port
        - objectName: redis-url-dev
          key: url
        - objectName: redis-celery-broker-url-dev
          key: CELERY_BROKER_URL
        - objectName: redis-celery-result-backend-dev
          key: CELERY_RESULT_BACKEND
    - secretName: storage-secret
      type: Opaque
      data:
        - objectName: storage-account-name-dev
          key: account-name
        - objectName: storage-account-key-dev
          key: account-key
        - objectName: storage-default-container-dev
          key: default-container
        - objectName: storage-public-container-dev
          key: public-container
    - secretName: auth0-secret
      type: Opaque
      data:
        - objectName: auth0-domain-dev
          key: domain
        - objectName: auth0-client-id-dev
          key: client-id
        - objectName: auth0-client-secret-dev
          key: client-secret
        - objectName: auth0-audience-dev
          key: audience
        - objectName: auth0-management-client-id-dev
          key: management-client-id
        - objectName: auth0-management-client-secret-dev
          key: management-client-secret
```

#### Step 3.2: Production SecretProviderClass

**File:** `Infrastructure/IaC/kubernetes/secrets/secret-provider-class-production.yaml` (NEW)

Same structure as development, but:
- Change namespace to `production`
- Change all `-dev` suffixes to `-prod`
- Update `keyvaultName` to production Key Vault

#### Step 3.3: Deploy SecretProviderClass

```bash
# Development
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secret-provider-class-development.yaml

# Production
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secret-provider-class-production.yaml

# Verify
kubectl get secretproviderclass -n development
kubectl get secretproviderclass -n production
```

### Phase 4: Update Deployments (Week 2-3)

#### Step 4.1: Update Backend Deployment

**File:** `Infrastructure/IaC/kubernetes/backend/backend-development.yaml`

**Changes Required:**

1. Add CSI volume to backend deployment:

```yaml
# Add to spec.template.spec.volumes (around line 320)
volumes:
  - name: secrets-store
    csi:
      driver: secrets-store.csi.k8s.io
      readOnly: true
      volumeAttributes:
        secretProviderClass: "azure-keyvault-secrets"
```

2. Add volume mount to containers:

```yaml
# Add to spec.template.spec.containers[*].volumeMounts
volumeMounts:
  - name: secrets-store
    mountPath: "/mnt/secrets-store"
    readOnly: true
```

3. Update environment variables to use secrets:

```yaml
# Replace hardcoded values with secretKeyRef
env:
  - name: AUTH0_CLIENT_SECRET
    valueFrom:
      secretKeyRef:
        name: auth0-secret
        key: client-secret
  - name: AUTH0_MANAGEMENT_CLIENT_SECRET
    valueFrom:
      secretKeyRef:
        name: auth0-secret
        key: management-client-secret
```

#### Step 4.2: Update ConfigMap

**File:** `Infrastructure/IaC/kubernetes/configmap/configmap-production.yaml`

**CRITICAL: Remove exposed secrets from ConfigMap**

```yaml
# REMOVE these lines (99-100, 109-110):
# VITE_AUTH0_MANAGEMENT_CLIENT_SECRET: "KAXDS-GMVUimKkXavJO_BPhc4gRFpjByQ-rmGdHOG1nRcrb-fRWb2r4REBVlV9fj"
# AUTH0_MANAGEMENT_CLIENT_SECRET: "KAXDS-GMVUimKkXavJO_BPhc4gRFpjByQ-rmGdHOG1nRcrb-fRWb2r4REBVlV9fj"

# These will now come from Key Vault via CSI Driver
```

### Phase 5: Migration & Testing (Week 3-4)

#### Step 5.1: Migration Checklist

```bash
# 1. Backup current secrets
kubectl get secrets -n development -o yaml > backup-secrets-dev.yaml
kubectl get secrets -n production -o yaml > backup-secrets-prod.yaml

# 2. Verify Key Vault access
kubectl run -it --rm debug --image=mcr.microsoft.com/azure-cli --restart=Never -- bash
# Inside pod:
az login --identity
az keyvault secret list --vault-name <keyvault-name>

# 3. Deploy SecretProviderClass
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secret-provider-class-development.yaml

# 4. Test with a single pod first
kubectl apply -f Infrastructure/IaC/kubernetes/backend/backend-development.yaml

# 5. Verify secrets are mounted
kubectl exec -n development deployment/backend-deployment -- ls -la /mnt/secrets-store

# 6. Check pod logs for errors
kubectl logs -n development deployment/backend-deployment --tail=100

# 7. If successful, proceed with other deployments
```

#### Step 5.2: Rollback Procedure

If issues occur:

```bash
# 1. Revert to old deployment
kubectl apply -f backup-deployment.yaml

# 2. Restore old secrets
kubectl apply -f backup-secrets-dev.yaml

# 3. Remove SecretProviderClass
kubectl delete secretproviderclass azure-keyvault-secrets -n development

# 4. Investigate issues
kubectl describe secretproviderclass azure-keyvault-secrets -n development
kubectl logs -n kube-system -l app=csi-secrets-store-provider-azure
```

---

## 5. Secret Rotation Strategy

### 5.1 Rotation Schedule

| Secret Type | Frequency | Method | Automation |
|-------------|-----------|--------|------------|
| Database Passwords | 90 days | Manual + Script | Semi-automated |
| Auth0 Secrets | 180 days | Auth0 Dashboard | Manual |
| Azure Storage Keys | 90 days | Azure CLI | Automated |
| Redis Passwords | 90 days | Manual | Semi-automated |
| API Keys | 180 days | Provider Dashboard | Manual |

### 5.2 Automated Rotation Script

**File:** `Infrastructure/IaC/scripts/rotate-storage-key.sh` (NEW)

```bash
#!/bin/bash
# rotate-storage-key.sh
# Rotates Azure Storage Account keys and updates Key Vault

set -e

ENVIRONMENT=$1
KEYVAULT_NAME=$2
STORAGE_ACCOUNT=$3

if [ -z "$ENVIRONMENT" ] || [ -z "$KEYVAULT_NAME" ] || [ -z "$STORAGE_ACCOUNT" ]; then
    echo "Usage: $0 <environment> <keyvault-name> <storage-account>"
    exit 1
fi

echo "Rotating storage key for ${ENVIRONMENT}..."

# Rotate key2 (assuming key1 is currently in use)
echo "Step 1: Regenerating key2..."
az storage account keys renew \
  --account-name "$STORAGE_ACCOUNT" \
  --key key2

# Get new key
echo "Step 2: Retrieving new key..."
NEW_KEY=$(az storage account keys list \
  --account-name "$STORAGE_ACCOUNT" \
  --query "[1].value" -o tsv)

# Update Key Vault
echo "Step 3: Updating Key Vault..."
az keyvault secret set \
  --vault-name "$KEYVAULT_NAME" \
  --name "storage-account-key-${ENVIRONMENT}" \
  --value "$NEW_KEY" \
  --tags \
    rotated="$(date -u +%Y-%m-%d)" \
    next-rotation="$(date -u -d '+90 days' +%Y-%m-%d)"

echo "✅ Key rotated successfully!"
echo "⏱️  CSI driver will sync in 2 minutes"
echo "📊 Monitor pod logs for any connection issues"
echo ""
echo "After verification, rotate key1:"
echo "  az storage account keys renew --account-name $STORAGE_ACCOUNT --key key1"
```

### 5.3 Rotation Monitoring

**File:** `Infrastructure/IaC/scripts/check-rotation-status.sh` (NEW)

```bash
#!/bin/bash
# check-rotation-status.sh
# Checks which secrets need rotation

KEYVAULT_NAME=$1
DAYS_THRESHOLD=7  # Alert if rotation due within 7 days

if [ -z "$KEYVAULT_NAME" ]; then
    echo "Usage: $0 <keyvault-name>"
    exit 1
fi

echo "Checking rotation status for: $KEYVAULT_NAME"
echo "Alert threshold: $DAYS_THRESHOLD days"
echo ""

# Get all secrets with rotation tags
SECRETS=$(az keyvault secret list --vault-name "$KEYVAULT_NAME" --query "[].name" -o tsv)

for SECRET in $SECRETS; do
    NEXT_ROTATION=$(az keyvault secret show \
        --vault-name "$KEYVAULT_NAME" \
        --name "$SECRET" \
        --query "tags.\"next-rotation\"" -o tsv 2>/dev/null)
    
    if [ -n "$NEXT_ROTATION" ]; then
        DAYS_UNTIL=$(( ($(date -d "$NEXT_ROTATION" +%s) - $(date +%s)) / 86400 ))
        
        if [ $DAYS_UNTIL -le $DAYS_THRESHOLD ]; then
            echo "⚠️  $SECRET - Due in $DAYS_UNTIL days (Next: $NEXT_ROTATION)"
        else
            echo "✅ $SECRET - OK ($DAYS_UNTIL days remaining)"
        fi
    fi
done
```

---

## 6. Deployment Scripts

### 6.1 Unified Deployment Script Update

**File:** `Infrastructure/IaC/kubernetes/deploy-unified.sh`

Add Key Vault deployment step:

```bash
# Add after namespace deployment, before secrets
deploy_secretproviderclass() {
    local env=$1
    echo "Deploying SecretProviderClass for $env..."
    
    # Get Key Vault name from Terraform
    cd ../../terraform
    KV_NAME=$(terraform output -raw key_vault_name)
    cd ../kubernetes
    
    # Update SecretProviderClass with actual KV name
    sed "s/KV_NAME_PLACEHOLDER/$KV_NAME/g" \
        secrets/secret-provider-class-${env}.yaml | \
        kubectl apply -f -
    
    echo "✅ SecretProviderClass deployed"
}

# Call in main deployment flow
deploy_secretproviderclass $ENVIRONMENT
```

### 6.2 Verification Script

**File:** `Infrastructure/IaC/scripts/verify-keyvault-integration.sh` (NEW)

```bash
#!/bin/bash
# verify-keyvault-integration.sh
# Verifies Key Vault integration is working

ENVIRONMENT=$1
NAMESPACE=$ENVIRONMENT

if [ -z "$ENVIRONMENT" ]; then
    echo "Usage: $0 <environment>"
    exit 1
fi

echo "Verifying Key Vault integration for: $ENVIRONMENT"
echo ""

# Check CSI driver pods
echo "1. Checking CSI driver pods..."
CSI_PODS=$(kubectl get pods -n kube-system -l app=csi-secrets-store-provider-azure --no-headers | wc -l)
if [ $CSI_PODS -gt 0 ]; then
    echo "✅ CSI driver pods running: $CSI_PODS"
else
    echo "❌