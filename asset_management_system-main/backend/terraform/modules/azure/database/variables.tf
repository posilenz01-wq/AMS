# Tenant Database Module Variables

variable "tenant_slug" {
  description = "Unique slug for the tenant"
  type        = string
}

variable "resource_group_name" {
  description = "Name of the resource group"
  type        = string
}

variable "location" {
  description = "Azure region for resources"
  type        = string
  default     = "East US"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "postgresql_version" {
  description = "PostgreSQL version"
  type        = string
  default     = "16"
}

variable "compute_sku" {
  description = "Compute SKU for the database"
  type        = string
}

variable "admin_username" {
  description = "Administrator username for PostgreSQL"
  type        = string
  default     = "ams_psql_admin"
}

variable "database_name" {
  description = "Name of the database to create"
  type        = string
  default     = "asset_management"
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

variable "high_availability" {
  description = "Enable high availability"
  type        = bool
  default     = false
}

variable "tags" {
  description = "Tags to apply to resources"
  type        = map(string)
  default     = {}
}