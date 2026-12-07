import React, { useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  CircularProgress,
  Container,
  Divider,
  Grid,
  IconButton,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  Pagination,
  Paper,
  Tooltip,
  Typography,
} from '@mui/material';
import {
  Error as ErrorIcon,
  Info as InfoIcon,
  MarkEmailRead as MarkReadIcon,
  CheckCircle as SuccessIcon,
  Assignment as TaskIcon,
  Warning as WarningIcon,
} from '@mui/icons-material';
import { formatDistanceToNow } from 'date-fns';
import { useNavigate } from 'react-router-dom';
import {
  Notification,
  useGetNotificationCountQuery,
  useGetNotificationsQuery,
  useMarkAllNotificationsAsReadMutation,
  useMarkNotificationAsReadMutation,
} from '../store/api/notificationApi';
import NotificationTypeFilter from '../components/notifications/NotificationCenter/NotificationTypeFilter';
import { downloadFromSignedUrl } from '@/services/documentService';

// Shared styles for notification summary cards
const summaryCardContentSx = {
  height: '100%',
  display: 'flex',
  flexDirection: 'column',
  minHeight: 120
} as const;

const summaryCardHeaderSx = {
  display: 'flex',
  alignItems: 'center',
  mb: 1,
  minHeight: 32
} as const;

