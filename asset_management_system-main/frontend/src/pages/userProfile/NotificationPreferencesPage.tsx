import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  IconButton,
  Alert,
  CircularProgress
} from '@mui/material';
import NotificationPreferences from '../../components/audit/NotificationPreferences';
import { NotificationPreferencesData } from '../../types/audit.types';
import auditService from '../../services/auditService';
import Images from '@/assets/Images';

const NotificationPreferencesPage: React.FC = () => {
  const navigate = useNavigate();
  
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);

  const handleSave = async (preferences: NotificationPreferencesData) => {
    setLoading(true);
    setError(null);
    setSuccess(false);
    
    try {
      await auditService.updateNotificationPreferences(preferences);
      setSuccess(true);
      
      // Navigate back to profile after a short delay
      setTimeout(() => {
        navigate('/profile');
      }, 2000);
    } catch (err) {
      console.error('Error saving notification preferences:', err);
      setError('Failed to save notification preferences. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleCancel = () => {
    navigate('/profile');
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <IconButton
          onClick={handleCancel}
          className="back"
          aria-label="Go back"
          size="small"
        >
          <img src={Images.BACK} alt="Back" width="22" />
        </IconButton>
        Notification Preferences
      </h3>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {success && (
        <Alert severity="success" sx={{ mb: 3 }}>
          Notification preferences saved successfully! Redirecting...
        </Alert>
      )}

      {loading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
          <CircularProgress />
        </Box>
      ) : (
        <NotificationPreferences
          onSave={handleSave}
          onCancel={handleCancel}
        />
      )}
    </div>
  );
};

export default NotificationPreferencesPage;