import React, { useState, useEffect } from 'react';
import { useForm, Controller } from 'react-hook-form';
import { yupResolver } from '@hookform/resolvers/yup';
import * as yup from 'yup';
import {
  Box,
  Button,
  CircularProgress,
  FormControl,
  FormHelperText,
  InputLabel,
  MenuItem,
  Select,
  TextField,
  Typography,
  Snackbar,
  Alert,
} from '@mui/material';
import useAuth0Redirect from '../../hooks/useAuth0Redirect';
import { useAuth0 } from '@auth0/auth0-react';
import { getUsersRoles, isSuperAdmin } from '../../utils/getUsersRoles';
import { useCreateUserMutation, UserCreateInput } from '../../store/api/userApi';
import { parseApiError } from '../../utils/apiFieldErrors';

// Validation schema using Yup
const validationSchema = yup.object().shape({
  firstName: yup.string().required('First Name is required'),
  lastName: yup.string().required('Last Name is required'),
  email: yup.string().email('Invalid email format').required('Email is required'),
  password: yup.string()
    .min(8, 'Password must be at least 8 characters')
    .required('Password is required'),
  employeeId: yup.string()
    .matches(/^\d+$/, 'Employee ID must be numeric')
    .required('Employee ID is required'),
  role: yup.string().required('Role is required'),
  contactNumber: yup.string()
    .matches(/^[0-9+\-\s]+$/, 'Invalid phone number')
    .required('Contact Number is required'),
  reportingManager: yup.string().required('Reporting Manager is required'),
  department: yup.string().required('Department is required'),
  userLocations: yup.string().required('User Locations is required'),
  language: yup.string().required('Language is required'),
});

type UserFormInputs = yup.InferType<typeof validationSchema>;

// Initial form values
const initialValues = {
  firstName: '',
  lastName: '',
  email: '',
  password: '',
  employeeId: '',
  role: 'user', // Default role
  contactNumber: '',
  reportingManager: '',
  department: '',
  userLocations: '',
  language: 'en', // Default language
};

// Available roles
const roles = [
  { id: 'user', name: 'User' },
  { id: 'admin', name: 'Admin' },
  { id: 'superadmin', name: 'Super Admin' },
];

// Available languages
const languages = [
  { id: 'en', name: 'English' },
  { id: 'es', name: 'Spanish' },
  { id: 'fr', name: 'French' },
  { id: 'de', name: 'German' },
  { id: 'hi', name: 'Hindi' },
];