const NotificationsPage: React.FC = () => {
  const navigate = useNavigate();
  const [page, setPage] = useState(1);
  const [selectedType, setSelectedType] = useState<string | null>(null);
  const limit = 10;

  // Fetch notification count with type breakdown
  const { data: notificationCount } = useGetNotificationCountQuery({});

  // Fetch notifications with pagination
  const { data: notifications, isLoading, error } = useGetNotificationsQuery({
    page,
    limit,
    unread_only: false,
  });

  // Fetch filtered notifications if a type is selected
  const { data: filteredNotifications, isLoading: isFilteredLoading, error: filteredError } = useGetNotificationsQuery(
    {
      page,
      limit,
      unread_only: false,
      notification_type: selectedType || undefined,
    },
    { skip: !selectedType }
  );

  const [markAsRead] = useMarkNotificationAsReadMutation();
  const [markAllAsRead] = useMarkAllNotificationsAsReadMutation();

  const handlePageChange = (event: React.ChangeEvent<unknown>, value: number) => {
    setPage(value);
  };

  const handleMarkAllAsRead = async () => {
    try {
      await markAllAsRead().unwrap();
    } catch (error) {
      console.error('Failed to mark all notifications as read:', error);
    }
  };

  const handleNotificationClick = async (notification: Notification) => {
    try {
      // Mark as read if unread
      if (!notification.read) {
        await markAsRead(notification.id).unwrap();
      }

      // If this is a report download notification, download the file
      if (notification.notification_type === 'report_download' || notification.notification_type === 'document_download') {
        let downloadUrl;
        if(notification.notification_type === 'report_download'){
          downloadUrl = (notification as any)?.metadata?.report?.download_url;
        }
        if(notification.notification_type === 'document_download'){
          downloadUrl = (notification as any)?.metadata?.document?.download_url;
        } 
        if (downloadUrl) {
          await downloadFromSignedUrl(downloadUrl);
        }

        return;
      }

      // Navigate to related entity if available
      if (notification.related_entity_type && notification.related_entity_id) {
        navigateToEntity(notification.related_entity_type, notification.related_entity_id);
      }
    } catch (error) {
      console.error('Failed to mark notification as read:', error);
    }
  };

  const navigateToEntity = (entityType: string, entityId: string) => {
    switch (entityType) {
      case 'approval_task':
        navigate(`/approval-tasks/${entityId}`);
        break;
      case 'workflow_transaction':
        navigate(`/workflow-transactions/${entityId}`);
        break;
      case 'workflow_template':
        navigate(`/workflow-templates/${entityId}`);
        break;
      default:
        // If no specific route, just stay on current page
        break;
    }
  };

  const getNotificationIcon = (type: string) => {
    switch (type) {
      case 'error':
        return <ErrorIcon color="error" />;
      case 'warning':
        return <WarningIcon color="warning" />;
      case 'success':
        return <SuccessIcon color="success" />;
      case 'task_assignment':
      case 'task_reminder':
      case 'task_escalation':
        return <TaskIcon color="primary" />;
      default:
        return <InfoIcon color="info" />;
    }
  };

  // Determine which notifications to display
  const displayNotifications = selectedType && filteredNotifications ? filteredNotifications : notifications;
  const isLoadingData = selectedType ? isFilteredLoading : isLoading;
  const hasError = selectedType ? filteredError : error;

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Paper sx={{ p: 3, mb: 4 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
          <Typography variant="h4" component="h1">
            Notifications
          </Typography>
          <Tooltip title="Mark all as read">
            <IconButton onClick={handleMarkAllAsRead} color="primary">
              <MarkReadIcon />
            </IconButton>
          </Tooltip>
        </Box>

        {/* Notification type filter */}
        {notificationCount?.type_breakdown && (
          <NotificationTypeFilter
            selectedType={selectedType}
            typeBreakdown={notificationCount.type_breakdown}
            onChange={setSelectedType}
          />
        )}

        {/* Notification summary cards */}
        {notificationCount?.type_breakdown && Object.keys(notificationCount.type_breakdown).length > 0 && (
          <Grid container spacing={2} sx={{ mb: 3 }}>
            <Grid item xs={12} md={4}>
              <Card sx={{ height: '100%' }}>
                <CardContent sx={summaryCardContentSx}>
                  <Box sx={summaryCardHeaderSx}>
                    <InfoIcon color="info" />
                    <Typography variant="h6" sx={{ ml: 1 }}>
                      Total Unread
                    </Typography>
                  </Box>
                  <Typography variant="h3" color="primary" sx={{ mt: 'auto' }}>
                    {notificationCount.count}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            {Object.entries(notificationCount.type_breakdown)
              .slice(0, 2) // Show only the first 2 types in cards
              .map(([type, count]) => (
                <Grid item xs={12} md={4} key={type}>
                  <Card sx={{ height: '100%' }}>
                    <CardContent sx={summaryCardContentSx}>
                      <Box sx={summaryCardHeaderSx}>
                        {getNotificationIcon(type)}
                        <Typography variant="h6" sx={{ ml: 1 }}>
                          {type.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')}
                        </Typography>
                      </Box>
                      <Typography variant="h3" color="primary" sx={{ mt: 'auto' }}>
                        {count}
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>
              ))}
          </Grid>
        )}

        {/* Notifications list */}
        <Paper variant="outlined">
          {isLoadingData ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
              <CircularProgress />
            </Box>
          ) : hasError ? (
            <Box sx={{ p: 4, textAlign: 'center' }}>
              <Typography color="error">Error loading notifications</Typography>
            </Box>
          ) : displayNotifications && displayNotifications.results.length > 0 ? (
            <>
              <List sx={{ width: '100%' }}>
                {displayNotifications.results.map((notification, index) => [
                  <ListItem
                    key={notification.id}
                    alignItems="flex-start"
                    onClick={() => handleNotificationClick(notification)}
                    sx={{
                      backgroundColor: notification.read ? 'transparent' : 'rgba(0, 0, 0, 0.04)',
                      '&:hover': {
                        backgroundColor: 'rgba(0, 0, 0, 0.08)',
                      },
                      cursor: 'pointer',
                      py: 2,
                    }}
                  >
                    <ListItemAvatar>{getNotificationIcon(notification.notification_type)}</ListItemAvatar>
                    <ListItemText
                      primary={
                        <Typography variant="subtitle1" fontWeight={notification.read ? 'normal' : 'bold'}>
                          {notification.title}
                        </Typography>
                      }
                      secondary={
                        <>
                          <Typography component="span" variant="body2" color="text.primary" sx={{ display: 'block' }}>
                            {notification.message}
                          </Typography>
                          <Typography component="span" variant="caption" color="text.secondary">
                            {formatDistanceToNow(new Date(notification.created_at), { addSuffix: true })}
                          </Typography>
                        </>
                      }
                    />
                  </ListItem>,
                  ...(index < displayNotifications.results.length - 1 ? [<Divider key={`divider-${notification.id}`} component="li" />] : [])
                ])}
              </List>

              {/* Pagination */}
              {displayNotifications.count > limit && (
                <Box sx={{ display: 'flex', justifyContent: 'center', p: 2 }}>
                  <Pagination
                    count={Math.ceil(displayNotifications.count / limit)}
                    page={page}
                    onChange={handlePageChange}
                    color="primary"
                  />
                </Box>
              )}
            </>
          ) : (
            <Box sx={{ p: 4, textAlign: 'center' }}>
              <Typography color="textSecondary">No notifications found</Typography>
            </Box>
          )}
        </Paper>
      </Paper>
    </Container>
  );
};

export default NotificationsPage;