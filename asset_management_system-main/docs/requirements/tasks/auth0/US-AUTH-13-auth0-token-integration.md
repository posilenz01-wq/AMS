# User Story: Auth0 Token Integration

**User Story ID:** US-AUTH-13

**User Story:** As a developer, I want to consume the backend `/users/auth0/token/` endpoint in the frontend and make the token globally accessible for the application, so that we have a centralized authentication mechanism and can remove the current 'users/auth0/me' call which is no longer required.

**Acceptance Criteria:**
1. The frontend should call the `/users/auth0/token/` endpoint after Auth0 authentication
2. The token should be stored globally and used for all API requests
3. The token should be refreshed when needed
4. The current 'users/auth0/me' call should be removed
5. The authentication flow should be simplified and centralized
6. The application should handle token expiration and refresh gracefully

## Backend Tasks

The backend endpoint `/users/auth0/token/` is already implemented in `backend/asset_management_system/apps/users/api/views_auth.py`. This endpoint:

1. Validates the Auth0 token
2. Retrieves user information, roles, and permissions from the database
3. Returns this information along with access and refresh tokens

No additional backend changes are required for this task.

## Frontend Tasks

### 1. Create a Token Service

1. Create a new service to handle token management:
   ```typescript
   // Create a new file: frontend/src/services/tokenService.ts
   import axios from 'axios';
   import { store } from '../store';
   import { loginSuccess, logout, setTokenData } from '../store/slices/authSlice';
   import { User } from '../store/slices/authSlice';
   import { mapAuth0UserToAppUser } from './authService';

   interface TokenResponse {
     user: any;
     roles: string[];
     permissions: Array<{
       action: string;
       entity_type: string;
       name: string;
     }>;
     access_token: string;
     refresh_token: string;
     token_type: string;
   }

   class TokenService {
     private tokenEndpoint: string;

     constructor() {
       this.tokenEndpoint = `${import.meta.env.VITE_API_URL || '/api/v1'}/users/auth0/token/`;
     }

     /**
      * Fetch token from the backend using Auth0 token
      * @param getAccessTokenSilently Function to get Auth0 token
      * @param user Auth0 user object
      * @returns Promise with token response
      */
     async fetchToken(getAccessTokenSilently: () => Promise<string>, user: any): Promise<TokenResponse> {
       try {
         // Get the access token from Auth0
         const accessToken = await getAccessTokenSilently();
         
         // Call the token endpoint
         const response = await axios.get<TokenResponse>(this.tokenEndpoint, {
           headers: {
             Authorization: `Bearer ${accessToken}`
           }
         });
         
         // Map Auth0 user to app user
         const appUser = mapAuth0UserToAppUser(user);
         
         // Store user and token in Redux
         store.dispatch(loginSuccess({
           user: appUser,
           accessToken: response.data.access_token,
           companyId: appUser.companyId
         }));
         
         // Store additional token data in Redux
         store.dispatch(setTokenData({
           refreshToken: response.data.refresh_token,
           roles: response.data.roles,
           permissions: response.data.permissions
         }));
         
         return response.data;
       } catch (error) {
         console.error('Error fetching token:', error);
         throw error;
       }
     }

     /**
      * Refresh the token
      * @param refreshToken The refresh token
      * @returns Promise with new token response
      */
     async refreshToken(refreshToken: string): Promise<TokenResponse> {
       try {
         // Implementation for token refresh will be added in a future task
         // This is a placeholder for now
         throw new Error('Token refresh not implemented yet');
       } catch (error) {
         console.error('Error refreshing token:', error);
         // If refresh fails, log the user out
         store.dispatch(logout());
         throw error;
       }
     }
   }

   export default new TokenService();
   ```

### 2. Update Auth Redirect Handler

