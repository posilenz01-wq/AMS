/**
 * WebSocket Service for real-time notifications
 * 
 * This service manages WebSocket connections for real-time features like notifications.
 * It handles connection establishment, reconnection, message handling, and cleanup.
 */

import { store } from '../store';
import { Notification } from '../store/api/notificationApi';
import {
  buildWebSocketUrl,
  WEBSOCKET_AUTH_TOKEN_PARAM,
  WEBSOCKET_NOTIFICATIONS_PATH,
} from '../config/api.config';

// Define message types
export interface WebSocketMessage {
  type: string;
  payload: unknown;
}

export interface NotificationMessage extends WebSocketMessage {
  type: 'notification';
  payload: Notification;
}

// WebSocket connection status
export enum ConnectionStatus {
  CONNECTING = 'connecting',
  CONNECTED = 'connected',
  DISCONNECTED = 'disconnected',
  RECONNECTING = 'reconnecting',
}

class WebSocketService {
  private socket: WebSocket | null = null;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectInterval = 3000; // 3 seconds
  private reconnectTimeoutId: number | null = null;
  private messageHandlers: Map<string, ((message: unknown) => void)[]> = new Map();
  private connectionStatus: ConnectionStatus = ConnectionStatus.DISCONNECTED;
  private statusChangeHandlers: ((status: ConnectionStatus) => void)[] = [];

  /**
   * Initialize WebSocket connection
   */
  public connect(): void {
    if (this.socket) {
      this.disconnect();
    }

    this.setConnectionStatus(ConnectionStatus.CONNECTING);
    
    // Get auth token from store
    const state = store.getState();
    const token = state.auth.accessToken;
    
    if (!token) {
      console.error('Cannot connect to WebSocket: No authentication token available');
      this.setConnectionStatus(ConnectionStatus.DISCONNECTED);
      return;
    }
    
    // Create WebSocket connection with auth token
    const wsUrl = buildWebSocketUrl(WEBSOCKET_NOTIFICATIONS_PATH, {
      [WEBSOCKET_AUTH_TOKEN_PARAM]: token,
    });
    this.socket = new WebSocket(wsUrl);
    
    // Set up event handlers
    this.socket.onopen = this.handleOpen.bind(this);
    this.socket.onmessage = this.handleMessage.bind(this);
    this.socket.onclose = this.handleClose.bind(this);
    this.socket.onerror = this.handleError.bind(this);
  }

  /**
   * Disconnect WebSocket
   */
  public disconnect(): void {
    if (this.socket) {
      this.socket.close();
      this.socket = null;
    }
    
    if (this.reconnectTimeoutId) {
      window.clearTimeout(this.reconnectTimeoutId);
      this.reconnectTimeoutId = null;
    }
    
    this.setConnectionStatus(ConnectionStatus.DISCONNECTED);
    this.reconnectAttempts = 0;
  }

  /**
   * Register a message handler for a specific message type
   */
  public on<T extends WebSocketMessage>(
    messageType: string, 
    handler: (message: T['payload']) => void
  ): () => void {
    if (!this.messageHandlers.has(messageType)) {
      this.messageHandlers.set(messageType, []);
    }
    
    this.messageHandlers.get(messageType)!.push(handler);
    
    // Return unsubscribe function
    return () => {
      const handlers = this.messageHandlers.get(messageType);
      if (handlers) {
        const index = handlers.indexOf(handler);
        if (index !== -1) {
          handlers.splice(index, 1);
        }
      }
    };
  }

  /**
   * Register a connection status change handler
   */
  public onStatusChange(handler: (status: ConnectionStatus) => void): () => void {
    this.statusChangeHandlers.push(handler);
    
    // Return unsubscribe function
    return () => {
      const index = this.statusChangeHandlers.indexOf(handler);
      if (index !== -1) {
        this.statusChangeHandlers.splice(index, 1);
      }
    };
  }

  /**
   * Get current connection status
   */
  public getStatus(): ConnectionStatus {
    return this.connectionStatus;
  }

  /**
   * Handle WebSocket open event
   */
  private handleOpen(): void {
    console.log('WebSocket connection established');
    this.reconnectAttempts = 0;
    this.setConnectionStatus(ConnectionStatus.CONNECTED);
  }

  /**
   * Handle WebSocket message event
   */
  private handleMessage(event: MessageEvent): void {
    try {
      const message = JSON.parse(event.data) as WebSocketMessage;
      
      // Dispatch message to registered handlers
      if (this.messageHandlers.has(message.type)) {
        const handlers = this.messageHandlers.get(message.type);
        handlers?.forEach(handler => handler(message.payload));
      }
    } catch (error) {
      console.error('Error parsing WebSocket message:', error);
    }
  }

  /**
   * Handle WebSocket close event
   */
  private handleClose(event: CloseEvent): void {
    console.log(`WebSocket connection closed: ${event.code} ${event.reason}`);
    this.socket = null;
    
    // Attempt to reconnect if not a normal closure
    if (event.code !== 1000 && event.code !== 1001) {
      this.attemptReconnect();
    } else {
      this.setConnectionStatus(ConnectionStatus.DISCONNECTED);
    }
  }

  /**
   * Handle WebSocket error event
   */
  private handleError(event: Event): void {
    console.error('WebSocket error:', event);
    this.socket = null;
    this.attemptReconnect();
  }

  /**
   * Attempt to reconnect to WebSocket
   */
  private attemptReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.error(`Failed to reconnect after ${this.maxReconnectAttempts} attempts`);
      this.setConnectionStatus(ConnectionStatus.DISCONNECTED);
      return;
    }
    
    this.setConnectionStatus(ConnectionStatus.RECONNECTING);
    this.reconnectAttempts++;
    
    console.log(`Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`);
    
    // Schedule reconnect attempt
    this.reconnectTimeoutId = window.setTimeout(() => {
      this.connect();
    }, this.reconnectInterval);
  }

  /**
   * Update connection status and notify handlers
   */
  private setConnectionStatus(status: ConnectionStatus): void {
    this.connectionStatus = status;
    this.statusChangeHandlers.forEach(handler => handler(status));
  }
}

// Create singleton instance
const websocketService = new WebSocketService();

export default websocketService;