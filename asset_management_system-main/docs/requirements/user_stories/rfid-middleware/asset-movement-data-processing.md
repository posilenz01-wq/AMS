# Asset Movement Data Processing

## US-RFID-MIDDLEWARE-21: Asset Movement Data Processing

As a System Integrator, I want the middleware to process asset movement data from RFID readers, so that individual asset transfers can be automatically tracked.

### Acceptance Criteria

- The middleware MQTT subscriber receives asset tag scan data from edge devices via MQTT topics
- The middleware uses Redis to deduplicate multiple scans of the same asset within a configurable time window
- The middleware normalizes the data format for consistent processing
- The middleware enriches the data with additional context (if available)
- The middleware converts the data to a standardized JSON format with the following fields:
  - Asset EPC ID
  - Reader ID
  - Reader location
  - Reader type (entry/exit)
  - Timestamp
  - Scan event type (check-in/check-out)
  - Parent asset EPC ID (if applicable)
- The middleware identifies parent-child relationships between assets (e.g., assets on pallets)
- The middleware enqueues the processed data as Celery tasks via RabbitMQ
- Celery workers process the tasks and send HTTP POST requests to the Django REST API
- The middleware handles high volumes of asset scan data without performance degradation
- The middleware logs all processing activities for troubleshooting
- The middleware provides error handling for malformed or incomplete data
- Flower dashboard provides monitoring of Celery task processing

### Dependencies

- RFID edge devices must be configured to publish asset tag data via MQTT
- MQTT broker (Mosquitto) must be running and accessible
- Redis server must be running for deduplication
- RabbitMQ must be running as the Celery broker
- Celery workers must be configured and running
- Django REST API endpoints must be implemented and accessible
- Data format standards must be defined
- Parent-child asset relationships must be defined in the system

### Implementation Status

**Status:** Partially Implemented

**Implementation Notes:**
- MQTT subscriber implemented to receive asset tag scan data
- Redis-based deduplication implemented with configurable time window
- Data normalization implemented in the MQTTSubscriber class
- Basic data enrichment implemented
- AssetMovementEvent class defined with all required fields including parent_asset_id
- Celery task implemented for sending asset movement events to Django API
- Error handling and retries implemented for reliability
- Logging implemented for troubleshooting
- API client implemented for communicating with Django backend
- Parent-child relationship identification not fully implemented yet

### Notes

- Asset movement data is used for both transfer tracking and warehouse location verification
- For assets with parent-child relationships, the middleware should include the parent asset information
- The middleware should handle both individual asset scans and batch scans efficiently
- Redis-based deduplication is important to prevent duplicate status updates in the system
- Celery task retries ensure reliable delivery to the Django API even during network issues
- Flower monitoring provides visibility into task processing and system health