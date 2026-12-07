import api from './api';

export interface AdminUser {
  email: string;
  name: string;
  first_name: string;
  last_name: string;
  phone_number: string;
  phone_number_detail?: {
    dial_code: string;
    national_number: string
  }
  is_active: boolean;
  is_staff: boolean;
  is_superuser: boolean;
  created_at: string;
  company_name: string;
}

export interface AdminUsersResponse {
  start: number;
  page: number;
  limit: number;
  length: number;
  total: number;
  users: AdminUser[];
}

/**
 * Fetches admin users from Auth0 with pagination
 * @param page Page number (0-based)
 * @param perPage Number of items per page
 * @returns Promise with paginated admin users data
 */
// export const fetchAdminUsers = async (
// page: number = 0, perPage: number = 10, searchParams: Record<string, string>): Promise<AdminUsersResponse> => {
//   try {
//     // API expects 1-based page index
//     const response = await api.get(
//       `/auth0/organizations/admin-users/?page=${page + 1}&per_page=${perPage}`
//     );
    
//     // Map the API response to the expected structure
//     const apiData = response.data;
//     const mappedResponse: AdminUsersResponse = {
//       start: (page * perPage),
//       limit: perPage,
//       length: apiData.results.length,
//       total: apiData.count,
//       users: apiData.results.map((item: any) => ({
//         email: item.user_detail.email,
//         name: `${item.user_detail.first_name || ''} ${item.user_detail.last_name || ''}`.trim(),
//         first_name: item.user_detail.first_name || '',
//         last_name: item.user_detail.last_name || '',
//         phone_number: item.user_detail.phone_number || '',
//         is_active: item.user_detail.is_active,
//         is_staff: item.user_detail.is_staff,
//         is_superuser: item.user_detail.is_superuser,
//         created_at: item.created_at,
//         company_name: item.client_organization_detail?.name || 'N/A'
//       }))
//     };
    
//     return mappedResponse;
//   } catch (error) {
//     console.error('Error fetching admin users:', error);
    
//     // Log more specific error information
//     if (error && typeof error === 'object' && 'response' in error) {
//       const err = error as { response?: { data?: { error?: string, details?: string } } };
//       if (err.response?.data?.error) {
//         if (err.response.data.details) {
//           console.warn(`API Error: ${err.response.data.error}`);
//           console.warn(`Error Details: ${err.response.data.details}`);
//         } else {
//           console.warn(`API Error: ${err.response.data.error}`);
//         }
//       }
//     }
    
//     throw error;
//   }
// };

export const fetchAdminUsers = async (
  params: { 
    page: number; 
    page_size: number; 
    search_params?: Record<string, string> 
  }
): Promise<AdminUsersResponse> => {
  try {
    // Build query parameters
    const queryParams = new URLSearchParams();
    
    // Add pagination parameters
    queryParams.append('page', params.page.toString());
    queryParams.append('limit', params.page_size.toString());
    queryParams.append('paginate', true.toString());
    
    // Add search parameters if they exist
    if (params.search_params && Object.keys(params.search_params).length > 0) {
      Object.entries(params.search_params).forEach(([key, value]) => {
        if (value && value.trim() !== '') {
          queryParams.append(key, value);
        }
      });
    }
    
    // Make API call with query parameters
    const response = await api.get(
      `/auth0/organizations/admin-users/?${queryParams.toString()}`
    );
    
    // Map the API response to the expected structure
    const apiData = response.data;
    const mappedResponse: AdminUsersResponse = {
      start: ((params.page - 1) * params.page_size), // Calculate start index (0-based)
      page: params.page,
      limit: params.page_size,
      length: apiData.results.length,
      total: apiData.count,
      users: apiData.results.map((item: any) => ({
        email: item.user_detail.email,
        name: `${item.user_detail.first_name || ''} ${item.user_detail.last_name || ''}`.trim(),
        first_name: item.user_detail.first_name || '',
        last_name: item.user_detail.last_name || '',
        phone_number: item.user_detail.phone_number || '',
        phone_number_detail: item.user_detail.phone_number_detail || null,
        is_active: item.user_detail.is_active,
        is_staff: item.user_detail.is_staff,
        is_superuser: item.user_detail.is_superuser,
        created_at: item.created_at,
        company_name: item.client_organization_detail?.name || 'N/A'
      }))
    };
    
    return mappedResponse;
  } catch (error) {
    console.error('Error fetching admin users:', error);
    
    // Log more specific error information
    if (error && typeof error === 'object' && 'response' in error) {
      const err = error as { response?: { data?: { error?: string, details?: string } } };
      if (err.response?.data?.error) {
        if (err.response.data.details) {
          console.warn(`API Error: ${err.response.data.error}`);
          console.warn(`Error Details: ${err.response.data.details}`);
        } else {
          console.warn(`API Error: ${err.response.data.error}`);
        }
      }
    }
    
    throw error;
  }
};