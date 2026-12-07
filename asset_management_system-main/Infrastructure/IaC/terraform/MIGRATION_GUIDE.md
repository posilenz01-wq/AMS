# Migration Guide: Environment Separation for ACR and Storage

**Date:** 2025-10-14  
**Status:** Ready for Implementation  
**Priority:** 🔴 CRITICAL

## Overview

This guide provides step-by-step instructions for migrating from shared Azure Container Registry (ACR) and Storage Account to environment-separated resources.

## 🎯 Migration Goals

- ✅ Separate ACR for Development and Production
- ✅ Separate Storage Accounts for Development and Production
- ✅ Zero downtime for production
- ✅ Maintain data integrity
- ✅ Remove hardcoded credentials

## 📋 Pre-Migration Checklist

### 1. Backup Current State

```bash
# Backup Terraform state
cp terraform.tfstate terraform.tfstate.backup.$(date +%Y%m%d)

# Backup current storage data (if needed)
az storage blob download-batch \
  --account-name stassetmgmtdevmnscb3 \
  --source assets \
  --destination ./backup/assets

# Document current ACR images
az acr repository list --name acrgwcacr --output table > acr-images-backup.txt
```

### 2. Verify Prerequisites

- [ ] Terraform >= 1.0 installed
- [ ] Azure CLI authenticated
- [ ] Sufficient Azure subscription quota
- [ ] Team notified of upcoming changes
- [ ] Maintenance window scheduled (for production)

## 🚀 Migration Steps

### Phase 1: Deploy Development Environment (No Impact)

#### Step 1.1: Initialize New Configuration

```bash
cd Infrastructure/IaC/terraform

# Initialize Terraform with new modules
terraform init -upgrade

# Validate configuration
terraform validate
```

#### Step 1.2: Plan Development Deployment

```bash
# Review what will be created
terraform plan -var-file="terraform.tfvars.development" -out=dev-migration.tfplan

# Expected new resources:
# + azurerm_container_registry.main (acrassetmgmtdevelopment)
# + azurerm_storage_account.main (stassetmgmtdevelopment<suffix>)
# + azurerm_storage_container.assets
# + azurerm_storage_container.backups
# + azurerm_storage_container.logs
# + azurerm_storage_container.web
```

#### Step 1.3: Apply Development Changes

```bash
# Deploy new development resources
terraform apply dev-migration.tfplan

# Capture outputs
terraform output -json > dev-outputs.json
```

#### Step 1.4: Update Development Kubernetes Secrets

```bash
# Get new storage credentials
DEV_STORAGE_NAME=$(terraform output -raw storage_account_name)
DEV_STORAGE_KEY=$(terraform output -raw storage_account_primary_access_key)
DEV_ACR_SERVER=$(terraform output -raw container_registry_login_server)

# Update Kubernetes secret in development namespace
kubectl create secret generic azure-storage-secret \
  --from-literal=account-name=$DEV_STORAGE_NAME \
  --from-literal=account-key=$DEV_STORAGE_KEY \
  --namespace=development \
  --dry-run=client -o yaml | kubectl apply -f -

# Update ACR credentials (if using admin)
kubectl create secret docker-registry acr-secret \
  --docker-server=$DEV_ACR_SERVER \
  --docker-username=$(terraform output -raw container_registry_admin_username) \
  --docker-password=$(terraform output -raw container_registry_admin_password) \
  --namespace=development \
  --dry-run=client -o yaml | kubectl apply -f -
```

#### Step 1.5: Update Development Backend Code

Update [`backend/settings/azure_storage.py`](../../backend/settings/azure_storage.py):

```python
# Remove hardcoded values
import os

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
AZURE_STORAGE_ACCOUNT_NAME = os.getenv("AZURE_STORAGE_ACCOUNT_NAME")
AZURE_STORAGE_ACCOUNT_KEY = os.getenv("AZURE_STORAGE_ACCOUNT_KEY")

if not AZURE_STORAGE_ACCOUNT_NAME or not AZURE_STORAGE_ACCOUNT_KEY:
    raise ValueError("Azure Storage credentials must be set via environment variables")

AZURE_DEFAULT_CONTAINER = "assets"
AZURE_BLOB_PUBLIC_URL = f"https://{AZURE_STORAGE_ACCOUNT_NAME}.blob.core.windows.net"
```

