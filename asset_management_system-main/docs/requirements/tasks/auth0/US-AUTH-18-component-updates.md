# User Component Updates

This document provides detailed implementation guidance for updating the user components to use the new RTK Query API and consolidated Auth0 hook.

## InviteUserForm.tsx Updates

### Import Changes

```typescript
// Remove these imports
import { useAuth0WithRedux } from '../../hooks/useAuth0WithRedux';
import api from '../../services/api';

// Add these imports
import { useAuth0Redirect } from '../../hooks/useAuth0Redirect';
import { useInviteUserMutation } from '../../store/api/userApi';
import type { UserInviteInput } from '../../store/api/userApi';
```

### Component Changes

```typescript
const InviteUserForm: React.FC = () => {
  // Replace this
  const { getToken } = useAuth0WithRedux();
  
  // With this
  const { getUserProfile } = useAuth0Redirect();
  
  // Add this for the RTK Query mutation
  const [inviteUser, { isLoading: isSubmitting }] = useInviteUserMutation();
  
  // Replace loading state with isSubmitting from the mutation
  // const [loading, setLoading] = useState(false);
  // Use isSubmitting from the mutation instead
  
  // Update the onSubmit function
  const onSubmit = async (values: UserFormInputs) => {
    try {
      // No need to manually set loading state or get token
      // setLoading(true);
      // const token = await getToken();
      
      // Map form values to API request format
      const userData: UserInviteInput = {
        first_name: values.firstName,
        last_name: values.lastName,
        email: values.email,
        employee_id: values.employeeId,
        role: values.role,
        contact_number: values.contactNumber,
        reporting_manager: values.reportingManager,
        department: values.department,
        user_locations: values.userLocations,
        language: values.language,
      };
      
      // Use the mutation instead of direct API call
      await inviteUser(userData).unwrap();
      
      // Show success message
      setSnackbar({
        open: true,
        message: isSuperAdminUser ? 'Owner invited successfully' : 'User invited successfully',
        severity: 'success',
      });
      
      // Reset form
      reset();
      
    } catch (error) {
      console.error('Error inviting user:', error);
      let errorMessage = 'Failed to invite user';
      
      // Extract error message from response if available
      if ('status' in error) {
        // Handle rate limiting (429 Too Many Requests)
        if (error.status === 429) {
          errorMessage = "Too many invitation requests. Please try again later.";
        } else if ('data' in error) {
          const responseData = error.data as any;
          if (responseData.error) {
            errorMessage = responseData.error;
          } else if (responseData.message) {
            errorMessage = responseData.message;
          } else if (typeof responseData === 'object') {
            // Handle validation errors
            const validationErrors = Object.values(responseData).flat();
            if (validationErrors.length > 0 && typeof validationErrors[0] === 'string') {
              errorMessage = validationErrors[0];
            }
          }
        }
      }
      
      setSnackbar({
        open: true,
        message: errorMessage,
        severity: 'error',
      });
    }
  };
  
  // Update the loading state in the submit button
  <Button
    type="submit"
    variant="contained"
    color="primary"
    disabled={isSubmitting}
    className="button button__solid--primary"
  >
    {isSubmitting ? <CircularProgress size={24} /> : 'Invite User'}
  </Button>
}
```

## CreateUserForm.tsx Updates

### Import Changes

```typescript
// Remove these imports
import { useAuth0WithRedux } from '../../hooks/useAuth0WithRedux';
import api from '../../services/api';

// Add these imports
import { useAuth0Redirect } from '../../hooks/useAuth0Redirect';
import { useCreateUserMutation } from '../../store/api/userApi';
import type { UserCreateInput } from '../../store/api/userApi';
```

### Component Changes

```typescript
const CreateUserForm: React.FC = () => {
  // Replace this
  const { getToken } = useAuth0WithRedux();
  
  // With this
  const { getUserProfile } = useAuth0Redirect();
  
  // Add this for the RTK Query mutation
  const [createUser, { isLoading: isSubmitting }] = useCreateUserMutation();
  
  // Replace loading state with isSubmitting from the mutation
  // const [loading, setLoading] = useState(false);
  // Use isSubmitting from the mutation instead
  
  // Update the onSubmit function
  const onSubmit = async (values: UserFormInputs) => {
    try {
      // No need to manually set loading state or get token
      // setLoading(true);
      // const token = await getToken();
      
      // Map form values to API request format
      const userData: UserCreateInput = {
        first_name: values.firstName,
        last_name: values.lastName,
        email: values.email,
        password: values.password,
        employee_id: values.employeeId,
        role: values.role,
        contact_number: values.contactNumber,
        reporting_manager: values.reportingManager,
        department: values.department,
        user_locations: values.userLocations,
        language: values.language,
      };
      
      // Use the mutation instead of direct API call
      await createUser(userData).unwrap();
      
      // Show success message
      setSnackbar({
        open: true,
        message: 'Owner invited successfully',
        severity: 'success',
      });
      
      // Reset form
      reset();
      
    } catch (error) {
      console.error('Error creating user:', error);
      let errorMessage = 'Failed to create user';
      
      // Extract error message from response if available
      if ('status' in error && 'data' in error) {
        const responseData = error.data as any;
        if (responseData.error) {
          errorMessage = responseData.error;
        } else if (typeof responseData === 'object') {
          // Handle validation errors
          const validationErrors = Object.values(responseData).flat();
          if (validationErrors.length > 0 && typeof validationErrors[0] === 'string') {
            errorMessage = validationErrors[0];
          }
        }
      }
      
      setSnackbar({
        open: true,
        message: errorMessage,
        severity: 'error',
      });
    }
  };
  
  // Update the loading state in the submit button
  <Button
    type="submit"
    variant="contained"
    color="primary"
    disabled={isSubmitting}
    className="button button__solid--primary"
  >
    {isSubmitting ? <CircularProgress size={24} /> : 'Create User'}
  </Button>
}
```

