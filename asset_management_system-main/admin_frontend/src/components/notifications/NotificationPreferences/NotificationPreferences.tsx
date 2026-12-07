import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  CardHeader,
  Checkbox,
  CircularProgress,
  Divider,
  FormControl,
  FormControlLabel,
  FormGroup,
  FormLabel,
  Grid,
  Paper,
  Radio,
  RadioGroup,
  Snackbar,
  Typography
} from '@mui/material';
import React, { useState, useEffect } from 'react';
import {
  NotificationPreference,
  useGetNotificationPreferencesQuery,
  useGetNotificationPreferenceByTypeQuery,
  useTestNotificationMutation,
  useUpdateNotificationPreferencesMutation,
} from '../../../store/api/notificationApi';

const notificationTypes = [
  {
    id: 'task_assignment',
    name: 'Task Assignment',
    description: 'Notifications when you are assigned a new approval task',
  },
  {
    id: 'task_reminder',
    name: 'Task Reminder',
    description: 'Reminders for tasks approaching their due date',
  },
  {
    id: 'task_escalation',
    name: 'Task Escalation',
    description: 'Notifications when a task is escalated due to inactivity',
  },
  {
    id: 'workflow_status',
    name: 'Workflow Status',
    description: 'Updates on workflow status changes',
  },
  {
    id: 'system_notification',
    name: 'System Notification',
    description: 'Important system notifications and announcements',
  },
  {
    id: 'activity_assignment',
    name: 'Activity Assignment',
    description: 'Notifications when a new activity is assigned to your user group',
  },
  {
    id: 'activity_due',
    name: 'Activity Due Date',
    description: 'Reminders for activities approaching their due date',
  },
];