#### Step 1.6: Update Development Kubernetes Manifests

Update [`Infrastructure/IaC/kubernetes/backend/backend-development.yaml`](../../Infrastructure/IaC/kubernetes/backend/backend-development.yaml):

```yaml
# Replace hardcoded values with secret references
env:
- name: ENVIRONMENT
  value: "development"
- name: AZURE_STORAGE_ACCOUNT_NAME
  valueFrom:
    secretKeyRef:
      name: azure-storage-secret
      key: account-name
- name: AZURE_STORAGE_ACCOUNT_KEY
  valueFrom:
    secretKeyRef:
      name: azure-storage-secret
      key: account-key
```

#### Step 1.7: Deploy and Test Development

```bash
# Deploy updated backend
kubectl apply -f Infrastructure/IaC/kubernetes/backend/backend-development.yaml

# Verify pods are running
kubectl get pods -n development

# Test file upload/download
kubectl exec -it <backend-pod> -n development -- python manage.py shell
# >>> from apps.core.utils.file_handler import AzureBlobService
# >>> AzureBlobService.upload_frombytes("test.txt", b"test", "assets")
```

### Phase 2: Deploy Production Environment (Scheduled Maintenance)

#### Step 2.1: Schedule Maintenance Window

- **Recommended:** Sunday 2:00 AM - 4:00 AM
- **Duration:** ~2 hours
- **Notification:** Send to all stakeholders 48 hours in advance

#### Step 2.2: Pre-Production Backup

```bash
# Full backup of production storage
az storage blob download-batch \
  --account-name stassetmgmtdevmnscb3 \
  --source assets \
  --destination ./backup/production/assets \
  --pattern "*"

# Backup production database (if applicable)
kubectl exec -it <postgres-pod> -n production -- \
  pg_dump -U postgres assetmgmt > backup/production/db-$(date +%Y%m%d).sql
```

#### Step 2.3: Plan Production Deployment

```bash
# Review production changes
terraform plan -var-file="terraform.tfvars.production" -out=prod-migration.tfplan

# Expected new resources:
# + azurerm_container_registry.main (acrassetmgmtproduction)
# + azurerm_storage_account.main (stassetmgmtproduction<suffix>)
# + Storage containers (assets, backups, logs, web)
```

#### Step 2.4: Apply Production Changes

```bash
# Deploy new production resources
terraform apply prod-migration.tfplan

# Capture outputs
terraform output -json > prod-outputs.json
```

#### Step 2.5: Migrate Production Data

```bash
# Get new storage account details
PROD_STORAGE_NAME=$(terraform output -raw storage_account_name)
PROD_STORAGE_KEY=$(terraform output -raw storage_account_primary_access_key)

# Copy data from old to new storage account
az storage blob copy start-batch \
  --source-account-name stassetmgmtdevmnscb3 \
  --source-container assets \
  --destination-account-name $PROD_STORAGE_NAME \
  --destination-container assets \
  --account-name $PROD_STORAGE_NAME \
  --account-key $PROD_STORAGE_KEY

# Monitor copy progress
az storage blob list \
  --account-name $PROD_STORAGE_NAME \
  --container-name assets \
  --query "[?properties.copy.status=='pending'].name" \
  --output table
```

#### Step 2.6: Update Production Kubernetes Secrets

```bash
# Update production secrets
kubectl create secret generic azure-storage-secret \
  --from-literal=account-name=$PROD_STORAGE_NAME \
  --from-literal=account-key=$PROD_STORAGE_KEY \
  --namespace=production \
  --dry-run=client -o yaml | kubectl apply -f -

# Update ACR credentials
PROD_ACR_SERVER=$(terraform output -raw container_registry_login_server)
kubectl create secret docker-registry acr-secret \
  --docker-server=$PROD_ACR_SERVER \
  --docker-username=$(terraform output -raw container_registry_admin_username) \
  --docker-password=$(terraform output -raw container_registry_admin_password) \
  --namespace=production \
  --dry-run=client -o yaml | kubectl apply -f -
```

