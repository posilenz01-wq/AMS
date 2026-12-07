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

class EnhancedTenantApiService {
  private debugMode = process.env.NODE_ENV === 'development';

  private log(message: string, data?: any) {
    if (this.debugMode) {
      console.log(`[TenantAPI] ${message}`, data || '');
    }
  }

  private logError(message: string, error?: any) {
    console.error(`[TenantAPI ERROR] ${message}`, error || '');
  }

  // Enhanced error handling wrapper
  private async executeRequest<T>(
    requestFn: () => Promise<any>,
    operation: string,
    data?: any
  ): Promise<T> {
    this.log(`Starting ${operation}`, data);
    
    try {
      const response = await requestFn();
      this.log(`${operation} successful`, {
        status: response.status,
        statusText: response.statusText,
        data: response.data
      });
      return response.data;
    } catch (error: any) {
      this.logError(`${operation} failed`, {
        message: error.message,
        status: error.response?.status,
        statusText: error.response?.statusText,
        data: error.response?.data,
        config: {
          method: error.config?.method,
          url: error.config?.url,
          baseURL: error.config?.baseURL,
          headers: error.config?.headers
        }
      });
      
      // Enhanced error information
      if (error.response) {
        // Server responded with error status
        const errorMessage = error.response.data?.detail || 
                            error.response.data?.message || 
                            `Server error: ${error.response.status}`;
        throw new Error(errorMessage);
      } else if (error.request) {
        // Request was made but no response received
        this.logError('No response received from server', error.request);
        throw new Error('Network error: Unable to connect to server');
      } else {
        // Something else happened
        throw new Error(`Request setup error: ${error.message}`);
      }
    }
  }

  // Tenant CRUD operations with enhanced logging
  async getTenants(params?: TenantListParams): Promise<ApiResponse<Tenant>> {
    return this.executeRequest(
      () => apiClient.get('/tenants/', { params }),
      'getTenants',
      params
    );
  }

  async getTenant(id: string): Promise<Tenant> {
    return this.executeRequest(
      () => apiClient.get(`/tenants/${id}/`),
      'getTenant',
      { id }
    );
  }

  async createTenant(data: TenantCreateRequest): Promise<Tenant> {
    this.log('Creating tenant with data:', {
      ...data,
      // Don't log sensitive information
      billing_email: data.billing_email ? '[REDACTED]' : undefined
    });

    // Pre-request validation
    if (!data.name || !data.slug) {
      throw new Error('Name and slug are required for tenant creation');
    }

    // Validate slug format
    if (!/^[a-z0-9-]+$/.test(data.slug)) {
      throw new Error('Slug must contain only lowercase letters, numbers, and hyphens');
    }

    return this.executeRequest(
      () => apiClient.post('/tenants/', data),
      'createTenant',
      { name: data.name, slug: data.slug, tier: data.tier }
    );
  }

  async updateTenant(id: string, data: TenantUpdateRequest): Promise<Tenant> {
    return this.executeRequest(
      () => apiClient.patch(`/tenants/${id}/`, data),
      'updateTenant',
      { id, ...data }
    );
  }

  async deleteTenant(id: string): Promise<void> {
    return this.executeRequest(
      () => apiClient.delete(`/tenants/${id}/`),
      'deleteTenant',
      { id }
    );
  }

  // Tenant provisioning operations
  async provisionTenant(id: string, options?: Omit<TenantProvisionRequest, 'tenant_id'>): Promise<{
    message: string;
    task_id: string;
    tenant_id: string;
    status: string;
  }> {
    return this.executeRequest(
      () => apiClient.post(`/tenants/${id}/provision/`, {
        tenant_id: id,
        ...options,
      }),
      'provisionTenant',
      { id, options }
    );
  }

  async deprovisionTenant(id: string, confirm: boolean = false): Promise<{
    message: string;
    task_id: string;
    tenant_id: string;
    status: string;
  }> {
    return this.executeRequest(
      () => apiClient.post(`/tenants/${id}/deprovision/`, { confirm }),
      'deprovisionTenant',
      { id, confirm }
    );
  }

  async updateTenantStatus(id: string, status: TenantStatus, reason?: string): Promise<{
    message: string;
    tenant: Tenant;
  }> {
    return this.executeRequest(
      () => apiClient.patch(`/tenants/${id}/update_status/`, { status, reason }),
      'updateTenantStatus',
      { id, status, reason }
    );
  }

  // Tenant monitoring and logs
  async getTenantProvisioningLogs(id: string, params?: {
    page?: number;
    page_size?: number;
  }): Promise<ApiResponse<TenantProvisioningLog>> {
    return this.executeRequest(
      () => apiClient.get(`/tenants/${id}/provisioning_logs/`, { params }),
      'getTenantProvisioningLogs',
      { id, params }
    );
  }

  async getTenantMetrics(id: string): Promise<TenantMetrics> {
    return this.executeRequest(
      () => apiClient.get(`/tenants/${id}/metrics/`),
      'getTenantMetrics',
      { id }
    );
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
    return this.executeRequest(
      () => apiClient.get(`/tenants/${id}/status/`),
      'getTenantProvisioningStatus',
      { id }
    );
  }

  async getTenantHealthCheck(id: string): Promise<TenantHealthCheck> {
    return this.executeRequest(
      () => apiClient.get(`/tenants/${id}/health/`),
      'getTenantHealthCheck',
      { id }
    );
  }

  // Utility methods
  async validateTenantSlug(slug: string): Promise<{ available: boolean; suggestions?: string[] }> {
    try {
      this.log('Validating tenant slug', { slug });
      await this.getTenants({ search: slug });
      this.log('Slug validation: not available', { slug });
      return { available: false };
    } catch (error) {
      this.log('Slug validation: available', { slug });
      return { available: true };
    }
  }

  // Debug method to test API connectivity
  async testConnection(): Promise<{
    success: boolean;
    message: string;
    details?: any;
  }> {
    try {
      this.log('Testing API connection...');
      const response = await apiClient.get('/tenants/', { params: { page_size: 1 } });
      this.log('API connection test successful', {
        status: response.status,
        baseURL: apiClient.instance.defaults.baseURL
      });
      return {
        success: true,
        message: 'API connection successful',
        details: {
          status: response.status,
          baseURL: 'API connection working'
        }
      };
    } catch (error: any) {
      this.logError('API connection test failed', error);
      return {
        success: false,
        message: 'API connection failed',
        details: {
          error: error.message,
          status: error.response?.status,
          baseURL: 'API connection failed'
        }
      };
    }
  }
}

// Export enhanced singleton instance
export const enhancedTenantApi = new EnhancedTenantApiService();

// Export original for backward compatibility
export { tenantApi } from './tenantApi';