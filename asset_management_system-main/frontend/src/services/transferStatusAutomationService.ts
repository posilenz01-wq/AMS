import axios from '../config/axiosConfig';
import {
  API_URL,
  buildWebSocketUrl,
  WEBSOCKET_RFID_PATH,
} from '@/config/api.config';
import { ScanData } from '../components/status/RFIDScanNotification';
import { getErrorMessage } from '@/utils/errorUtils';

// Types
export interface StatusFlowResult {
  flow: Record<string, string[]>;
  error: string | null;
}

export interface StatusUpdateResult {
  success: boolean;
  transfer: any;
  error: string | null;
}

export interface WebSocketConnection {
  socket: WebSocket;
  disconnect: () => void;
}

export interface StatusHistoryItem {
  id: string;
  status: string;
  timestamp: string;
  user?: {
    id: string;
    name: string;
    email?: string;
  } | null;
  reason?: string;
  comments?: string;
  is_rfid_triggered?: boolean;
  reader_name?: string;
  location_name?: string;
}

// API Service
const transferStatusAutomationService = {
  // Get the configured status flow for asset transfers
  getTransferStatusFlow: async (): Promise<StatusFlowResult> => {
    try {
      const response = await axios.get(`${API_URL}/assets/transfers/status-flow/`);
      return {
        flow: response.data,
        error: null,
      };
    } catch (error: any) {
      console.error('Error fetching transfer status flow:', error);
      return {
        flow: {},
        error: getErrorMessage(error, 'Failed to load status flow'),
      };
    }
  },

  // Update the status of a transfer request
  updateTransferStatus: async (
    transferId: string,
    newStatus: string,
    reason: string
  ): Promise<StatusUpdateResult> => {
    try {
      const response = await axios.post(
        `${API_URL}/assets/transfers/${transferId}/update-status/`,
        {
          status: newStatus,
          reason: reason,
        }
      );
      return {
        success: true,
        transfer: response.data,
        error: null,
      };
    } catch (error: any) {
      console.error('Error updating transfer status:', error);
      return {
        success: false,
        transfer: null,
        error: getErrorMessage(error, 'Failed to update transfer status'),
      };
    }
  },

  // Get transfer status history
  getTransferStatusHistory: async (transferId: string): Promise<StatusHistoryItem[]> => {
    try {
      const response = await axios.get(
        `${API_URL}/assets/transfers/${transferId}/status-history/`
      );
      return response.data;
    } catch (error: any) {
      console.error('Error fetching transfer status history:', error);
      throw error;
    }
  },

  // Connect to WebSocket for RFID scan notifications
  connectToRFIDScanWebSocket: (): WebSocketConnection => {
    const socket = new WebSocket(buildWebSocketUrl(WEBSOCKET_RFID_PATH));

    socket.onopen = () => {
      console.log('Connected to RFID scan WebSocket');
    };

    socket.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    socket.onclose = () => {
      console.log('Disconnected from RFID scan WebSocket');
    };

    return {
      socket,
      disconnect: () => socket.close(),
    };
  },

  // Parse WebSocket message
  parseWebSocketMessage: (event: MessageEvent): { type: string; data: any } => {
    try {
      const data = JSON.parse(event.data);
      return {
        type: data.type || 'unknown',
        data: data,
      };
    } catch (error) {
      console.error('Error parsing WebSocket message:', error);
      return {
        type: 'error',
        data: { error: 'Failed to parse message' },
      };
    }
  },

  // Format scan data from WebSocket message
  formatScanData: (data: any): ScanData => {
    return {
      id: data.id || '',
      asset_id: data.asset_id,
      asset_name: data.asset_name,
      asset_code: data.asset_code,
      vehicle_id: data.vehicle_id,
      vehicle_name: data.vehicle_name,
      vehicle_registration: data.vehicle_registration,
      reader_id: data.reader_id || '',
      reader_name: data.reader_name || 'Unknown Reader',
      reader_type: data.reader_type,
      location_id: data.location_id,
      location_name: data.location_name,
      timestamp: data.timestamp || new Date().toISOString(),
      transfer_id: data.transfer_id,
      transfer_updated: data.transfer_updated || false,
      previous_status: data.previous_status,
      new_status: data.new_status,
    };
  },
};

export default transferStatusAutomationService;