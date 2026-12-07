import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  Stack,
  Typography,
  FormControl,
  RadioGroup,
  Button,
  CircularProgress,
  Alert,
  Divider,
  Switch,
  useTheme,
} from '@mui/material';
import { alpha } from '@mui/material/styles';
import {
  Assignment as AssignmentIcon,
  SwapHoriz as StatusIcon,
  CheckCircle as CompletionIcon,
  Replay as ReverifyIcon,
  Email as EmailIcon,
  NotificationsActive as InAppIcon,
  PhoneAndroid as PushIcon,
  Sms as SmsIcon,
  Bolt as BoltIcon,
  Today as TodayIcon,
  DateRange as WeekIcon,
  NotificationsNone as BellIcon,
  Save as SaveIcon,
  Check as CheckIcon,
} from '@mui/icons-material';
import { NotificationPreferencesData } from '../../../types/audit.types';
import auditService from '../../../services/auditService';

interface NotificationPreferencesProps {
  onSave: (preferences: NotificationPreferencesData) => void;
  onCancel: () => void;
}

type NotificationTypeKey = 'audit_assignment' | 'audit_status_change' | 'audit_completion' | 'audit_reverification';
type ChannelKey = 'email_notifications' | 'in_app_notifications' | 'push_notifications' | 'sms_notifications';

const notificationTypes: {
  key: NotificationTypeKey;
  name: string;
  description: string;
  icon: React.ElementType;
  color: string;
}[] = [
  {
    key: 'audit_assignment',
    name: 'Audit Assignment',
    description: 'Receive notifications when you are assigned to an audit',
    icon: AssignmentIcon,
    color: '#0B907B',
  },
  {
    key: 'audit_status_change',
    name: 'Audit Status Change',
    description: 'Receive notifications when the status of an audit changes',
    icon: StatusIcon,
    color: '#0288d1',
  },
  {
    key: 'audit_completion',
    name: 'Audit Completion',
    description: 'Receive notifications when an audit is completed',
    icon: CompletionIcon,
    color: '#1b9e43',
  },
  {
    key: 'audit_reverification',
    name: 'Audit Re-verification',
    description: 'Receive notifications when an audit needs re-verification',
    icon: ReverifyIcon,
    color: '#f7b217',
  },
];

const channelConfig: {
  key: ChannelKey;
  name: string;
  description: string;
  icon: React.ElementType;
  color: string;
}[] = [
  {
    key: 'in_app_notifications',
    name: 'In-App',
    description: 'Notifications within the application',
    icon: InAppIcon,
    color: '#0B907B',
  },
  {
    key: 'email_notifications',
    name: 'Email',
    description: 'Email to your registered address',
    icon: EmailIcon,
    color: '#0288d1',
  },
  {
    key: 'push_notifications',
    name: 'Push',
    description: 'Push notifications to your device',
    icon: PushIcon,
    color: '#1b9e43',
  },
  {
    key: 'sms_notifications',
    name: 'SMS',
    description: 'Text messages to your phone',
    icon: SmsIcon,
    color: '#f7b217',
  },
];

const frequencyOptions: {
  value: 'immediate' | 'daily' | 'weekly';
  label: string;
  description: string;
  icon: React.ElementType;
}[] = [
  {
    value: 'immediate',
    label: 'Immediate',
    description: 'Receive as events occur',
    icon: BoltIcon,
  },
  {
    value: 'daily',
    label: 'Daily Digest',
    description: 'A summary once a day',
    icon: TodayIcon,
  },
  {
    value: 'weekly',
    label: 'Weekly Digest',
    description: 'A summary once a week',
    icon: WeekIcon,
  },
];

