import React, { useEffect } from 'react';
import useNotificationWebSocket from '../../../hooks/useNotificationWebSocket';
import { ConnectionStatus } from '../../../services/websocketService';
import { useToast } from '../../common/Toast/ToastProvider';

/**
 * Component that initializes and manages WebSocket connection for notifications
 * 
 * This component should be placed near the root of the application to ensure
 * the WebSocket connection is established when the app starts.
 */
const NotificationWebSocketProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { connectionStatus, lastNotification } = useNotificationWebSocket();
  const { showToast } = useToast();

  // Show connection status changes
  useEffect(() => {
    switch (connectionStatus) {
      case ConnectionStatus.CONNECTED:
        showToast('Notification service connected', 'success');
        break;
      case ConnectionStatus.DISCONNECTED:
        showToast('Notification service disconnected', 'error');
        break;
      case ConnectionStatus.RECONNECTING:
        showToast('Attempting to reconnect notification service...', 'warning');
        break;
      default:
        break;
    }
  }, [connectionStatus, showToast]);

  // Show new notifications
  useEffect(() => {
    if (lastNotification) {
      showToast(lastNotification.title, 'info');
    }
  }, [lastNotification, showToast]);

  return <>{children}</>;
};

export default NotificationWebSocketProvider;