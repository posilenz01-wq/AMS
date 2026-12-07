# Environment Separation Analysis: Azure Resource Sharing Problem

**Date:** 2025-10-14  
**Status:** Analysis Complete  
**Priority:** 🔴 CRITICAL

## Executive Summary

The Asset Management System has a **critical infrastructure problem**: Azure Container Registry (ACR) and Azure Storage are shared between Development and Production environments, while Kubernetes resources are properly separated by namespace. This creates significant security, compliance, and operational risks.

**Key Findings:**
- ✅ Kubernetes resources properly isolated by namespace
- ❌ Single ACR shared across all environments
- ❌ Single Azure Storage Account shared across all environments
- ❌ Storage credentials hardcoded in source code and Kubernetes manifests
- ❌ No environment parameterization in Terraform modules

**Immediate Actions Required:**
1. Separate Azure Storage Accounts per environment (CRITICAL)
2. Remove hardcoded credentials from code (CRITICAL)
3. Implement Azure Key Vault for secrets management (HIGH)

---

## Current State Architecture

### Infrastructure Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    Azure Subscription                            │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │              Single AKS Cluster                             │ │
│  │                                                              │ │
│  │  ┌──────────────────┐      ┌──────────────────┐           │ │
│  │  │   development    │      │   production     │           │ │
│  │  │   namespace      │      │   namespace      │           │ │
│  │  │                  │      │                  │           │ │
│  │  │  - Backend       │      │  - Backend       │           │ │
│  │  │  - Frontend      │      │  - Frontend      │           │ │
│  │  │  - Postgres      │      │  - Postgres      │           │ │
│  │  │  - Redis         │      │  - Redis         │           │ │
│  │  └──────────────────┘      └──────────────────┘           │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │    ❌ SHARED: Azure Container Registry (acrgwcacr)         │ │
│  │         - All environment images in single registry         │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │    ❌ SHARED: Azure Storage (stassetmgmtdevmnscb3)         │ │
│  │         - Containers: assets, backups, logs, web            │ │
│  │         - No environment separation                          │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Component Status

| Component | Separation Status | Details |
|-----------|------------------|---------|
| **Kubernetes Namespaces** | ✅ Properly Separated | `development` and `production` namespaces |
| **Deployments** | ✅ Properly Separated | Backend, Frontend, Celery per namespace |
| **Databases** | ✅ Properly Separated | PostgreSQL, Redis per namespace |
| **Secrets/ConfigMaps** | ✅ Properly Separated | Per namespace configuration |
| **Azure Container Registry** | ❌ **SHARED** | Single ACR for all environments |
| **Azure Storage** | ❌ **SHARED** | Single storage account for all environments |

---

## Critical Problems Identified

### 1. Data Isolation Violation 🔴 CRITICAL

**Problem:**
Both Development and Production environments write to the same Azure Storage account and containers.

**Evidence:**
```python
# backend/settings/azure_storage.py (Lines 13-14)
AZURE_STORAGE_ACCOUNT_NAME = "stassetmgmtdevmnscb3"  # Hardcoded - same for all
AZURE_STORAGE_ACCOUNT_KEY = "<redacted>"

AZURE_DEFAULT_CONTAINER = "assets"  # Same container for dev and prod
```

```yaml
# Both environments use identical storage configuration
# backend-development.yaml (Lines 198-203)
# backend-production.yaml (Lines 198-203)
- name: AZURE_STORAGE_ACCOUNT_NAME
  value: "stassetmgmtdevmnscb3"
- name: AZURE_STORAGE_ACCOUNT_KEY
  value: "<redacted>"
- name: AZURE_DEFAULT_CONTAINER
  value: "asset-files"
```

**Risks:**
- Production data can be corrupted by development activities
- Compliance violations (GDPR, SOC2, HIPAA)
- No audit trail separation
- Cannot restore production independently

### 2. Security Exposure 🔴 CRITICAL

