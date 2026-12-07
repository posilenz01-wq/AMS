import React, { useState } from 'react';
import {
  Box,
  Button,
  TextField,
  Typography,
  Avatar,
  Chip,
  CircularProgress,
  Card,
  CardContent,
} from '@mui/material';
import styles from './Profile.module.scss';
import {
  useGetCurrentUserQuery,
  useUpdateCurrentUserMutation,
} from '../../store/api/userApi';
import toast from '../../utils/toast';

const ProfilePage: React.FC = () => {
  const [isEditing, setIsEditing] = useState(false);

  // -- ADDED: state for bio editing

  // Update formData to match API response
  const [formData, setFormData] = useState({
    first_name: '',
    last_name: '',
    username: '',
    email: '',
    phone_number: '',
  });

  const {
    data: userData,
    isLoading,
    error,
    refetch,
  } = useGetCurrentUserQuery();
  const [updateCurrentUser, { isLoading: isSaving }] = useUpdateCurrentUserMutation();


  const handleEditToggle = async () => {
    if (isEditing) {
      // Save: PATCH current user
      try {
        await updateCurrentUser({
          first_name: formData.first_name,
          last_name: formData.last_name,
          phone_number: formData.phone_number,
        }).unwrap();
        toast.success('Profile updated successfully!');
        setIsEditing(false);
        refetch();
      } catch (err: any) {
        toast.error('Failed to update profile');
      }
    } else {
      // Start editing: set form fields with current user data
      if (userData) {
        setFormData({
          first_name: userData.first_name,
          last_name: userData.last_name || '',
          username: userData.username || '',
          email: userData.email || '',
          phone_number: userData.phone_number || '',
        });
      }
      setIsEditing(true);
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    // Handle top-level fields
    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };


  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    toast.error('Failed to load profile data');
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">Profile</h3>
        <div>Failed to load profile data</div>
      </div>
    );
  }

  if (!userData) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">Profile</h3>
        <div>No user data available</div>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">My Profile</h3>
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadRight">
            <ul className="iconsList">
              <li>
                <Button
                  variant="outlined"
                  onClick={() => refetch()}
                  className="button button__outlined--secondary"
                >
                  Refresh
                </Button>
              </li>
              <li>
                <Button
                  variant="contained"
                  color="primary"
                  onClick={handleEditToggle}
                  className="button button__solid--primary"
                  disabled={isSaving}
                >
                  {isSaving
                    ? 'Saving...'
                    : isEditing
                      ? 'Save Changes'
                      : 'Edit Profile'}
                </Button>
              </li>
            </ul>
          </div>
        </div>

        <div className="gridWrapper">
          <div className={styles.userDetWrapper}>
            <Card variant="outlined" sx={{ padding: '24px' }}>
              <CardContent>
              <Box display="flex" alignItems="center" sx={{ mb: 3 }}>
                <Avatar
                  sx={{ width: 80, height: 80, mr: 3 }}
                  alt={`${userData.first_name} ${userData.last_name}`}
                >
                  {`${userData.first_name.charAt(0)}${userData.last_name?.charAt(0) || ''}`}
                </Avatar>
                <Box>
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                    <Box>
                      <Typography variant="body2" color="text.secondary">
                        First Name
                      </Typography>
                      {isEditing ? (
                        <TextField
                          name="first_name"
                          value={formData.first_name}
                          onChange={handleInputChange}
                          variant="outlined"
                          size="small"
                          fullWidth
                        />
                      ) : (
                        <Typography variant="body1">
                          {userData.first_name}
                        </Typography>
                      )}
                    </Box>
                    <Box>
                      <Typography variant="body2" color="text.secondary">
                        Last Name
                      </Typography>
                      {isEditing ? (
                        <TextField
                          name="last_name"
                          value={formData.last_name}
                          onChange={handleInputChange}
                          variant="outlined"
                          size="small"
                          fullWidth
                        />
                      ) : (
                        <Typography variant="body1">
                          {userData.last_name}
                        </Typography>
                      )}
                    </Box>
                  </Box>
                </Box>
              </Box>


              {/* BASIC INFO SECTION */}
              <section className={`border_bottom ${styles.userBasic}`}>
                <Typography variant="h6" gutterBottom>
                  Account Information
                </Typography>
                <Box
                  display="flex"
                  flexWrap="wrap"
                  gap={2}
                  sx={{ mt: 2, mb: 2 }}
                >
                  <Box flex={1} minWidth={200}>
                    <label className="label">Account Status</label>
                    <h5 className="body1">
                      <Chip
                        label={userData.is_active ? 'Active' : 'Inactive'}
                        color={userData.is_active ? 'success' : 'error'}
                        size="small"
                      />
                    </h5>
                  </Box>
                  <Box flex={1} minWidth={200}>
                    <label className="label">Email Address</label>
                    <h5 className="body1">{userData.email || '--'}</h5>
                  </Box>
                  <Box flex={1} minWidth={200}>
                    <label className="label">Contact Number</label>
                    {isEditing ? (
                      <TextField
                        name="phone_number"
                        value={formData.phone_number}
                        onChange={handleInputChange}
                        variant="outlined"
                        fullWidth
                        size="small"
                        sx={{ mt: 0.5 }}
                      />
                    ) : (
                      <h5 className="body1">{userData.phone_number || '--'}</h5>
                    )}
                  </Box>
                </Box>
              </section>

              {/* USER ROLE INFORMATION */}
              <section className={`border_bottom ${styles.userBasic}`}>
                <Typography variant="h6" gutterBottom>
                  User Permissions
                </Typography>
                <Box
                  display="flex"
                  flexWrap="wrap"
                  gap={2}
                  sx={{ mt: 2, mb: 2 }}
                >
                  <Box flex={1} minWidth={200}>
                    <label className="label">Administrator Access</label>
                    <h5 className="body1">
                      <Chip
                        label={userData.is_superuser ? 'Yes' : 'No'}
                        color={userData.is_superuser ? 'primary' : 'default'}
                        size="small"
                      />
                    </h5>
                  </Box>
                  <Box flex={1} minWidth={200}>
                    <label className="label">Staff Access</label>
                    <h5 className="body1">
                      <Chip
                        label={userData.is_staff ? 'Yes' : 'No'}
                        color={userData.is_staff ? 'primary' : 'default'}
                        size="small"
                      />
                    </h5>
                  </Box>
                </Box>
              </section>


              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProfilePage;
