# Azure Key Vault Auth0 Integration - Setup Guide

**Document Version:** 1.0  
**Last Updated:** 2025-10-16  
**Status:** ✅ PRODUCTION READY  
**Implementation Date:** 2025-10-16

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Prerequisites](#prerequisites)
4. [Implementation Components](#implementation-components)
5. [Step-by-Step Setup](#step-by-step-setup)
6. [Secret Flow](#secret-flow)
7. [Deployment Process](#deployment-process)
8. [Verification](#verification)
9. [Troubleshooting](#troubleshooting)
10. [Security Best Practices](#security-best-practices)

---

## Overview

This guide documents the complete implementation of Azure Key Vault integration for Auth0 credentials in the Asset Management System. The implementation uses the Azure Key Vault Provider for Secrets Store CSI Driver to securely mount Auth0 secrets from Azure Key Vault into Kubernetes pods.

### What Was Implemented

- ✅ All Auth0 secrets stored in Azure Key Vault (12 secrets total)
- ✅ SecretProviderClass resources for both environments
- ✅ Backend deployments updated to use Kubernetes Secrets
- ✅ CSI Driver enabled and verified on AKS cluster
- ✅ Zero hardcoded credentials in deployment files
- ✅ Automated secret sync from Key Vault to Kubernetes

### Key Benefits

- **Enhanced Security**: Secrets stored in Azure Key Vault with encryption at rest
- **Centralized Management**: Single source of truth for all Auth0 credentials
- **Audit Trail**: All secret access logged in Azure Monitor
- **Rotation Support**: Secrets can be rotated without code changes
- **Environment Isolation**: Separate secrets for development and production

---

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Azure Key Vault                              │
│                  kv-assetmgmt-8wiskw                            │
│                                                                  │
│  ┌──────────────────────┐    ┌──────────────────────┐         │
│  │  Development Secrets │    │  Production Secrets  │         │
│  │  (6 Auth0 secrets)   │    │  (6 Auth0 secrets)   │         │
│  └──────────────────────┘    └──────────────────────┘         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ Managed Identity
                              │ (acfd2886-b345-4b7a-a674-ab1b83980d29)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    AKS Cluster (aks-assetmgmt)                  │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐   │
│  │         CSI Driver (secrets-store.csi.k8s.io)          │   │
│  │                                                         │   │
│  │  ┌──────────────────┐      ┌──────────────────┐      │   │
│  │  │ SecretProvider   │      │ SecretProvider   │      │   │
│  │  │ Class (dev)      │      │ Class (prod)     │      │   │
│  │  └──────────────────┘      └──────────────────┘      │   │
│  └────────────────────────────────────────────────────────┘   │
│                              │                                  │
│                              ▼                                  │
│  ┌────────────────────────────────────────────────────────┐   │
│  │         Kubernetes Secrets (auth0-secret)              │   │
│  │  - AUTH0_DOMAIN                                        │   │
│  │  - AUTH0_CLIENT_ID                                     │   │
│  │  - AUTH0_CLIENT_SECRET                                 │   │
│  │  - AUTH0_API_IDENTIFIER                                │   │
│  │  - AUTH0_MANAGEMENT_CLIENT_ID                          │   │
│  │  - AUTH0_MANAGEMENT_CLIENT_SECRET                      │   │
│  └────────────────────────────────────────────────────────┘   │
│                              │                                  │
│                              ▼                                  │
│  ┌────────────────────────────────────────────────────────┐   │
│  │         Application Pods                                │   │
│  │  - Backend Deployment                                   │   │
│  │  - Celery Worker                                        │   │
│  │  - Celery Beat                                          │   │
│  └────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### Component Interaction Flow

1. **Azure Key Vault** stores all Auth0 secrets with proper tagging and metadata
2. **AKS Managed Identity** authenticates to Key Vault using system-assigned identity
3. **CSI Driver** mounts secrets from Key Vault as volumes in pods
4. **SecretProviderClass** defines which secrets to sync and how to map them
5. **Kubernetes Secrets** are automatically created from mounted secrets
6. **Application Pods** consume secrets via environment variables

---

## Prerequisites

Before implementing this solution, ensure you have:

### Azure Resources

- ✅ Azure Key Vault: `kv-assetmgmt-8wiskw`
- ✅ AKS Cluster with CSI Driver enabled
- ✅ Managed Identity with Key Vault access
- ✅ Azure CLI installed and configured

### Kubernetes Resources

- ✅ Namespaces: `development` and `production`
- ✅ CSI Driver pods running in `kube-system`
- ✅ Azure provider pods running in `kube-system`

### Access Requirements

- Azure subscription access
- Key Vault `Get` and `List` permissions
- Kubernetes cluster admin access
- GitLab CI/CD pipeline access

---

## Implementation Components

### 1. Azure Key Vault Secrets

**Key Vault Name:** `kv-assetmgmt-8wiskw`  
**Tenant ID:** `76015437-c81b-4212-bb16-d81ed693aa5f`  
**Managed Identity Client ID:** `acfd2886-b345-4b7a-a674-ab1b83980d29`

#### Development Environment Secrets (6)

| Secret Name | Description | Rotation Policy |
|-------------|-------------|-----------------|
| `auth0-domain-development` | Auth0 tenant domain | No rotation |
| `auth0-client-id-development` | Auth0 application client ID | No rotation |
| `auth0-client-secret-development` | Auth0 application client secret | 180 days |
| `auth0-api-identifier-development` | Auth0 API identifier/audience | No rotation |
| `auth0-management-client-id-development` | Auth0 Management API client ID | No rotation |
| `auth0-management-client-secret-development` | Auth0 Management API client secret | 180 days |

#### Production Environment Secrets (6)

| Secret Name | Description | Rotation Policy |
|-------------|-------------|-----------------|
| `auth0-domain-production` | Auth0 tenant domain | No rotation |
| `auth0-client-id-production` | Auth0 application client ID | No rotation |
| `auth0-client-secret-production` | Auth0 application client secret | 180 days |
| `auth0-api-identifier-production` | Auth0 API identifier/audience | No rotation |
| `auth0-management-client-id-production` | Auth0 Management API client ID | No rotation |
| `auth0-management-client-secret-production` | Auth0 Management API client secret | 180 days |

**Total Secrets:** 12 (6 per environment)

### 2. SecretProviderClass Resources

Two SecretProviderClass resources define how secrets are synced:

- [`Infrastructure/IaC/kubernetes/secrets/secret-provider-class-auth0-development.yaml`](../../Infrastructure/IaC/kubernetes/secrets/secret-provider-class-auth0-development.yaml)
- [`Infrastructure/IaC/kubernetes/secrets/secret-provider-class-auth0-production.yaml`](../../Infrastructure/IaC/kubernetes/secrets/secret-provider-class-auth0-production.yaml)

**Key Configuration:**
```yaml
metadata:
  name: azure-auth0-secrets
  namespace: development  # or production
spec:
  provider: azure
  parameters:
    usePodIdentity: "false"
    useVMManagedIdentity: "true"
    userAssignedIdentityID: "acfd2886-b345-4b7a-a674-ab1b83980d29"
    keyvaultName: "kv-assetmgmt-8wiskw"
    tenantId: "76015437-c81b-4212-bb16-d81ed693aa5f"
```

### 3. Kubernetes Secret Mapping

The SecretProviderClass creates a Kubernetes Secret named `auth0-secret` with the following keys:

```yaml
secretObjects:
  - secretName: auth0-secret
    type: Opaque
    data:
      - objectName: AUTH0_DOMAIN
        key: AUTH0_DOMAIN
      - objectName: AUTH0_CLIENT_ID
        key: AUTH0_CLIENT_ID
      - objectName: AUTH0_CLIENT_SECRET
        key: AUTH0_CLIENT_SECRET
      - objectName: AUTH0_API_IDENTIFIER
        key: AUTH0_API_IDENTIFIER
      - objectName: AUTH0_MANAGEMENT_CLIENT_ID
        key: AUTH0_MANAGEMENT_CLIENT_ID
      - objectName: AUTH0_MANAGEMENT_CLIENT_SECRET
        key: AUTH0_MANAGEMENT_CLIENT_SECRET
```

### 4. Backend Deployment Integration

All backend deployments mount the CSI volume and reference the Kubernetes Secret:

**Volume Mount:**
```yaml
volumes:
  - name: auth0-secrets-store
    csi:
      driver: secrets-store.csi.k8s.io
      readOnly: true
      volumeAttributes:
        secretProviderClass: "azure-auth0-secrets"

volumeMounts:
  - name: auth0-secrets-store
    mountPath: "/mnt/secrets-store"
    readOnly: true
```

**Environment Variables:**
```yaml
env:
  - name: AUTH0_DOMAIN
    valueFrom:
      secretKeyRef:
        name: auth0-secret
        key: AUTH0_DOMAIN
  - name: AUTH0_CLIENT_SECRET
    valueFrom:
      secretKeyRef:
        name: auth0-secret
        key: AUTH0_CLIENT_SECRET
  # ... (all 6 Auth0 environment variables)
```

---

## Step-by-Step Setup

### Phase 1: Verify Prerequisites

#### Step 1.1: Verify CSI Driver Installation

```bash
# Check CSI driver pods
kubectl get pods -n kube-system -l app=secrets-store-csi-driver

# Expected output: All pods in Running state
# NAME                                     READY   STATUS    RESTARTS   AGE
# csi-secrets-store-xxxxx                  3/3     Running   0          10d
# csi-secrets-store-xxxxx                  3/3     Running   0          10d
```

#### Step 1.2: Verify Azure Provider Pods

```bash
# Check Azure provider pods
kubectl get pods -n kube-system -l app=secrets-store-provider-azure

# Expected output: All pods in Running state
# NAME                                     READY   STATUS    RESTARTS   AGE
# csi-secrets-store-provider-azure-xxxxx   1/1     Running   0          10d
```

#### Step 1.3: Verify Key Vault Access

```bash
# Test Key Vault access
az keyvault secret list \
  --vault-name kv-assetmgmt-8wiskw \
  --query "[?tags.service=='auth0'].name" \
  -o table

# Expected output: List of 12 Auth0 secrets
```

### Phase 2: Populate Key Vault (Already Completed)

The secrets have already been populated using the script:
[`Infrastructure/IaC/scripts/populate-auth0-secrets.sh`](../../Infrastructure/IaC/scripts/populate-auth0-secrets.sh)

To verify secrets are present:

```bash
# List all Auth0 secrets
az keyvault secret list \
  --vault-name kv-assetmgmt-8wiskw \
  --query "[?tags.service=='auth0'].{Name:name, Environment:tags.environment}" \
  -o table
```

### Phase 3: Deploy SecretProviderClass (Already Completed)

The SecretProviderClass resources have been created and are deployed via CI/CD pipeline.

To verify deployment:

```bash
# Check development SecretProviderClass
kubectl get secretproviderclass azure-auth0-secrets -n development

# Check production SecretProviderClass
kubectl get secretproviderclass azure-auth0-secrets -n production

# View details
kubectl describe secretproviderclass azure-auth0-secrets -n development
```

### Phase 4: Backend Deployment (Already Completed)

The backend deployments have been updated to:
1. Mount the CSI volume
2. Reference the `auth0-secret` Kubernetes Secret
3. Use environment variables from the secret

Files updated:
- [`Infrastructure/IaC/kubernetes/backend/backend-development.yaml`](../../Infrastructure/IaC/kubernetes/backend/backend-development.yaml)
- [`Infrastructure/IaC/kubernetes/backend/backend-production.yaml`](../../Infrastructure/IaC/kubernetes/backend/backend-production.yaml)

---

## Secret Flow

### How Secrets Flow from Key Vault to Applications

```
1. Pod Creation
   └─> Pod spec includes CSI volume with SecretProviderClass reference

2. CSI Driver Activation
   └─> CSI driver detects volume mount request
   └─> Reads SecretProviderClass configuration

3. Azure Authentication
   └─> Uses Managed Identity to authenticate to Azure
   └─> Managed Identity: acfd2886-b345-4b7a-a674-ab1b83980d29

4. Key Vault Access
   └─> Connects to kv-assetmgmt-8wiskw
   └─> Retrieves secrets listed in SecretProviderClass

5. Secret Mounting
   └─> Mounts secrets as files in /mnt/secrets-store
   └─> Creates Kubernetes Secret (auth0-secret)

6. Application Access
   └─> Pod reads environment variables from Kubernetes Secret
   └─> Application uses Auth0 credentials
```

### Secret Sync Timing

- **Initial Sync**: When pod starts (during volume mount)
- **Periodic Sync**: Every 2 minutes (CSI driver default)
- **Pod Restart**: Secrets re-synced on pod restart
- **Secret Update**: New values available within 2 minutes

---

## Deployment Process

### CI/CD Pipeline Deployment

**IMPORTANT:** All deployments are done via GitLab CI/CD pipeline, not manual `kubectl apply`.

#### Pipeline Stages

1. **Build Stage**: Builds Docker images
2. **Deploy Stage**: Deploys to Kubernetes using Kustomize
3. **Verify Stage**: Verifies deployment health

#### Deployment Command (in pipeline)

```bash
# The pipeline uses this command structure:
kubectl apply -k Infrastructure/IaC/kubernetes/overlays/${ENVIRONMENT}
```

#### Manual Verification (Read-Only)

```bash
# View current deployment
kubectl get deployment backend-deployment -n development -o yaml

# Check secret mounting
kubectl get pods -n development -l app=asset-mgmt-backend
kubectl describe pod <pod-name> -n development | grep -A 10 "Volumes:"
```

### Rollout Strategy

The deployment uses a **RollingUpdate** strategy:

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1
    maxUnavailable: 0
```

This ensures:
- Zero downtime during deployment
- New pods start before old pods terminate
- Secrets are available before application starts

---

## Verification

### Verify Secret Sync

#### 1. Check SecretProviderClass Status

```bash
# Development
kubectl get secretproviderclass azure-auth0-secrets -n development

# Production
kubectl get secretproviderclass azure-auth0-secrets -n production

# Expected output:
# NAME                  AGE
# azure-auth0-secrets   10d
```

#### 2. Verify Kubernetes Secret Creation

```bash
# Check if auth0-secret exists
kubectl get secret auth0-secret -n development

# View secret keys (not values)
kubectl get secret auth0-secret -n development -o jsonpath='{.data}' | jq 'keys'

# Expected output:
# [
#   "AUTH0_API_IDENTIFIER",
#   "AUTH0_CLIENT_ID",
#   "AUTH0_CLIENT_SECRET",
#   "AUTH0_DOMAIN",
#   "AUTH0_MANAGEMENT_CLIENT_ID",
#   "AUTH0_MANAGEMENT_CLIENT_SECRET"
# ]
```

#### 3. Verify Secret Mounting in Pods

```bash
# Get a backend pod name
POD_NAME=$(kubectl get pods -n development -l app=asset-mgmt-backend -o jsonpath='{.items[0].metadata.name}')

# Check if secrets are mounted
kubectl exec -n development $POD_NAME -- ls -la /mnt/secrets-store

# Expected output: List of secret files
# AUTH0_CLIENT_ID
# AUTH0_CLIENT_SECRET
# AUTH0_DOMAIN
# AUTH0_API_IDENTIFIER
# AUTH0_MANAGEMENT_CLIENT_ID
# AUTH0_MANAGEMENT_CLIENT_SECRET
```

#### 4. Verify Environment Variables

```bash
# Check if environment variables are set (without showing values)
kubectl exec -n development $POD_NAME -- env | grep AUTH0

# Expected output:
# AUTH0_DOMAIN=...
# AUTH0_CLIENT_ID=...
# AUTH0_CLIENT_SECRET=...
# AUTH0_API_IDENTIFIER=...
# AUTH0_MANAGEMENT_CLIENT_ID=...
# AUTH0_MANAGEMENT_CLIENT_SECRET=...
```

#### 5. Check Application Logs

```bash
# View backend logs for Auth0 initialization
kubectl logs -n development $POD_NAME --tail=100 | grep -i auth0

# Should show successful Auth0 initialization
```

### Health Checks

```bash
# Check pod health
kubectl get pods -n development -l app=asset-mgmt-backend

# All pods should be Running with READY 1/1

# Check deployment status
kubectl rollout status deployment/backend-deployment -n development

# Expected: deployment "backend-deployment" successfully rolled out
```

---

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: SecretProviderClass Not Found

**Symptoms:**
```
Error: SecretProviderClass "azure-auth0-secrets" not found
```

**Solution:**
```bash
# Verify SecretProviderClass exists
kubectl get secretproviderclass -n development

# If missing, check CI/CD pipeline logs
# SecretProviderClass should be deployed via pipeline
```

#### Issue 2: Secrets Not Mounting

**Symptoms:**
- Pod stuck in `ContainerCreating` state
- Error: `failed to mount secrets store objects`

**Diagnosis:**
```bash
# Check pod events
kubectl describe pod <pod-name> -n development

# Check CSI driver logs
kubectl logs -n kube-system -l app=secrets-store-provider-azure --tail=100
```

**Common Causes:**
1. **Managed Identity not configured**: Verify identity has Key Vault access
2. **Key Vault name incorrect**: Check `keyvaultName` in SecretProviderClass
3. **Secrets don't exist**: Verify secrets in Key Vault
4. **Network issues**: Check AKS to Key Vault connectivity

**Solution:**
```bash
# Verify Managed Identity
az aks show --resource-group rg-assetmgmt --name aks-assetmgmt \
  --query "identityProfile.kubeletidentity.clientId" -o tsv

# Should match: acfd2886-b345-4b7a-a674-ab1b83980d29

# Verify Key Vault access
az keyvault show --name kv-assetmgmt-8wiskw \
  --query "properties.accessPolicies[?objectId=='<managed-identity-object-id>']"
```

#### Issue 3: Kubernetes Secret Not Created

**Symptoms:**
- Secrets mount successfully but Kubernetes Secret not created
- Error: `secret "auth0-secret" not found`

**Diagnosis:**
```bash
# Check if secret exists
kubectl get secret auth0-secret -n development

# Check SecretProviderClass configuration
kubectl get secretproviderclass azure-auth0-secrets -n development -o yaml
```

**Solution:**
- Verify `secretObjects` section in SecretProviderClass
- Ensure pod is running (secret only created when pod mounts volume)
- Restart pod to trigger secret creation

```bash
# Restart deployment to trigger secret creation
kubectl rollout restart deployment/backend-deployment -n development
```

#### Issue 4: Environment Variables Not Set

**Symptoms:**
- Application errors: "AUTH0_DOMAIN not set"
- Environment variables missing in pod

**Diagnosis:**
```bash
# Check pod environment variables
kubectl exec -n development <pod-name> -- env | grep AUTH0
```

**Solution:**
- Verify deployment YAML has correct `secretKeyRef` references
- Ensure secret name matches: `auth0-secret`
- Ensure secret keys match environment variable names
- Redeploy via CI/CD pipeline

#### Issue 5: Secret Values Not Updating

**Symptoms:**
- Updated secret in Key Vault but pod still uses old value

**Solution:**
```bash
# Secrets sync every 2 minutes, but pod restart is faster
kubectl rollout restart deployment/backend-deployment -n development

# Wait for rollout to complete
kubectl rollout status deployment/backend-deployment -n development
```

### Debug Commands

```bash
# View CSI driver logs
kubectl logs -n kube-system -l app=secrets-store-csi-driver --tail=100

# View Azure provider logs
kubectl logs -n kube-system -l app=secrets-store-provider-azure --tail=100

# Check pod events
kubectl get events -n development --sort-by='.lastTimestamp' | grep <pod-name>

# Describe SecretProviderClass
kubectl describe secretproviderclass azure-auth0-secrets -n development

# Check secret details
kubectl describe secret auth0-secret -n development
```

---

## Security Best Practices

### 1. Access Control

✅ **Implemented:**
- Managed Identity used for authentication (no credentials in code)
- Least privilege access (Get and List only)
- Separate secrets per environment

⚠️ **Recommendations:**
### Testing with Test Pods

During implementation, test pods were used to verify secret mounting before updating production deployments.

#### Test Pod Deployment

Test pod manifests are available:
- [`Infrastructure/IaC/kubernetes/secrets/test-pod-development.yaml`](../../Infrastructure/IaC/kubernetes/secrets/test-pod-development.yaml)
- [`Infrastructure/IaC/kubernetes/secrets/test-pod-production.yaml`](../../Infrastructure/IaC/kubernetes/secrets/test-pod-production.yaml)

**Test Pod Configuration:**
```yaml
apiVersion: v1
kind: Pod
metadata:
  name: auth0-secret-test-pod
  namespace: development  # or production
spec:
  containers:
  - name: busybox
    image: busybox:latest
    command: ["sleep", "3600"]
    volumeMounts:
    - name: secrets-store
      mountPath: "/mnt/secrets-store"
      readOnly: true
  volumes:
  - name: secrets-store
    csi:
      driver: secrets-store.csi.k8s.io
      readOnly: true
      volumeAttributes:
        secretProviderClass: "azure-auth0-secrets"
```

#### Running Test Pod Verification

```bash
# Deploy test pod
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/test-pod-development.yaml

# Wait for pod to be ready
kubectl wait --for=condition=Ready pod/auth0-secret-test-pod -n development --timeout=60s

# Verify secrets are mounted
kubectl exec -n development auth0-secret-test-pod -- ls -la /mnt/secrets-store

# Expected output: All 6 Auth0 secret files
# AUTH0_API_IDENTIFIER
# AUTH0_CLIENT_ID
# AUTH0_CLIENT_SECRET
# AUTH0_DOMAIN
# AUTH0_MANAGEMENT_CLIENT_ID
# AUTH0_MANAGEMENT_CLIENT_SECRET

# Read a secret value (for testing only - never log production secrets!)
kubectl exec -n development auth0-secret-test-pod -- cat /mnt/secrets-store/AUTH0_DOMAIN

# Verify Kubernetes Secret was created
kubectl get secret auth0-secret -n development

# Clean up test pod
kubectl delete pod auth0-secret-test-pod -n development
```

#### Test Pod Verification Checklist

- [ ] Test pod starts successfully
- [ ] CSI volume mounts without errors
- [ ] All 6 secret files present in `/mnt/secrets-store`
- [ ] Secret values match Key Vault values
- [ ] Kubernetes Secret `auth0-secret` created automatically
- [ ] Secret has all 6 keys with correct values
- [ ] No errors in CSI driver logs
- [ ] No errors in Azure provider logs

- Regularly audit Key Vault access logs
- Use Azure RBAC for Key Vault access control
- Implement IP restrictions for Key Vault access

### 2. Secret Rotation

✅ **Implemented:**
- 180-day rotation policy for client secrets
- Secrets tagged with rotation metadata

⚠️ **Recommendations:**
- Set up Azure Monitor alerts for expiring secrets
- Document rotation procedures (see [Operations Runbook](./azure-keyvault-auth0-operations.md))
- Test rotation process in development first

### 3. Audit and Monitoring

✅ **Implemented:**
- All Key Vault access logged
- Secrets tagged with environment and service

⚠️ **Recommendations:**
- Enable Azure Key Vault diagnostic settings
- Send logs to Log Analytics workspace
- Create alerts for:
  - Failed secret access attempts
  - Secrets nearing expiration
  - Unusual access patterns

### 4. Disaster Recovery

✅ **Implemented:**
- Soft delete enabled (7-day recovery period)
- Secrets backed up in Key Vault

⚠️ **Recommendations:**
- Document recovery procedures
- Test secret recovery process
- Maintain offline backup of critical secrets (encrypted)

### 5. Network Security

✅ **Implemented:**
- Secrets transmitted over TLS
- CSI driver uses secure connections

⚠️ **Recommendations:**
- Consider enabling Key Vault firewall
- Use Private Endpoints for production
- Restrict Key Vault access to AKS subnet only

---

## Related Documentation

- [Operations Runbook](./azure-keyvault-auth0-operations.md) - Day-to-day operations guide
- [Quick Reference Card](./azure-keyvault-auth0-quick-reference.md) - Common commands and info
- [Integration Plan](./azure-keyvault-integration-plan.md) - Overall Key Vault strategy
- [Implementation Summary](./azure-keyvault-auth0-implementation.md) - Technical implementation details

---

## Support and Escalation

### For Issues

1. Check [Troubleshooting](#troubleshooting) section
2. Review [Operations Runbook](./azure-keyvault-auth0-operations.md)
3. Check CSI driver and Azure provider logs
4. Contact DevOps team

### Emergency Contacts

- **DevOps Team**: devops@example.com
- **Security Team**: security@example.com
- **On-Call Engineer**: See PagerDuty rotation

---

**Document Maintained By:** DevOps Team  
**Last Reviewed:** 2025-10-16  
**Next Review:** 2025-11-16