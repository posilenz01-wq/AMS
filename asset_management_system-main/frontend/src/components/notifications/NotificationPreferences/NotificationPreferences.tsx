import React, { useState } from 'react';
import {
  Box,
  Card,
  Checkbox,
  Chip,
  CircularProgress,
  Divider,
  MenuItem,
  Select,
  SelectChangeEvent,
  Stack,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  Tooltip,
  Typography,
  useTheme,
} from '@mui/material';
import { alpha } from '@mui/material/styles';
import {
  Email as EmailIcon,
  NotificationsActive as InAppIcon,
  PhoneAndroid as PushIcon,
  Sms as SmsIcon,
  NotificationsNone as BellIcon,
} from '@mui/icons-material';
import { useToast } from '../../common/Toast/ToastProvider';
import {
  AggregateState,
  ChannelFlags,
  NotificationFrequency,
  NotificationType,
  useGetGlobalStatusQuery,
  useGetNotificationPreferencesQuery,
  useSetGlobalChannelsMutation,
  useUpdateNotificationPreferenceMutation,
  useUpdatePreferenceChannelsMutation,
} from '../../../store/api/notificationApi';
import { DEFAULT_PAGE_SIZE } from '@/config/constants';

// ---------------------------------------------------------------------------
// Static config
// ---------------------------------------------------------------------------

type ChannelKey = keyof ChannelFlags;

const channelConfig: {
  key: ChannelKey;
  name: string;
  description: string;
  icon: React.ElementType;
  color: string;
}[] = [
  { key: 'in_app', name: 'In-App', description: 'In the application bell/feed', icon: InAppIcon, color: '#0B907B' },
  { key: 'email', name: 'Email', description: 'To your registered address', icon: EmailIcon, color: '#0288d1' },
  { key: 'sms', name: 'SMS', description: 'Text message to your phone', icon: SmsIcon, color: '#f7b217' },
  { key: 'push', name: 'Push', description: 'Push to your device', icon: PushIcon, color: '#1b9e43' },
];

const notificationTypeLabels: Record<NotificationType, string> = {
  task_assignment: 'Task Assignment',
  task_assignment_sso: 'Task Assignment (SSO)',
  task_reminder: 'Task Reminder',
  task_escalation: 'Task Escalation',
  task_completion: 'Task Completion',
  workflow_approval: 'Workflow Approved',
  workflow_rejection: 'Workflow Rejected',
  workflow_completion: 'Workflow Completed',
  workflow_cancellation: 'Workflow Cancelled',
  comment_added: 'Comment Added',
  sla_breach: 'SLA Breach',
  delegation: 'Delegation',
  schedule_activity_generated: 'Schedule Activity Generated',
  schedule_activity_due: 'Schedule Activity Due',
  schedule_activity_overdue: 'Schedule Activity Overdue',
  one_off_activity_created: 'One-off Activity Created',
  document_download: 'Document Download',
  report_download: 'Report Download',
  report_generation_failed: 'Report Generation Failed',
  custom: 'Custom',
};

const frequencyOptions: { value: NotificationFrequency; label: string }[] = [
  { value: 'immediate', label: 'Immediate' },
  { value: 'hourly', label: 'Hourly' },
  { value: 'daily', label: 'Daily' },
  { value: 'weekly', label: 'Weekly' },
];

const typeLabel = (type: NotificationType): string =>
  notificationTypeLabels[type] ?? type.replace(/_/g, ' ');

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

