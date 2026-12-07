export type TenantStatus = 'pending' | 'provisioning' | 'active' | 'suspended' | 'terminated';
export type TenantTier = 'basic' | 'standard' | 'premium' | 'enterprise';

export interface Tenant {
  id: string;
  name: string;
  slug: string;
  description?: string;
  status: TenantStatus;
  tier: TenantTier;
  database_host?: string;
  database_name: string;
  database_username?: string;
  resource_group_name?: string;
  postgresql_server_name?: string;
  auth0_organization_id?: string;
  company?: string;
  company_name?: string;
  max_users: number;
  max_assets: number;
  storage_quota_gb: number;
  billing_email?: string;
  subscription_start_date?: string;
  subscription_end_date?: string;
  provisioning_status: Record<string, any>;
  provisioning_error?: string;
  metadata: Record<string, any>;
  created_at: string;
  updated_at: string;
  provisioned_at?: string;
  created_by?: string;
  created_by_name?: string;
  updated_by?: string;
  updated_by_name?: string;
  connection_string?: string;
  is_active: boolean;
  is_provisioned: boolean;
  tier_limits: TierLimits;
  user_count?: number;
  asset_count?: number;
}

export interface TierLimits {
  max_users: number;
  max_assets: number;
  storage_quota_gb: number;
  backup_retention_days: number;
  high_availability: boolean;
}

export interface TenantConfiguration {
  id: string;
  tenant: string;
  features_enabled: Record<string, boolean>;
  custom_settings: Record<string, any>;
  integrations: Record<string, any>;
  notification_settings: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface TenantProvisioningLog {
  id: string;
  tenant: string;
  step: string;
  status: 'started' | 'in_progress' | 'completed' | 'failed' | 'skipped';
  message: string;
  error_details: Record<string, any>;
  duration_seconds?: number;
  created_at: string;
}

export interface TenantMetrics {
  tenant_id: string;
  tenant_name: string;
  user_count: number;
  asset_count: number;
  storage_used_gb: number;
  max_users: number;
  max_assets: number;
  storage_quota_gb: number;
  user_utilization: number;
  asset_utilization: number;
  storage_utilization: number;
  status: TenantStatus;
  tier: TenantTier;
  last_activity?: string;
  created_at: string;
}

export interface TenantCreateRequest {
  name: string;
  slug: string;
  description?: string;
  tier: TenantTier;
  max_users?: number;
  max_assets?: number;
  storage_quota_gb?: number;
  billing_email?: string;
  metadata?: Record<string, any>;
}

export interface TenantUpdateRequest {
  name?: string;
  description?: string;
  tier?: TenantTier;
  max_users?: number;
  max_assets?: number;
  storage_quota_gb?: number;
  billing_email?: string;
  subscription_start_date?: string;
  subscription_end_date?: string;
  metadata?: Record<string, any>;
}

export interface TenantProvisionRequest {
  tenant_id: string;
  force_reprovision?: boolean;
  skip_database_creation?: boolean;
  skip_auth0_setup?: boolean;
}

export interface TenantStatusUpdateRequest {
  status: TenantStatus;
  reason?: string;
}

export interface TenantOverview {
  total_tenants: number;
  active_tenants: number;
  pending_tenants: number;
  provisioning_tenants: number;
  suspended_tenants: number;
  terminated_tenants: number;
  tier_distribution: {
    basic: number;
    standard: number;
    premium: number;
    enterprise: number;
  };
}

export interface TenantHealthCheck {
  tenant_id: string;
  tenant_name: string;
  overall_status: 'healthy' | 'degraded' | 'unhealthy';
  checks: {
    tenant_active: boolean;
    database_configured: boolean;
    auth0_configured: boolean;
    provisioned: boolean;
  };
  last_checked: string;
}