**Problem:**
Storage credentials are hardcoded in source code and committed to version control.

**Evidence:**
- Credentials visible in [`backend/settings/azure_storage.py`](../../backend/settings/azure_storage.py:13-14)
- Credentials visible in [`backend-development.yaml`](../../Infrastructure/IaC/kubernetes/backend/backend-development.yaml:198-201)
- Credentials visible in [`backend-production.yaml`](../../Infrastructure/IaC/kubernetes/backend/backend-production.yaml:198-201)

**Risks:**
- Credential leakage through version control
- Unauthorized access to all environment data
- Cannot rotate credentials without code changes
- Same credentials exposed to all developers

### 3. Container Registry Namespace Collision 🟡 MEDIUM

**Problem:**
Single ACR stores images for all environments with only branch-based tagging.

**Evidence:**
```yaml
# .gitlab-ci.yml (Lines 21-24)
variables:
  AZURE_CONTAINER_REGISTRY: $AZURE_CONTAINER_REGISTRY  # Same for all

# Image tagging (Lines 233-234)
FRONT_TAG="${AZURE_CONTAINER_REGISTRY}/asset-mgmt-frontend:develop-${SHORT}"
BACK_TAG="${AZURE_CONTAINER_REGISTRY}/asset-mgmt-backend:main-${SHORT}"
```

**Risks:**
- Production could pull development images
- Image cleanup affects all environments
- No clear audit trail per environment

### 4. Lack of Terraform Parameterization 🟡 MEDIUM

**Problem:**
Terraform modules don't support environment-specific resource creation.

**Evidence:**
```hcl
# modules/storage/main.tf (Line 19)
resource "azurerm_storage_account" "main" {
  name = "st${replace(var.resource_prefix, "-", "")}${random_string.storage_suffix.result}"
  # No environment parameter
}

# modules/container-registry/main.tf (Line 5)
resource "azurerm_container_registry" "main" {
  name = "acr${replace(var.resource_prefix, "-", "")}"
  # No environment parameter
}
```

**Risks:**
- Cannot deploy multiple environments with same code
- Manual intervention required for each environment
- Infrastructure drift between environments

---

## Resource Sharing Analysis

### Current Configuration Flow

```
Terraform (Single Deployment)
    │
    ├──► Creates: 1x ACR (shared)
    │              └─► Used by: dev + prod
    │
    ├──► Creates: 1x Storage Account (shared)
    │              ├─► Container: assets (shared)
    │              ├─► Container: backups (shared)
    │              ├─► Container: logs (shared)
    │              └─► Container: web (shared)
    │
    └──► Creates: 1x AKS Cluster
              ├──► Namespace: development
              │         └──► Uses: Shared ACR + Shared Storage
              └──► Namespace: production
                        └──► Uses: Shared ACR + Shared Storage
```

### Backend Storage Usage

**File Handler Service:**
```python
# backend/apps/core/utils/file_handler.py
class AzureBlobService:
    @classmethod
    def upload_frombytes(cls, file_name, data, container_name=AZURE_DEFAULT_CONTAINER):
        # Uses shared storage account
        client = BlobServiceClient.from_connection_string(AZURE_CONNECTION_STRING)
        container = client.get_container_client(container_name)
        # Uploads to shared container
```

**URL Generation:**
```python
# backend/apps/core/utils/file_handler.py (Lines 77-78)
def generate_public_url(cls, container_name, blob_name):
    return f"{AZURE_BLOB_PUBLIC_URL}/{container_name}/{blob_name}"
    # Returns: https://stassetmgmtdevmnscb3.blob.core.windows.net/assets/file.pdf
```

### Frontend Storage Consumption

- Frontend receives file URLs from backend API
- URLs point to shared storage: `https://stassetmgmtdevmnscb3.blob.core.windows.net/`
- No direct Azure Storage SDK usage in frontend
- Consumes URLs via services: `assetDisposalService`, `assetTransferService`, `activityService`

