# Production Storage Deployment Plan

## Overview
This document outlines the plan to sync the Infrastructure folder from the `develop` branch to the `main` branch and deploy Azure Storage for the production environment.

---

## Current State Analysis

### Git Repository Status
- **Current Branch**: `develop`
- **Target Branch**: `main`
- **Scope**: Merge entire `Infrastructure/` folder from develop to main

### Existing Infrastructure Components

#### 1. Storage Module (`Infrastructure/IaC/terraform/modules/storage/`)
The storage module is production-ready with the following features:
- ✅ Environment-aware naming (uses `var.environment`)
- ✅ Geo-redundant storage support (GRS for production)
- ✅ Private endpoint support
- ✅ Network access controls
- ✅ Soft delete and versioning
- ✅ Multiple containers (assets, backups, logs, web)
- ✅ File share for persistent volumes

#### 2. Production Configuration (`terraform.tfvars.production`)
Already exists with production-optimized settings:
- **Storage Tier**: Standard
- **Replication**: GRS (Geo-Redundant Storage)
- **Public Access**: Disabled (secure)
- **Private Endpoint**: Enabled
- **Soft Delete Retention**: 30 days
- **File Share Quota**: 200 GB

---

## Deployment Plan

### Phase 1: Git Synchronization ✅

#### Step 1.1: Verify Current State
```bash
# Check current branch
git branch

# Check for uncommitted changes
git status

# View what will be merged
git diff main..develop -- Infrastructure/
```

#### Step 1.2: Switch to Main Branch
```bash
# Fetch latest changes
git fetch origin

# Switch to main branch
git checkout main

# Pull latest main branch changes
git pull origin main
```

#### Step 1.3: Sync ONLY Infrastructure Folder (Preserve Other Files)
**IMPORTANT**: This approach syncs ONLY the Infrastructure folder, preserving all other files on main branch.

```bash
# Checkout ONLY the Infrastructure folder from develop branch
# This will NOT affect backend/, frontend/, or other folders
git checkout develop -- Infrastructure/

# Review what will be committed
git status
git diff --cached

# Commit the changes
git commit -m "Sync Infrastructure folder from develop to main

- Merge only Infrastructure folder changes from develop
- Preserve all other main branch files (backend, frontend, etc.)
- Include storage module with production-ready settings
- Prepare for production storage deployment"
```

**Why This Approach?**
- ✅ Only syncs Infrastructure folder
- ✅ Preserves all developer changes in backend/, frontend/, etc.
- ✅ No merge conflicts with other folders
- ✅ Clean, targeted sync

#### Step 1.4: Push to Remote
```bash
# Push merged changes to main
git push origin main
```

---

### Phase 2: Production Storage Deployment 🚀

#### Prerequisites
Before deploying, ensure you have:
1. ✅ Azure CLI installed and authenticated
2. ✅ Terraform installed (>= 1.0)
3. ✅ Appropriate Azure permissions (Contributor or Owner role)
4. ✅ Service Principal credentials (if using automated deployment)

#### Step 2.1: Prepare Environment Variables
Create a file `production.env` (DO NOT commit this file):

```bash
# Azure Authentication
export ARM_CLIENT_ID="<your-service-principal-client-id>"
export ARM_CLIENT_SECRET="<your-service-principal-client-secret>"
export ARM_SUBSCRIPTION_ID="<your-subscription-id>"
export ARM_TENANT_ID="<your-tenant-id>"

# Terraform Variables (Sensitive)
export TF_VAR_database_connection_string="<production-db-connection-string>"
export TF_VAR_redis_connection_string="<production-redis-connection-string>"
export TF_VAR_jwt_secret_key="<production-jwt-secret>"
```

#### Step 2.2: Initialize Terraform
```bash
cd Infrastructure/IaC/terraform

# Initialize Terraform with production backend
terraform init

# Validate configuration
terraform validate
```

#### Step 2.3: Plan Storage Deployment
```bash
# Create a plan targeting only storage resources
terraform plan \
  -var-file="terraform.tfvars.production" \
  -target=module.storage \
  -target=azurerm_resource_group.main \
  -target=module.networking \
  -out=production-storage.tfplan

# Review the plan carefully
terraform show production-storage.tfplan
```

#### Step 2.4: Deploy Storage
```bash
# Apply the plan
terraform apply production-storage.tfplan

# Verify deployment
terraform output storage_account_name
terraform output storage_account_primary_blob_endpoint
```

#### Step 2.5: Verify Deployment
```bash
# Get storage account details
az storage account show \
  --name $(terraform output -raw storage_account_name) \
  --resource-group $(terraform output -raw resource_group_name)

# List containers
az storage container list \
  --account-name $(terraform output -raw storage_account_name) \
  --auth-mode login

# Verify private endpoint (if enabled)
az network private-endpoint list \
  --resource-group $(terraform output -raw resource_group_name)
```

