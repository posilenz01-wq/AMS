# Asset Management System - Refactored Terraform Configuration
# This configuration manages only: Kubernetes Cluster, Container Registry, and Storage
# Database and Redis are managed separately outside of Terraform

terraform {
  required_version = ">= 1.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.0"
    }
  }
}

# Configure the Microsoft Azure Provider with retry mechanisms
provider "azurerm" {
  features {
    resource_group {
      prevent_deletion_if_contains_resources = false
    }
  }

  # API retry configuration to handle transient failures
  skip_provider_registration = false

  # Enable detailed logging for debugging API issues
  # Set ARM_DEBUG=true environment variable for detailed logs
}

# Data source for current client configuration
data "azurerm_client_config" "current" {}

# Resource Group
resource "azurerm_resource_group" "main" {
  name     = "rg-${var.resource_prefix}"
  location = var.location
  tags     = var.tags
}

# Networking Module
module "networking" {
  source = "./modules/networking"

  vnet_name                    = "vnet-${var.resource_prefix}"
  aks_subnet_name              = "snet-${var.resource_prefix}-aks"
  resource_group_name          = azurerm_resource_group.main.name
  location                     = var.location
  vnet_address_space           = var.vnet_address_space[0]
  aks_subnet_prefix            = var.subnet_configs["aks-nodes"].address_prefixes[0]
  aks_subnet_service_endpoints = var.subnet_configs["aks-nodes"].service_endpoints
  tags                         = var.tags
}

# Key Vault Module for Asset Management System
module "key_vault" {
  source = "./modules/key-vault"

  resource_prefix     = var.resource_prefix
  resource_group_name = azurerm_resource_group.main.name
  location            = var.location
  tenant_id           = data.azurerm_client_config.current.tenant_id
  object_id           = data.azurerm_client_config.current.object_id
  sku_name            = "standard" # Standard pricing tier as requested

  # Network configuration
  enable_public_access = true
  allowed_ip_ranges    = []
  allowed_subnet_ids   = []

  # Private endpoint configuration (disabled for now)
  enable_private_endpoint    = false
  private_endpoint_subnet_id = ""
  virtual_network_id         = module.networking.vnet_id

  # Additional access policies for AKS and tenant provisioning
  additional_access_policies = [
    {
      # AKS kubelet (node pool) user-assigned managed identity — used by vault.py
      # (ManagedIdentityCredential) and the CSI secrets-store driver.
      # Must be kubelet_identity.object_id, NOT identity.principal_id (cluster identity).
      # When client_id=None, ManagedIdentityCredential requests the system-assigned identity
      # via IMDS, which fails on AKS because nodes only have the user-assigned kubelet identity.
      object_id               = module.kubernetes.kubelet_identity.object_id
      key_permissions         = []
      secret_permissions      = ["Get", "List", "Set", "Delete", "Recover", "Purge"]
      certificate_permissions = []
    }
  ]

  # Application secrets
  database_connection_string = var.database_connection_string
  redis_connection_string    = var.redis_connection_string
  storage_connection_string  = "" # Will be set after storage module is created
  jwt_secret_key             = var.jwt_secret_key

  # Tenant provisioning — only the client secret is passed; all other values
  # (subscription_id, tenant_id, client_id, key_vault_url) are derived inside
  # the module from data.azurerm_client_config.current and the vault URI.
  tenant_provisioning_client_secret_uat = var.tenant_provisioning_client_secret_uat

  tags = merge(var.tags, {
    Purpose      = "Asset Management System Secrets"
    Component    = "Security"
    Subscription = "GWC_AMS"
  })

  depends_on = [azurerm_resource_group.main, module.networking, module.kubernetes, module.storage_development, module.storage_production]
}

# Container Registry Module
module "container_registry" {
  source = "./modules/container-registry"

  registry_name            = var.acr_registry_name
  resource_prefix          = var.resource_prefix
  environment              = var.environment
  resource_group_name      = azurerm_resource_group.main.name
  location                 = var.location
  sku                      = var.acr_sku
  admin_enabled            = var.acr_admin_enabled
  georeplications          = var.acr_georeplications
  retention_policy_enabled = var.acr_retention_policy_enabled
  retention_policy_days    = var.acr_retention_policy_days
  trust_policy_enabled     = var.acr_trust_policy_enabled
  webhook_enabled          = var.acr_webhook_enabled
  webhook_service_uri      = var.acr_webhook_service_uri
  webhook_scope            = var.acr_webhook_scope
  webhook_actions          = var.acr_webhook_actions
  webhook_custom_headers   = var.acr_webhook_custom_headers
  tags                     = var.tags

