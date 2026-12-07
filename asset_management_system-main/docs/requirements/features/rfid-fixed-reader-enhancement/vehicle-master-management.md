# Vehicle Master Management Features

This document outlines the features related to the management of vehicles used in asset transfers with RFID tracking using the MQTT/RabbitMQ/Celery architecture.

## Feature List

### [F-RFR-05]: Vehicle Registration

**Description:** Functionality to register vehicles in the system with unique identifiers and basic information for use in asset transfers.

**User Story:** As an operations manager, I want to register vehicles with unique identifiers so that I can track assets being transported in these vehicles.

**Acceptance Criteria:**
- System supports registration of vehicles with unique identifiers
- System captures basic vehicle information (make, model, year, type)
- System assigns unique internal ID to each vehicle
- System validates registration information before saving
- System prevents duplicate vehicle registrations
- System provides search and filtering capabilities for vehicles

**Dependencies:** None
**Priority:** H - Essential for vehicle-based asset tracking

**Implementation:** This feature is implemented in the RFID Django Integration component as US-RFID-DJANGO-33: Vehicle Registration and Management.

### [F-RFR-06]: Vehicle RFID Tag Association

**Description:** Functionality to associate RFID tags with registered vehicles to enable automated tracking of vehicle movements.

**User Story:** As an operations manager, I want to associate RFID tags with vehicles so that I can automatically track their movements through RFID readers.

**Acceptance Criteria:**
- System allows association of RFID tags (EPC ID) with vehicles
- System validates RFID tag format and uniqueness
- System supports changing or updating tag associations
- System maintains history of tag associations
- System prevents association of the same tag to multiple vehicles
- System provides bulk tag association capabilities

**Dependencies:** F-RFR-05
**Priority:** H - Critical for automated vehicle tracking

**Implementation:** This feature is implemented in the RFID Django Integration component as US-RFID-DJANGO-34: Vehicle RFID Tag Association.

### [F-RFR-07]: Vehicle Master Data Management

**Description:** Comprehensive functionality for managing vehicle master data, including details, status, maintenance information, and operational parameters.

**User Story:** As a fleet manager, I want to maintain comprehensive vehicle master data so that I have complete information for operations and reporting.

**Acceptance Criteria:**
- System maintains detailed vehicle specifications
- System tracks vehicle operational status (active, maintenance, retired)
- System records vehicle capacity and load parameters
- System supports custom attributes for vehicles
- System enables bulk import/export of vehicle data
- System maintains vehicle documentation (registration, insurance)
- System provides audit trail of data changes

**Dependencies:** F-RFR-05
**Priority:** M - Important for comprehensive vehicle management

**Implementation:** This feature is implemented in the RFID Django Integration component as US-RFID-DJANGO-33: Vehicle Registration and Management.

## Component Organization

The implementation of these features is distributed across multiple components:

- **RFID Django Integration**: Contains the backend implementation for vehicle management (US-RFID-DJANGO-33), vehicle RFID tag association (US-RFID-DJANGO-34), and vehicle transfer integration (US-RFID-DJANGO-35).
- **RFID Edge Device**: Contains the hardware-related implementation for vehicle tag reading and MQTT message publishing.
- **RFID Middleware**: Contains the MQTT subscriber, Redis deduplication, Celery task queue, and Django REST API client implementation for processing vehicle movement data.

## Communication Architecture

The communication between components for vehicle tracking follows this flow:

1. Edge devices read vehicle RFID tags and publish data via MQTT protocol
2. Middleware subscribes to MQTT topics to receive vehicle tag data
3. Middleware deduplicates vehicle events using Redis within a configurable time window
4. Middleware enqueues processed vehicle events as Celery tasks via RabbitMQ
5. Celery workers process tasks and send vehicle data to Django REST API
6. Django backend processes the vehicle data and updates transfer statuses

This architecture provides several benefits for vehicle tracking:
- Lightweight MQTT protocol for efficient communication from edge devices
- Redis-based deduplication prevents duplicate vehicle movement processing
- Celery/RabbitMQ ensures reliable delivery of vehicle movement data
- Direct Django REST API integration for real-time transfer status updates
- Flower dashboard for monitoring vehicle movement processing