1. Modify the `AuthRedirectHandler.tsx` component to use the new token service:
   ```typescript
   // Update frontend/src/components/guards/AuthRedirectHandler.tsx
   import React, { useEffect } from 'react';
   import { useAuth0, User as Auth0User } from '@auth0/auth0-react';
   import { useNavigate, useLocation } from 'react-router-dom';
   import { useDispatch } from 'react-redux';
   import tokenService from '../../services/tokenService';

   // Define Auth0 user with roles interface
   interface Auth0UserWithRoles extends Auth0User {
     [key: string]: unknown;
     nickname?: string;
     given_name?: string;
     family_name?: string;
     sub: string;
     email: string;
   }

   /**
    * AuthRedirectHandler component that redirects users based on their Auth0 roles
    * - Superadmin users are redirected to /companies
    * - All other users are redirected to /dashboard
    */
   const AuthRedirectHandler: React.FC = () => {
     const { isAuthenticated, user, getAccessTokenSilently } = useAuth0();
     const navigate = useNavigate();
     const location = useLocation();
     const dispatch = useDispatch();

     useEffect(() => {
       console.log('AuthRedirectHandler useEffect triggered', { isAuthenticated, user });
       
       const handleAuthentication = async () => {
         if (isAuthenticated && user) {
           console.log('User is authenticated, proceeding with authentication flow');
           try {
             // Fetch token from backend
             const tokenResponse = await tokenService.fetchToken(getAccessTokenSilently, user as Auth0UserWithRoles);
             console.log('Token fetched successfully', tokenResponse);
             
             // Check if this is the first login (after authentication)
             const isFirstLogin = location.pathname === '/';
             
             if (isFirstLogin) {
               // Redirect based on role
               if (tokenResponse.roles.includes('Superadmin')) {
                 navigate('/admin/organization'); // Redirect to the new OrganizationList page
               } else {
                 navigate('/dashboard');
               }
             }
           } catch (error) {
             console.error('Error handling authentication:', error);
           }
         }
       };

       handleAuthentication();
     }, [isAuthenticated, user, getAccessTokenSilently, dispatch, navigate, location]);

     return null; // This component doesn't render anything
   };

   export default AuthRedirectHandler;
   ```

### 3. Update RequireAuth Component

1. Modify the `RequireAuth.tsx` component to use the new token service:
   ```typescript
   // Update frontend/src/components/guards/RequireAuth.tsx
   import React, { useEffect, useState } from 'react';
   import { useAuth0 } from '@auth0/auth0-react';
   import { useLocation } from 'react-router-dom';
   import useAuth0Redirect from '../../hooks/useAuth0Redirect';
   import { CircularProgress, Box, Typography } from '@mui/material';
   import tokenService from '../../services/tokenService';

   /**
    * RequireAuth component that automatically redirects to Auth0 login
    * if the user is not authenticated.
    *
    * It also handles role-based redirection after successful authentication.
    */
   const RequireAuth = ({ children }: { children: React.ReactElement }) => {
     const { isLoading, isAuthenticated, loginWithRedirect, getAccessTokenSilently, user } = useAuth0();
     const [isInitializing, setIsInitializing] = useState(true);
     const location = useLocation();
     
     // Use our custom hook for role-based redirection
     useAuth0Redirect();

     // Add an effect to update user status when authenticated
     useEffect(() => {
       const updateUserStatus = async () => {
         if (isAuthenticated && !isLoading && user) {
           console.log('RequireAuth: Updating user status on authentication');
           try {
             // Fetch token from backend
             await tokenService.fetchToken(getAccessTokenSilently, user);
             console.log('Token fetched successfully from RequireAuth');
           } catch (error) {
             console.warn('Failed to fetch token from RequireAuth:', error);
             // Continue with the flow even if this fails
           }
         }
       };

       updateUserStatus();
     }, [isAuthenticated, isLoading, getAccessTokenSilently, user]);

     useEffect(() => {
       // If not authenticated and not loading, redirect to login
       if (!isLoading && !isAuthenticated) {
         loginWithRedirect({
           appState: { returnTo: location.pathname }
         });
       }
       
       // Set initializing to false immediately if authenticated
       // This reduces the artificial delay and improves perceived performance
       if (isAuthenticated) {
         setIsInitializing(false);
       }
     }, [isLoading, isAuthenticated, loginWithRedirect, location.pathname]);

     // Show loading state while authentication is in progress
     if (isLoading || !isAuthenticated || isInitializing) {
       return (
         <Box
           sx={{
             display: 'flex',
             flexDirection: 'column',
             justifyContent: 'center',
             alignItems: 'center',
             height: '100vh',
             width: '100vw',
           }}
         >
           <CircularProgress size={30} sx={{ mb: 1 }} />
           <Typography variant="body1" color="text.secondary">
             {isLoading ? 'Checking authentication...' :
              !isAuthenticated ? 'Redirecting to login...' :
              'Loading your profile...'}
           </Typography>
         </Box>
       );
     }

     return children;
   };

   export default RequireAuth;
   ```

