# Asset Management System - Terraform Variables
# Refactored to support only: Kubernetes Cluster, Container Registry, and Storage

# General Configuration
variable "resource_prefix" {
  description = "Prefix for all resource names"
  type        = string
  default     = "assetmgmt"
}

variable "location" {
  description = "Azure region for resources"
  type        = string
  default     = "East US"
}

variable "environment" {
  description = "Environment name (development, staging, production)"
  type        = string
  default     = "development"
  validation {
    condition     = contains(["development", "staging", "production"], var.environment)
    error_message = "Environment must be one of: development, staging, production."
  }
}

variable "tags" {
  description = "Tags to apply to all resources"
  type        = map(string)
  default = {
    Project     = "Asset Management System"
    Environment = "development"
    ManagedBy   = "Terraform"
  }
}

# Networking Configuration
variable "vnet_address_space" {
  description = "Address space for the virtual network"
  type        = list(string)
  default     = ["10.0.0.0/16"]
}

variable "subnet_configs" {
  description = "Configuration for subnets"
  type = map(object({
    address_prefixes  = list(string)
    service_endpoints = optional(list(string), [])
    delegations = optional(list(object({
      name = string
      service_delegation = object({
        name    = string
        actions = list(string)
      })
    })), [])
  }))
  default = {
    "aks-nodes" = {
      address_prefixes  = ["10.0.1.0/24"]
      service_endpoints = ["Microsoft.Storage", "Microsoft.KeyVault"]
    }
    "private-endpoints" = {
      address_prefixes  = ["10.0.2.0/24"]
      service_endpoints = ["Microsoft.Storage"]
    }
  }
}

# Container Registry Configuration
variable "acr_registry_name" {
  description = "Globally unique name for the ACR. Must be alphanumeric only, 5-50 chars. Override per region (e.g. 'acrgwcacrqatarcentral') to avoid global naming conflicts."
  type        = string
  default     = "acrgwcacr"
}

variable "acr_sku" {
  description = "SKU for Azure Container Registry"
  type        = string
  default     = "Standard"
  validation {
    condition     = contains(["Basic", "Standard", "Premium"], var.acr_sku)
    error_message = "ACR SKU must be Basic, Standard, or Premium."
  }
}

variable "acr_admin_enabled" {
  description = "Enable admin user for ACR"
  type        = bool
  default     = false
}

variable "acr_georeplications" {
  description = "Geo-replication configuration for Premium ACR"
  type = list(object({
    location                = string
    zone_redundancy_enabled = bool
  }))
  default = []
}

variable "acr_retention_policy_enabled" {
  description = "Enable retention policy for ACR"
  type        = bool
  default     = true
}

variable "acr_retention_policy_days" {
  description = "Number of days to retain untagged manifests"
  type        = number
  default     = 7
}

variable "acr_trust_policy_enabled" {
  description = "Enable trust policy for ACR"
  type        = bool
  default     = false
}

variable "acr_webhook_enabled" {
  description = "Enable webhook for ACR"
  type        = bool
  default     = false
}

variable "acr_webhook_service_uri" {
  description = "Service URI for ACR webhook"
  type        = string
  default     = ""
}

variable "acr_webhook_scope" {
  description = "Scope for ACR webhook"
  type        = string
  default     = ""
}

variable "acr_webhook_actions" {
  description = "Actions for ACR webhook"
  type        = list(string)
  default     = ["push"]
}

variable "acr_webhook_custom_headers" {
  description = "Custom headers for ACR webhook"
  type        = map(string)
  default     = {}
}

# Storage Configuration
variable "storage_account_tier" {
  description = "Storage account tier"
  type        = string
  default     = "Standard"
  validation {
    condition     = contains(["Standard", "Premium"], var.storage_account_tier)
    error_message = "Storage account tier must be Standard or Premium."
  }
}

