import React, { useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import useRFIDScanNotifications from '../../hooks/useRFIDScanNotifications';
import RFIDScanNotification from './RFIDScanNotification';

interface RFIDScanNotificationProviderProps {
  children: React.ReactNode;
}

/**
 * Provider component that manages RFID scan notifications
 * This component should be placed high in the component tree to provide
 * RFID scan notifications throughout the application
 */
const RFIDScanNotificationProvider: React.FC<RFIDScanNotificationProviderProps> = ({ children }) => {
  const navigate = useNavigate();

  // Handle navigation to transfer details when user clicks on notification
  const handleViewTransfer = useCallback(
    (transferId: string) => {
      navigate(`/asset-transfer/${transferId}`);
    },
    [navigate]
  );

  // Handle transfer status updates
  const handleTransferUpdated = useCallback(
    (transferId: string, previousStatus: string, newStatus: string) => {
      console.log(`Transfer ${transferId} status updated from ${previousStatus} to ${newStatus}`);
      // You could dispatch an action to update the UI or show a different notification here
    },
    []
  );

  // Handle connection status changes
  const handleConnectionChange = useCallback((connected: boolean) => {
    console.log(`WebSocket connection status: ${connected ? 'Connected' : 'Disconnected'}`);
    // You could update a global connection status indicator here
  }, []);

  // Use the hook to manage WebSocket connection and notifications
  const {
    currentScan,
    showNotification,
    clearNotification,
    isConnected,
  } = useRFIDScanNotifications({
    autoReconnect: true,
    reconnectInterval: 5000,
    onTransferUpdated: handleTransferUpdated,
    onConnectionChange: handleConnectionChange,
  });

  return (
    <>
      {children}
      <RFIDScanNotification
        scan={currentScan}
        open={showNotification}
        onClose={clearNotification}
        onViewTransfer={handleViewTransfer}
        autoHideDuration={6000}
      />
    </>
  );
};

export default RFIDScanNotificationProvider;