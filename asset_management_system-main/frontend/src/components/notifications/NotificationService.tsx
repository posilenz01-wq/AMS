import React, { useState, useEffect, useCallback } from 'react';
import { Badge, IconButton, Menu, MenuItem, Typography, Box, Divider } from '@mui/material';
import { Notifications as NotificationsIcon } from '@mui/icons-material';
import notificationService, { Notification } from '../../services/notificationService';
import { formatDate as formatDateUtil } from '@/utils/formatters';

interface NotificationServiceProps {
  pollingInterval?: number; // in milliseconds
}

const NotificationService: React.FC<NotificationServiceProps> = ({ 
  pollingInterval = 60000 // Default to 1 minute
}) => {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState<number>(0);
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const open = Boolean(anchorEl);

  // Fetch notifications
  const fetchNotifications = useCallback(async () => {
    try {
      // Get notifications
      const response = await notificationService.getNotifications();
      setNotifications(response.results);
      setUnreadCount(response.results.filter(n => !n.is_read).length);
    } catch (error) {
      console.error('Error fetching notifications:', error);
    }
  }, []);

  // Initial fetch
  useEffect(() => {
    fetchNotifications();
  }, [fetchNotifications]);

  // Set up polling
  useEffect(() => {
    const intervalId = setInterval(() => {
      fetchNotifications();
    }, pollingInterval);
    
    return () => clearInterval(intervalId);
  }, [fetchNotifications, pollingInterval]);

  // Handle notification click
  const handleNotificationClick = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };

  // Handle menu close
  const handleClose = () => {
    setAnchorEl(null);
  };

  // Handle mark as read
  const handleMarkAsRead = async (notificationId: string) => {
    try {
      await notificationService.markNotificationAsRead(notificationId);
      // Update local state
      setNotifications(prevNotifications => 
        prevNotifications.map(notification => 
          notification.id === notificationId 
            ? { ...notification, is_read: true } 
            : notification
        )
      );
      setUnreadCount(prev => Math.max(0, prev - 1));
    } catch (error) {
      console.error('Error marking notification as read:', error);
    }
  };

  // Handle mark all as read
  const handleMarkAllAsRead = async () => {
    try {
      await notificationService.markAllNotificationsAsRead();
      // Update local state
      setNotifications(prevNotifications => 
        prevNotifications.map(notification => ({ ...notification, is_read: true }))
      );
      setUnreadCount(0);
    } catch (error) {
      console.error('Error marking all notifications as read:', error);
    }
  };

  // Format notification date
  const formatDate = (dateString: string) => formatDateUtil(dateString, 'M/d/yyyy, h:mm:ss a', 'Invalid Date');

  return (
    <>
      <IconButton
        color="inherit"
        onClick={handleNotificationClick}
        aria-label="notifications"
      >
        <Badge badgeContent={unreadCount} color="error">
          <NotificationsIcon />
        </Badge>
      </IconButton>
      
      <Menu
        anchorEl={anchorEl}
        open={open}
        onClose={handleClose}
        PaperProps={{
          style: {
            maxHeight: 400,
            width: 350,
          },
        }}
      >
        <Box sx={{ p: 2, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Typography variant="h6">Notifications</Typography>
          {unreadCount > 0 && (
            <Typography 
              variant="body2" 
              color="primary" 
              sx={{ cursor: 'pointer' }}
              onClick={handleMarkAllAsRead}
            >
              Mark all as read
            </Typography>
          )}
        </Box>
        
        <Divider />
        
        {notifications.length === 0 ? (
          <MenuItem disabled>
            <Typography variant="body2">No notifications</Typography>
          </MenuItem>
        ) : (
          notifications.map(notification => (
            <MenuItem 
              key={notification.id} 
              onClick={() => handleMarkAsRead(notification.id)}
              sx={{ 
                backgroundColor: notification.is_read ? 'inherit' : 'rgba(0, 0, 0, 0.04)',
                display: 'block'
              }}
            >
              <Typography variant="body2" fontWeight={notification.is_read ? 'normal' : 'bold'}>
                {notification.message}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {formatDate(notification.created_at)}
              </Typography>
            </MenuItem>
          ))
        )}
      </Menu>
    </>
  );
};

export default NotificationService;