variable "storage_account_replication_type" {
  description = "Storage account replication type"
  type        = string
  default     = "LRS"
  validation {
    condition     = contains(["LRS", "GRS", "RAGRS", "ZRS", "GZRS", "RAGZRS"], var.storage_account_replication_type)
    error_message = "Invalid storage replication type."
  }
}

variable "storage_prod_replication_type" {
  description = "Replication type for the production storage account. Use GRS for East US. Use ZRS for regions where GRS paired regions are not available (e.g. Qatar Central)."
  type        = string
  default     = "GRS"
  validation {
    condition     = contains(["LRS", "GRS", "RAGRS", "ZRS", "GZRS", "RAGZRS"], var.storage_prod_replication_type)
    error_message = "Invalid storage replication type."
  }
}

variable "storage_enable_public_access" {
  description = "Enable public access to storage account"
  type        = bool
  default     = false
}

variable "storage_allowed_ip_ranges" {
  description = "IP ranges allowed to access storage account"
  type        = list(string)
  default     = []
}

variable "storage_allowed_subnet_ids" {
  description = "Subnet IDs allowed to access storage account"
  type        = list(string)
  default     = []
}

variable "storage_blob_soft_delete_retention_days" {
  description = "Number of days to retain soft-deleted blobs"
  type        = number
  default     = 7
}

variable "storage_container_soft_delete_retention_days" {
  description = "Number of days to retain soft-deleted containers"
  type        = number
  default     = 7
}

variable "storage_file_share_quota_gb" {
  description = "Quota for file share in GB"
  type        = number
  default     = 100
}

variable "storage_enable_private_endpoint" {
  description = "Enable private endpoint for storage account"
  type        = bool
  default     = true
}

# Kubernetes Configuration
variable "kubernetes_version" {
  description = "Kubernetes version for AKS cluster"
  type        = string
  default     = "1.28"
}

variable "aks_node_count" {
  description = "Number of nodes in the default node pool"
  type        = number
  default     = 2
}

variable "aks_node_vm_size" {
  description = "VM size for AKS nodes"
  type        = string
  default     = "Standard_D2s_v3"
}

variable "aks_enable_auto_scaling" {
  description = "Enable auto-scaling for AKS node pool"
  type        = bool
  default     = true
}

variable "aks_min_node_count" {
  description = "Minimum number of nodes when auto-scaling is enabled"
  type        = number
  default     = 1
}

variable "aks_max_node_count" {
  description = "Maximum number of nodes when auto-scaling is enabled"
  type        = number
  default     = 5
}

variable "aks_max_pods_per_node" {
  description = "Maximum number of pods per node"
  type        = number
  default     = 30
}

variable "aks_os_disk_size_gb" {
  description = "OS disk size in GB for AKS nodes"
  type        = number
  default     = 128
}

variable "aks_os_disk_type" {
  description = "OS disk type for AKS nodes"
  type        = string
  default     = "Managed"
}

variable "aks_network_plugin" {
  description = "Network plugin for AKS"
  type        = string
  default     = "azure"
  validation {
    condition     = contains(["azure", "kubenet"], var.aks_network_plugin)
    error_message = "Network plugin must be azure or kubenet."
  }
}

variable "aks_network_policy" {
  description = "Network policy for AKS"
  type        = string
  default     = "azure"
  validation {
    condition     = contains(["azure", "calico"], var.aks_network_policy)
    error_message = "Network policy must be azure or calico."
  }
}

variable "aks_dns_service_ip" {
  description = "DNS service IP for AKS"
  type        = string
  default     = "10.0.0.10"
}

variable "aks_service_cidr" {
  description = "Service CIDR for AKS"
  type        = string
  default     = "10.0.0.0/16"
}

variable "aks_outbound_type" {
  description = "Outbound type for AKS"
  type        = string
  default     = "loadBalancer"
}

variable "aks_admin_group_object_ids" {
  description = "Azure AD group object IDs for AKS admin access"
  type        = list(string)
  default     = []
}

variable "aks_azure_rbac_enabled" {
  description = "Enable Azure RBAC for AKS"
  type        = bool
  default     = true
}

