# Asset Management System - Terraform Outputs
# Refactored to output only: Kubernetes Cluster, Container Registry, and Storage

# Resource Group Outputs
output "resource_group_name" {
  description = "Name of the resource group"
  value       = azurerm_resource_group.main.name
}

output "resource_group_location" {
  description = "Location of the resource group"
  value       = azurerm_resource_group.main.location
}

# Networking Outputs
output "vnet_id" {
  description = "ID of the virtual network"
  value       = module.networking.vnet_id
}

output "vnet_name" {
  description = "Name of the virtual network"
  value       = module.networking.vnet_name
}

output "aks_subnet_id" {
  description = "ID of the AKS nodes subnet"
  value       = module.networking.aks_subnet_id
}

output "aks_subnet_name" {
  description = "Name of the AKS nodes subnet"
  value       = module.networking.aks_subnet_name
}

# Container Registry Outputs
output "container_registry_id" {
  description = "ID of the Azure Container Registry"
  value       = module.container_registry.registry_id
}

output "container_registry_name" {
  description = "Name of the Azure Container Registry (environment-specific)"
  value       = module.container_registry.registry_name
}

output "container_registry_login_server" {
  description = "Login server URL of the Azure Container Registry (environment-specific)"
  value       = module.container_registry.login_server
}

output "container_registry_admin_username" {
  description = "Admin username for the Azure Container Registry"
  value       = module.container_registry.admin_username
  sensitive   = true
}

output "container_registry_admin_password" {
  description = "Admin password for the Azure Container Registry"
  value       = module.container_registry.admin_password
  sensitive   = true
}

# Storage Outputs - Development Environment
output "storage_development_account_id" {
  description = "ID of the development storage account"
  value       = module.storage_development.account_id
}

output "storage_development_account_name" {
  description = "Name of the development storage account"
  value       = module.storage_development.account_name
}

output "storage_development_primary_blob_endpoint" {
  description = "Primary blob endpoint of the development storage account"
  value       = module.storage_development.primary_blob_endpoint
}

output "storage_development_primary_access_key" {
  description = "Primary access key of the development storage account"
  value       = module.storage_development.primary_access_key
  sensitive   = true
}

output "storage_development_containers" {
  description = "Development storage container information"
  value = {
    assets  = module.storage_development.assets_container_name
    backups = module.storage_development.backups_container_name
    logs    = module.storage_development.logs_container_name
    web     = module.storage_development.web_container_name
  }
}

output "storage_development_file_share_name" {
  description = "Name of the development file share"
  value       = module.storage_development.app_data_share_name
}

# Storage Outputs - Production Environment
output "storage_production_account_id" {
  description = "ID of the production storage account"
  value       = module.storage_production.account_id
}

output "storage_production_account_name" {
  description = "Name of the production storage account"
  value       = module.storage_production.account_name
}

output "storage_production_primary_blob_endpoint" {
  description = "Primary blob endpoint of the production storage account"
  value       = module.storage_production.primary_blob_endpoint
}

output "storage_production_primary_access_key" {
  description = "Primary access key of the production storage account"
  value       = module.storage_production.primary_access_key
  sensitive   = true
}

output "storage_production_containers" {
  description = "Production storage container information"
  value = {
    assets  = module.storage_production.assets_container_name
    backups = module.storage_production.backups_container_name
    logs    = module.storage_production.logs_container_name
    web     = module.storage_production.web_container_name
  }
}

output "storage_production_file_share_name" {
  description = "Name of the production file share"
  value       = module.storage_production.app_data_share_name
}

# Kubernetes Outputs
output "kubernetes_cluster_id" {
  description = "ID of the AKS cluster"
  value       = module.kubernetes.cluster_id
}

output "kubernetes_cluster_name" {
  description = "Name of the AKS cluster"
  value       = module.kubernetes.cluster_name
}

output "kubernetes_cluster_fqdn" {
  description = "FQDN of the AKS cluster"
  value       = module.kubernetes.cluster_fqdn
}

output "kubernetes_cluster_endpoint" {
  description = "Endpoint of the AKS cluster"
  value       = module.kubernetes.cluster_endpoint
  sensitive   = true
}