### 4. Update useAuth0Redirect Hook

1. Modify the `useAuth0Redirect.ts` hook to use the new token service:
   ```typescript
   // Update frontend/src/hooks/useAuth0Redirect.ts
   import { useEffect, useState, useRef } from 'react';
   import { useAuth0, User as Auth0User } from '@auth0/auth0-react';
   import { useNavigate, useLocation } from 'react-router-dom';
   import { getUsersRoles, isSuperAdmin } from '../utils/getUsersRoles';
   import tokenService from '../services/tokenService';

   // Define Auth0 user with roles interface
   interface Auth0UserWithRoles extends Auth0User {
     [key: string]: unknown;
     nickname?: string;
     given_name?: string;
     family_name?: string;
     sub: string;
     email: string;
   }

   /**
    * Custom hook that handles Auth0 authentication and role-based redirection
    */
   const useAuth0Redirect = () => {
     const { isAuthenticated, user, getAccessTokenSilently } = useAuth0();
     const navigate = useNavigate();
     const location = useLocation();
     const [isRedirecting, setIsRedirecting] = useState(false);

     // Use a ref to track if we've already redirected
     const hasRedirectedRef = useRef(false);

     useEffect(() => {
       // Function to handle the authentication and redirection
       const handleAuthentication = async () => {
         // Skip if already redirecting or if we've already redirected
         if (isRedirecting || hasRedirectedRef.current) return;
         
         // Only proceed if authenticated and at the root path
         if (isAuthenticated && user && location.pathname === '/') {
           try {
             setIsRedirecting(true);
             
             // Fetch token from backend
             const tokenResponse = await tokenService.fetchToken(getAccessTokenSilently, user as Auth0UserWithRoles);
             
             // Set the redirected flag to true to prevent future redirects
             hasRedirectedRef.current = true;
             
             // Immediate redirect based on role
             if (tokenResponse.roles.includes('Superadmin')) {
               navigate('/admin/organization', { replace: true });
             } else {
               navigate('/dashboard', { replace: true });
             }
           } catch (error) {
             console.error('Error handling authentication:', error);
             // If there's an error, redirect to dashboard as fallback
             if (location.pathname === '/') {
               hasRedirectedRef.current = true;
               navigate('/dashboard', { replace: true });
             }
           } finally {
             setIsRedirecting(false);
           }
         }
       };

       // Only run this effect if we're at the root path and haven't redirected yet
       if (location.pathname === '/' && !hasRedirectedRef.current) {
         handleAuthentication();
       }
     }, [isAuthenticated, user, getAccessTokenSilently, navigate, location, isRedirecting]);
   };

   export default useAuth0Redirect;
   ```

### 5. Update User Service

1. Modify the `userService.ts` file to use the new token service:
   ```typescript
   // Update frontend/src/services/userService.ts
   import api from './api';
   import axios from 'axios';
   import tokenService from './tokenService';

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
    * Fetches the current user's profile from Auth0 and updates their status if needed
    * @param getToken Function to get the Auth0 token
    * @returns Promise with the user data
    */
   export const fetchCurrentUserAuth0Profile = async (getToken: () => Promise<string>, user: any): Promise<User> => {
     try {
       // Use the token service to fetch the token
       const tokenResponse = await tokenService.fetchToken(getToken, user);
       
       return tokenResponse.user;
     } catch (error) {
       console.error('Error fetching current user Auth0 profile:', error);
       throw error;
     }
   };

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
     fetchCurrentUserAuth0Profile,
     fetchUsers,
     fetchUserById,
     resendInvitation
   };
   ```

### 6. Update API Service

1. Ensure the API service is using the token from Redux store:
   ```typescript
   // No changes needed to frontend/src/services/api.ts
   // It already uses the token from Redux store:
   // const accessToken = state.auth.accessToken;
   ```
### 7. Update Auth Slice

