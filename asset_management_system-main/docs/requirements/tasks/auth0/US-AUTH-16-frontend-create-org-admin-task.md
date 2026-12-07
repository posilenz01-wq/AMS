# Frontend Tasks for US-AUTH-16: Create Organization and Admin User

## UI Components

### 1. Enhanced Organization Creation Form
- **Description:** Modify the existing organization creation form to include two sections:
  - Organization Information
  - Admin User Information
- **Implementation:**
  - Use a multi-step form or tabs to separate the sections
  - Add form validation for all fields
  - Implement password strength requirements
  - Add role selection dropdown populated from the roles API

## API Calls

### 1. Fetch Roles
- **Endpoint:** `GET /api/roles`
- **Description:** Fetch available roles for the admin user dropdown
- **Implementation:**
  ```typescript
  // Create a new API slice or extend existing one
  export const rolesApi = api.injectEndpoints({
    endpoints: (builder) => ({
      getRoles: builder.query<Role[], void>({
        query: () => 'roles',
        providesTags: ['Roles'],
      }),
    }),
  });
  
  export const { useGetRolesQuery } = rolesApi;
  ```

### 2. Create Organization with Admin
- **Endpoint:** `POST /api/organizations/create-with-admin`
- **Description:** Send organization and admin user data to create both in one request
- **Implementation:**
  ```typescript
  export const organizationApi = api.injectEndpoints({
    endpoints: (builder) => ({
      createOrganizationWithAdmin: builder.mutation<
        CreateOrgResponse,
        CreateOrgWithAdminRequest
      >({
        query: (data) => ({
          url: 'organizations/create-with-admin',
          method: 'POST',
          body: data,
        }),
        invalidatesTags: ['Organizations'],
      }),
    }),
  });
  
  export const { useCreateOrganizationWithAdminMutation } = organizationApi;
  ```

## Data Models

### 1. Organization Form Data
```typescript
interface OrganizationFormData {
  name: string;
  code: string;
  description?: string;
  address?: string;
  contactEmail?: string;
  contactPhone?: string;
  status: 'active' | 'inactive';
}
```

### 2. Admin User Form Data
```typescript
interface AdminUserFormData {
  firstName: string;
  lastName: string;
  email: string;
  password: string;
  confirmPassword: string;
  mobileNumber?: string;
  roleId: string;
}
```

### 3. Combined Request Data
```typescript
interface CreateOrgWithAdminRequest {
  organization: OrganizationFormData;
  admin: Omit<AdminUserFormData, 'confirmPassword'>;
}
```

### 4. Response Data
```typescript
interface CreateOrgResponse {
  organization: {
    id: string;
    auth0_org_id: string;
    name: string;
    code: string;
    status: string;
  };
  admin: {
    id: string;
    auth0_user_id: string;
    email: string;
  };
  message: string;
}
```

## Component Implementation

### 1. Update OrganizationCreation.tsx

```typescript
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  CircularProgress,
  TextField,
  Alert,
  Snackbar,
  Tab,
  Tabs,
  Typography,
  Paper,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  InputAdornment,
  IconButton,
} from '@mui/material';
import { Controller, useForm, FormProvider } from 'react-hook-form';
import { yupResolver } from '@hookform/resolvers/yup';
import * as yup from 'yup';
import { Visibility, VisibilityOff } from '@mui/icons-material';
import { useCreateOrganizationWithAdminMutation } from '../../store/api/organizationApi';
import { useGetRolesQuery } from '../../store/api/rolesApi';

// Tab Panel Component
interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`organization-tabpanel-${index}`}
      aria-labelledby={`organization-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

// Form validation schema
const organizationSchema = yup.object().shape({
  name: yup.string().required('Organization name is required'),
  code: yup.string().required('Organization code is required'),
  description: yup.string(),
  address: yup.string(),
  contactEmail: yup.string().email('Invalid email format'),
  contactPhone: yup.string(),
  status: yup.string().oneOf(['active', 'inactive']).default('active'),
});

const adminUserSchema = yup.object().shape({
  firstName: yup.string().required('First name is required'),
  lastName: yup.string().required('Last name is required'),
  email: yup.string().email('Invalid email format').required('Email is required'),
  password: yup
    .string()
    .required('Password is required')
    .min(8, 'Password must be at least 8 characters')
    .matches(
      /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]/,
      'Password must contain at least one uppercase letter, one lowercase letter, one number, and one special character'
    ),
  confirmPassword: yup
    .string()
    .oneOf([yup.ref('password')], 'Passwords must match')
    .required('Confirm password is required'),
  mobileNumber: yup.string(),
  roleId: yup.string().required('Role is required'),
});

const combinedSchema = yup.object().shape({
  organization: organizationSchema,
  admin: adminUserSchema,
});

// Form data types
interface OrganizationFormData {
  name: string;
  code: string;
  description: string;
  address: string;
  contactEmail: string;
  contactPhone: string;
  status: 'active' | 'inactive';
}