---

## Impact Assessment

### Business Impact Matrix

| Impact Area | Severity | Current Risk | Post-Fix Risk |
|------------|----------|--------------|---------------|
| **Data Integrity** | 🔴 Critical | Production data corruption | ✅ Isolated |
| **Compliance** | 🔴 Critical | GDPR/SOC2 violations | ✅ Compliant |
| **Security** | 🔴 Critical | Exposed credentials | ✅ Secured |
| **Operational Stability** | 🟠 High | Dev impacts prod | ✅ Independent |
| **Disaster Recovery** | 🟠 High | Cannot restore independently | ✅ Independent |
| **Cost Management** | 🟡 Medium | No cost attribution | ✅ Tracked |

### Technical Debt

- **Immediate:** Remove hardcoded credentials
- **Short-term:** Separate storage accounts
- **Medium-term:** Implement Key Vault integration
- **Long-term:** Full IaC with environment parameterization

---

## Recommendations

### Phase 1: Immediate Actions (Week 1-2) 🔴 CRITICAL

#### 1.1 Create Separate Storage Accounts

**Terraform Changes:**
```hcl
# Add environment variable
variable "environment" {
  description = "Environment name (dev, prod)"
  type        = string
}

# Update storage module
resource "azurerm_storage_account" "main" {
  name = "st${var.resource_prefix}${var.environment}${random_string.storage_suffix.result}"
  
  tags = merge(var.tags, {
    Environment = var.environment
  })
}

# Environment-specific containers
resource "azurerm_storage_container" "assets" {
  name = "assets"
  storage_account_name = azurerm_storage_account.main.name
}
```

**Result:**
- `stassetmgmtdev<suffix>` - Development
- `stassetmgmtprod<suffix>` - Production

#### 1.2 Move Credentials to Kubernetes Secrets

**Create Secrets (not in version control):**
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: azure-storage-secret
  namespace: development
type: Opaque
stringData:
  account-name: stassetmgmtdev<suffix>
  account-key: <from-keyvault>
```

**Update Deployments:**
```yaml
env:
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

#### 1.3 Update Backend Configuration

**Make Environment-Aware:**
```python
# backend/settings/azure_storage.py
import os

AZURE_STORAGE_ACCOUNT_NAME = os.getenv("AZURE_STORAGE_ACCOUNT_NAME")
AZURE_STORAGE_ACCOUNT_KEY = os.getenv("AZURE_STORAGE_ACCOUNT_KEY")

if not AZURE_STORAGE_ACCOUNT_NAME or not AZURE_STORAGE_ACCOUNT_KEY:
    raise ValueError("Azure Storage credentials must be set via environment variables")

ENVIRONMENT = os.getenv("ENVIRONMENT", "dev")
AZURE_DEFAULT_CONTAINER = "assets"
AZURE_BLOB_PUBLIC_URL = f"https://{AZURE_STORAGE_ACCOUNT_NAME}.blob.core.windows.net"
```

### Phase 2: Short-term Improvements (Week 3-4) 🟠 HIGH

#### 2.1 Separate Container Registries

**Create Environment-Specific ACRs:**
```hcl
resource "azurerm_container_registry" "main" {
  name = "acr${var.resource_prefix}${var.environment}"
  
  tags = merge(var.tags, {
    Environment = var.environment
  })
}
```

**Update CI/CD:**
```yaml
variables:
  DEV_ACR: acrgwcacrdev.azurecr.io
  PROD_ACR: acrgwcacrprod.azurecr.io

build-frontend-dev:
  script:
    - export REGISTRY=$DEV_ACR
```

#### 2.2 Implement Azure Key Vault