const NotificationPreferences: React.FC = () => {
  const theme = useTheme();
  const { showToast } = useToast();

  // Pagination (MUI uses 0-based pages; the API is 1-based).
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);

  const { data: preferencesPage, isLoading: prefsLoading } = useGetNotificationPreferencesQuery({
    page: page + 1,
    limit: rowsPerPage,
  });
  const { data: globalStatus, isLoading: statusLoading } = useGetGlobalStatusQuery();

  const [setGlobalChannels, { isLoading: settingGlobal }] = useSetGlobalChannelsMutation();
  const [updatePreferenceChannels] = useUpdatePreferenceChannelsMutation();
  const [updatePreference] = useUpdateNotificationPreferenceMutation();

  // -- Global channel toggle (applies a channel across ALL types) -----------
  const handleGlobalChannel = async (channel: ChannelKey, value: boolean) => {
    try {
      await setGlobalChannels({ [channel]: value }).unwrap();
      showToast(
        `${channelConfig.find((c) => c.key === channel)?.name} ${value ? 'enabled' : 'disabled'} for all notifications`,
        'success'
      );
    } catch (error) {
      console.error('Failed to update global channel:', error);
      showToast('Failed to update channel. Please try again.', 'error');
    }
  };

  // -- Per-type single channel toggle --------------------------------------
  const handleRowChannel = async (id: string, channel: ChannelKey, value: boolean) => {
    try {
      await updatePreferenceChannels({ id, channels: { [channel]: value } }).unwrap();
    } catch (error) {
      console.error('Failed to update channel:', error);
      showToast('Failed to update channel. Please try again.', 'error');
    }
  };

  // -- Per-type enabled toggle ---------------------------------------------
  const handleRowEnabled = async (id: string, enabled: boolean) => {
    // enable/disable specific notification update
    try {
      await updatePreference({ id, enabled }).unwrap();
    } catch (error) {
      console.error('Failed to update preference:', error);
      showToast('Failed to update notification. Please try again.', 'error');
    }
  };

  // -- Per-type frequency --------------------------------------------------
  const handleRowFrequency = async (id: string, frequency: NotificationFrequency) => {
    // frequency update
    try {
      await updatePreference({ id, frequency }).unwrap();
    } catch (error) {
      console.error('Failed to update frequency:', error);
      showToast('Failed to update frequency. Please try again.', 'error');
    }
  };

  if (prefsLoading || statusLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 320, p: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  const totalCount = preferencesPage?.count ?? 0;
  const sortedPreferences = preferencesPage?.results
    ? [...preferencesPage.results].sort((a, b) =>
        typeLabel(a.notification_type).localeCompare(typeLabel(b.notification_type))
      )
    : [];

  return (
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
        <Stack direction={{ xs: 'column', sm: 'row' }} alignItems={{ xs: 'flex-start', sm: 'center' }} spacing={2}>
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
              Turn delivery channels on or off globally, then fine-tune each notification type below
            </Typography>
          </Box>
          {globalStatus && (
            <Typography
              variant="caption"
              sx={{ display: { xs: 'none', sm: 'block' }, fontWeight: 700, color: 'text.secondary' }}
            >
              {globalStatus.enabled_count}/{globalStatus.total} types enabled
            </Typography>
          )}
        </Stack>
      </Box>

      {/* Global channel toggles ------------------------------------------- */}
      <Box sx={{ p: { xs: 2.5, md: 3 } }}>
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            Delivery Channels (all notifications)
          </Typography>
          <Typography variant="caption" color="text.secondary">
            Enable or disable a channel across every notification type at once
          </Typography>
        </Box>

        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', md: 'repeat(4, 1fr)' },
            gap: 1.5,
          }}
        >
          {channelConfig.map((channel) => {
            const IconComponent = channel.icon;
            const state: AggregateState = globalStatus?.channels[channel.key] ?? 'disabled';
            const isOn = state === 'enabled';
            const isPartial = state === 'partial';
            // A partial channel toggles ON; otherwise we flip the current value.
            const nextValue = !isOn;

            return (
              <Box
                key={channel.key}
                sx={{
                  p: 2,
                  borderRadius: 2,
                  border: '1.5px solid',
                  borderColor: isOn ? channel.color : theme.palette.divider,
                  backgroundColor: isOn ? alpha(channel.color, 0.05) : 'background.paper',
                  transition: 'all 0.2s ease',
                }}
              >
                <Stack direction="row" alignItems="center" spacing={1.5}>
                  <Box
                    sx={{
                      width: 38,
                      height: 38,
                      borderRadius: 1.5,
                      bgcolor: isOn ? channel.color : alpha(channel.color, 0.12),
                      color: isOn ? 'white' : channel.color,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      flexShrink: 0,
                    }}
                  >
                    <IconComponent fontSize="small" />
                  </Box>
                  <Box sx={{ flex: 1, minWidth: 0 }}>
                    <Stack direction="row" alignItems="center" spacing={0.75}>
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {channel.name}
                      </Typography>
                      {isPartial && (
                        <Tooltip title="On for some notification types, off for others">
                          <Chip label="Mixed" size="small" color="warning" variant="outlined" sx={{ height: 18 }} />
                        </Tooltip>
                      )}
                    </Stack>
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', lineHeight: 1.3 }}>
                      {channel.description}
                    </Typography>
                  </Box>
                  <Switch
                    checked={isOn}
                    onChange={() => handleGlobalChannel(channel.key, nextValue)}
                    disabled={settingGlobal}
                    size="small"
                    color="primary"
                    inputProps={{ 'aria-label': `${channel.name} for all notifications` }}
                  />
                </Stack>
              </Box>
            );
          })}
        </Box>
      </Box>

      <Divider />

      {/* Per-type preferences --------------------------------------------- */}
      <Box sx={{ p: { xs: 2.5, md: 3 } }}>
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            Notification Types
          </Typography>
          <Typography variant="caption" color="text.secondary">
            Control channels, frequency and on/off state for each type individually
          </Typography>
        </Box>

        <TableContainer sx={{ border: `1px solid ${theme.palette.divider}`, borderRadius: 2 }}>
          <Table size="small" sx={{ minWidth: 720 }}>
            <TableHead>
              <TableRow sx={{ backgroundColor: alpha(theme.palette.primary.main, 0.04) }}>
                <TableCell sx={{ fontWeight: 700 }}>Notification</TableCell>
                {channelConfig.map((c) => (
                  <TableCell key={c.key} align="center" sx={{ fontWeight: 700 }}>
                    {c.name}
                  </TableCell>
                ))}
                <TableCell sx={{ fontWeight: 700 }}>Frequency</TableCell>
                <TableCell align="center" sx={{ fontWeight: 700 }}>
                  Enabled
                </TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {sortedPreferences.map((pref) => (
                <TableRow key={pref.id} hover sx={{ opacity: pref.enabled ? 1 : 0.6 }}>
                  <TableCell sx={{ fontWeight: 500 }}>{typeLabel(pref.notification_type)}</TableCell>
                  {channelConfig.map((c) => (
                    <TableCell key={c.key} align="center" padding="checkbox">
                      <Checkbox
                        size="small"
                        checked={Boolean(pref.channels[c.key])}
                        onChange={(e) => handleRowChannel(pref.id, c.key, e.target.checked)}
                        inputProps={{ 'aria-label': `${c.name} for ${typeLabel(pref.notification_type)}` }}
                      />
                    </TableCell>
                  ))}
                  <TableCell>
                    <Select
                      size="small"
                      value={pref.frequency}
                      onChange={(e: SelectChangeEvent) =>
                        handleRowFrequency(pref.id, e.target.value as NotificationFrequency)
                      }
                      sx={{ minWidth: 120 }}
                    >
                      {frequencyOptions.map((f) => (
                        <MenuItem key={f.value} value={f.value}>
                          {f.label}
                        </MenuItem>
                      ))}
                    </Select>
                  </TableCell>
                  <TableCell align="center" padding="checkbox">
                    <Switch
                      size="small"
                      color="primary"
                      checked={pref.enabled}
                      onChange={(e) => handleRowEnabled(pref.id, e.target.checked)}
                      inputProps={{ 'aria-label': `Enable ${typeLabel(pref.notification_type)}` }}
                    />
                  </TableCell>
                </TableRow>
              ))}
              {sortedPreferences.length === 0 && (
                <TableRow>
                  <TableCell colSpan={channelConfig.length + 3} align="center" sx={{ py: 4 }}>
                    <Typography variant="body2" color="text.secondary">
                      No notification preferences found.
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>

        <TablePagination
          component="div"
          count={totalCount}
          page={page}
          onPageChange={(_, newPage) => setPage(newPage)}
          rowsPerPage={rowsPerPage}
          onRowsPerPageChange={(e) => {
            setRowsPerPage(parseInt(e.target.value, 10));
            setPage(0);
          }}
          rowsPerPageOptions={[10, 20, 50]}
        />
      </Box>
    </Card>
  );
};

export default NotificationPreferences;
