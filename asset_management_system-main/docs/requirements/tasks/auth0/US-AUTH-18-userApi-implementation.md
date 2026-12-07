# User API Implementation Details

This document provides detailed implementation guidance for creating the userApi.ts file using Redux Toolkit Query.

## File Structure

Create a new file at `frontend/src/store/api/userApi.ts` with the following structure:

```typescript
import { createApi } from '@reduxjs/toolkit/query/react';
import { createExtendedTokenBaseQuery } from './baseQuery';

// Define types for request and response
export interface UserCreateInput {
  // Define input fields for user creation
}

export interface UserInviteInput {
  // Define input fields for user invitation
}

export interface UserResponse {
  // Define user response fields
}

export interface UserListResponse {
  // Define user list response fields
}

export interface UserFilterParams {
  // Define filter parameters
}

// Create API
export const userApi = createApi({
  reducerPath: 'userApi',
  baseQuery: createExtendedTokenBaseQuery('/api/v1/'),
  tagTypes: ['User'],
  endpoints: (builder) => ({
    // Define endpoints here
  }),
});

// Export hooks
export const {
  // Export generated hooks here
} = userApi;
```

## Type Definitions

### UserCreateInput

```typescript
export interface UserCreateInput {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
  employee_id: string;
  role: string;
  contact_number: string;
  reporting_manager: string;
  department: string;
  user_locations: string;
  language: string;
}
```

### UserInviteInput

```typescript
export interface UserInviteInput {
  first_name: string;
  last_name: string;
  email: string;
  employee_id: string;
  role: string;
  contact_number: string;
  reporting_manager: string;
  department: string;
  user_locations: string;
  language: string;
}
```

### UserResponse

```typescript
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
```

### UserListResponse

```typescript
export interface UserListResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: User[];
}
```

### UserFilterParams

```typescript
export interface UserFilterParams {
  page?: number;
  page_size?: number;
  invitation_status?: 'sent' | 'accepted' | 'all';
  search?: string;
  role?: string;
  department?: string;
}
```

## API Endpoints

### List Users

```typescript
listUsers: builder.query<UserListResponse, UserFilterParams>({
  query: (params) => {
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
    return {
      url: `users/${queryString ? `?${queryString}` : ''}`,
      method: 'GET',
    };
  },
  providesTags: ['User'],
}),
```

### Get User by ID

```typescript
getUserById: builder.query<User, string>({
  query: (userId) => ({
    url: `users/${userId}/`,
    method: 'GET',
  }),
  providesTags: (result, error, userId) => [{ type: 'User', id: userId }],
}),
```

### Invite User

```typescript
inviteUser: builder.mutation<User, UserInviteInput>({
  query: (userData) => ({
    url: 'users/auth0/invite/',
    method: 'POST',
    body: userData,
  }),
  invalidatesTags: ['User'],
}),
```

### Create User

```typescript
createUser: builder.mutation<User, UserCreateInput>({
  query: (userData) => ({
    url: 'users/auth0/invite/',
    method: 'POST',
    body: userData,
  }),
  invalidatesTags: ['User'],
}),
```

### Resend Invitation

```typescript
resendInvitation: builder.mutation<User, string>({
  query: (userId) => ({
    url: `users/${userId}/resend-invitation/`,
    method: 'POST',
  }),
  invalidatesTags: (result, error, userId) => [{ type: 'User', id: userId }],
}),
```

## Export Hooks

```typescript
export const {
  useListUsersQuery,
  useGetUserByIdQuery,
  useInviteUserMutation,
  useCreateUserMutation,
  useResendInvitationMutation,
} = userApi;
```

## Redux Store Integration

Update the store configuration in `frontend/src/store/index.ts` to include the userApi reducer:

```typescript
import { userApi } from './api/userApi';

// Add to reducers
reducers: {
  // existing reducers
  [userApi.reducerPath]: userApi.reducer,
},

// Add middleware
middleware: (getDefaultMiddleware) =>
  getDefaultMiddleware().concat(
    // existing middleware
    userApi.middleware,
  ),