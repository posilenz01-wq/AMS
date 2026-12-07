import {
  Box,
  Button,
  CircularProgress,
  Container,
  FormControl,
  FormControlLabel,
  FormHelperText,
  Paper,
  Switch,
  TextField,
  Typography,
} from '@mui/material';
import React, { useEffect, useState, useMemo } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { UserGroup } from '../../../types/asset.types';
import { useGetAppAccessUsersDropdownQuery } from '../../../store/api/userApi';
import { useDebounce } from '../../../hooks/useDebounce';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

// Type for dropdown user response
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import userGroupService from '../../../services/userGroupService';

interface UserGroupFormProps {
  isEdit?: boolean;
}

const UserGroupForm: React.FC<UserGroupFormProps> = ({ isEdit = false }) => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  // Auto pagination navigation
  const { toListing, backToListing } = useCompletePaginationNavigation(navigate, '/user-groups');
  
  const [loading, setLoading] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [userIds, setUserIds] = useState<string[]>([]);
  
  const [formData, setFormData] = useState<Partial<UserGroup & {
    user_ids: string[],
    is_external: boolean
  }>>({
    name: '',
    description: '',
    users: [],
    user_ids: [],
    is_external: false
  });
    
  useEffect(() => {
    
    if (isEdit && id) {
      loadUserGroup(id);
    }
  }, [isEdit, id]);
  
  const loadUserGroup = async (userGroupId: string) => {
    try {
      setLoading(true);
      setError(null);
      
      const data = await userGroupService.getUserGroupById(userGroupId);
      console.log('User group data:', data);
      
      // Extract IDs from user objects
      const userIds = Array.isArray(data.users_detail)
        ? data.users_detail.map((user: any) => typeof user === 'object' && user.id ? user.id : user)
        : [];

      setUserIds(userIds);   // ✅ IMPORTANT
      console.log('userIds: ', userIds)
      
      setFormData({
        ...data,
        users: userIds,
        user_ids: userIds,
      });
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load user group details');
      console.error('Error loading user group:', err);
    }
  };

  const [userState, setUserState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });

  const debouncedUserSearch = useDebounce(userState.search, 300);

  const {
    data: usersData,
    isLoading: isUsersLoading,
    isFetching: isUsersFetching
  } = useGetAppAccessUsersDropdownQuery({
    page: userState.page,
    dropdown: true,
    limit: 25,
    search: debouncedUserSearch || undefined,
    is_active: true,
  });

  const userOptions = useMemo(() => {
    return userState.data.map((user: any) => ({
      label: user.name || 'Unknown User',
      value: user.id,
    }));
  }, [userState.data]);

  useEffect(() => {
    if (!usersData?.results) return;

    setUserState((prev) => {
      const mergedUsers =
        prev.page === 1
          ? [...prev.data, ...usersData.results]
          : [...prev.data, ...usersData.results];

      const uniqueUsers = mergedUsers.filter(
        (user, index, self) =>
          index === self.findIndex((u) => u.id === user.id)
      );

      return {
        ...prev,
        data: uniqueUsers,
        hasMore: !!usersData.next,
      };
    });
  }, [usersData]);
  
  const handleUserSearch = (value: string) => {
    setUserState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleUserScrollEnd = () => {
    if (userState.hasMore && !isUsersLoading && !isUsersFetching) {
      setUserState(prev => ({
        ...prev,
        page: prev.page + 1
      }));
    }
  };
  
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = e.target;
    setFormData({
      ...formData,
      [name]: type === 'checkbox' ? checked : value
    });
    if (errors[name]) {
      setErrors((prev) => {
        const newErrors = { ...prev };
        delete newErrors[name];
        return newErrors;
      });
    }
  };


  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};
    if (!formData.name) {
      newErrors.name = 'User group name is required';
    }
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate form
    if (!validateForm()) {
      return;
    }
    
    try {
      setSubmitting(true);
      setError(null);
      setErrors({});

      // Prepare data for API
      const apiData = {
        name: formData.name,
        description: formData.description,
        is_external: formData.is_external,
        user_ids: formData.user_ids,
      };

      if (isEdit && id) {
        await userGroupService.updateUserGroup(id, apiData);
      } else {
        await userGroupService.createUserGroup(apiData);
      }

      setSubmitting(false);
      toListing(); // Navigate back and clear saved state
    } catch (err: unknown) {
      setSubmitting(false);
      console.error('Error saving user group:', err);
      const { fieldErrors, message } = parseApiError(err);
      if (Object.keys(fieldErrors).length > 0) {
        // Surface server-side (API) validation errors under their field, same
        // as client-side ones.
        setErrors((prev) => ({ ...prev, ...fieldErrors }));
      } else {
        setError(message || 'Failed to save user group');
      }
    }
  };
  
  const handleCancel = () => {
    backToListing(); // Preserves saved state for potential future navigation
  };
  
  if (loading) {
    return (
      <Container maxWidth="md">
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
          <CircularProgress />
        </Box>
      </Container>
    );
  }
  
  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>
        {isEdit ? 'Edit User Group' : 'Create User Group'}
      </h3>
      <div className='appGridContainer'>
        <div className='gridWrapper'>
          {error && (
            <Paper sx={{ p: 3, mb: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
              <Typography>{error}</Typography>
            </Paper>
          )}
          <div className='formWrapper'>
            <div className='formContainer'>
              <form onSubmit={handleSubmit}>
                <h3 className='formTitle'>
                  Basic Information
                </h3>
                <div className='fieldWrapper' style={{ flexDirection: 'column' }}>
                  <div className='formField' style={{ flex: '1 1 100%', width: '100%' }}>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      User Group Name*
                    </Typography>
                    <TextField
                      fullWidth
                      required
                      placeholder="User Group Name"
                      name="name"
                      value={formData.name || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      margin="normal"
                      error={!!errors.name}
                      helperText={errors.name}
                    />
                  </div>
                  <div className='formField' style={{ flex: '1 1 100%', width: '100%' }}>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Description
                    </Typography>
                    <TextField
                      fullWidth
                      placeholder="Description"
                      name="description"
                      value={formData.description || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      margin="normal"
                      multiline
                      rows={3}
                      error={!!errors.description}
                      helperText={errors.description}
                    />
                  </div>
                  <div className='formField' style={{ flex: '1 1 100%', width: '100%' }}>
                    <FormControl fullWidth margin="normal" error={!!errors.user_ids}>
                      <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                        User
                      </Typography>
                      <AutoCompleteSelect
                        fullwidth
                        options={userOptions}
                        loading={isUsersLoading || isUsersFetching}
                        placeholder="Select User"
                        multiple
                        searchable
                        searchValue={userState.search}
                        onSearchChange={handleUserSearch}
                        value={formData.user_ids || []}
                        onChange={(value) =>
                          setFormData(prev => ({
                            ...prev,
                            user_ids: value as string[]
                          }))
                        }
                        onScrollEnd={handleUserScrollEnd}
                      />
                      {errors.user_ids && (
                        <FormHelperText>{errors.user_ids}</FormHelperText>
                      )}
                    </FormControl>
                  </div>
                  
                  <div className='formField' style={{ flex: '1 1 100%', width: '100%' }}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={formData.is_external === true}
                          onChange={handleInputChange}
                          name="is_external"
                          color="primary"
                        />
                      }
                      label="External"
                    />
                  </div>
                </div>
                
                <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end', gap: 2 }}>
                  <Button
                    variant="outlined"
                    color="secondary"
                    onClick={handleCancel}
                    disabled={submitting}
                    className='button button__bordered--primary'
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    variant="contained"
                    color="primary"
                    disabled={submitting}
                    startIcon={submitting ? <CircularProgress size={20} /> : null}
                    className='button button__solid--primary'
                  >
                    {submitting ? 'Saving...' : isEdit ? 'Update User Group' : 'Create User Group'}
                  </Button>
                </Box>
              </form>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default UserGroupForm;