interface AdminUserFormData {
  firstName: string;
  lastName: string;
  email: string;
  password: string;
  confirmPassword: string;
  mobileNumber: string;
  roleId: string;
}

interface CombinedFormData {
  organization: OrganizationFormData;
  admin: AdminUserFormData;
}

// Role interface
interface Role {
  id: number;
  name: string;
}

const OrganizationCreation: React.FC = () => {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState(0);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [snackbarOpen, setSnackbarOpen] = useState(false);
  const [snackbarMessage, setSnackbarMessage] = useState('');
  const [snackbarSeverity, setSnackbarSeverity] = useState<'success' | 'error'>('success');

  // API hooks
  const { data: roles, isLoading: rolesLoading } = useGetRolesQuery();
  const [createOrganizationWithAdmin, { isLoading }] = useCreateOrganizationWithAdminMutation();

  // Form setup
  const methods = useForm<CombinedFormData>({
    resolver: yupResolver(combinedSchema),
    defaultValues: {
      organization: {
        name: '',
        code: '',
        description: '',
        address: '',
        contactEmail: '',
        contactPhone: '',
        status: 'active',
      },
      admin: {
        firstName: '',
        lastName: '',
        email: '',
        password: '',
        confirmPassword: '',
        mobileNumber: '',
        roleId: null,
      },
    },
  });

  const { handleSubmit, control, formState: { errors } } = methods;

  // Tab change handler
  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setActiveTab(newValue);
  };

  // Password visibility toggle
  const togglePasswordVisibility = () => {
    setShowPassword(!showPassword);
  };

  const toggleConfirmPasswordVisibility = () => {
    setShowConfirmPassword(!showConfirmPassword);
  };

  // Form submission handler
  const onSubmit = async (data: CombinedFormData) => {
    try {
      // Remove confirmPassword from the request
      const { confirmPassword, ...adminData } = data.admin;
      
      const requestData = {
        organization: data.organization,
        admin: adminData,
      };

      await createOrganizationWithAdmin(requestData).unwrap();
      
      setSnackbarMessage('Organization and admin user created successfully');
      setSnackbarSeverity('success');
      setSnackbarOpen(true);
      
      // Navigate after success
      setTimeout(() => {
        navigate('/admin/organizations');
      }, 2000);
    } catch (error) {
      console.error('Failed to create organization and admin:', error);
      setSnackbarMessage('Failed to create organization and admin user');
      setSnackbarSeverity('error');
      setSnackbarOpen(true);
    }
  };

  const handleSnackbarClose = () => {
    setSnackbarOpen(false);
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Create Organization and Admin User</h3>
      
      <Paper elevation={3} className="formContainer">
        <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
          <Tabs value={activeTab} onChange={handleTabChange} aria-label="organization creation tabs">
            <Tab label="Organization Information" />
            <Tab label="Admin User Information" />
          </Tabs>
        </Box>
        
        <FormProvider {...methods}>
          <form onSubmit={handleSubmit(onSubmit)}>
            {/* Organization Information Tab */}
            <TabPanel value={activeTab} index={0}>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                <Controller
                  name="organization.name"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      label="Organization Name"
                      fullWidth
                      error={!!errors.organization?.name}
                      helperText={errors.organization?.name?.message}
                    />
                  )}
                />
                
                <Controller
                  name="organization.code"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      label="Organization Code"
                      fullWidth
                      error={!!errors.organization?.code}
                      helperText={errors.organization?.code?.message}
                    />
                  )}
                />
                
                <Controller
                  name="organization.description"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      label="Description"
                      fullWidth
                      multiline
                      rows={3}
                    />
                  )}
                />
                
                <Controller
                  name="organization.address"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      label="Address"
                      fullWidth
                      multiline
                      rows={2}
                    />
                  )}
                />
                
                <Controller
                  name="organization.contactEmail"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      label="Contact Email"
                      fullWidth
                      error={!!errors.organization?.contactEmail}
                      helperText={errors.organization?.contactEmail?.message}
                    />
                  )}
                />
                
                <Controller
                  name="organization.contactPhone"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      label="Contact Phone"
                      fullWidth
                    />
                  )}
                />
                
                <Controller
                  name="organization.status"
                  control={control}
                  render={({ field }) => (
                    <FormControl fullWidth>
                      <InputLabel>Status</InputLabel>
                      <Select {...field} label="Status">
                        <MenuItem value="active">Active</MenuItem>
                        <MenuItem value="inactive">Inactive</MenuItem>
                      </Select>
                    </FormControl>
                  )}
                />
                
                <Box sx={{ display: 'flex', justifyContent: 'flex-end', mt: 2 }}>
                  <Button
                    variant="contained"
                    color="primary"
                    onClick={() => setActiveTab(1)}
                    className="button button__solid--primary"
                  >
                    Next
                  </Button>
                </Box>
              </Box>
            </TabPanel>
            
            {/* Admin User Information Tab */}
            <TabPanel value={activeTab} index={1}>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                <Box sx={{ display: 'flex', gap: 2 }}>
                  <Controller
                    name="admin.firstName"
                    control={control}
                    render={({ field }) => (
                      <TextField
                        {...field}
                        label="First Name"
                        fullWidth
                        error={!!errors.admin?.firstName}
                        helperText={errors.admin?.firstName?.message}
                      />
                    )}
                  />
                  
                  <Controller
                    name="admin.lastName"
                    control={control}
                    render={({ field }) => (
                      <TextField
                        {...field}
                        label="Last Name"
                        fullWidth
                        error={!!errors.admin?.lastName}
                        helperText={errors.admin?.lastName?.message}
                      />
                    )}
                  />
                </Box>
                
                <Controller
                  name="admin.email"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      label="Email"
                      fullWidth
                      error={!!errors.admin?.email}
                      helperText={errors.admin?.email?.message}
                    />
                  )}
                />
                
                <Controller
                  name="admin.password"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      type={showPassword ? 'text' : 'password'}
                      label="Password"
                      fullWidth
                      error={!!errors.admin?.password}
                      helperText={errors.admin?.password?.message}
                      InputProps={{
                        endAdornment: (
                          <InputAdornment position="end">
                            <IconButton
                              aria-label="toggle password visibility"
                              onClick={togglePasswordVisibility}
                              edge="end"
                            >
                              {showPassword ? <VisibilityOff /> : <Visibility />}
                            </IconButton>
                          </InputAdornment>
                        ),
                      }}
                    />
                  )}
                />
                
                <Controller
                  name="admin.confirmPassword"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      type={showConfirmPassword ? 'text' : 'password'}
                      label="Confirm Password"
                      fullWidth
                      error={!!errors.admin?.confirmPassword}
                      helperText={errors.admin?.confirmPassword?.message}
                      InputProps={{
                        endAdornment: (
                          <InputAdornment position="end">
                            <IconButton
                              aria-label="toggle confirm password visibility"
                              onClick={toggleConfirmPasswordVisibility}
                              edge="end"
                            >
                              {showConfirmPassword ? <VisibilityOff /> : <Visibility />}
                            </IconButton>
                          </InputAdornment>
                        ),
                      }}
                    />
                  )}
                />
                
                <Controller
                  name="admin.mobileNumber"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      label="Mobile Number"
                      fullWidth
                    />
                  )}
                />
                
                <Controller
                  name="admin.roleId"
                  control={control}
                  render={({ field }) => (
                    <FormControl fullWidth error={!!errors.admin?.roleId}>
                      <InputLabel>Role</InputLabel>
                      <Select
                        {...field}
                        label="Role"
                        disabled={rolesLoading}
                      >
                        {roles?.map((role) => (
                          <MenuItem key={role.id} value={role.id}>
                            {role.name}
                          </MenuItem>
                        ))}
                      </Select>
                      {errors.admin?.roleId && (
                        <FormHelperText>{errors.admin?.roleId?.message}</FormHelperText>
                      )}
                    </FormControl>
                  )}
                />
                
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 2 }}>
                  <Button
                    variant="outlined"
                    color="secondary"
                    onClick={() => setActiveTab(0)}
                    className="button button__bordered--secondary"
                  >
                    Back
                  </Button>
                  
                  <Button
                    type="submit"
                    variant="contained"
                    color="primary"
                    disabled={isLoading}
                    className="button button__solid--primary"
                  >
                    {isLoading ? <CircularProgress size={24} /> : 'Create Organization & Admin'}
                  </Button>
                </Box>
              </Box>
            </TabPanel>
          </form>
        </FormProvider>
      </Paper>
      
      <Snackbar
        open={snackbarOpen}
        autoHideDuration={6000}
        onClose={handleSnackbarClose}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert onClose={handleSnackbarClose} severity={snackbarSeverity}>
          {snackbarMessage}
        </Alert>
      </Snackbar>
    </div>
  );
};

export default OrganizationCreation;
```

## User Flow

1. User navigates to the organization creation page
2. User fills out the organization information tab
3. User clicks "Next" to proceed to the admin user information tab
4. User fills out the admin user information, including selecting a role from the dropdown
5. User submits the form
6. System creates the organization and admin user in Auth0 and the local database
   - Organization name is slugified for Auth0 compatibility
   - Role is assigned only in the local database
7. User is redirected to the organizations list page with a success message
8. Admin user can now log in directly with the provided credentials

## Validation and Error Handling

- Implement form validation for all required fields
- For UI use exsiting ui style implemented other create forms (Company create , location create)
- Show appropriate error messages for validation failures
- Handle API errors and display them to the user
- Implement password strength requirements
- Ensure passwords match before submission

## Dependencies & Assumptions

- Auth0 Management API is properly configured on the backend
- Roles API endpoint is available and returns the expected data structure
- Material-UI components are used for the UI
- React Hook Form is used for form management
- Yup is used for validation