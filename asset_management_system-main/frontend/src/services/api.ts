import axios, {
  AxiosError,
  AxiosResponse,
  InternalAxiosRequestConfig
} from 'axios';
import { store } from '../store';
import { performLogout } from './logoutService';
import { API_URL } from '../config/api.config';
import toast from '../utils/toast';
import { getExtendedToken, renewExtendedToken } from './appAuthService';
import { handleDRFValidationErrors } from '@/utils/errorParser';
import { STORAGE_KEYS } from '../utils/storageKeys';

// Utility: Extract DRF-style error message
function extractErrorMessage(data: unknown): string | null {
  if (!data) return null;
  if (typeof data === 'string') {
    // Ignore HTML responses
    if (data.trim().startsWith('<')) return null;
    return data;
  }
  if (typeof data === 'object') {
    const obj = data as Record<string, unknown>;
    if (typeof obj.detail === 'string') return obj.detail;
  }
  return null;
}

// Enhanced error response type matching backend exception handler
interface BackendErrorResponse {
  detail?: string;
  error_type?: string;
  status_code?: number;
  non_field_errors?: string[];
  [field: string]: any;
}

// Global error handler (aligned with backend exception handler)
function handleErrorResponse(error: AxiosError) {
  if (!error.response) {
    toast.error('Network error. Please check your connection.', 3000);
    return;
  }

  const { status, data } = error.response;
  const responseData = data as BackendErrorResponse;
  const message = extractErrorMessage(responseData);

  // Log error details for debugging (matches backend error_type and status_code)
  if (responseData?.error_type) {
    console.error(`Backend Error [${responseData.error_type}]:`, responseData);
  }

  // Account deactivated by an admin - block access, tell the user, and force
  // a full logout so they land back on the Auth0 hosted login page.
  if (responseData?.error_type === 'account_inactive') {
    toast.error(
      message || 'This account is inactive. Please contact your administrator.',
      5000
    );
    performLogout();
    return;
  }

  // Handle DRF validation structure first (400 status)
  if (status === 400 && responseData && typeof responseData === 'object') {
    const handled = handleDRFValidationErrors(responseData);
    if (handled) return;
  }

  switch (status) {
    case 400:
      toast.error(message || 'Bad request. Please check your input.', 3000);
      break;

    case 401: {
      const failureCount = parseInt(
        sessionStorage.getItem(STORAGE_KEYS.AUTH_FAILURE_COUNT) || '0',
        10
      );

      sessionStorage.setItem(
        STORAGE_KEYS.AUTH_FAILURE_COUNT,
        (failureCount + 1).toString()
      );

      if (failureCount >= 2) {
        toast.error(
          message || 'Session expired. Please log in again.',
          3000
        );
        sessionStorage.removeItem(STORAGE_KEYS.AUTH_FAILURE_COUNT);
        performLogout();
      } else {
        toast.warning('Authentication issue detected.', 2000);
      }
      break;
    }

    case 403:
      toast.error(
        message || 'You do not have permission to perform this action.',
        3000
      );
      break;

    case 404:
      toast.error(
        message || 'The requested resource was not found.',
        3000
      );
      break;

    case 429:
      toast.error(
        message || 'Too many requests. Please try again later.',
        3000
      );
      break;

    default:
      if (status >= 500) {
        toast.error(
          message || 'Server error occurred. Please try again later.',
          3000
        );
      } else {
        toast.error(message || 'An error occurred. Please try again', 3000);
      }
  }
}

  // Axios instances
const api = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'application/json' }
});

export const apiFormData = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'multipart/form-data' }
});

  // Request interceptor
const authRequestInterceptor = (
  config: InternalAxiosRequestConfig
): InternalAxiosRequestConfig => {
  const extendedToken = getExtendedToken();
  const reduxToken = store.getState().auth.accessToken;
  const accessToken =
    extendedToken || reduxToken || localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN);

  // Don't override a caller's explicit Authorization header — the token
  // exchange (/users/auth0/me/) must send the fresh IdP token, not the stored
  // app token, or renewal fails once the app token has expired.
  if (accessToken && !config.headers?.Authorization) {
    config.headers = config.headers ?? {}; // ensure headers exist
    config.headers.Authorization = `Bearer ${accessToken}`;
  }

  if (config.data instanceof FormData) {
    delete config.headers?.['Content-Type'];
  }

  return config;
};

type RetriableRequestConfig = InternalAxiosRequestConfig & { _authRetried?: boolean };

// On a 401, renew the app token once with a fresh IdP token and retry the
// request, instead of counting it towards the forced logout (e.g. a tab left
// open past the 1h app-token expiry). Returns the config to retry, or null.
const getRetryConfigWithFreshToken = async (
  error: AxiosError
): Promise<RetriableRequestConfig | null> => {
  const config = error.config as RetriableRequestConfig | undefined;
  if (
    error.response?.status !== 401 ||
    !config ||
    config._authRetried ||
    config.url?.includes('/auth0/me/')
  ) {
    return null;
  }
  config._authRetried = true;

  const refreshed = await renewExtendedToken();
  if (!refreshed?.access_token) return null;

  config.headers.Authorization = `Bearer ${refreshed.access_token}`;
  return config;
};

  // Attach interceptors
api.interceptors.request.use(authRequestInterceptor);
apiFormData.interceptors.request.use(authRequestInterceptor);

api.interceptors.response.use(
  (response: AxiosResponse) => {
    sessionStorage.removeItem(STORAGE_KEYS.AUTH_FAILURE_COUNT);
    return response;
  },
  async (error: AxiosError) => {
    const retryConfig = await getRetryConfigWithFreshToken(error);
    if (retryConfig) return api(retryConfig);
    handleErrorResponse(error);
    return Promise.reject(error);
  }
);

apiFormData.interceptors.response.use(
  (response: AxiosResponse) => response,
  async (error: AxiosError) => {
    const retryConfig = await getRetryConfigWithFreshToken(error);
    if (retryConfig) return apiFormData(retryConfig);
    handleErrorResponse(error);
    return Promise.reject(error);
  }
);

export default api;