---

## Storage Resources Created

### 1. Storage Account
- **Name Pattern**: `st{environment}ams{random-6-chars}`
- **Example**: `stproductionamsabc123`
- **Tier**: Standard
- **Replication**: GRS (Geo-Redundant Storage)
- **Location**: East US (with geo-replication to paired region)

### 2. Blob Containers
| Container | Purpose | Access Level |
|-----------|---------|--------------|
| `assets` | Application asset files | Private |
| `backups` | Database and application backups | Private |
| `logs` | Application and system logs | Private |
| `web` | Static web content (if needed) | Private |

### 3. File Share
- **Name**: `app-data`
- **Quota**: 200 GB
- **Purpose**: Persistent volumes for Kubernetes

### 4. Network Security
- **Public Access**: Disabled
- **Private Endpoint**: Enabled (connected to AKS subnet)
- **Network Rules**: Only AKS subnet and Azure services allowed
- **TLS Version**: Minimum TLS 1.2

### 5. Data Protection
- **Blob Soft Delete**: 30 days retention
- **Container Soft Delete**: 30 days retention
- **Blob Versioning**: Enabled
- **Immutability**: Not configured (can be added later)

---

## Post-Deployment Tasks

### 1. Update Kubernetes Secrets
After storage is deployed, update the Kubernetes secrets with storage credentials:

```bash
# Get storage account key
STORAGE_KEY=$(terraform output -raw storage_account_primary_access_key)
STORAGE_NAME=$(terraform output -raw storage_account_name)

# Update Kubernetes secret (production namespace)
kubectl create secret generic azure-storage-secret \
  --from-literal=account-name=$STORAGE_NAME \
  --from-literal=account-key=$STORAGE_KEY \
  --namespace=production \
  --dry-run=client -o yaml | kubectl apply -f -
```

### 2. Configure Application
Update application configuration to use the new storage:

```yaml
# Example: Update configmap-production.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: production
data:
  AZURE_STORAGE_ACCOUNT: "<storage-account-name>"
  AZURE_STORAGE_CONTAINER_ASSETS: "assets"
  AZURE_STORAGE_CONTAINER_BACKUPS: "backups"
  AZURE_STORAGE_CONTAINER_LOGS: "logs"
```

### 3. Test Storage Access
```bash
# Test blob upload
az storage blob upload \
  --account-name $STORAGE_NAME \
  --container-name assets \
  --name test.txt \
  --file test.txt \
  --auth-mode login

# Test blob download
az storage blob download \
  --account-name $STORAGE_NAME \
  --container-name assets \
  --name test.txt \
  --file downloaded-test.txt \
  --auth-mode login
```

### 4. Configure Backup Strategy
Set up automated backups for critical data:

```bash
# Example: Configure blob lifecycle management
az storage account management-policy create \
  --account-name $STORAGE_NAME \
  --policy @lifecycle-policy.json
```

---

## Rollback Plan

If issues occur during deployment:

### Option 1: Terraform Destroy (Storage Only)
```bash
# Destroy only storage resources
terraform destroy \
  -var-file="terraform.tfvars.production" \
  -target=module.storage
```

### Option 2: Manual Cleanup
```bash
# Delete storage account
az storage account delete \
  --name $STORAGE_NAME \
  --resource-group $RESOURCE_GROUP \
  --yes
```

### Option 3: Git Rollback
```bash
# If git merge causes issues
git checkout main
git reset --hard origin/main
```

---

## Security Considerations

### 1. Access Control
- ✅ Use Managed Identity for AKS access to storage
- ✅ Disable shared key access after Managed Identity is configured
- ✅ Enable Azure AD authentication for storage
- ✅ Implement RBAC for storage account access

### 2. Network Security
- ✅ Private endpoint enabled (no public internet access)
- ✅ Network rules restrict access to AKS subnet only
- ✅ Azure services bypass enabled for monitoring/backup

### 3. Data Protection
- ✅ Soft delete enabled (30 days retention)
- ✅ Blob versioning enabled
- ✅ Consider enabling immutability policies for compliance
- ✅ Enable Azure Defender for Storage (optional)

### 4. Monitoring
- ✅ Enable diagnostic settings
- ✅ Send logs to Log Analytics workspace
- ✅ Configure alerts for:
  - Unauthorized access attempts
  - Unusual data transfer patterns
  - Storage capacity thresholds

---

## Cost Estimation

### Production Storage (Monthly)
- **Storage Account**: ~$0.02/GB (GRS)
- **Estimated Usage**: 200 GB
- **Transactions**: ~$0.004 per 10,000 transactions
- **Data Transfer**: First 5 GB free, then ~$0.087/GB

**Estimated Monthly Cost**: $10-50 (depending on usage)