output "kubernetes_cluster_ca_certificate" {
  description = "CA certificate of the AKS cluster"
  value       = module.kubernetes.cluster_ca_certificate
  sensitive   = true
}

output "kubernetes_client_certificate" {
  description = "Client certificate for the AKS cluster"
  value       = module.kubernetes.client_certificate
  sensitive   = true
}

output "kubernetes_client_key" {
  description = "Client key for the AKS cluster"
  value       = module.kubernetes.client_key
  sensitive   = true
}

output "kubernetes_cluster_identity" {
  description = "Identity of the AKS cluster"
  value       = module.kubernetes.identity
}

output "kubernetes_kubelet_identity" {
  description = "Kubelet identity of the AKS cluster"
  value       = module.kubernetes.kubelet_identity
}

output "kubernetes_oms_agent_identity" {
  description = "OMS agent identity of the AKS cluster"
  value       = module.kubernetes.oms_agent_identity
}

output "kubernetes_node_resource_group" {
  description = "Resource group containing AKS node resources"
  value       = module.kubernetes.node_resource_group
}

# Key Vault Outputs
output "key_vault_id" {
  description = "ID of the Key Vault"
  value       = module.key_vault.vault_id
}

output "key_vault_name" {
  description = "Name of the Key Vault"
  value       = module.key_vault.vault_name
}

output "key_vault_uri" {
  description = "URI of the Key Vault"
  value       = module.key_vault.vault_uri
}

output "key_vault_config" {
  description = "Key Vault configuration for applications"
  value       = module.key_vault.keyvault_config
  sensitive   = true
}

# Log Analytics Outputs (if created)
output "log_analytics_workspace_id" {
  description = "ID of the Log Analytics workspace"
  value       = var.create_log_analytics_workspace ? azurerm_log_analytics_workspace.aks[0].id : null
}

output "log_analytics_workspace_name" {
  description = "Name of the Log Analytics workspace"
  value       = var.create_log_analytics_workspace ? azurerm_log_analytics_workspace.aks[0].name : null
}

output "log_analytics_workspace_primary_shared_key" {
  description = "Primary shared key of the Log Analytics workspace"
  value       = var.create_log_analytics_workspace ? azurerm_log_analytics_workspace.aks[0].primary_shared_key : null
  sensitive   = true
}

# Deployment Information
output "deployment_info" {
  description = "Information about the deployed infrastructure"
  value = {
    resource_prefix = var.resource_prefix
    location        = var.location
    environment     = var.environment
    components = {
      kubernetes_cluster       = "✓ Deployed"
      container_registry       = "✓ Deployed (${var.environment})"
      storage_development      = "✓ Deployed"
      storage_production       = "✓ Deployed"
      networking               = "✓ Deployed"
      key_vault                = "✓ Deployed"
      database                 = "✗ Not managed by Terraform"
      redis                    = "✗ Not managed by Terraform"
    }
    managed_by   = "Terraform"
    last_updated = timestamp()
  }
}

# Environment-specific Resource Names (for Kubernetes manifests)
output "environment_resources" {
  description = "Environment-specific resource names for use in Kubernetes manifests"
  value = {
    environment               = var.environment
    container_registry_name   = module.container_registry.registry_name
    container_registry_server = module.container_registry.login_server
    
    # Development Storage
    storage_development = {
      account_name      = module.storage_development.account_name
      blob_endpoint     = module.storage_development.primary_blob_endpoint
      containers = {
        assets  = module.storage_development.assets_container_name
        backups = module.storage_development.backups_container_name
        logs    = module.storage_development.logs_container_name
        web     = module.storage_development.web_container_name
      }
    }
    
    # Production Storage
    storage_production = {
      account_name      = module.storage_production.account_name
      blob_endpoint     = module.storage_production.primary_blob_endpoint
      containers = {
        assets  = module.storage_production.assets_container_name
        backups = module.storage_production.backups_container_name
        logs    = module.storage_production.logs_container_name
        web     = module.storage_production.web_container_name
      }
    }
  }
}