1. Update the `authSlice.ts` file to include token data:
   ```typescript
   // Update frontend/src/store/slices/authSlice.ts
   import { createSlice, PayloadAction } from '@reduxjs/toolkit';

   // Define types
   export interface User {
     id: string;
     username: string;
     email: string;
     role: string;
     firstName?: string;
     lastName?: string;
     companyId?: string;
     companyName?: string;
   }

   export interface Permission {
     action: string;
     entity_type: string;
     name: string;
   }

   export interface AuthState {
     user: User | null;
     accessToken: string | null;
     refreshToken: string | null;
     isAuthenticated: boolean;
     isLoading: boolean;
     error: string | null;
     companyId: string | null;
     companyContext: {
       currentCompanyId: string | null;
       availableCompanies: Array<{ id: string, name: string }> | null;
     };
     roles: string[];
     permissions: Permission[];
   }

   // Define initial state
   const initialState: AuthState = {
     user: null,
     accessToken: null,
     refreshToken: null,
     isAuthenticated: false,
     isLoading: false,
     error: null,
     companyId: null,
     companyContext: {
       currentCompanyId: null,
       availableCompanies: null,
     },
     roles: [],
     permissions: [],
   };

   // Create slice
   const authSlice = createSlice({
     name: 'auth',
     initialState,
     reducers: {
       loginStart: (state) => {
         state.isLoading = true;
         state.error = null;
       },
       loginSuccess: (state, action: PayloadAction<{ user: User; accessToken: string; companyId?: string }>) => {
         state.isLoading = false;
         state.isAuthenticated = true;
         state.user = action.payload.user;
         state.accessToken = action.payload.accessToken;
         
         // Set company context if available
         if (action.payload.companyId) {
           state.companyId = action.payload.companyId;
           state.companyContext.currentCompanyId = action.payload.companyId;
           
           // If user has a company name, add it to available companies
           if (action.payload.user.companyId && action.payload.user.companyName) {
             state.companyContext.availableCompanies = [
               { id: action.payload.user.companyId, name: action.payload.user.companyName }
             ];
           }
         }
       },
       setTokenData: (state, action: PayloadAction<{ 
         refreshToken: string; 
         roles: string[]; 
         permissions: Permission[] 
       }>) => {
         state.refreshToken = action.payload.refreshToken;
         state.roles = action.payload.roles;
         state.permissions = action.payload.permissions;
       },
       loginFailure: (state, action: PayloadAction<string>) => {
         state.isLoading = false;
         state.error = action.payload;
       },
       logout: (state) => {
         state.user = null;
         state.accessToken = null;
         state.refreshToken = null;
         state.isAuthenticated = false;
         state.companyId = null;
         state.companyContext = {
           currentCompanyId: null,
           availableCompanies: null,
         };
         state.roles = [];
         state.permissions = [];
       },
       clearError: (state) => {
         state.error = null;
       },
       // Set company context
       setCompanyContext: (state, action: PayloadAction<{
         currentCompanyId: string;
         availableCompanies?: Array<{ id: string, name: string }>
       }>) => {
         state.companyId = action.payload.currentCompanyId;
         state.companyContext.currentCompanyId = action.payload.currentCompanyId;
         
         if (action.payload.availableCompanies) {
           state.companyContext.availableCompanies = action.payload.availableCompanies;
         }
       },
       
       // Switch company (for users with access to multiple companies)
       switchCompany: (state, action: PayloadAction<string>) => {
         state.companyId = action.payload;
         state.companyContext.currentCompanyId = action.payload;
       },
     },
   });

   // Export actions and reducer
   export const {
     loginStart,
     loginSuccess,
     loginFailure,
     logout,
     clearError,
     setCompanyContext,
     switchCompany,
     setTokenData
   } = authSlice.actions;
   export default authSlice.reducer;
   ```

## Dependencies & Assumptions

### Prerequisites
- Auth0 is properly configured and accessible
- The backend endpoint `/users/auth0/token/` is implemented and working
- The Redux store is set up to store authentication state

### Cross-team Dependencies
- None

## Testing

1. Test the authentication flow:
   - Test login with Auth0
   - Verify that the token is fetched from the backend
   - Verify that the token is stored in Redux
   - Verify that the token is used for API requests

2. Test token expiration and refresh:
   - Test what happens when the token expires
   - Verify that the user is redirected to login if needed

3. Test role-based redirection:
   - Test that Superadmin users are redirected to /admin/organization
   - Test that other users are redirected to /dashboard

## Implementation Notes

1. The token service is designed to be a singleton that manages token fetching and refreshing.
2. The token is stored in Redux and used by the API service for all requests.
3. The current implementation does not include token refresh, which will be added in a future task.
4. The authentication flow is simplified by centralizing token fetching in the token service.
5. The 'users/auth0/me' call is removed and replaced with the `/users/auth0/token/` endpoint.