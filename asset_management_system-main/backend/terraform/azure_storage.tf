terraform {
  required_version = ">= 1.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
  }
}

provider "azurerm" {
  features {}
}

# Data source to get existing resource group
data "azurerm_resource_group" "main" {
  name = var.identifier
}

# Module to create storage
module "storage" {
  source = "./modules/storage"

  tenant_slug         = var.tenant_slug
  resource_group_name = data.azurerm_resource_group.main.name
  location            = data.azurerm_resource_group.main.location
  environment         = var.environment
  account_tier        = var.account_tier
  enable_public_access= var.enable_public_access

  account_replication_type              = var.account_replication_type
  blob_soft_delete_retention_days       = var.blob_soft_delete_retention_days
  container_soft_delete_retention_days  = var.container_soft_delete_retention_days
  
  # Optional overrides
  tags = merge(var.common_tags, {
    TenantSlug = var.tenant_slug
    Purpose    = "tenant-storage"
    TerraformVersion = var.tfscript_version
    TenantID  = var.tenant_id
  })
}

# Output the connection details for the backend service
# standard outputs for db that need to be stores in secrets manager across cloud provider

output "AzureStorageOutput" {
  description = "Storage account details for the tenant"
  value = {
    account_name      = module.storage.account_name
    account_id        = module.storage.account_id

    primary_blob_endpoint = module.storage.primary_blob_endpoint
    primary_file_endpoint = module.storage.primary_file_endpoint
    primary_queue_endpoint = module.storage.primary_queue_endpoint
    primary_table_endpoint = module.storage.primary_table_endpoint

    primary_access_key    = module.storage.primary_access_key
    secondary_access_key  = module.storage.secondary_access_key
    primary_connection_string   = module.storage.primary_connection_string
    secondary_connection_string =  module.storage.secondary_connection_string

    primary_container    = module.storage.primary_container

    identifier        = var.identifier
    cloud_provider    = var.cloud_provider
    
    tenant_id         = var.tenant_id

    version           = var.tfscript_version

  }
  sensitive = true
}


output "TenantInfoOutput" {
  description = "Tenant information"
  value = {
    tenant_id   = var.tenant_id
    tenant_slug = module.storage.tenant_slug
    cloud_provider = var.cloud_provider
  }
}

# ----------------------------------------------------
# Tenant Storage Provisioning Variables
# ----------------------------------------------------

variable "tfscript_version" {
  description = "Terraform script version"
  type        = string
  default     = "0.1"
}

variable "tenant_id" {
  description = "UUID for the tenant in AMS"
  type        = string
}

variable "tenant_slug" {
  description = "Unique slug for the tenant"
  type        = string
}

variable "cloud_provider" {
  description = "Cloud provider (azure)"
  type        = string
}

variable "identifier" {
  description = "Unique identifier for the cloud tenant resources"
  type        = string
}

variable "identifier_type" {
  description = "Identifier type for the cloud tenant resources e.g rg for azure or project for gcp"
  type        = string
}

variable "location" {
  description = "Region for the resources for the specific cloud provider"
  type        = string
  # default     = "eastus"
}

variable "common_tags" {
  description = "Common tags to apply to all resources"
  type        = map(string)
  default     = {}
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "default"
}


variable "account_tier" {
  description = "Storage account tier"
  type        = string
  default     = "Standard"
  validation {
    condition     = contains(["Standard", "Premium"], var.account_tier)
    error_message = "Account tier must be either Standard or Premium."
  }
}

variable "account_replication_type" {
  description = "Storage account replication type"
  type        = string
  default     = "LRS"
  validation {
    condition     = contains(["LRS", "GRS", "RAGRS", "ZRS", "GZRS", "RAGZRS"], var.account_replication_type)
    error_message = "Account replication type must be one of: LRS, GRS, RAGRS, ZRS, GZRS, RAGZRS."
  }
}


variable "blob_soft_delete_retention_days" {
  description = "Number of days to retain soft deleted blobs"
  type        = number
  default     = 7
  validation {
    condition     = var.blob_soft_delete_retention_days >= 1 && var.blob_soft_delete_retention_days <= 365
    error_message = "Blob soft delete retention days must be between 1 and 365."
  }
}

variable "container_soft_delete_retention_days" {
  description = "Number of days to retain soft deleted containers"
  type        = number
  default     = 7
  validation {
    condition     = var.container_soft_delete_retention_days >= 1 && var.container_soft_delete_retention_days <= 365
    error_message = "Container soft delete retention days must be between 1 and 365."
  }
}

variable "enable_public_access" {
  description = "Enable public access to storage account"
  type        = bool
  default     = false
}