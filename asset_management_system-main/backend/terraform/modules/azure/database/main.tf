# Azure PostgreSQL Database Module for Tenant Provisioning

# Generate a random password for the PostgreSQL admin user
resource "random_password" "admin_password" {
  length  = 16
  special = true
  upper   = true
  lower   = true
  numeric = true
}

# Add uniqueness with random suffix
resource "random_string" "suffix" {
  length  = 6
  special = false
  upper   = false
}

# Create Azure PostgreSQL Flexible Server
resource "azurerm_postgresql_flexible_server" "tenant_db" {
  name                   = "ams-psql-${var.tenant_slug}-${random_string.suffix.result}-${var.environment}"
  resource_group_name    = var.resource_group_name
  location              = var.location
  version               = var.postgresql_version
  
  # FIXED: Proper conditional syntax
  sku_name = var.compute_sku
  
  # FIXED: Use valid Azure PostgreSQL storage sizes
  storage_mb = var.storage_quota_mb
  
  # Admin credentials
  administrator_login    = var.admin_username
  administrator_password = random_password.admin_password.result
  
  # Backup configuration
  backup_retention_days = var.backup_retention_days
  
  # High availability for premium and enterprise tiers
  dynamic "high_availability" {
    for_each = var.high_availability ? [1] : []
    content {
      mode = "ZoneRedundant"
    }
  }
  
  # Security and network configuration - SIMPLIFIED FOR TESTING
  public_network_access_enabled = true
  
  tags = {
    Environment = var.environment
    Tenant      = var.tenant_slug
    ManagedBy   = "terraform"
    Purpose     = "tenant-database"
  }
}

# Create the tenant database
resource "azurerm_postgresql_flexible_server_database" "tenant_database" {
  name      = var.database_name
  server_id = azurerm_postgresql_flexible_server.tenant_db.id
  collation = "en_US.utf8"
  charset   = "utf8"
}

# Firewall rule for Azure services
resource "azurerm_postgresql_flexible_server_firewall_rule" "allow_azure" {
  name             = "allow-azure-services"
  server_id        = azurerm_postgresql_flexible_server.tenant_db.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "0.0.0.0"
}

# Additional firewall rule to allow broader access for testing
resource "azurerm_postgresql_flexible_server_firewall_rule" "allow_all" {
  name             = "allow-all-ips"
  server_id        = azurerm_postgresql_flexible_server.tenant_db.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "255.255.255.255"
}