# Asset Management System - Terraform Infrastructure

This directory contains Terraform configurations for provisioning and managing the Azure infrastructure for the Asset Management System with **environment separation** for Development and Production environments.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Environment Separation](#environment-separation)
- [Quick Start](#quick-start)
- [Detailed Usage](#detailed-usage)
- [Resource Naming Convention](#resource-naming-convention)
- [Outputs](#outputs)
- [State Management](#state-management)
- [Security Best Practices](#security-best-practices)
- [Troubleshooting](#troubleshooting)

## 🎯 Overview

This Terraform configuration manages the following Azure resources:

- **Azure Kubernetes Service (AKS)** - Container orchestration platform
- **Azure Container Registry (ACR)** - Docker image registry (environment-specific)
- **Azure Storage Account** - Blob storage for assets, backups, logs (environment-specific)
- **Virtual Network (VNet)** - Network infrastructure
- **Azure Key Vault** - Secrets management
- **Log Analytics Workspace** - Monitoring and logging

### What's NOT Managed by Terraform

- **PostgreSQL Database** - Managed separately (deployed in Kubernetes)
- **Redis Cache** - Managed separately (deployed in Kubernetes)

## 🏗️ Architecture

### Environment Separation Strategy

```
┌─────────────────────────────────────────────────────────────────┐
│                    Azure Subscription                            │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │              Single AKS Cluster                             │ │
│  │  ┌──────────────────┐      ┌──────────────────┐           │ │
│  │  │   development    │      │   production     │           │ │
│  │  │   namespace      │      │   namespace      │           │ │
│  │  └──────────────────┘      └──────────────────┘           │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │    ✅ SEPARATED: ACR (acrassetmgmtdevelopment)            │ │
│  │    ✅ SEPARATED: ACR (acrassetmgmtproduction)             │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │    ✅ SEPARATED: Storage (stassetmgmtdevelopment<suffix>) │ │
│  │    ✅ SEPARATED: Storage (stassetmgmtproduction<suffix>)  │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## 📦 Prerequisites

### Required Tools

- **Terraform** >= 1.0
- **Azure CLI** >= 2.40.0
- **kubectl** (for AKS management)
- **Git** (for version control)

### Azure Authentication

Authenticate with Azure using one of these methods:

```bash
# Method 1: Azure CLI (recommended for local development)
az login
az account set --subscription "<subscription-id>"

# Method 2: Service Principal (recommended for CI/CD)
export ARM_CLIENT_ID="<client-id>"
export ARM_CLIENT_SECRET="<client-secret>"
export ARM_SUBSCRIPTION_ID="<subscription-id>"
export ARM_TENANT_ID="<tenant-id>"

# Method 3: Managed Identity (for Azure-hosted runners)
# Automatically configured when running on Azure VMs/Container Instances
```

## 🌍 Environment Separation

### Supported Environments

- **development** - Development environment (mapped to `develop` branch)
- **production** - Production/UAT environment (mapped to `main` branch)

### Environment-Specific Resources

Each environment gets its own:

| Resource Type | Development | Production |
|--------------|-------------|------------|
| **ACR** | `acrassetmgmtdevelopment` | `acrassetmgmtproduction` |
| **Storage** | `stassetmgmtdevelopment<suffix>` | `stassetmgmtproduction<suffix>` |
| **VNet CIDR** | `10.0.0.0/16` | `10.1.0.0/16` |
| **Node Count** | 2 (min: 1, max: 3) | 3 (min: 2, max: 10) |
| **VM Size** | Standard_D2s_v3 | Standard_D4s_v3 |
| **Storage Replication** | LRS | GRS |
| **Retention Days** | 7 days | 30 days |

## 🚀 Quick Start

### 1. Initialize Terraform

```bash
cd Infrastructure/IaC/terraform
terraform init
```

### 2. Deploy Development Environment

```bash
# Plan the deployment
terraform plan -var-file="terraform.tfvars.development" -out=dev.tfplan

# Review the plan, then apply
terraform apply dev.tfplan
```

### 3. Deploy Production Environment

```bash
# Plan the deployment
terraform plan -var-file="terraform.tfvars.production" -out=prod.tfplan

# Review the plan, then apply
terraform apply prod.tfplan
```

## 📖 Detailed Usage

### Working with Specific Environments

#### Development Environment

```bash
# Initialize (first time only)
terraform init

# Validate configuration
terraform validate

# Format code
terraform fmt -recursive

# Plan changes
terraform plan -var-file="terraform.tfvars.development"

# Apply changes
terraform apply -var-file="terraform.tfvars.development"

# Show current state
terraform show

# Get outputs
terraform output -json

# Destroy (use with caution!)
terraform destroy -var-file="terraform.tfvars.development"
```

#### Production Environment

```bash
# Plan changes
terraform plan -var-file="terraform.tfvars.production"

# Apply changes (with approval)
terraform apply -var-file="terraform.tfvars.production"

# Get specific output
terraform output container_registry_login_server
```

### Using Terraform Workspaces (Alternative Approach)

If you prefer using workspaces instead of separate tfvars files:

```bash
# Create workspaces
terraform workspace new development
terraform workspace new production

# Switch to development
terraform workspace select development
terraform apply -var="environment=development"

# Switch to production
terraform workspace select production
terraform apply -var="environment=production"

# List workspaces
terraform workspace list
```

### Retrieving Outputs for Kubernetes

After deployment, retrieve environment-specific values for Kubernetes manifests:

```bash
# Get all environment resources
terraform output -json environment_resources

# Get specific values
terraform output -raw storage_account_name
terraform output -raw container_registry_login_server

# Export for use in scripts
export ACR_NAME=$(terraform output -raw container_registry_name)
export STORAGE_ACCOUNT=$(terraform output -raw storage_account_name)
```

## 🏷️ Resource Naming Convention

### Naming Pattern

```
<resource-type><resource-prefix><environment><random-suffix>
```

### Examples

| Resource | Development | Production |
|----------|-------------|------------|
| Resource Group | `rg-assetmgmt` | `rg-assetmgmt` |
| ACR | `acrassetmgmtdevelopment` | `acrassetmgmtproduction` |
| Storage | `stassetmgmtdevelopmentabc123` | `stassetmgmtproductionxyz789` |
| AKS | `aks-assetmgmt-dev` | `aks-assetmgmt-prod` |
| Key Vault | `kv-assetmgmt-dev` | `kv-assetmgmt-prod` |
| VNet | `vnet-assetmgmt` | `vnet-assetmgmt` |

### Azure Naming Restrictions

- **Storage Account**: 3-24 characters, lowercase letters and numbers only
- **ACR**: 5-50 characters, alphanumeric only
- **Key Vault**: 3-24 characters, alphanumeric and hyphens

## 📤 Outputs

### Available Outputs

```bash
# Resource Group
terraform output resource_group_name
terraform output resource_group_location

# Container Registry (environment-specific)
terraform output container_registry_name
terraform output container_registry_login_server

# Storage Account (environment-specific)
terraform output storage_account_name
terraform output storage_account_primary_blob_endpoint

# Kubernetes Cluster
terraform output kubernetes_cluster_name
terraform output kubernetes_cluster_fqdn

# Environment Resources (for Kubernetes manifests)
terraform output -json environment_resources
```

### Using Outputs in Kubernetes Manifests

```yaml
# Example: Using Terraform outputs in Kubernetes secrets
apiVersion: v1
kind: Secret
metadata:
  name: azure-storage-secret
  namespace: development
type: Opaque
stringData:
  account-name: "$(terraform output -raw storage_account_name)"
  account-key: "$(terraform output -raw storage_account_primary_access_key)"
```

## 💾 State Management

### Local State (Current Setup)

State files are stored locally in `terraform.tfstate`. **Important considerations:**

- ⚠️ **Never commit state files to version control**
- ⚠️ State files contain sensitive information
- ⚠️ Local state doesn't support team collaboration

### Recommended: Remote State with Azure Storage

Configure remote state for production use:

```hcl
# backend.tf
terraform {
  backend "azurerm" {
    resource_group_name  = "rg-terraform-state"
    storage_account_name = "sttfstateproduction"
    container_name       = "tfstate"
    key                  = "assetmgmt-${var.environment}.tfstate"
  }
}
```

Initialize with remote backend:

```bash
terraform init -backend-config="key=assetmgmt-development.tfstate"
```

### State Locking

Azure Storage backend automatically provides state locking to prevent concurrent modifications.

## 🔒 Security Best Practices

### 1. Secrets Management

**Never commit secrets to version control!**

```bash
# Set secrets via environment variables
export TF_VAR_database_connection_string="<secret>"
export TF_VAR_redis_connection_string="<secret>"
export TF_VAR_jwt_secret_key="<secret>"

# Or use Azure Key Vault
az keyvault secret set --vault-name "kv-assetmgmt-dev" \
  --name "database-connection-string" \
  --value "<secret>"
```

### 2. Use Managed Identity

Prefer Managed Identity over Service Principals:

```hcl
# In AKS module
identity {
  type = "SystemAssigned"
}
```

### 3. Enable Private Endpoints

For production, enable private endpoints:

```hcl
storage_enable_private_endpoint = true
```

### 4. Network Security

- Use Network Security Groups (NSGs)
- Restrict storage account access to specific subnets
- Enable Azure Policy for compliance

### 5. RBAC Configuration

```bash
# Assign AKS admin role to Azure AD group
az aks update \
  --resource-group rg-assetmgmt \
  --name aks-assetmgmt-prod \
  --enable-aad \
  --aad-admin-group-object-ids "<group-id>"
```

## 🔧 Troubleshooting

### Common Issues

#### 1. Storage Account Name Conflict

**Error:** `Storage account name already exists`

**Solution:** Storage names must be globally unique. The random suffix should prevent this, but if it occurs:

```bash
# Force new random suffix
terraform taint module.storage.random_string.storage_suffix
terraform apply -var-file="terraform.tfvars.development"
```

#### 2. ACR Name Conflict

**Error:** `Container registry name already exists`

**Solution:** Ensure environment parameter is correctly set:

```bash
# Verify environment variable
terraform plan -var-file="terraform.tfvars.development" | grep environment
```

#### 3. Authentication Errors

**Error:** `Error building AzureRM Client: obtain subscription`

**Solution:** Re-authenticate with Azure:

```bash
az login
az account set --subscription "<subscription-id>"
az account show
```

#### 4. State Lock Errors

**Error:** `Error acquiring the state lock`

**Solution:** If using remote state and lock is stuck:

```bash
# Force unlock (use with caution!)
terraform force-unlock <lock-id>
```

#### 5. Module Not Found

**Error:** `Module not found`

**Solution:** Re-initialize Terraform:

```bash
rm -rf .terraform
terraform init
```

### Debugging

Enable detailed logging:

```bash
export TF_LOG=DEBUG
export TF_LOG_PATH=./terraform-debug.log
terraform apply -var-file="terraform.tfvars.development"
```

### Getting Help

```bash
# Validate configuration
terraform validate

# Check formatting
terraform fmt -check -recursive

# Show dependency graph
terraform graph | dot -Tpng > graph.png

# List all resources
terraform state list

# Show specific resource
terraform state show module.storage.azurerm_storage_account.main
```

## 📚 Additional Resources

- [Terraform Azure Provider Documentation](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs)
- [Azure Naming Conventions](https://docs.microsoft.com/en-us/azure/cloud-adoption-framework/ready/azure-best-practices/naming-and-tagging)
- [AKS Best Practices](https://docs.microsoft.com/en-us/azure/aks/best-practices)
- [Terraform Best Practices](https://www.terraform-best-practices.com/)

## 🤝 Contributing

When making changes to infrastructure:

1. Create a feature branch
2. Test changes in development environment first
3. Document any new variables or outputs
4. Update this README if needed
5. Create a pull request with detailed description

## 📝 Version History

- **v2.0** - Added environment separation for ACR and Storage
- **v1.0** - Initial Terraform configuration

---

**Last Updated:** 2025-10-14  
**Maintained By:** DevOps Team