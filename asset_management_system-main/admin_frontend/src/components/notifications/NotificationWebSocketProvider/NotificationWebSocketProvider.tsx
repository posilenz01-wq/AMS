import { Alert, Button, Snackbar } from '@mui/material';
import React, { useEffect, useState } from 'react';
import useNotificationWebSocket from '../../../hooks/useNotificationWebSocket';
import { ConnectionStatus } from '../../../services/websocketService';

/**
 * Component that initializes and manages WebSocket connection for notifications
 * 
 * This component should be placed near the root of the application to ensure
 * the WebSocket connection is established when the app starts.
 */
const NotificationWebSocketProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { connectionStatus, lastNotification, reconnect } = useNotificationWebSocket();
  const [snackbar, setSnackbar] = useState<{
    open: boolean;
    message: string;
    severity: 'success' | 'info' | 'warning' | 'error';
    action?: React.ReactNode;
  }>({
    open: false,
    message: '',
    severity: 'info',
  });

  // Show connection status changes
  useEffect(() => {
    switch (connectionStatus) {
      case ConnectionStatus.CONNECTED:
        setSnackbar({
          open: true,
          message: 'Notification service connected',
          severity: 'success',
        });
        break;
      case ConnectionStatus.DISCONNECTED:
        setSnackbar({
          open: true,
          message: 'Notification service disconnected',
          severity: 'error',
          action: (
            <Button 
              color="inherit" 
              size="small" 
              onClick={reconnect}
            >
              Reconnect
            </Button>
          ),
        });
        break;
      case ConnectionStatus.RECONNECTING:
        setSnackbar({
          open: true,
          message: 'Attempting to reconnect notification service...',
          severity: 'warning',
        });
        break;
      default:
        break;
    }
  }, [connectionStatus, reconnect]);

  // Show new notifications
  useEffect(() => {
    if (lastNotification) {
      setSnackbar({
        open: true,
        message: lastNotification.title,
        severity: 'info',
        action: lastNotification.related_entity_type && lastNotification.related_entity_id ? (
          <Button 
            color="inherit" 
            size="small" 
            component="a"
            href={`/${lastNotification.related_entity_type.replace('_', '-')}s/${lastNotification.related_entity_id}`}
          >
            View
          </Button>
        ) : undefined,
      });
    }
  }, [lastNotification]);

  const handleCloseSnackbar = () => {
    setSnackbar(prev => ({ ...prev, open: false }));
  };

  // Just render children with snackbar for notifications
  return (
    <>
      {children}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={6000}
        onClose={handleCloseSnackbar}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert
          onClose={handleCloseSnackbar}
          severity={snackbar.severity}
          sx={{ width: '100%' }}
          action={snackbar.action}
        >
          {snackbar.message}
        </Alert>
      </Snackbar>
    </>
  );
};

export default NotificationWebSocketProvider;