**Install CSI Driver:**
```yaml
apiVersion: secrets-store.csi.x-k8s.io/v1
kind: SecretProviderClass
metadata:
  name: azure-storage-secrets
  namespace: development
spec:
  provider: azure
  parameters:
    keyvaultName: "kv-assetmgmt-dev"
    objects: |
      array:
        - objectName: storage-account-name
          objectType: secret
        - objectName: storage-account-key
          objectType: secret
```

#### 2.3 Implement Terraform Workspaces

```bash
terraform workspace new dev
terraform workspace new prod

terraform workspace select dev
terraform apply -var-file="environments/dev.tfvars"
```

### Phase 3: Long-term Enhancements (Month 2-3) 🟡 MEDIUM

- Implement resource tagging strategy
- Set up Azure RBAC per environment
- Implement environment-specific monitoring
- Create automated backup/restore procedures

---

## Migration Plan

### Pre-Migration Checklist

- [ ] Backup all production data
- [ ] Create new storage accounts (dev and prod)
- [ ] Test new storage with dev environment
- [ ] Update Terraform modules
- [ ] Update backend code
- [ ] Update Kubernetes manifests
- [ ] Update CI/CD pipelines
- [ ] Create rollback plan

### Migration Steps

1. **Create New Resources** (No downtime)
   - Provision new storage accounts
   - Set up Key Vault secrets
   - Test with dev environment

2. **Update Development** (Minimal impact)
   - Update dev secrets
   - Deploy updated backend
   - Migrate dev data
   - Verify functionality

3. **Update Production** (Scheduled maintenance)
   - Schedule maintenance window
   - Update prod secrets
   - Deploy updated backend
   - Migrate prod data
   - Verify and monitor

4. **Cleanup** (After verification)
   - Remove old shared resources
   - Update documentation
   - Remove hardcoded credentials

---

## Cost Analysis

### Current State
- 1x ACR Standard: ~$5/month
- 1x Storage Account (LRS): ~$20/month
- **Total: ~$25/month**

### Proposed State
- 2x ACR Standard: ~$10/month
- 2x Storage Account (LRS): ~$40/month
- 1x Key Vault: ~$0.03/month
- **Total: ~$50/month**

**Additional Cost: ~$25/month (100% increase)**

**Justification:** Critical security, compliance, and operational requirements justify the cost.

---

## Success Criteria

### Technical
- ✅ Zero shared Azure resources between environments
- ✅ All credentials in Key Vault
- ✅ No hardcoded credentials
- ✅ Independent deployment per environment

### Operational
- ✅ Zero production incidents from dev activities
- ✅ Independent backup/restore
- ✅ Clear cost attribution
- ✅ Audit trail per environment

### Compliance
- ✅ Data isolation achieved
- ✅ Security audit findings resolved
- ✅ Access control implemented

---

## Appendix

### Key File References

**Terraform:**
- [`Infrastructure/IaC/terraform/main.tf`](../../Infrastructure/IaC/terraform/main.tf)
- [`Infrastructure/IaC/terraform/modules/container-registry/main.tf`](../../Infrastructure/IaC/terraform/modules/container-registry/main.tf)
- [`Infrastructure/IaC/terraform/modules/storage/main.tf`](../../Infrastructure/IaC/terraform/modules/storage/main.tf)

**Kubernetes:**
- [`Infrastructure/IaC/kubernetes/backend/backend-development.yaml`](../../Infrastructure/IaC/kubernetes/backend/backend-development.yaml)
- [`Infrastructure/IaC/kubernetes/backend/backend-production.yaml`](../../Infrastructure/IaC/kubernetes/backend/backend-production.yaml)

**Backend:**
- [`backend/settings/azure_storage.py`](../../backend/settings/azure_storage.py)
- [`backend/apps/core/utils/file_handler.py`](../../backend/apps/core/utils/file_handler.py)

**CI/CD:**
- [`.gitlab-ci.yml`](../../.gitlab-ci.yml)

---

**Document Version:** 1.0  
**Last Updated:** 2025-10-14  
**Next Review:** 2025-11-14