### Cost Optimization Tips
1. Use lifecycle management to move old data to cool/archive tiers
2. Monitor and delete unused blobs
3. Consider LRS instead of GRS for non-critical data
4. Use reserved capacity for predictable workloads

---

## Monitoring and Alerts

### Key Metrics to Monitor
1. **Storage Capacity**: Alert when > 80% full
2. **Transaction Rate**: Monitor for unusual spikes
3. **Availability**: Alert on < 99.9% availability
4. **Latency**: Alert on high E2E latency
5. **Failed Requests**: Alert on authentication failures

### Sample Alert Configuration
```bash
# Create alert for storage capacity
az monitor metrics alert create \
  --name "storage-capacity-alert" \
  --resource-group $RESOURCE_GROUP \
  --scopes $(terraform output -raw storage_account_id) \
  --condition "avg UsedCapacity > 160000000000" \
  --description "Storage account is over 80% capacity"
```

---

## Compliance and Governance

### Tags Applied
All storage resources are tagged with:
- `Project`: Asset Management System
- `Environment`: production
- `ManagedBy`: Terraform
- `Owner`: DevOps Team
- `CostCenter`: IT-Production
- `Branch`: main
- `Criticality`: High

### Compliance Features
- ✅ Encryption at rest (Microsoft-managed keys)
- ✅ Encryption in transit (TLS 1.2+)
- ✅ Audit logging enabled
- ✅ Soft delete for data recovery
- ✅ Private endpoint for network isolation

---

## Troubleshooting

### Common Issues

#### Issue 1: Terraform State Lock
```bash
# If state is locked
terraform force-unlock <lock-id>
```

#### Issue 2: Permission Denied
```bash
# Verify Azure permissions
az role assignment list --assignee $(az account show --query user.name -o tsv)
```

#### Issue 3: Private Endpoint Connection Failed
```bash
# Check private endpoint status
az network private-endpoint show \
  --name <pe-name> \
  --resource-group <rg-name>
```

#### Issue 4: Storage Account Name Conflict
```bash
# Storage account names must be globally unique
# If conflict occurs, Terraform will generate a new random suffix
# Check the actual name: terraform output storage_account_name
```

---

## Next Steps After Deployment

1. ✅ **Update Key Vault** (Separate Task)
   - Store storage connection strings in Key Vault
   - Configure environment-specific secrets
   - Update application to read from Key Vault

2. ✅ **Configure Monitoring**
   - Set up Azure Monitor alerts
   - Configure Log Analytics integration
   - Create dashboards for storage metrics

3. ✅ **Implement Backup Strategy**
   - Configure blob lifecycle management
   - Set up automated backups
   - Test restore procedures

4. ✅ **Update CI/CD Pipelines**
   - Update deployment scripts to use new storage
   - Configure artifact storage
   - Update backup/restore jobs

5. ✅ **Documentation**
   - Update runbooks
   - Document access procedures
   - Create disaster recovery plan

---

## Support and Contacts

### Team Contacts
- **DevOps Team**: devops@company.com
- **Infrastructure Lead**: infrastructure@company.com
- **Security Team**: security@company.com

### Azure Support
- **Support Portal**: https://portal.azure.com/#blade/Microsoft_Azure_Support/HelpAndSupportBlade
- **Documentation**: https://docs.microsoft.com/azure/storage/

---

## Appendix

### A. Terraform Module Structure
```
Infrastructure/IaC/terraform/
├── main.tf                          # Main configuration
├── variables.tf                     # Variable definitions
├── outputs.tf                       # Output definitions
├── terraform.tfvars.production      # Production variables
└── modules/
    └── storage/
        ├── main.tf                  # Storage resources
        ├── variables.tf             # Storage variables
        └── outputs.tf               # Storage outputs
```

### B. Storage Account Naming Convention
- **Pattern**: `st{environment}ams{random}`
- **Development**: `stdevamsXXXXXX`
- **Production**: `stproductionamsXXXXXX`
- **Length**: 3-24 characters (lowercase, numbers only)

### C. Useful Commands Reference
```bash
# Terraform
terraform init
terraform plan -var-file="terraform.tfvars.production"
terraform apply -var-file="terraform.tfvars.production"
terraform output
terraform state list
terraform state show module.storage.azurerm_storage_account.main

# Azure CLI
az storage account list
az storage account show --name <name>
az storage container list --account-name <name>
az storage blob list --account-name <name> --container-name <container>

# Kubernetes
kubectl get secrets -n production
kubectl describe secret azure-storage-secret -n production
kubectl get configmap -n production
```

---

## Document Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-10-14 | DevOps Team | Initial deployment plan |

---

**Status**: Ready for Deployment ✅
**Last Updated**: 2025-10-14
**Next Review**: After successful deployment