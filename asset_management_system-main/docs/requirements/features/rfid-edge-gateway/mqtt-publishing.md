# MQTT Publishing Features

## Overview
The RFID Edge Gateway publishes tag data to an MQTT broker, allowing for real-time data integration with other systems. It handles connection management, message formatting, and delivery guarantees.

## Features

### [F-MQTT-01]: MQTT Broker Connection
**Description:** Connect to an MQTT broker using configured settings
**User Story:** As a system administrator, I want the edge gateway to connect to an MQTT broker so that tag data can be published to other systems
**Acceptance Criteria:**
- Gateway connects to MQTT broker using configured host, port, username, and password
- Connection status is monitored and displayed in the web interface
- Connection failures are detected and logged
- Automatic reconnection is attempted with exponential backoff
- TLS/SSL is supported for secure connections
- Connection events are logged with appropriate detail

### [F-MQTT-02]: Tag Data Publishing
**Description:** Publish tag data to MQTT topics in a standardized format
**User Story:** As a system administrator, I want the edge gateway to publish tag data to MQTT topics so that other systems can process the data
**Acceptance Criteria:**
- Gateway publishes tag data to MQTT topics in the format:
  ```
  rfid/<organization_id>/<reader_id>/tags
  ```
- Published messages include:
  - Organization ID
  - Reader ID
  - EPC (Electronic Product Code)
  - RSSI (signal strength)
  - Timestamp
- Messages are published in JSON format
- Messages are published with configurable QoS level
- Publication failures are detected and logged
- Failed publications are retried with exponential backoff

### [F-MQTT-03]: Message Formatting
**Description:** Format MQTT messages in a standardized JSON structure
**User Story:** As a developer, I want the edge gateway to format MQTT messages in a standardized structure so that they can be easily processed by other systems
**Acceptance Criteria:**
- Messages are formatted in JSON with the following structure:
  ```json
  {
    "org_id": "<organization_id>",
    "reader_id": "<id>",
    "epc": "<epc_code>",
    "rssi": -62,
    "timestamp": "2025-10-29T12:00:00Z"
  }
  ```
- Timestamps are in ISO 8601 format
- Message format is consistent across all readers
- Message schema is documented
- Message validation is performed before publishing
- Invalid messages are logged and not published

### [F-MQTT-04]: Topic Management
**Description:** Manage MQTT topics for different types of data
**User Story:** As a system administrator, I want the edge gateway to publish different types of data to different MQTT topics so that they can be processed appropriately
**Acceptance Criteria:**
- Gateway publishes tag data to the topic `rfid/<organization_id>/<reader_id>/tags`
- Gateway publishes reader status to the topic `rfid/<organization_id>/<reader_id>/status`
- Gateway publishes gateway status to the topic `rfid/<organization_id>/gateway/status`
- Topic structure is configurable
- Topic prefixes are configurable
- Topic structure is documented
- Topic subscriptions are logged

### [F-MQTT-05]: Quality of Service Management
**Description:** Configure and manage MQTT Quality of Service (QoS) levels
**User Story:** As a system administrator, I want to configure MQTT QoS levels so that message delivery guarantees can be adjusted based on requirements
**Acceptance Criteria:**
- Gateway supports QoS levels 0, 1, and 2
- QoS level is configurable per topic
- Default QoS level is 1 (at least once delivery)
- QoS level is included in configuration
- QoS level changes are logged
- QoS level is displayed in the web interface

### [F-MQTT-06]: Message Batching
**Description:** Batch multiple tag reads into a single MQTT message
**User Story:** As a system administrator, I want the edge gateway to batch multiple tag reads into a single MQTT message so that network traffic is reduced
**Acceptance Criteria:**
- Gateway can batch multiple tag reads into a single MQTT message
- Batch size is configurable
- Batch timeout is configurable
- Batching can be enabled or disabled
- Batching status is displayed in the web interface
- Batch statistics are logged
- Batched messages include all individual tag data

### [F-MQTT-07]: Offline Operation
**Description:** Store messages locally when MQTT broker is unavailable
**User Story:** As a system administrator, I want the edge gateway to store messages locally when the MQTT broker is unavailable so that no data is lost
**Acceptance Criteria:**
- Gateway detects when MQTT broker is unavailable
- Messages are stored locally when broker is unavailable
- Messages are published when broker becomes available again
- Local storage size is configurable
- Oldest messages are discarded when storage is full
- Storage status is displayed in the web interface
- Storage events are logged