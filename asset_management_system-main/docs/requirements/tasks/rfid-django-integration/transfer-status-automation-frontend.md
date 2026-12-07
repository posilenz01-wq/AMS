# Transfer Status Automation Frontend Tasks

This document outlines the frontend tasks required to implement the Transfer Status Automation feature for RFID-enabled transfers.

## Frontend Tasks

### UI Components

1. **Transfer Status Badge Component**
   - Create a reusable component to display transfer status
   - Support different status types with appropriate colors and icons
   - Include tooltips with status descriptions
   - Support animation for status transitions

2. **Transfer Status Timeline Component**
   - Create a component to display the status history of a transfer
   - Show status changes in chronological order
   - Include timestamps, users, and reasons for each status change
   - Highlight RFID-triggered status changes

3. **Transfer Dashboard Component**
   - Create a dashboard component to display transfers with their current status
   - Include filtering options for status, date range, location, etc.
   - Show counts of transfers by status
   - Support sorting and pagination

4. **Transfer Status Update Modal**
   - Create a modal for manual status updates
   - Include dropdown for selecting new status (only showing valid transitions)
   - Include field for entering reason for status change
   - Show confirmation before submitting

5. **RFID Scan Notification Component**
   - Create a component to display notifications for RFID scans
   - Show scan details (asset/vehicle, reader, timestamp)
   - Include status update information if scan triggered a status change
   - Support auto-dismissal and manual dismissal

### API Calls

1. **Transfer Status Flow API**
   - Implement function to call `GET /api/assets/transfers/status-flow/` endpoint
   - Retrieve the configured status flow for asset transfers
   - Cache the results for performance
   - Handle error cases and loading states

2. **Transfer Status Update API**
   - Implement function to call `POST /api/assets/transfers/{id}/update-status/` endpoint
   - Accept transfer ID, new status, and reason as input
   - Return updated transfer information
   - Handle error cases and loading states

3. **Transfer Dashboard API**
   - Implement function to call `GET /api/assets/transfers/dashboard/` endpoint
   - Support filtering, sorting, and pagination parameters
   - Return transfer requests with their current status
   - Handle error cases and loading states

4. **RFID Scan Webhook/WebSocket Integration**
   - Implement WebSocket connection to receive real-time RFID scan notifications
   - Process scan data and update UI accordingly
   - Handle connection errors and reconnection logic
   - Include fallback polling mechanism if WebSockets are not available

### User Flows

1. **Transfer Status Monitoring Flow**
   - Implement dashboard view for monitoring transfer statuses
   - Show filters for different status types, date ranges, locations, etc.
   - Include real-time updates when transfer statuses change
   - Provide drill-down capability to view transfer details

2. **Manual Status Update Flow**
   - Implement flow for users to manually update transfer status
   - Show only valid status transitions based on current status
   - Require reason for manual updates
   - Show confirmation before submitting update

3. **RFID Scan Notification Flow**
   - Implement notification system for RFID scans
   - Show toast notifications when scans occur
   - Include details about status changes triggered by scans
   - Provide option to view transfer details from notification

4. **Transfer Detail Status History Flow**
   - Implement view for transfer status history
   - Show timeline of status changes
   - Include details about each status change (timestamp, user, reason)
   - Highlight RFID-triggered status changes

### Error Handling

1. **Status Update Error Handling**
   - Implement error handling for status update API calls
   - Show appropriate error messages when updates fail
   - Provide retry options for failed updates
   - Include validation to prevent invalid status transitions

2. **WebSocket Connection Error Handling**
   - Implement error handling for WebSocket connection issues
   - Automatically attempt to reconnect when connection is lost
   - Fall back to polling if WebSocket connection cannot be established
   - Show connection status indicator to users

3. **Dashboard Loading Error Handling**
   - Implement error handling for dashboard data loading
   - Show appropriate error messages when data loading fails
   - Provide retry options for failed data loading
   - Include skeleton UI during loading

### Example Implementation

```typescript
// Transfer status flow function
async function getTransferStatusFlow(): Promise<StatusFlowResult> {
  try {
    const response = await api.get('/api/assets/transfers/status-flow/');
    
    return {
      flow: response.data,
      error: null
    };
  } catch (error) {
    return {
      flow: {},
      error: 'Failed to load status flow. Please try again.'
    };
  }
}

// Transfer status update function
async function updateTransferStatus(
  transferId: string, 
  newStatus: string, 
  reason: string
): Promise<StatusUpdateResult> {
  try {
    const response = await api.post(`/api/assets/transfers/${transferId}/update-status/`, {
      status: newStatus,
      reason: reason
    });
    
    return {
      success: true,
      transfer: response.data,
      error: null
    };
  } catch (error) {
    return {
      success: false,
      transfer: null,
      error: 'Failed to update transfer status. Please try again.'
    };
  }
}

// Transfer dashboard data function
async function getTransferDashboardData(filters: DashboardFilters): Promise<DashboardResult> {
  try {
    const response = await api.get('/api/assets/transfers/dashboard/', {
      params: filters
    });
    
    return {
      data: response.data,
      error: null
    };
  } catch (error) {
    return {
      data: null,
      error: 'Failed to load dashboard data. Please try again.'
    };
  }
}

// WebSocket connection for RFID scan notifications
function connectToRFIDScanWebSocket(): WebSocketConnection {
  const socket = new WebSocket('ws://your-api-domain/ws/rfid-scans/');
  
  socket.onopen = () => {
    console.log('Connected to RFID scan WebSocket');
  };
  
  socket.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    if (data.type === 'scan') {
      // Handle scan notification
      showScanNotification(data.scan);
    } else if (data.type === 'transfer_update') {
      // Handle transfer status update
      updateTransferInUI(data.transfer);
    }
  };
  
  socket.onerror = (error) => {
    console.error('WebSocket error:', error);
    // Implement reconnection logic
    setTimeout(() => connectToRFIDScanWebSocket(), 5000);
  };
  
  socket.onclose = () => {
    console.log('Disconnected from RFID scan WebSocket');
    // Implement reconnection logic
    setTimeout(() => connectToRFIDScanWebSocket(), 5000);
  };
  
  return {
    socket,
    disconnect: () => socket.close()
  };
}

// Show scan notification
function showScanNotification(scan: ScanData): void {
  const notification = {
    id: scan.id,
    title: scan.asset_name ? `Asset Scanned: ${scan.asset_name}` : `Vehicle Scanned: ${scan.vehicle_name}`,
    message: `Scanned by ${scan.reader_name} at ${formatDateTime(scan.timestamp)}`,
    type: 'info',
    duration: 5000,
    transferUpdate: scan.transfer_updated ? {
      transferId: scan.transfer_id,
      previousStatus: scan.previous_status,
      newStatus: scan.new_status
    } : null
  };
  
  notificationService.show(notification);
}

// Update transfer in UI
function updateTransferInUI(transfer: TransferData): void {
  // Find transfer in current data
  const index = transfersData.findIndex(t => t.id === transfer.id);
  
  if (index >= 0) {
    // Update existing transfer
    transfersData[index] = transfer;
  } else {
    // Add new transfer
    transfersData.push(transfer);
  }
  
  // Update UI
  refreshTransferList();
}
```

### Dependencies & Assumptions

#### Prerequisites
- Asset Transfer UI must be implemented
- WebSocket infrastructure must be in place
- API endpoints for transfer status updates must be implemented by the backend team

#### Cross-team Needs
- Backend team needs to implement status update API endpoints
- Backend team needs to implement WebSocket notifications for RFID scans
- Design team needs to provide mockups for status badges and timeline
- UX team needs to define status transition flows and error messages