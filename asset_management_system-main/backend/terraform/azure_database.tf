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

# Module to create database
module "database" {
  source = "./modules/database"

  tenant_slug         = var.tenant_slug
  compute_sku        = var.compute_sku
  resource_group_name = data.azurerm_resource_group.main.name
  location            = data.azurerm_resource_group.main.location
  environment         = var.environment
  storage_quota_gb    = var.storage_quota_gb
  storage_quota_mb    = var.storage_quota_mb

  # Optional overrides
  postgresql_version = var.postgresql_version
  backup_retention_days = var.backup_retention_days
  geo_redundant_backup = var.geo_redundant_backup

  tags = merge(var.common_tags, {
    TenantSlug = var.tenant_slug
    Purpose    = "tenant-database"
    TerraformVersion = var.tfscript_version
    TenantID  = var.tenant_id
  })
}

# Output the connection details for the backend service
# standard outputs for db that need to be stores in secrets manager across cloud provider

output "DatabaseOutput" {
  description = "Database connection details for the tenant"
  value = {
    connection_string = module.database.connection_string
    server_name       = module.database.postgresql_server_name
    server_fqdn       = module.database.postgresql_server_fqdn
    host              = module.database.postgresql_server_fqdn

    database_name     = module.database.database_name
    admin_username    = module.database.admin_username
    admin_password    = module.database.admin_password
    server_id         = module.database.server_id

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
    tenant_slug = module.database.tenant_slug
    cloud_provider = var.cloud_provider
  }
}

# ----------------------------------------------------
# Tenant Provisioning Variables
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

variable "compute_sku" {
  description = "Compute SKU for the database"
  type        = string
}

variable "postgresql_version" {
  description = "PostgreSQL version"
  type        = string
  default     = "16"
}

variable "backup_retention_days" {
  description = "Number of days to retain backups"
  type        = number
  default     = 7
}

variable "geo_redundant_backup" {
  description = "Enable geo-redundant backups"
  type        = bool
  default     = false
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

variable "storage_quota_gb" {
  description = "Storage quota in GB"
  type        = number
  default     = 32
}

variable "storage_quota_mb" {
  description = "Storage quota in MB"
  type        = number
  default     = 32768
}

variable "database_name" {
  description = "Name of the database"
  type        = string
}