## UserList.tsx Updates

### Import Changes

```typescript
// Remove these imports
import { fetchUsers, resendInvitation, User, UserFilterParams } from '../../services/userService';

// Add these imports
import { 
  useListUsersQuery, 
  useResendInvitationMutation,
  User,
  UserFilterParams 
} from '../../store/api/userApi';
```

### Component Changes

```typescript
const UserList: React.FC = () => {
  // Replace these states
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [totalCount, setTotalCount] = useState(0);
  
  // With RTK Query hook
  const [filters, setFilters] = useState<UserFilterParams>({
    invitation_status: 'all',
    page: 1,
    page_size: 10,
  });
  
  const { 
    data: userData, 
    isLoading, 
    isFetching,
    error: queryError 
  } = useListUsersQuery(filters);
  
  // Add resend invitation mutation
  const [resendInvitation, { isLoading: isResending }] = useResendInvitationMutation();
  
  // Derive users and totalCount from userData
  const users = userData?.results || [];
  const totalCount = userData?.count || 0;
  
  // Remove the loadUsers function and useEffect
  // useEffect(() => {
  //   loadUsers();
  // }, [filters]);
  
  // const loadUsers = async () => {
  //   setLoading(true);
  //   setError(null);
  //   try {
  //     const response = await fetchUsers(filters);
  //     setUsers(response.results);
  //     setTotalCount(response.count);
  //   } catch (err) {
  //     console.error('Error loading users:', err);
  //     setError('Failed to load users. Please try again.');
  //   } finally {
  //     setLoading(false);
  //   }
  // };
  
  // Update the handleResendInvitation function
  const handleResendInvitation = async (userId: string) => {
    try {
      await resendInvitation(userId).unwrap();
      // No need to manually refresh the list, RTK Query will handle cache invalidation
    } catch (err) {
      console.error('Error resending invitation:', err);
      
      // Handle errors
      let errorMessage = 'Failed to resend invitation. Please try again.';
      
      if ('status' in err) {
        // Handle rate limiting (429 Too Many Requests)
        if (err.status === 429) {
          errorMessage = 'Too many invitation requests. Please try again later.';
        } else if ('data' in err && err.data && (err.data as any).message) {
          errorMessage = (err.data as any).message;
        }
      }
      
      setError(errorMessage);
    }
  };
  
  // Update the refresh button to use refetch
  <Button
    variant="contained"
    color="primary"
    onClick={() => refetch()}
    startIcon={<RefreshIcon />}
    disabled={isLoading || isFetching}
  >
    Refresh
  </Button>
  
  // Update the loading state in the table
  {isLoading ? (
    <TableRow>
      <TableCell colSpan={7} align="center" sx={{ py: 3 }}>
        <CircularProgress />
      </TableCell>
    </TableRow>
  ) : users.length === 0 ? (
    // ...
  
  // Update the resending state in the resend button
  <Button
    size="small"
    variant="outlined"
    color="primary"
    startIcon={isResending && resendingInvitation === user.id ? <CircularProgress size={20} /> : <SendIcon />}
    onClick={() => handleResendInvitation(user.id)}
    disabled={isResending && resendingInvitation === user.id}
  >
    Resend
  </Button>
}
```

## useAuth0Redirect.ts Updates

Add the missing functionality from useAuth0WithRedux.ts to useAuth0Redirect.ts:

```typescript
// Add these to the return object of useAuth0Redirect
return {
  isRedirecting,
  logout: handleLogout,
  // Get the user profile from the singleton
  getUserProfile: async () => {
    if (isAuthenticated) {
      const accessToken = await getAccessTokenSilently();
      return getUserProfileWithAccessToken(accessToken);
    }
    return null;
  },
  // Add these from useAuth0WithRedux
  getToken: async () => {
    if (!isAuthenticated) {
      throw new Error('User is not authenticated');
    }
    return await getAccessTokenSilently();
  },
  updateProfile: async (userData: Partial<User>) => {
    if (!isAuthenticated) {
      throw new Error('User is not authenticated');
    }
    
    try {
      return await authService.updateProfile(userData, getAccessTokenSilently);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to update profile';
      throw new Error(errorMessage);
    }
  },
  // Add these properties
  isAuthenticated,
  isLoading: isRedirecting,
  error: null,
  user,
  accessToken: null, // This will be handled by the getToken method
};