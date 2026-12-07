import axios, { AxiosInstance } from 'axios';
import { store } from '../../store';
import { logout } from '../../store/slices/authSlice';
import { API_URL } from '../../config/api.config';

/**
 * API client for tenant-related operations
 * This is a specialized axios instance with tenant-specific configurations
 */
class ApiClient {
  private instance: AxiosInstance;

  constructor() {
    this.instance = axios.create({
      baseURL: API_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      timeout: 30000, // 30 seconds timeout for tenant operations
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor
    this.instance.interceptors.request.use(
      (config) => {
        const state = store.getState();
        const accessToken = state.auth.accessToken;
        
        // Add auth token to headers if available
        if (accessToken && config.headers) {
          config.headers.Authorization = `Bearer ${accessToken}`;
        }
        
        // Add company context if available
        const companyId = state.auth.companyContext?.currentCompanyId;
        if (companyId && config.headers) {
          config.headers['X-Company-ID'] = companyId;
        }
        
        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    // Response interceptor
    this.instance.interceptors.response.use(
      (response) => {
        return response;
      },
      (error) => {
        // Handle 401 Unauthorized errors
        if (error.response && error.response.status === 401) {
          store.dispatch(logout());
        }
        
        // Handle 403 Forbidden errors
        if (error.response && error.response.status === 403) {
          const errorData = error.response.data;
          if (errorData && errorData.detail) {
            console.error('Permission denied:', errorData.detail);
          }
        }
        
        // Handle 500+ Server errors
        if (error.response && error.response.status >= 500) {
          console.error('Server error:', error.response.status, error.response.data);
        }
        
        return Promise.reject(error);
      }
    );
  }

  // HTTP methods
  get(url: string, config?: any) {
    return this.instance.get(url, config);
  }

  post(url: string, data?: any, config?: any) {
    return this.instance.post(url, data, config);
  }

  put(url: string, data?: any, config?: any) {
    return this.instance.put(url, data, config);
  }

  patch(url: string, data?: any, config?: any) {
    return this.instance.patch(url, data, config);
  }

  delete(url: string, config?: any) {
    return this.instance.delete(url, config);
  }

  // Specialized method for file uploads
  postFormData(url: string, formData: FormData, config?: any) {
    return this.instance.post(url, formData, {
      ...config,
      headers: {
        'Content-Type': 'multipart/form-data',
        ...config?.headers,
      },
    });
  }
}

// Export singleton instance
export const apiClient = new ApiClient();