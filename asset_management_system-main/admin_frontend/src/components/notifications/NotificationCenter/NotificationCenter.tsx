import {
  Error as ErrorIcon,
  Info as InfoIcon,
  MarkEmailRead as MarkReadIcon,
  Notifications as NotificationsIcon,
  Settings as SettingsIcon,
  CheckCircle as SuccessIcon,
  Assignment as TaskIcon,
  Warning as WarningIcon,
} from '@mui/icons-material';
import {
  Badge,
  Box,
  CircularProgress,
  Divider,
  IconButton,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  Menu,
  MenuItem,
  Tooltip,
  Typography,
} from '@mui/material';
import { formatDistanceToNow } from 'date-fns';
import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Notification,
  useGetNotificationCountQuery,
  useGetNotificationsQuery,
  useMarkAllNotificationsAsReadMutation,
  useMarkNotificationAsReadMutation,
} from '../../../store/api/notificationApi';

const NotificationCenter: React.FC = () => {
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const open = Boolean(anchorEl);
  const navigate = useNavigate();

  const { data: notificationCount, error: countError, refetch: refetchCount } = useGetNotificationCountQuery({});
  const { data: notifications, isLoading, error: notificationsError, refetch: refetchNotifications } = useGetNotificationsQuery({
    page: 1,
    limit: 10,
    unread_only: true
  });
  
  const [markAsRead] = useMarkNotificationAsReadMutation();
  const [markAllAsRead] = useMarkAllNotificationsAsReadMutation();

  // Refetch notifications and count periodically
  useEffect(() => {
    const interval = setInterval(() => {
      refetchCount();
      if (open) {
        refetchNotifications();
      }
    }, 30000); // Every 30 seconds

    return () => clearInterval(interval);
  }, [refetchCount, refetchNotifications, open]);

  const handleClick = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
    refetchNotifications();
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const handleMarkAllAsRead = async () => {
    try {
      await markAllAsRead().unwrap();
      refetchCount();
      refetchNotifications();
    } catch (error) {
      console.error('Failed to mark all notifications as read:', error);
    }
  };

  const handleNotificationClick = async (notification: Notification) => {
    try {
      // Mark as read
      if (!notification.read) {
        await markAsRead(notification.id).unwrap();
        refetchCount();
      }

      // Navigate to related entity if available
      if (notification.related_entity_type && notification.related_entity_id) {
        handleClose();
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

  const handleSettingsClick = () => {
    handleClose();
    navigate('/notification-preferences');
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
        return <TaskIcon color="primary" />;
      default:
        return <InfoIcon color="info" />;
    }
  };

  return (
    <>
      <Tooltip title="Notifications">
        <IconButton
          onClick={handleClick}
          size="large"
          aria-controls={open ? 'notification-menu' : undefined}
          aria-haspopup="true"
          aria-expanded={open ? 'true' : undefined}
        >
          <Badge badgeContent={countError ? 0 : (notificationCount?.count || 0)} color="error">
            <NotificationsIcon />
          </Badge>
        </IconButton>
      </Tooltip>
      
      <Menu
        id="notification-menu"
        anchorEl={anchorEl}
        open={open}
        onClose={handleClose}
        PaperProps={{
          elevation: 3,
          sx: {
            width: 360,
            maxHeight: 500,
            overflow: 'auto',
          },
        }}
        transformOrigin={{ horizontal: 'right', vertical: 'top' }}
        anchorOrigin={{ horizontal: 'right', vertical: 'bottom' }}
      >
        <Box sx={{ p: 2, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Typography variant="h6">Notifications</Typography>
          <Box>
            <Tooltip title="Mark all as read">
              <IconButton onClick={handleMarkAllAsRead} size="small">
                <MarkReadIcon />
              </IconButton>
            </Tooltip>
            <Tooltip title="Notification settings">
              <IconButton onClick={handleSettingsClick} size="small">
                <SettingsIcon />
              </IconButton>
            </Tooltip>
          </Box>
        </Box>
        
        <Divider />
        
        {/* Display notification type breakdown if available */}
        {notificationCount?.type_breakdown && Object.keys(notificationCount.type_breakdown).length > 0 && (
          <>
            <Box sx={{ p: 1.5, bgcolor: 'background.default' }}>
              <Typography variant="subtitle2" color="textSecondary" sx={{ mb: 1 }}>
                Notification Summary
              </Typography>
              {Object.entries(notificationCount.type_breakdown).map(([type, count]) => (
                <Box
                  key={type}
                  sx={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    mb: 0.5
                  }}
                >
                  <Box sx={{ display: 'flex', alignItems: 'center' }}>
                    <Box sx={{ mr: 1 }}>
                      {getNotificationIcon(type)}
                    </Box>
                    <Typography variant="body2">
                      {type.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')}
                    </Typography>
                  </Box>
                  <Typography variant="body2" fontWeight="bold">
                    {count}
                  </Typography>
                </Box>
              ))}
            </Box>
            <Divider />
          </>
        )}
        
        {isLoading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
            <CircularProgress size={24} />
          </Box>
        ) : notificationsError ? (
          <Box sx={{ p: 3, textAlign: 'center' }}>
            <Typography color="textSecondary">Unable to load notifications</Typography>
          </Box>
        ) : notifications && notifications.results.length > 0 ? (
          <List sx={{ p: 0 }}>
            {notifications.results.map((notification) => (
              <React.Fragment key={notification.id}>
                <ListItem
                  alignItems="flex-start"
                  onClick={() => handleNotificationClick(notification)}
                  sx={{
                    backgroundColor: notification.read ? 'transparent' : 'rgba(0, 0, 0, 0.04)',
                    '&:hover': {
                      backgroundColor: 'rgba(0, 0, 0, 0.08)',
                    },
                    cursor: 'pointer',
                  }}
                >
                  <ListItemAvatar>
                    {getNotificationIcon(notification.notification_type)}
                  </ListItemAvatar>
                  <ListItemText
                    primary={notification.title}
                    secondary={
                      <>
                        <Typography
                          component="span"
                          variant="body2"
                          color="text.primary"
                          sx={{ display: 'block' }}
                        >
                          {notification.message}
                        </Typography>
                        <Typography
                          component="span"
                          variant="caption"
                          color="text.secondary"
                        >
                          {formatDistanceToNow(new Date(notification.created_at), { addSuffix: true })}
                        </Typography>
                      </>
                    }
                  />
                </ListItem>
                <Divider component="li" />
              </React.Fragment>
            ))}
          </List>
        ) : (
          <Box sx={{ p: 3, textAlign: 'center' }}>
            <Typography color="textSecondary">No new notifications</Typography>
          </Box>
        )}
        
        <Divider />
        
        <MenuItem onClick={() => { handleClose(); navigate('/notifications'); }}>
          <Typography sx={{ width: '100%', textAlign: 'center' }}>
            View all notifications
          </Typography>
        </MenuItem>
      </Menu>
    </>
  );
};

export default NotificationCenter;