const CreateUserForm: React.FC = () => {
  // Use useAuth0Redirect instead of useAuth0WithRedux
  useAuth0Redirect();
  const { user } = useAuth0();
  const [isSuperAdminUser, setIsSuperAdminUser] = useState(false);
  const [snackbar, setSnackbar] = useState<{
    open: boolean;
    message: string;
    severity: 'success' | 'error';
  }>({
    open: false,
    message: '',
    severity: 'success',
  });

  // Use RTK Query mutation hook
  const [createUser, { isLoading }] = useCreateUserMutation();

  // Check if user is superadmin
  useEffect(() => {
    const checkUserRole = async () => {
      if (user) {
        try {
          const userRoles = await getUsersRoles(user);
          setIsSuperAdminUser(isSuperAdmin(userRoles));
        } catch (error) {
          console.error('Error fetching user roles:', error);
        }
      }
    };

    checkUserRole();
  }, [user]);

  const {
    control,
    handleSubmit,
    reset,
    setError,
    formState: { errors }
  } = useForm<UserFormInputs>({
    resolver: yupResolver(validationSchema),
    defaultValues: initialValues
  });

  // Backend (snake_case) field name -> react-hook-form field name
  const apiToFormField: Partial<Record<string, keyof UserFormInputs>> = {
    first_name: 'firstName',
    last_name: 'lastName',
    email: 'email',
    password: 'password',
    employee_id: 'employeeId',
    role: 'role',
    contact_number: 'contactNumber',
    reporting_manager: 'reportingManager',
    department: 'department',
    user_locations: 'userLocations',
    language: 'language',
  };

  const onSubmit = async (values: UserFormInputs) => {
    try {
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
      
      // Use the mutation hook instead of direct API call
      await createUser(userData).unwrap();
      
      // Show success message
      setSnackbar({
        open: true,
        message: 'User created successfully',
        severity: 'success',
      });
      
      // Reset form
      reset();
      
    } catch (err) {
      console.error('Error creating user:', err);

      const { fieldErrors, message } = parseApiError(err);
      let mappedAny = false;
      Object.entries(fieldErrors).forEach(([apiField, msg]) => {
        const formField = apiToFormField[apiField];
        if (formField) {
          setError(formField, { type: 'server', message: msg });
          mappedAny = true;
        }
      });

      if (!mappedAny) {
        setSnackbar({
          open: true,
          message: message || 'Failed to create user',
          severity: 'error',
        });
      }
    }
  };

  return (
    <Box className="formWrapper">
      <Typography variant="h5" component="h2" className="formTitle" sx={{ mb: 3 }}>
        {isSuperAdminUser ? 'Create New Owner' : 'Create New User'}
      </Typography>
      
      <form onSubmit={handleSubmit(onSubmit)}>
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
          {/* First Name */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="firstName"
              control={control}
              render={({ field }) => (
                <TextField
                  {...field}
                  fullWidth
                  label="First Name"
                  error={!!errors.firstName}
                  helperText={errors.firstName?.message}
                  variant="outlined"
                  sx={{ mb: 2 }}
                />
              )}
            />
          </Box>
          
          {/* Last Name */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="lastName"
              control={control}
              render={({ field }) => (
                <TextField
                  {...field}
                  fullWidth
                  label="Last Name"
                  error={!!errors.lastName}
                  helperText={errors.lastName?.message}
                  variant="outlined"
                  sx={{ mb: 2 }}
                />
              )}
            />
          </Box>
          
          {/* Email */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="email"
              control={control}
              render={({ field }) => (
                <TextField
                  {...field}
                  fullWidth
                  label="Email Address"
                  error={!!errors.email}
                  helperText={errors.email?.message}
                  variant="outlined"
                  sx={{ mb: 2 }}
                />
              )}
            />
          </Box>
          
          {/* Password */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="password"
              control={control}
              render={({ field }) => (
                <TextField
                  {...field}
                  fullWidth
                  label="Password"
                  type="password"
                  error={!!errors.password}
                  helperText={errors.password?.message}
                  variant="outlined"
                  sx={{ mb: 2 }}
                />
              )}
            />
          </Box>
          
          {/* Employee ID */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="employeeId"
              control={control}
              render={({ field }) => (
                <TextField
                  {...field}
                  fullWidth
                  label="Employee ID"
                  error={!!errors.employeeId}
                  helperText={errors.employeeId?.message}
                  variant="outlined"
                  sx={{ mb: 2 }}
                />
              )}
            />
          </Box>
          
          {/* Role */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="role"
              control={control}
              render={({ field }) => (
                <FormControl
                  fullWidth
                  error={!!errors.role}
                  sx={{ mb: 2 }}
                >
                  <InputLabel id="role-label">Role</InputLabel>
                  <Select
                    {...field}
                    labelId="role-label"
                    label="Role"
                  >
                    {roles.map((role) => (
                      <MenuItem key={role.id} value={role.id}>
                        {role.name}
                      </MenuItem>
                    ))}
                  </Select>
                  {errors.role && (
                    <FormHelperText>{errors.role.message}</FormHelperText>
                  )}
                </FormControl>
              )}
            />
          </Box>
          
          {/* Contact Number */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="contactNumber"
              control={control}
              render={({ field }) => (
                <TextField
                  {...field}
                  fullWidth
                  label="Contact Number"
                  error={!!errors.contactNumber}
                  helperText={errors.contactNumber?.message}
                  variant="outlined"
                  sx={{ mb: 2 }}
                />
              )}
            />
          </Box>
          
          {/* Reporting Manager */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="reportingManager"
              control={control}
              render={({ field }) => (
                <TextField
                  {...field}
                  fullWidth
                  label="Reporting Manager"
                  error={!!errors.reportingManager}
                  helperText={errors.reportingManager?.message}
                  variant="outlined"
                  sx={{ mb: 2 }}
                />
              )}
            />
          </Box>
          
          {/* Department */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="department"
              control={control}
              render={({ field }) => (
                <TextField
                  {...field}
                  fullWidth
                  label="Department"
                  error={!!errors.department}
                  helperText={errors.department?.message}
                  variant="outlined"
                  sx={{ mb: 2 }}
                />
              )}
            />
          </Box>
          
          {/* User Locations */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="userLocations"
              control={control}
              render={({ field }) => (
                <TextField
                  {...field}
                  fullWidth
                  label="User Locations"
                  error={!!errors.userLocations}
                  helperText={errors.userLocations?.message}
                  variant="outlined"
                  sx={{ mb: 2 }}
                />
              )}
            />
          </Box>
          
          {/* Language */}
          <Box sx={{ flex: '1 1 calc(50% - 8px)', minWidth: '240px' }}>
            <Controller
              name="language"
              control={control}
              render={({ field }) => (
                <FormControl
                  fullWidth
                  error={!!errors.language}
                  sx={{ mb: 2 }}
                >
                  <InputLabel id="language-label">Language</InputLabel>
                  <Select
                    {...field}
                    labelId="language-label"
                    label="Language"
                  >
                    {languages.map((language) => (
                      <MenuItem key={language.id} value={language.id}>
                        {language.name}
                      </MenuItem>
                    ))}
                  </Select>
                  {errors.language && (
                    <FormHelperText>{errors.language.message}</FormHelperText>
                  )}
                </FormControl>
              )}
            />
          </Box>
          
          {/* Submit Button */}
          <Box sx={{ width: '100%', display: 'flex', justifyContent: 'flex-end', gap: 2, mt: 2 }}>
            <Button
              variant="outlined"
              color="secondary"
              onClick={() => reset()}
              disabled={isLoading}
            >
              Reset
            </Button>
            <Button
              type="submit"
              variant="contained"
              color="primary"
              disabled={isLoading}
              className="button button__solid--primary"
            >
              {isLoading ? <CircularProgress size={24} /> : 'Create User'}
            </Button>
          </Box>
        </Box>
      </form>
      
      {/* Snackbar for notifications */}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={6000}
        onClose={() => setSnackbar(prev => ({ ...prev, open: false }))}
      >
        <Alert
          onClose={() => setSnackbar(prev => ({ ...prev, open: false }))}
          severity={snackbar.severity}
        >
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
};

export default CreateUserForm;