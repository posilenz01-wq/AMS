import { useEffect, useState } from 'react';
import { useDispatch } from 'react-redux';
import websocketService, { ConnectionStatus } from '../services/websocketService';
import type { Notification as AppNotification } from '../store/api/notificationApi';

/**
 * Hook for managing WebSocket notifications
 * 
 * This hook connects to the WebSocket service for real-time notifications
 * and provides connection status and notification handling.
 */
export const useNotificationWebSocket = () => {
  const dispatch = useDispatch();
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>(
    websocketService.getStatus()
  );
  const [lastNotification, setLastNotification] = useState<AppNotification | null>(null);

  useEffect(() => {
    // Connect to WebSocket when component mounts
    websocketService.connect();

    // Subscribe to connection status changes
    const statusUnsubscribe = websocketService.onStatusChange((status) => {
      setConnectionStatus(status);
    });

    // Subscribe to notification messages
    const notificationUnsubscribe = websocketService.on<{ type: 'notification', payload: AppNotification }>(
      'notification',
      (notification) => {
        // Update last notification
        setLastNotification(notification);
        
        // Trigger a refetch of notifications in the API slice
        // This will update the notification count and list
        dispatch({ type: 'notificationApi/invalidateTags', payload: [{ type: 'Notification', id: 'LIST' }] });
        dispatch({ type: 'notificationApi/invalidateTags', payload: [{ type: 'Notification', id: 'COUNT' }] });
        
        // Show browser notification if permission granted
        if (Notification.permission === 'granted') {
          const browserNotification = new Notification(notification.title, {
            body: notification.message,
            icon: '/favicon.ico',
          });
          
          // Close browser notification after 5 seconds
          setTimeout(() => browserNotification.close(), 5000);
          
          // Handle notification click
          browserNotification.onclick = () => {
            window.focus();
            if (notification.related_entity_type && notification.related_entity_id) {
              // Navigate to related entity
              window.location.href = `/${notification.related_entity_type.replace('_', '-')}s/${notification.related_entity_id}`;
            }
          };
        }
      }
    );

    // Request browser notification permission if not already granted
    if (Notification.permission !== 'granted' && Notification.permission !== 'denied') {
      Notification.requestPermission();
    }

    // Clean up subscriptions when component unmounts
    return () => {
      statusUnsubscribe();
      notificationUnsubscribe();
      websocketService.disconnect();
    };
  }, [dispatch]);

  return {
    connectionStatus,
    lastNotification,
    reconnect: () => websocketService.connect(),
  };
};

export default useNotificationWebSocket;