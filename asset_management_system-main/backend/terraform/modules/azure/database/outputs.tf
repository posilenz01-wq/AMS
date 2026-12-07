# Tenant Database Module Outputs

output "postgresql_server_name" {
  description = "Name of the PostgreSQL server"
  value       = azurerm_postgresql_flexible_server.tenant_db.name
}

output "postgresql_server_fqdn" {
  description = "FQDN of the PostgreSQL server"
  value       = azurerm_postgresql_flexible_server.tenant_db.fqdn
}

output "database_name" {
  description = "Name of the database"
  value       = azurerm_postgresql_flexible_server_database.tenant_database.name
}

output "admin_username" {
  description = "Administrator username"
  value       = azurerm_postgresql_flexible_server.tenant_db.administrator_login
}

output "admin_password" {
  description = "Administrator password"
  value       = random_password.admin_password.result
  sensitive   = true
}

output "connection_string" {
  description = "Database connection string"
  value       = "postgresql://${azurerm_postgresql_flexible_server.tenant_db.administrator_login}:${random_password.admin_password.result}@${azurerm_postgresql_flexible_server.tenant_db.fqdn}:5432/${azurerm_postgresql_flexible_server_database.tenant_database.name}?sslmode=require"
  sensitive   = true
}

output "server_id" {
  description = "ID of the PostgreSQL server"
  value       = azurerm_postgresql_flexible_server.tenant_db.id
}

output "tenant_slug" {
  description = "Tenant slug"
  value       = var.tenant_slug
}

output "resource_group_name" {
  description = "Resource group name"
  value       = var.resource_group_name
}

output "location" {
  description = "Azure location"
  value       = var.location
}

output "environment" {
  description = "Environment name (dev, staging, prod)"
  value      = var.environment
}

output "compute_sku" {
  description = "Compute SKU for the database"
  value       = var.compute_sku
}