#### Step 2.7: Update Production Kubernetes Manifests

Update [`Infrastructure/IaC/kubernetes/backend/backend-production.yaml`](../../Infrastructure/IaC/kubernetes/backend/backend-production.yaml):

```yaml
env:
- name: ENVIRONMENT
  value: "production"
- name: AZURE_STORAGE_ACCOUNT_NAME
  valueFrom:
    secretKeyRef:
      name: azure-storage-secret
      key: account-name
- name: AZURE_STORAGE_ACCOUNT_KEY
  valueFrom:
    secretKeyRef:
      name: azure-storage-secret
      key: account-key
```

#### Step 2.8: Deploy Production Changes

```bash
# Apply updated manifests
kubectl apply -f Infrastructure/IaC/kubernetes/backend/backend-production.yaml

# Rolling restart to pick up new environment variables
kubectl rollout restart deployment/backend -n production

# Monitor rollout
kubectl rollout status deployment/backend -n production

# Verify pods are healthy
kubectl get pods -n production
```

#### Step 2.9: Verify Production

```bash
# Test file operations
kubectl exec -it <backend-pod> -n production -- python manage.py shell

# Check storage connectivity
curl https://$PROD_STORAGE_NAME.blob.core.windows.net/assets/

# Verify application functionality
# - Upload a test file
# - Download an existing file
# - Check logs for errors
```

### Phase 3: Update CI/CD Pipelines

> **📖 Detailed Documentation:** See [CI/CD ACR Configuration Guide](../../docs/infrastructure/cicd-acr-configuration.md) for complete setup instructions.

#### Step 3.1: Create Azure Service Principal for CI/CD

```bash
# Create Service Principal with required permissions
az ad sp create-for-rbac \
  --name "sp-assetmgmt-cicd" \
  --role Contributor \
  --scopes /subscriptions/<subscription-id>/resourceGroups/rg-assetmgmt \
  --sdk-auth

# Output will provide credentials for GitLab CI/CD variables:
# {
#   "clientId": "<client-id>",           # → AZURE_CLIENT_ID
#   "clientSecret": "<client-secret>",   # → AZURE_CLIENT_SECRET
#   "subscriptionId": "<subscription-id>", # → AZURE_SUBSCRIPTION_ID
#   "tenantId": "<tenant-id>"            # → AZURE_TENANT_ID
# }
```

#### Step 3.2: Grant ACR Permissions to Service Principal

```bash
# Get Service Principal Object ID
SP_ID=$(az ad sp list --display-name "sp-assetmgmt-cicd" --query "[0].id" -o tsv)

# Grant AcrPush to Development ACR
az role assignment create \
  --assignee $SP_ID \
  --role AcrPush \
  --scope /subscriptions/<subscription-id>/resourceGroups/rg-assetmgmt/providers/Microsoft.ContainerRegistry/registries/acrassetmgmtdevelopment

# Grant AcrPush to Production ACR
az role assignment create \
  --assignee $SP_ID \
  --role AcrPush \
  --scope /subscriptions/<subscription-id>/resourceGroups/rg-assetmgmt/providers/Microsoft.ContainerRegistry/registries/acrassetmgmtproduction
```

#### Step 3.3: Configure GitLab CI/CD Variables

Navigate to **GitLab → Settings → CI/CD → Variables** and add:

**Global Variables (Shared):**

