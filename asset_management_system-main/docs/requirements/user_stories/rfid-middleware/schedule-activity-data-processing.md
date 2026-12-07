# Schedule Activity Data Processing

## US-RFID-MIDDLEWARE-22: Schedule Activity Data Processing

As a System Integrator, I want the middleware to process asset movement data related to scheduled activities, so that maintenance activities requiring asset movement can be automatically tracked.

### Acceptance Criteria

- The middleware MQTT subscriber receives asset/vehicle tag scan data from edge devices via MQTT topics
- The middleware identifies scan events that may be related to scheduled activities
- The middleware uses Redis to deduplicate multiple scans within a configurable time window
- The middleware normalizes the data format for consistent processing
- The middleware enriches the data with additional context (if available)
- The middleware converts the data to a standardized JSON format with the following fields:
  - Asset/Vehicle EPC ID
  - Reader ID
  - Reader location
  - Reader type (entry/exit)
  - Timestamp
  - Scan event type (check-out/check-in)
  - Activity context (if available)
- The middleware enqueues the processed data as Celery tasks via RabbitMQ
- Celery workers process the tasks and send HTTP POST requests to the Django REST API
- The middleware prioritizes schedule-related movement data appropriately
- The middleware logs all processing activities for troubleshooting
- The middleware provides error handling for malformed or incomplete data
- Flower dashboard provides monitoring of Celery task processing

### Dependencies

- RFID edge devices must be configured to publish asset/vehicle tag data via MQTT
- MQTT broker (Mosquitto) must be running and accessible
- Redis server must be running for deduplication
- RabbitMQ must be running as the Celery broker
- Celery workers must be configured and running
- Django REST API endpoints must be implemented and accessible
- Data format standards must be defined
- Schedule and activity data structures must be defined in the system

### Implementation Status

**Status:** Planned

**Implementation Notes:**
- Basic infrastructure for MQTT subscription, deduplication, and message processing is in place
- Schedule activity-specific processing not yet implemented
- Activity context enrichment not yet implemented
- The data models and API endpoints are defined but not fully implemented
- This feature will be implemented after the core vehicle and asset movement tracking is complete

### Notes

- Schedule activity movement data is used to track asset check-out and check-in for maintenance activities
- The middleware doesn't need to know the details of the scheduled activities, it just processes the movement data
- The Django application will associate the movement data with the appropriate scheduled activities
- Redis-based deduplication is important to prevent duplicate status updates in the system
- Celery task retries ensure reliable delivery to the Django API even during network issues
- Flower monitoring provides visibility into task processing and system health