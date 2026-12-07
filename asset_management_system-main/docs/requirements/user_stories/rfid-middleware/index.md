# RFID Middleware User Stories

This document contains user stories for the RFID Middleware component of the RFID integration system. These user stories focus on the middleware functionality including MQTT subscription, Redis-based deduplication, data normalization, Celery task queuing, and mobile app request processing.

## Overview

The Middleware component is responsible for:
1. Subscribing to MQTT topics to receive data from edge devices
2. Deduplicating data using Redis within a configurable time window
3. Normalizing the data and converting it to JSON format
4. Enqueuing processed data as Celery tasks via RabbitMQ
5. Processing tasks with Celery workers and sending data to Django REST API
6. Monitoring task processing with Flower dashboard
7. Processing and queuing requests from the mobile app for asset operations

## User Stories

The following user stories are included in this section:

| User Story | Description | Status |
|------------|-------------|--------|
| [US-RFID-MID-01](data-deduplication.md) | Process and Deduplicate RFID Data | Implemented |
| [US-RFID-MID-02](json-conversion.md) | Convert RFID Data to JSON Format | Implemented |
| [US-RFID-MID-03](message-queuing.md) | Queue RFID Messages for Processing | Implemented |
| [US-RFID-MID-04](data-deduplication.md#us-rfid-mid-04-implement-data-validation-rules) | Implement Data Validation Rules | Partially Implemented |
| [US-RFID-MID-05](data-deduplication.md#us-rfid-mid-05-implement-data-enrichment) | Implement Data Enrichment | Partially Implemented |
| [US-RFID-MID-06](json-conversion.md#us-rfid-mid-06-implement-schema-versioning) | Implement Schema Versioning | Planned |
| [US-RFID-MID-07](json-conversion.md#us-rfid-mid-07-implement-payload-compression) | Implement Payload Compression | Planned |
| [US-RFID-MID-08](message-queuing.md#us-rfid-mid-08-implement-dead-letter-queue) | Implement Dead Letter Queue | Planned |
| [US-RFID-MID-09](message-queuing.md#us-rfid-mid-09-implement-message-throttling) | Implement Message Throttling | Planned |
| [US-RFID-MIDDLEWARE-10](mobile-app-requests.md#us-rfid-middleware-10-process-asset-operation-requests-from-mobile-app) | Process Asset Operation Requests from Mobile App | Planned |
| [US-RFID-MIDDLEWARE-11](mobile-app-requests.md#us-rfid-middleware-11-queue-mobile-app-requests-for-backend-processing) | Queue Mobile App Requests for Backend Processing | Planned |
| [US-RFID-MIDDLEWARE-12](mobile-app-requests.md#us-rfid-middleware-12-handle-mobile-app-offline-synchronization) | Handle Mobile App Offline Synchronization | Planned |
| [US-RFID-MIDDLEWARE-13](mobile-app-requests.md#us-rfid-middleware-13-provide-mobile-app-request-status-updates) | Provide Mobile App Request Status Updates | Planned |
| [US-RFID-MIDDLEWARE-20](vehicle-movement-data-processing.md) | Vehicle Movement Data Processing | Implemented |
| [US-RFID-MIDDLEWARE-21](asset-movement-data-processing.md) | Asset Movement Data Processing | Partially Implemented |
| [US-RFID-MIDDLEWARE-22](schedule-activity-data-processing.md) | Schedule Activity Data Processing | Planned |
| [US-RFID-MID-30](event-type-classification.md) | Event Type Classification | Planned |

## Implementation Status Summary

The RFID middleware implementation currently focuses on the core functionality:
1. MQTT subscription for receiving RFID events from readers
2. Redis-based deduplication of events
3. JSON conversion and normalization
4. Celery task queuing via RabbitMQ
5. Vehicle and asset movement data processing

The following features are planned for future implementation:
1. Schema versioning and payload compression
2. Dead letter queue and message throttling
3. Mobile app integration
4. Schedule activity data processing
5. Advanced data enrichment and validation
6. Event type classification for proper routing