| Variable Name | Value | Protected | Masked |
|--------------|-------|-----------|--------|
| `AZURE_CLIENT_ID` | `<from-step-3.1>` | ✅ Yes | ✅ Yes |
| `AZURE_CLIENT_SECRET` | `<from-step-3.1>` | ✅ Yes | ✅ Yes |
| `AZURE_TENANT_ID` | `<from-step-3.1>` | ✅ Yes | ✅ Yes |
| `AZURE_SUBSCRIPTION_ID` | `<from-step-3.1>` | ✅ Yes | ❌ No |
| `AZURE_RESOURCE_GROUP` | `rg-assetmgmt` | ❌ No | ❌ No |
| `AZURE_AKS_CLUSTER` | `aks-assetmgmt-dev` | ❌ No | ❌ No |

**Environment-Specific Variables:**

Set these with appropriate environment scopes (`development` or `production`):

```bash
# Development scope
VITE_API_BASE_URL=https://dev-api.example.com
VITE_AUTH0_DOMAIN=dev-tenant.auth0.com
VITE_AUTH0_CLIENT_ID=<dev-client-id>
# ... (see CI/CD configuration guide for complete list)

# Production scope
VITE_API_BASE_URL=https://api.example.com
VITE_AUTH0_DOMAIN=prod-tenant.auth0.com
VITE_AUTH0_CLIENT_ID=<prod-client-id>
# ... (see CI/CD configuration guide for complete list)
```

#### Step 3.4: Verify Updated `.gitlab-ci.yml`

The `.gitlab-ci.yml` has been updated with environment-aware ACR logic. Key changes:

```yaml
# Environment-separated ACR registries
variables:
  ACR_DEVELOPMENT: "acrassetmgmtdevelopment.azurecr.io"
  ACR_PRODUCTION: "acrassetmgmtproduction.azurecr.io"

# Automatic environment detection based on branch
.detect-environment: &detect-environment
  - |
    if [ "$CI_COMMIT_BRANCH" = "develop" ]; then
      export ENVIRONMENT="development"
      export AZURE_CONTAINER_REGISTRY="$ACR_DEVELOPMENT"
    elif [ "$CI_COMMIT_BRANCH" = "main" ]; then
      export ENVIRONMENT="production"
      export AZURE_CONTAINER_REGISTRY="$ACR_PRODUCTION"
    fi
```

#### Step 3.5: Test Development Pipeline

```bash
# Push to develop branch to trigger pipeline
git checkout develop
git commit --allow-empty -m "test: CI/CD with environment-separated ACR"
git push origin develop

# Monitor pipeline in GitLab CI/CD
# Expected output:
# 🔵 Environment: DEVELOPMENT
# 📦 ACR: acrassetmgmtdevelopment.azurecr.io
# ✅ Successfully authenticated to acrassetmgmtdevelopment.azurecr.io
```

#### Step 3.6: Verify Images in Development ACR

```bash
# List repositories in development ACR
az acr repository list --name acrassetmgmtdevelopment --output table

# Show tags for frontend
az acr repository show-tags \
  --name acrassetmgmtdevelopment \
  --repository asset-mgmt-frontend \
  --output table

# Show tags for backend
az acr repository show-tags \
  --name acrassetmgmtdevelopment \
  --repository asset-mgmt-backend \
  --output table
```

#### Step 3.7: Test Production Pipeline

```bash
# Push to main branch to trigger production pipeline
git checkout main
git merge develop
git push origin main

# Monitor pipeline in GitLab CI/CD
# Expected output:
# 🟢 Environment: PRODUCTION
# 📦 ACR: acrassetmgmtproduction.azurecr.io
# ✅ Successfully authenticated to acrassetmgmtproduction.azurecr.io
```

#### Step 3.8: Update Kubernetes Image References

The deployment scripts already use environment variables for image references, but verify:

```bash
# Check development deployment
kubectl get deployment backend-deployment -n development -o yaml | grep image:
# Should show: acrassetmgmtdevelopment.azurecr.io/asset-mgmt-backend:develop-<sha>

# Check production deployment
kubectl get deployment backend-deployment -n production -o yaml | grep image:
# Should show: acrassetmgmtproduction.azurecr.io/asset-mgmt-backend:main-<sha>
```

#### Step 3.9: CI/CD Migration Verification