const NotificationPreferences: React.FC = () => {
  const [selectedType, setSelectedType] = useState<string>('task_assignment');
  const [localPreferences, setLocalPreferences] = useState<Record<string, NotificationPreference>>({});
  const [snackbar, setSnackbar] = useState<{ open: boolean; message: string; severity: 'success' | 'error' }>({
    open: false,
    message: '',
    severity: 'success',
  });

  const { data: preferences, isLoading } = useGetNotificationPreferencesQuery();
  const { data: currentTypePreference, refetch: refetchCurrentType } =
    useGetNotificationPreferenceByTypeQuery(selectedType);
  const [updatePreferences, { isLoading: isUpdating }] = useUpdateNotificationPreferencesMutation();
  const [testNotification, { isLoading: isTesting }] = useTestNotificationMutation();

  // Initialize local preferences when data is loaded
  useEffect(() => {
    if (preferences) {
      const prefsMap: Record<string, NotificationPreference> = {};
      preferences.forEach(pref => {
        prefsMap[pref.notification_type] = pref;
      });
      
      // Add default preferences for any missing types
      notificationTypes.forEach(type => {
        if (!prefsMap[type.id]) {
          prefsMap[type.id] = {
            id: '',
            user: '',
            notification_type: type.id,
            channels: {
              email: true,
              in_app: true,
              sms: false,
              push: false,
            },
            frequency: 'immediate',
          };
        }
      });
      
      setLocalPreferences(prefsMap);
    }
  }, [preferences]);

  // Update current type preference when it changes
  useEffect(() => {
    if (currentTypePreference && selectedType) {
      setLocalPreferences(prev => ({
        ...prev,
        [selectedType]: currentTypePreference
      }));
    }
  }, [currentTypePreference, selectedType]);

  const handleTypeChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setSelectedType(event.target.value);
    refetchCurrentType();
  };

  const handleChannelChange = (channel: keyof NotificationPreference['channels']) => {
    setLocalPreferences(prev => {
      const updated = { ...prev };
      if (updated[selectedType]) {
        updated[selectedType] = {
          ...updated[selectedType],
          channels: {
            ...updated[selectedType].channels,
            [channel]: !updated[selectedType].channels[channel],
          },
        };
      }
      return updated;
    });
  };

  const handleFrequencyChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setLocalPreferences(prev => {
      const updated = { ...prev };
      if (updated[selectedType]) {
        updated[selectedType] = {
          ...updated[selectedType],
          frequency: event.target.value as 'immediate' | 'daily' | 'weekly',
        };
      }
      return updated;
    });
  };

  const handleSave = async () => {
    try {
      // Save the current preference
      if (localPreferences[selectedType]) {
        await updatePreferences(localPreferences[selectedType]).unwrap();
        
        setSnackbar({
          open: true,
          message: 'Notification preferences saved successfully',
          severity: 'success',
        });
      }
    } catch (error) {
      console.error('Failed to save preferences:', error);
      setSnackbar({
        open: true,
        message: 'Failed to save notification preferences',
        severity: 'error',
      });
    }
  };

  const handleTestNotification = async () => {
    try {
      await testNotification({
        notification_type: selectedType,
        channel: 'in_app',
      }).unwrap();
      
      setSnackbar({
        open: true,
        message: 'Test notification sent successfully',
        severity: 'success',
      });
    } catch (error) {
      console.error('Failed to send test notification:', error);
      setSnackbar({
        open: true,
        message: 'Failed to send test notification',
        severity: 'error',
      });
    }
  };

  const handleCloseSnackbar = () => {
    setSnackbar(prev => ({ ...prev, open: false }));
  };

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  const currentPreference = localPreferences[selectedType];

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>
        Notification Preferences
      </Typography>
      
      <Box sx={{ flexGrow: 1 }}>
        <Grid container spacing={3}>
          <Grid item xs={12} md={4}>
            <Paper sx={{ p: 2 }}>
              <Typography variant="h6" gutterBottom>
                Notification Types
              </Typography>
              <Divider sx={{ mb: 2 }} />
              
              <FormControl component="fieldset">
                <RadioGroup
                  aria-label="notification-type"
                  name="notification-type"
                  value={selectedType}
                  onChange={handleTypeChange}
                >
                  {notificationTypes.map(type => (
                    <FormControlLabel
                      key={type.id}
                      value={type.id}
                      control={<Radio />}
                      label={type.name}
                    />
                  ))}
                </RadioGroup>
              </FormControl>
            </Paper>
          </Grid>
          
          <Grid item xs={12} md={8}>
            {currentPreference && (
              <Card>
                <CardHeader
                  title={notificationTypes.find(t => t.id === selectedType)?.name || 'Notification Settings'}
                  subheader={notificationTypes.find(t => t.id === selectedType)?.description}
                />
                <Divider />
                <CardContent>
                  <Box sx={{ mb: 3 }}>
                    <FormLabel component="legend">Notification Channels</FormLabel>
                    <FormGroup>
                      <FormControlLabel
                        control={
                          <Checkbox
                            checked={currentPreference.channels.in_app}
                            onChange={() => handleChannelChange('in_app')}
                          />
                        }
                        label="In-app notifications"
                      />
                      <FormControlLabel
                        control={
                          <Checkbox
                            checked={currentPreference.channels.email}
                            onChange={() => handleChannelChange('email')}
                          />
                        }
                        label="Email notifications"
                      />
                      <FormControlLabel
                        control={
                          <Checkbox
                            checked={currentPreference.channels.sms || false}
                            onChange={() => handleChannelChange('sms')}
                          />
                        }
                        label="SMS notifications (if available)"
                      />
                      <FormControlLabel
                        control={
                          <Checkbox
                            checked={currentPreference.channels.push || false}
                            onChange={() => handleChannelChange('push')}
                          />
                        }
                        label="Push notifications (if available)"
                      />
                    </FormGroup>
                  </Box>
                  
                  <Box sx={{ mb: 3 }}>
                    <FormLabel component="legend">Notification Frequency</FormLabel>
                    <RadioGroup
                      aria-label="frequency"
                      name="frequency"
                      value={currentPreference.frequency}
                      onChange={handleFrequencyChange}
                    >
                      <FormControlLabel
                        value="immediate"
                        control={<Radio />}
                        label="Immediate - Send notifications as events occur"
                      />
                      <FormControlLabel
                        value="daily"
                        control={<Radio />}
                        label="Daily Digest - Send a daily summary of notifications"
                      />
                      <FormControlLabel
                        value="weekly"
                        control={<Radio />}
                        label="Weekly Digest - Send a weekly summary of notifications"
                      />
                    </RadioGroup>
                  </Box>
                  
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 3 }}>
                    <Button
                      variant="outlined"
                      onClick={handleTestNotification}
                      disabled={isTesting}
                    >
                      {isTesting ? <CircularProgress size={24} /> : 'Send Test Notification'}
                    </Button>
                    <Button
                      variant="contained"
                      color="primary"
                      onClick={handleSave}
                      disabled={isUpdating}
                    >
                      {isUpdating ? <CircularProgress size={24} /> : 'Save Preferences'}
                    </Button>
                  </Box>
                </CardContent>
              </Card>
            )}
          </Grid>
        </Grid>
      </Box>
      
      <Snackbar
        open={snackbar.open}
        autoHideDuration={6000}
        onClose={handleCloseSnackbar}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert onClose={handleCloseSnackbar} severity={snackbar.severity}>
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
};

export default NotificationPreferences;