  depends_on = [azurerm_resource_group.main]
}

# Storage Module - Development Environment
module "storage_development" {
  source = "./modules/storage"

  resource_prefix                      = var.resource_prefix
  environment                          = "development"
  resource_group_name                  = azurerm_resource_group.main.name
  location                             = var.location
  account_tier                         = "Standard"
  account_replication_type             = "LRS"
  enable_public_access                 = true
  allowed_ip_ranges                    = []
  allowed_subnet_ids                   = []
  blob_soft_delete_retention_days      = 7
  container_soft_delete_retention_days = 7
  file_share_quota_gb                  = 50
  enable_private_endpoint              = false
  private_endpoint_subnet_id           = null
  virtual_network_id                   = module.networking.vnet_id
  tags                                 = merge(var.tags, {
    Environment = "development"
    CostCenter  = "IT-Development"
  })

  depends_on = [azurerm_resource_group.main, module.networking]
}

# Storage Module - Production Environment
module "storage_production" {
  source = "./modules/storage"

  resource_prefix                      = var.resource_prefix
  environment                          = "production"
  resource_group_name                  = azurerm_resource_group.main.name
  location                             = var.location
  account_tier                         = "Standard"
  account_replication_type             = var.storage_prod_replication_type
  enable_public_access                 = true  # Temporarily enabled for initial deployment
  allowed_ip_ranges                    = []  # Empty for now - will be secured after deployment
  allowed_subnet_ids                   = []  # Subnet service endpoints need to be configured first
  blob_soft_delete_retention_days      = 30
  container_soft_delete_retention_days = 30
  file_share_quota_gb                  = 200
  enable_private_endpoint              = true
  private_endpoint_subnet_id           = module.networking.aks_subnet_id
  virtual_network_id                   = module.networking.vnet_id
  tags                                 = merge(var.tags, {
    Environment = "production"
    CostCenter  = "IT-Production"
    Criticality = "High"
  })

  depends_on = [azurerm_resource_group.main, module.networking]
}

# Kubernetes Module
module "kubernetes" {
  source = "./modules/kubernetes"

  resource_prefix     = var.resource_prefix
  resource_group_name = azurerm_resource_group.main.name
  location            = var.location
  kubernetes_version  = var.kubernetes_version
  subnet_id           = module.networking.aks_subnet_id
  vnet_id             = module.networking.vnet_id
  environment         = var.environment

  # Node pool configuration
  node_count          = var.aks_node_count
  node_vm_size        = var.aks_node_vm_size
  enable_auto_scaling = var.aks_enable_auto_scaling
  min_node_count      = var.aks_min_node_count
  max_node_count      = var.aks_max_node_count
  max_pods_per_node   = var.aks_max_pods_per_node
  os_disk_size_gb     = var.aks_os_disk_size_gb
  os_disk_type        = var.aks_os_disk_type

  # Network configuration
  network_plugin = var.aks_network_plugin
  network_policy = var.aks_network_policy
  dns_service_ip = var.aks_dns_service_ip
  service_cidr   = var.aks_service_cidr
  outbound_type  = var.aks_outbound_type

  # RBAC configuration
  admin_group_object_ids = var.aks_admin_group_object_ids
  azure_rbac_enabled     = var.aks_azure_rbac_enabled

  # Add-ons
  log_analytics_workspace_id         = var.create_log_analytics_workspace ? azurerm_log_analytics_workspace.aks[0].id : var.aks_log_analytics_workspace_id
  azure_policy_enabled               = var.aks_azure_policy_enabled
  key_vault_secrets_provider_enabled = true

  # Maintenance window
  maintenance_window_enabled = var.aks_maintenance_window_enabled
  maintenance_window_day     = var.aks_maintenance_window_day
  maintenance_window_hours   = var.aks_maintenance_window_hours

  # Auto-upgrade
  automatic_channel_upgrade = var.aks_automatic_channel_upgrade
  node_os_channel_upgrade   = var.aks_node_os_channel_upgrade

  # Additional node pool
  create_app_node_pool = var.aks_create_app_node_pool
  app_node_vm_size     = var.aks_app_node_vm_size
  app_node