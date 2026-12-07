import api from './api';
import axios from 'axios';

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  is_active: boolean;
  auth0_user_id: string | null;
  auth0_invitation_id: string | null;
  invitation_sent_at: string | null;
  invitation_accepted_at: string | null;
  role: string;
  department?: string;
  position?: string;
  employee_id?: string;
  phone_number?: string;
}

export interface UserListResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: User[];
}

export interface UserFilterParams {
  page?: number;
  page_size?: number;
  invitation_status?: 'sent' | 'accepted' | 'all';
  search?: string;
  role?: string;
  department?: string;
}

/**
 * Fetches users with pagination and filtering
 * @param params Filter and pagination parameters
 * @returns Promise with paginated user data
 */
export const fetchUsers = async (params: UserFilterParams = {}): Promise<UserListResponse> => {
  try {
    // Build query string from params
    const queryParams = new URLSearchParams();
    
    if (params.page) queryParams.append('page', params.page.toString());
    if (params.page_size) queryParams.append('page_size', params.page_size.toString());
    if (params.invitation_status && params.invitation_status !== 'all') {
      queryParams.append('invitation_status', params.invitation_status);
    }
    if (params.search) queryParams.append('search', params.search);
    if (params.role) queryParams.append('role', params.role);
    if (params.department) queryParams.append('department', params.department);
    
    const queryString = queryParams.toString();
    const url = `/users/${queryString ? `?${queryString}` : ''}`;
    
    const response = await api.get<UserListResponse>(url);
    return response.data;
  } catch (error) {
    console.error('Error fetching users:', error);
    throw error;
  }
};

/**
 * Fetches a single user by ID
 * @param userId The user ID
 * @returns Promise with the user data
 */
export const fetchUserById = async (userId: string): Promise<User> => {
  try {
    const response = await api.get<User>(`/users/${userId}/`);
    return response.data;
  } catch (error) {
    console.error(`Error fetching user with ID ${userId}:`, error);
    throw error;
  }
};

/**
 * Resends an invitation to a user
 * @param userId The user ID
 * @returns Promise with the updated user data
 */
export const resendInvitation = async (userId: string): Promise<User> => {
  try {
    const response = await api.post<User>(`/users/${userId}/resend-invitation/`);
    return response.data;
  } catch (error) {
    console.error(`Error resending invitation to user with ID ${userId}:`, error);
    
    // Add specific error handling for rate limiting
    if (axios.isAxiosError(error) && error.response?.status === 429) {
      const rateLimitError = new Error('Too many invitation requests. Please try again later.');
      rateLimitError.name = 'RateLimitError';
      throw rateLimitError;
    }
    
    throw error;
  }
};

export default {
  fetchUsers,
  fetchUserById,
  resendInvitation
};