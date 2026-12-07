import { useEffect, useRef, useCallback } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  setScanData,
  clearScanNotification,
  setWebSocketConnected,
  selectCurrentScan,
  selectShowScanNotification,
  selectIsWebSocketConnected,
} from '../store/slices/transferStatusAutomationSlice';
import transferStatusAutomationService from '../services/transferStatusAutomationService';
import { ScanData } from '../components/status/RFIDScanNotification';

interface UseRFIDScanNotificationsOptions {
  autoReconnect?: boolean;
  reconnectInterval?: number;
  onScanReceived?: (scan: ScanData) => void;
  onTransferUpdated?: (transferId: string, previousStatus: string, newStatus: string) => void;
  onConnectionChange?: (connected: boolean) => void;
}

/**
 * Hook to manage WebSocket connection for RFID scan notifications
 */
const useRFIDScanNotifications = (options: UseRFIDScanNotificationsOptions = {}) => {
  const {
    autoReconnect = true,
    reconnectInterval = 5000,
    onScanReceived,
    onTransferUpdated,
    onConnectionChange,
  } = options;

  const dispatch = useDispatch();
  const socketRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  
  const currentScan = useSelector(selectCurrentScan);
  const showNotification = useSelector(selectShowScanNotification);
  const isConnected = useSelector(selectIsWebSocketConnected);

  // Connect to WebSocket
  const connect = useCallback(() => {
    try {
      // Clean up any existing connection
      if (socketRef.current) {
        socketRef.current.close();
      }

      // Clear any pending reconnect timeout
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }

      // Create new WebSocket connection
      const connection = transferStatusAutomationService.connectToRFIDScanWebSocket();
      socketRef.current = connection.socket;

      // Set up event handlers
      socketRef.current.onopen = () => {
        console.log('WebSocket connection established');
        dispatch(setWebSocketConnected(true));
        if (onConnectionChange) {
          onConnectionChange(true);
        }
      };

      socketRef.current.onclose = () => {
        console.log('WebSocket connection closed');
        dispatch(setWebSocketConnected(false));
        if (onConnectionChange) {
          onConnectionChange(false);
        }

        // Attempt to reconnect if autoReconnect is enabled
        if (autoReconnect && !reconnectTimeoutRef.current) {
          reconnectTimeoutRef.current = setTimeout(() => {
            connect();
          }, reconnectInterval);
        }
      };

      socketRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
        // The onclose handler will be called after this
      };

      socketRef.current.onmessage = (event) => {
        const { type, data } = transferStatusAutomationService.parseWebSocketMessage(event);
        
        if (type === 'scan') {
          const scanData = transferStatusAutomationService.formatScanData(data.scan);
          dispatch(setScanData(scanData));
          
          if (onScanReceived) {
            onScanReceived(scanData);
          }

          // If the scan triggered a transfer status update, call the callback
          if (scanData.transfer_updated && scanData.transfer_id && scanData.previous_status && scanData.new_status) {
            if (onTransferUpdated) {
              onTransferUpdated(scanData.transfer_id, scanData.previous_status, scanData.new_status);
            }
          }
        }
      };
    } catch (error) {
      console.error('Error connecting to WebSocket:', error);
      dispatch(setWebSocketConnected(false));
      if (onConnectionChange) {
        onConnectionChange(false);
      }

      // Attempt to reconnect if autoReconnect is enabled
      if (autoReconnect && !reconnectTimeoutRef.current) {
        reconnectTimeoutRef.current = setTimeout(() => {
          connect();
        }, reconnectInterval);
      }
    }
  }, [
    dispatch,
    autoReconnect,
    reconnectInterval,
    onScanReceived,
    onTransferUpdated,
    onConnectionChange,
  ]);

  // Disconnect from WebSocket
  const disconnect = useCallback(() => {
    if (socketRef.current) {
      socketRef.current.close();
      socketRef.current = null;
    }

    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    dispatch(setWebSocketConnected(false));
    if (onConnectionChange) {
      onConnectionChange(false);
    }
  }, [dispatch, onConnectionChange]);

  // Clear the current notification
  const clearNotification = useCallback(() => {
    dispatch(clearScanNotification());
  }, [dispatch]);

  // Connect on mount, disconnect on unmount
  useEffect(() => {
    connect();

    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  return {
    connect,
    disconnect,
    clearNotification,
    currentScan,
    showNotification,
    isConnected,
  };
};

export default useRFIDScanNotifications;