const NotificationPreferences: React.FC<NotificationPreferencesProps> = ({ onSave, onCancel }) => {
  const theme = useTheme();
  const [preferences, setPreferences] = useState<NotificationPreferencesData>({
    audit_assignment: true,
    audit_status_change: true,
    audit_completion: true,
    audit_reverification: true,
    email_notifications: true,
    in_app_notifications: true,
    push_notifications: false,
    sms_notifications: false,
    notification_frequency: 'immediate',
  });

  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);

  useEffect(() => {
    fetchPreferences();
  }, []);

  const fetchPreferences = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await auditService.getNotificationPreferences();
      setPreferences({
        audit_assignment: response.audit_assignment,
        audit_status_change: response.audit_status_change,
        audit_completion: response.audit_completion,
        audit_reverification: response.audit_reverification,
        email_notifications: response.email_notifications,
        in_app_notifications: response.in_app_notifications,
        push_notifications: response.push_notifications,
        sms_notifications: response.sms_notifications,
        notification_frequency: response.notification_frequency,
      });
    } catch (err) {
      console.error('Error fetching notification preferences:', err);
      setError('Failed to fetch notification preferences. Using default settings.');
      // Continue with default preferences
    } finally {
      setLoading(false);
    }
  };

  const handleSwitchChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const { name, checked } = event.target;
    setPreferences(prev => ({
      ...prev,
      [name]: checked,
    }));
  };

  const handleToggle = (name: NotificationTypeKey | ChannelKey) => {
    setPreferences(prev => ({
      ...prev,
      [name]: !prev[name],
    }));
  };

  const handleFrequencyChange = (value: 'immediate' | 'daily' | 'weekly') => {
    setPreferences(prev => ({
      ...prev,
      notification_frequency: value,
    }));
  };

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    
    setSubmitting(true);
    setError(null);
    
    try {
      onSave(preferences);
    } catch (err) {
      console.error('Error saving notification preferences:', err);
      setError('Failed to save notification preferences. Please try again.');
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 320, p: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  const enabledTypeCount = notificationTypes.filter(t => preferences[t.key]).length;
  const enabledChannelCount = channelConfig.filter(c => preferences[c.key]).length;

  return (
    <Box component="form" onSubmit={handleSubmit} noValidate>
      <Card
        sx={{
          boxShadow: 'none',
          border: `1px solid ${theme.palette.divider}`,
          overflow: 'hidden',
        }}
      >
        {/* Hero header */}
        <Box
          sx={{
            p: { xs: 2.5, md: 3 },
            borderBottom: `1px solid ${theme.palette.divider}`,
            background: `linear-gradient(135deg, ${alpha(theme.palette.primary.main, 0.08)} 0%, ${alpha(
              theme.palette.primary.main,
              0.02
            )} 100%)`,
          }}
        >
          <Stack
            direction={{ xs: 'column', sm: 'row' }}
            alignItems={{ xs: 'flex-start', sm: 'center' }}
            spacing={2}
          >
            <Box
              sx={{
                width: 48,
                height: 48,
                borderRadius: 2,
                bgcolor: theme.palette.primary.main,
                color: 'white',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                boxShadow: `0 6px 16px ${alpha(theme.palette.primary.main, 0.3)}`,
                flexShrink: 0,
              }}
            >
              <BellIcon />
            </Box>
            <Box sx={{ flex: 1 }}>
              <Typography variant="h6" sx={{ fontWeight: 700, lineHeight: 1.2, mb: 0.25 }}>
                Notification Preferences
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Choose which audit events to track and how you'd like to be notified
              </Typography>
            </Box>
            <Box
              sx={{
                display: { xs: 'none', sm: 'flex' },
                flexDirection: 'column',
                alignItems: 'flex-end',
                gap: 0.25,
              }}
            >
              <Typography
                variant="caption"
                sx={{
                  fontWeight: 700,
                  color: enabledTypeCount > 0 ? 'success.main' : 'text.disabled',
                }}
              >
                {enabledTypeCount}/{notificationTypes.length} events
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {enabledChannelCount} channel{enabledChannelCount === 1 ? '' : 's'} active
              </Typography>
            </Box>
          </Stack>
        </Box>

        {error && (
          <Box sx={{ px: { xs: 2.5, md: 3 }, pt: 2 }}>
            <Alert severity="error">{error}</Alert>
          </Box>
        )}

        {/* Notification Types */}
        <Box sx={{ p: { xs: 2.5, md: 3 } }}>
          <Box sx={{ mb: 2 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
              Audit Events
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Select which audit-related events should trigger a notification
            </Typography>
          </Box>

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' },
              gap: 1.5,
            }}
          >
            {notificationTypes.map(type => {
              const IconComponent = type.icon;
              const isEnabled = Boolean(preferences[type.key]);
              return (
                <Box
                  key={type.key}
                  onClick={() => handleToggle(type.key)}
                  sx={{
                    p: 2,
                    borderRadius: 2,
                    border: '1.5px solid',
                    borderColor: isEnabled ? type.color : theme.palette.divider,
                    backgroundColor: isEnabled ? alpha(type.color, 0.05) : 'background.paper',
                    cursor: 'pointer',
                    transition: 'all 0.2s ease',
                    '&:hover': {
                      borderColor: type.color,
                      backgroundColor: alpha(type.color, 0.05),
                    },
                  }}
                >
                  <Stack direction="row" alignItems="center" spacing={1.5}>
                    <Box
                      sx={{
                        width: 40,
                        height: 40,
                        borderRadius: 1.5,
                        bgcolor: isEnabled ? type.color : alpha(type.color, 0.12),
                        color: isEnabled ? 'white' : type.color,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        flexShrink: 0,
                        transition: 'all 0.2s ease',
                      }}
                    >
                      <IconComponent fontSize="small" />
                    </Box>
                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {type.name}
                      </Typography>
                      <Typography
                        variant="caption"
                        color="text.secondary"
                        sx={{ display: 'block', mt: 0.25, lineHeight: 1.35 }}
                      >
                        {type.description}
                      </Typography>
                    </Box>
                    <Switch
                      checked={isEnabled}
                      onChange={handleSwitchChange}
                      onClick={e => e.stopPropagation()}
                      name={type.key}
                      size="small"
                      color="primary"
                    />
                  </Stack>
                </Box>
              );
            })}
          </Box>
        </Box>

        <Divider />

        {/* Channels */}
        <Box sx={{ p: { xs: 2.5, md: 3 } }}>
          <Box sx={{ mb: 2 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
              Delivery Channels
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Choose how you'd like to receive these notifications
            </Typography>
          </Box>

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' },
              gap: 1.5,
            }}
          >
            {channelConfig.map(channel => {
              const IconComponent = channel.icon;
              const isEnabled = Boolean(preferences[channel.key]);
              return (
                <Box
                  key={channel.key}
                  onClick={() => handleToggle(channel.key)}
                  sx={{
                    p: 2,
                    borderRadius: 2,
                    border: '1.5px solid',
                    borderColor: isEnabled ? channel.color : theme.palette.divider,
                    backgroundColor: isEnabled ? alpha(channel.color, 0.05) : 'background.paper',
                    cursor: 'pointer',
                    transition: 'all 0.2s ease',
                    '&:hover': {
                      borderColor: channel.color,
                      backgroundColor: alpha(channel.color, 0.05),
                    },
                  }}
                >
                  <Stack direction="row" alignItems="center" spacing={1.5}>
                    <Box
                      sx={{
                        width: 38,
                        height: 38,
                        borderRadius: 1.5,
                        bgcolor: isEnabled ? channel.color : alpha(channel.color, 0.12),
                        color: isEnabled ? 'white' : channel.color,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        flexShrink: 0,
                        transition: 'all 0.2s ease',
                      }}
                    >
                      <IconComponent fontSize="small" />
                    </Box>
                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {channel.name}
                      </Typography>
                      <Typography
                        variant="caption"
                        color="text.secondary"
                        sx={{ display: 'block', mt: 0.25, lineHeight: 1.35 }}
                      >
                        {channel.description}
                      </Typography>
                    </Box>
                    <Switch
                      checked={isEnabled}
                      onChange={handleSwitchChange}
                      onClick={e => e.stopPropagation()}
                      name={channel.key}
                      size="small"
                      color="primary"
                    />
                  </Stack>
                </Box>
              );
            })}
          </Box>
        </Box>

        <Divider />

        {/* Frequency */}
        <Box sx={{ p: { xs: 2.5, md: 3 } }}>
          <Box sx={{ mb: 2 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
              Delivery Frequency
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Control how often these notifications are delivered
            </Typography>
          </Box>

          <FormControl component="fieldset" sx={{ width: '100%' }}>
            <RadioGroup
              name="notification_frequency"
              value={preferences.notification_frequency}
              sx={{ display: 'block' }}
            >
              <Box
                sx={{
                  display: 'grid',
                  gridTemplateColumns: { xs: '1fr', sm: 'repeat(3, 1fr)' },
                  gap: 1.5,
                }}
              >
                {frequencyOptions.map(option => {
                  const FreqIcon = option.icon;
                  const isSelected = preferences.notification_frequency === option.value;
                  return (
                    <Box
                      key={option.value}
                      onClick={() => handleFrequencyChange(option.value)}
                      sx={{
                        p: 2.5,
                        borderRadius: 2,
                        border: '1.5px solid',
                        borderColor: isSelected ? theme.palette.primary.main : theme.palette.divider,
                        backgroundColor: isSelected
                          ? alpha(theme.palette.primary.main, 0.06)
                          : 'background.paper',
                        cursor: 'pointer',
                        transition: 'all 0.2s ease',
                        textAlign: 'center',
                        position: 'relative',
                        '&:hover': {
                          borderColor: theme.palette.primary.main,
                          backgroundColor: alpha(theme.palette.primary.main, 0.04),
                        },
                      }}
                    >
                      {isSelected && (
                        <Box
                          sx={{
                            position: 'absolute',
                            top: 8,
                            right: 8,
                            width: 18,
                            height: 18,
                            borderRadius: '50%',
                            bgcolor: theme.palette.primary.main,
                            color: 'white',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                          }}
                        >
                          <CheckIcon sx={{ fontSize: 14 }} />
                        </Box>
                      )}
                      <Box
                        sx={{
                          width: 44,
                          height: 44,
                          mx: 'auto',
                          mb: 1,
                          borderRadius: '50%',
                          bgcolor: isSelected
                            ? theme.palette.primary.main
                            : alpha(theme.palette.primary.main, 0.1),
                          color: isSelected ? 'white' : theme.palette.primary.main,
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                        }}
                      >
                        <FreqIcon fontSize="small" />
                      </Box>
                      <Typography variant="body2" sx={{ fontWeight: 600, mb: 0.25 }}>
                        {option.label}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {option.description}
                      </Typography>
                    </Box>
                  );
                })}
              </Box>
            </RadioGroup>
          </FormControl>
        </Box>

        <Divider />

        {/* Footer actions */}
        <Box
          sx={{
            p: { xs: 2.5, md: 3 },
            backgroundColor: alpha(theme.palette.primary.main, 0.02),
          }}
        >
          <Stack
            direction={{ xs: 'column-reverse', sm: 'row' }}
            spacing={1.5}
            justifyContent="flex-end"
          >
            <Button variant="outlined" onClick={onCancel} disabled={submitting} sx={{ minWidth: 120 }}>
              Cancel
            </Button>
            <Button
              type="submit"
              variant="contained"
              color="primary"
              disabled={submitting}
              startIcon={!submitting ? <SaveIcon /> : undefined}
              sx={{ minWidth: 160 }}
            >
              {submitting ? <CircularProgress size={22} sx={{ color: 'white' }} /> : 'Save Preferences'}
            </Button>
          </Stack>
        </Box>
      </Card>
    </Box>
  );
};

export default NotificationPreferences;