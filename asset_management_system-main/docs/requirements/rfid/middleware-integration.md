# RFID Middleware Integration

This document describes the integration between the RFID middleware and the Django backend.

## Overview

The RFID middleware processes raw RFID tag readings from readers and sends them to the Django backend for further processing. The middleware is responsible for:

1. Collecting raw RFID tag readings from readers
2. Deduplicating readings within a configurable time window
3. Normalizing the data and converting it to JSON format
4. Classifying events based on reader type and event type
5. Sending processed events to the Django backend

The Django backend provides endpoints for receiving these events and integrating them with the asset management system.

## Endpoints

The following endpoints are available for middleware integration:

### Raw Events Endpoint

**URL**: `/api/rfid/middleware/events/raw/`

**Method**: `POST`

**Authentication**: None (middleware integration)

**Description**: Receives raw RFID events from the middleware and processes them.

**Request Body**:
```json
{
  "reader_id": "reader123",
  "tag_id": "tag456",
  "event_type": "entry",
  "timestamp": "2025-11-11T05:00:00Z",
  "rssi": -65,
  "antenna": 1,
  "reader_location": "warehouse-a",
  "metadata": {
    "additional_info": "any additional data"
  }
}
```

**Response**:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "received",
  "reader_id": "reader123",
  "tag_id": "tag456",
  "timestamp": "2025-11-11T05:00:00Z",
  "event_type": "entry"
}
```

### Transfer Events Endpoint

**URL**: `/api/rfid/middleware/events/transfer/`

**Method**: `POST`

**Authentication**: None (middleware integration)

**Description**: Receives transfer events from the middleware and processes them.

**Request Body**:
```json
{
  "reader_id": "handheld123",
  "tag_id": "tag456",
  "source_location": "warehouse-a",
  "destination_location": "warehouse-b",
  "timestamp": "2025-11-11T05:00:00Z",
  "user_id": "user123",
  "transfer_type": "rfid_scan",
  "metadata": {
    "additional_info": "any additional data"
  }
}
```

**Response**:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "transfer_received",
  "reader_id": "handheld123",
  "tag_id": "tag456",
  "timestamp": "2025-11-11T05:00:00Z",
  "source_location": "warehouse-a",
  "destination_location": "warehouse-b"
}
```

### Batch Events Endpoint

**URL**: `/api/rfid/middleware/events/batch/`

**Method**: `POST`

**Authentication**: None (middleware integration)

**Description**: Receives a batch of events from the middleware and processes them.

**Request Body**:
```json
{
  "events": [
    {
      "reader_id": "reader123",
      "tag_id": "tag456",
      "event_type": "entry",
      "timestamp": "2025-11-11T05:00:00Z"
    },
    {
      "reader_id": "reader123",
      "tag_id": "tag789",
      "event_type": "entry",
      "timestamp": "2025-11-11T05:00:05Z"
    }
  ],
  "event_type": "raw_event"
}
```

**Response**:
```json
{
  "processed_count": 2,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "status": "received",
      "reader_id": "reader123",
      "tag_id": "tag456",
      "timestamp": "2025-11-11T05:00:00Z",
      "event_type": "entry"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "status": "received",
      "reader_id": "reader123",
      "tag_id": "tag789",
      "timestamp": "2025-11-11T05:00:05Z",
      "event_type": "entry"
    }
  ]
}
```

## Integration with RFID Middleware

The RFID middleware should be configured to send events to these endpoints. The middleware can send events in real-time or in batches, depending on the configuration.

### Event Types

The middleware classifies events into the following types:

1. **Movement Events**: Events related to asset movement, such as entry or exit from a location.
2. **Location Verification Events**: Events related to verifying the location of assets, such as inventory scans.
3. **Handheld Scan Events**: Events from handheld readers, such as transfer scans.

### Error Handling

If an event cannot be processed, the middleware should handle the error and retry sending the event. The backend will return appropriate error responses with details about the issue.

## Security Considerations

While these endpoints do not require authentication for ease of integration, they should be secured in production environments. Consider the following security measures:

1. Use HTTPS for all communications
2. Implement IP-based restrictions to only allow connections from trusted middleware servers
3. Consider adding API key authentication for the middleware
4. Monitor and log all requests to these endpoints

## Monitoring and Troubleshooting

The backend logs all events received from the middleware. These logs can be used for troubleshooting integration issues.

To monitor the integration:

1. Check the backend logs for any errors related to middleware events
2. Verify that events are being received and processed correctly
3. Check the middleware logs for any errors related to sending events to the backend

## Example Integration Code

Here's an example of how to send events to the backend from the middleware:

```python
import requests
import json

def send_raw_event(event_data):
    url = "https://your-backend-url/api/rfid/middleware/events/raw/"
    headers = {
        "Content-Type": "application/json"
    }
    
    response = requests.post(url, headers=headers, data=json.dumps(event_data))
    
    if response.status_code == 200:
        print("Event sent successfully")
        return response.json()
    else:
        print(f"Error sending event: {response.status_code}")
        print(response.text)
        return None