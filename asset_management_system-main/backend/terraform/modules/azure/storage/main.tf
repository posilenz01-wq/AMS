# Azure Storage Account Module

# Random string for storage account name uniqueness
resource "random_string" "suffix" {
  length  = 8
  special = false
  upper   = false
}

locals {
  # Original string: "amsst" + first 6 chars of tenant_slug + random suffix + first char of environment
  input_name = "amsst${substr(var.tenant_slug, 0, 10)}${random_string.suffix.result}${substr(var.environment, 0, 1)}"
  
  # Replace all occurrences of "-" with an empty string ""
  input_name1 = replace(local.input_name, "-", "")
  clean_name = replace(local.input_name1, "_", "")
  # Result: "amsstxxxxxx"
}

# Storage Account
resource "azurerm_storage_account" "main" {
  name                     = lower(local.clean_name)
  resource_group_name      = var.resource_group_name
  location                = var.location
  account_tier            = var.account_tier
  account_replication_type = var.account_replication_type
  account_kind            = "StorageV2"
  
  # Security settings
  min_tls_version                = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled      = true
  
  # Enable blob versioning and soft delete
  blob_properties {
    versioning_enabled = true
    delete_retention_policy {
      days = var.blob_soft_delete_retention_days
    }
    container_delete_retention_policy {
      days = var.container_soft_delete_retention_days
    }
  }
  
  # Network access rules
  network_rules {
    default_action             = var.enable_public_access ? "Allow" : "Deny"
    bypass                     = ["AzureServices", "Logging", "Metrics"]
    ip_rules                   = var.allowed_ip_ranges
    virtual_network_subnet_ids = var.allowed_subnet_ids
  }
  
  tags = var.tags
}

# Container for application assets
resource "azurerm_storage_container" "ams" {
  name                  = "ams"
  storage_account_name  = azurerm_storage_account.main.name
  container_access_type = "private"
}