- [ ] Service Principal created with correct permissions
- [ ] GitLab CI/CD variables configured (global and environment-specific)
- [ ] Development pipeline successfully builds and pushes to development ACR
- [ ] Production pipeline successfully builds and pushes to production ACR
- [ ] Images are correctly tagged with branch and commit SHA
- [ ] Deployments pull from correct environment-specific ACR
- [ ] No authentication errors in pipeline logs
- [ ] Image cleanup job works for both ACRs

### Phase 4: Cleanup (After Verification)

#### Step 4.1: Monitor for 7 Days

- Monitor application logs
- Check for any storage access errors
- Verify all features working correctly
- Collect user feedback

#### Step 4.2: Remove Old Resources (After Confirmation)

```bash
# ⚠️ ONLY after confirming everything works!

# Delete old shared ACR (if no longer needed)
az acr delete --name acrgwcacr --resource-group rg-assetmgmt --yes

# Delete old shared storage (if no longer needed)
az storage account delete \
  --name stassetmgmtdevmnscb3 \
  --resource-group rg-assetmgmt \
  --yes
```

#### Step 4.3: Update Documentation

- [ ] Update architecture diagrams
- [ ] Update runbooks
- [ ] Update team wiki
- [ ] Archive old credentials

## 🔄 Rollback Plan

If issues occur during migration:

### Development Rollback

```bash
# Revert Kubernetes secrets to old values
kubectl create secret generic azure-storage-secret \
  --from-literal=account-name=stassetmgmtdevmnscb3 \
  --from-literal=account-key=<old-key> \
  --namespace=development \
  --dry-run=client -o yaml | kubectl apply -f -

# Restart pods
kubectl rollout restart deployment/backend -n development
```

### Production Rollback

```bash
# Revert to old storage account
kubectl create secret generic azure-storage-secret \
  --from-literal=account-name=stassetmgmtdevmnscb3 \
  --from-literal=account-key=<old-key> \
  --namespace=production \
  --dry-run=client -o yaml | kubectl apply -f -

# Rolling restart
kubectl rollout restart deployment/backend -n production
kubectl rollout status deployment/backend -n production
```

## ✅ Post-Migration Verification

### Checklist

- [ ] Development environment fully functional
- [ ] Production environment fully functional
- [ ] All file uploads/downloads working
- [ ] No errors in application logs
- [ ] CI/CD pipelines updated and working
- [ ] Team trained on new setup
- [ ] Documentation updated
- [ ] Old credentials removed from code
- [ ] Monitoring alerts configured

### Verification Commands

```bash
# Check resource separation
terraform output -json environment_resources

# Verify storage accounts
az storage account list --query "[?contains(name, 'assetmgmt')].{Name:name, Environment:tags.Environment}" -o table

# Verify ACRs
az acr list --query "[?contains(name, 'assetmgmt')].{Name:name, Environment:tags.Environment}" -o table

# Check Kubernetes secrets
kubectl get secrets -n development | grep azure-storage
kubectl get secrets -n production | grep azure-storage
```

## 📞 Support

If you encounter issues during migration:

1. Check the [Troubleshooting section](README.md#troubleshooting) in README.md
2. Review Terraform logs: `export TF_LOG=DEBUG`
3. Check Azure Portal for resource status
4. Contact DevOps team

## 📚 References

- [Environment Separation Analysis](../../docs/infrastructure/environment-separation-analysis.md)
- [CI/CD ACR Configuration Guide](../../docs/infrastructure/cicd-acr-configuration.md)
- [Terraform README](README.md)
- [Azure Storage Migration Guide](https://docs.microsoft.com/en-us/azure/storage/common/storage-migration-overview)
- [GitLab CI/CD Documentation](https://docs.gitlab.com/ee/ci/)
- [Azure Container Registry Documentation](https://docs.microsoft.com/en-us/azure/container-registry/)

---

**Document Version:** 1.0  
**Last Updated:** 2025-10-14  
**Maintained By:** DevOps Team