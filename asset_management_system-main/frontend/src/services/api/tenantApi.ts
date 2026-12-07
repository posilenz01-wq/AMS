import { apiClient } from './apiClient';
import {
  Tenant,
  TenantCreateRequest,
  TenantUpdateRequest,
  TenantProvisionRequest,
  TenantStatusUpdateRequest,
  TenantConfiguration,
  TenantProvisioningLog,
  TenantMetrics,
  TenantOverview,
  TenantHealthCheck,
  TenantStatus,
  TenantTier,
} from '../../types/tenant';

export interface TenantListParams {
  search?: string;
  status?: TenantStatus;
  tier?: TenantTier;
  page?: number;
  page_size?: number;
  ordering?: string;
}

export interface ApiResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

class TenantApiService {
  // Tenant CRUD operations
  async getTenants(params?: TenantListParams): Promise<ApiResponse<Tenant>> {
    const response = await apiClient.get('/tenants/', { params });
    return response.data;
  }

  async getTenant(id: string): Promise<Tenant> {
    const response = await apiClient.get(`/tenants/${id}/`);
    return response.data;
  }

  async createTenant(data: TenantCreateRequest): Promise<Tenant> {
    const response = await apiClient.post('/tenants/', data);
    return response.data;
  }

  async updateTenant(id: string, data: TenantUpdateRequest): Promise<Tenant> {
    const response = await apiClient.patch(`/tenants/${id}/`, data);
    return response.data;
  }

  async deleteTenant(id: string): Promise<void> {
    await apiClient.delete(`/tenants/${id}/`);
  }

  // Tenant provisioning operations
  async provisionTenant(id: string, options?: Omit<TenantProvisionRequest, 'tenant_id'>): Promise<{
    message: string;
    task_id: string;
    tenant_id: string;
    status: string;
  }> {
    const response = await apiClient.post(`/tenants/${id}/provision/`, {
      tenant_id: id,
      ...options,
    });
    return response.data;
  }

  async deprovisionTenant(id: string, confirm: boolean = false): Promise<{
    message: string;
    task_id: string;
    tenant_id: string;
    status: string;
  }> {
    const response = await apiClient.post(`/tenants/${id}/deprovision/`, {
      confirm,
    });
    return response.data;
  }

  async updateTenantStatus(id: string, status: TenantStatus, reason?: string): Promise<{
    message: string;
    tenant: Tenant;
  }> {
    const response = await apiClient.patch(`/tenants/${id}/update_status/`, {
      status,
      reason,
    });
    return response.data;
  }

  // Tenant monitoring and logs
  async getTenantProvisioningLogs(id: string, params?: {
    page?: number;
    page_size?: number;
  }): Promise<ApiResponse<TenantProvisioningLog>> {
    const response = await apiClient.get(`/tenants/${id}/provisioning_logs/`, { params });
    return response.data;
  }

  async getTenantMetrics(id: string): Promise<TenantMetrics> {
    const response = await apiClient.get(`/tenants/${id}/metrics/`);
    return response.data;
  }

  async getTenantProvisioningStatus(id: string): Promise<{
    tenant_id: string;
    tenant_name: string;
    tenant_slug: string;
    status: TenantStatus;
    provisioning_status: Record<string, any>;
    provisioning_error?: string;
    provisioned_at?: string;
    recent_logs: TenantProvisioningLog[];
  }> {
    const response = await apiClient.get(`/tenants/${id}/status/`);
    return response.data;
  }

  async getTenantHealthCheck(id: string): Promise<TenantHealthCheck> {
    const response = await apiClient.get(`/tenants/${id}/health/`);
    return response.data;
  }

  // Tenant configuration
  async getTenantConfiguration(tenantId: string): Promise<TenantConfiguration> {
    const response = await apiClient.get('/tenant-configurations/', {
      params: { tenant: tenantId },
    });
    return response.data.results[0];
  }

  async updateTenantConfiguration(id: string, data: Partial<TenantConfiguration>): Promise<TenantConfiguration> {
    const response = await apiClient.patch(`/tenant-configurations/${id}/`, data);
    return response.data;
  }

  async updateFeatureFlag(configId: string, featureName: string, enabled: boolean): Promise<{
    message: string;
    feature_flags: Record<string, boolean>;
  }> {
    const response = await apiClient.post(`/tenant-configurations/${configId}/update_feature_flag/`, {
      feature_name: featureName,
      enabled,
    });
    return response.data;
  }

  // Bulk operations
  async bulkUpdateTenants(operation: 'suspend' | 'activate', tenantIds: string[]): Promise<{
    message: string;
    operation: string;
    affected_tenants: number;
  }> {
    const response = await apiClient.post('/tenants/bulk-operations/', {
      operation,
      tenant_ids: tenantIds,
    });
    return response.data;
  }

  // Overview and analytics
  async getTenantOverview(): Promise<TenantOverview> {
    const response = await apiClient.get('/tenants/overview/');
    return response.data;
  }

  async getAllTenantMetrics(): Promise<{
    tenant_metrics: TenantMetrics[];
    summary: {
      total_tenants: number;
      total_users: number;
      total_assets: number;
      average_user_utilization: number;
      average_asset_utilization: number;
    };
  }> {
    const response = await apiClient.get('/tenant-metrics/');
    return response.data;
  }

  // Provisioning logs (global)
  async getProvisioningLogs(params?: {
    tenant_id?: string;
    step?: string;
    status?: string;
    page?: number;
    page_size?: number;
    ordering?: string;
  }): Promise<ApiResponse<TenantProvisioningLog>> {
    const response = await apiClient.get('/provisioning-logs/', { params });
    return response.data;
  }

  // Utility methods
  async validateTenantSlug(slug: string): Promise<{ available: boolean; suggestions?: string[] }> {
    try {
      await this.getTenants({ search: slug });
      return { available: false };
    } catch (error) {
      // If tenant not found, slug is available
      return { available: true };
    }
  }

  async getTenantsByStatus(status: TenantStatus): Promise<Tenant[]> {
    const response = await this.getTenants({ status });
    return response.results;
  }

  async getTenantsByTier(tier: TenantTier): Promise<Tenant[]> {
    const response = await this.getTenants({ tier });
    return response.results;
  }

  // Real-time status polling
  async pollTenantStatus(id: string, callback: (status: TenantStatus) => void, interval: number = 5000): Promise<() => void> {
    const poll = async () => {
      try {
        const tenant = await this.getTenant(id);
        callback(tenant.status);
      } catch (error) {
        console.error('Error polling tenant status:', error);
      }
    };

    const intervalId = setInterval(poll, interval);
    
    // Initial poll
    poll();

    // Return cleanup function
    return () => clearInterval(intervalId);
  }

  // Export/Import functionality
  async exportTenantData(id: string, format: 'json' | 'csv' = 'json'): Promise<Blob> {
    const response = await apiClient.get(`/tenants/${id}/export/`, {
      params: { format },
      responseType: 'blob',
    });
    return response.data;
  }

  async importTenantData(file: File): Promise<{
    success: boolean;
    imported_count: number;
    errors: string[];
  }> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await apiClient.post('/tenants/import/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }
}

export const tenantApi = new TenantApiService();