import React, { useEffect, useCallback } from 'react';
import notificationService from '../../../services/notificationService';

interface NotificationPollerProps {
  interval?: number; // in milliseconds
  onNewNotifications?: (notifications: any[]) => void;
}

const NotificationPoller: React.FC<NotificationPollerProps> = ({
  interval = 60000, // Default to 1 minute
  onNewNotifications
}) => {
  // Fetch notifications
  const fetchNotifications = useCallback(async () => {
    try {
      const response = await notificationService.getNotifications();
      if (onNewNotifications) {
        onNewNotifications(response.results);
      }
    } catch (error) {
      console.error('Error polling notifications:', error);
    }
  }, [onNewNotifications]);

  // Set up polling
  useEffect(() => {
    // Initial fetch
    fetchNotifications();
    
    // Set up interval
    const intervalId = setInterval(() => {
      fetchNotifications();
    }, interval);
    
    // Clean up
    return () => clearInterval(intervalId);
  }, [fetchNotifications, interval]);

  // This component doesn't render anything
  return null;
};

export default NotificationPoller;