variable "aks_log_analytics_workspace_id" {
  description = "Log Analytics workspace ID for AKS monitoring"
  type        = string
  default     = ""
}

variable "aks_azure_policy_enabled" {
  description = "Enable Azure Policy for AKS"
  type        = bool
  default     = true
}

variable "aks_key_vault_secrets_provider_enabled" {
  description = "Enable Key Vault secrets provider for AKS"
  type        = bool
  default     = false
}

variable "aks_maintenance_window_enabled" {
  description = "Enable maintenance window for AKS"
  type        = bool
  default     = true
}

variable "aks_maintenance_window_day" {
  description = "Day of week for AKS maintenance window"
  type        = string
  default     = "Sunday"
}

variable "aks_maintenance_window_hours" {
  description = "Hours for AKS maintenance window"
  type        = list(number)
  default     = [2, 3, 4]
}

variable "aks_automatic_channel_upgrade" {
  description = "Automatic channel upgrade for AKS"
  type        = string
  default     = "stable"
  validation {
    condition     = contains(["patch", "rapid", "node-image", "stable", "none"], var.aks_automatic_channel_upgrade)
    error_message = "Invalid automatic channel upgrade option."
  }
}

variable "aks_node_os_channel_upgrade" {
  description = "Node OS channel upgrade for AKS"
  type        = string
  default     = "NodeImage"
  validation {
    condition     = contains(["Unmanaged", "SecurityPatch", "NodeImage", "None"], var.aks_node_os_channel_upgrade)
    error_message = "Invalid node OS channel upgrade option."
  }
}

variable "aks_create_app_node_pool" {
  description = "Create additional node pool for applications"
  type        = bool
  default     = false
}

variable "aks_app_node_vm_size" {
  description = "VM size for application node pool"
  type        = string
  default     = "Standard_D4s_v3"
}

variable "aks_app_node_count" {
  description = "Number of nodes in application node pool"
  type        = number
  default     = 2
}

variable "aks_app_min_node_count" {
  description = "Minimum nodes in application node pool"
  type        = number
  default     = 1
}

variable "aks_app_max_node_count" {
  description = "Maximum nodes in application node pool"
  type        = number
  default     = 10
}

variable "aks_app_node_taints" {
  description = "Taints for application node pool"
  type        = list(string)
  default     = []
}

# Log Analytics Configuration
variable "create_log_analytics_workspace" {
  description = "Create Log Analytics workspace for AKS monitoring"
  type        = bool
  default     = true
}

variable "log_analytics_retention_days" {
  description = "Retention days for Log Analytics workspace"
  type        = number
  default     = 30
}

# Key Vault Configuration Variables
variable "tenant_provisioning_sp_object_id" {
  description = "Object ID of the service principal for tenant provisioning"
  type        = string
  default     = ""
}

variable "database_connection_string" {
  description = "Database connection string to store in Key Vault"
  type        = string
  default     = ""
  sensitive   = true
}

variable "redis_connection_string" {
  description = "Redis connection string to store in Key Vault"
  type        = string
  default     = ""
  sensitive   = true
}

variable "jwt_secret_key" {
  description = "JWT secret key for application authentication"
  type        = string
  default     = ""
  sensitive   = true
}

variable "auth0_client_secret" {
  description = "Auth0 client secret"
  type        = string
  default     = ""
  sensitive   = true
}

variable "auth0_management_client_secret" {
  description = "Auth0 management client secret"
  type        = string
  default     = ""
  sensitive   = true
}

# Tenant provisioning — subscription_id, tenant_id, client_id and key_vault_url
# are derived inside the key-vault module from data.azurerm_client_config.current
# and the vault URI. Only the client secret needs to be supplied externally.
variable "tenant_provisioning_client_secret_uat" {
  description = "Service principal client secret for UAT tenant provisioning (set via CI TF_VAR_tenant_provisioning_client_secret_uat)"
  type        = string
  default     = ""
  sensitive   = true
}
