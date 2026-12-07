# RFID Reader Master Backend

This module implements the backend for the RFID Reader Master, which provides functionality for managing RFID readers, processing RFID data, and tracking asset movements. It serves as the final component in the RFID data flow pipeline, receiving processed events from the RFID middleware and integrating them with the asset management system.

## Features

- Reader registration and management
- Reader authentication and security
- Reader location assignment
- Reader-based reporting
- Asset movement tracking
- Middleware integration for RFID event processing
- Multi-tenant support for RFID operations
- Transaction-based processing with Celery

## Models

### Reader

The main model for RFID readers with the following key fields:

- `name`: The name of the reader
- `device_id`: The unique device ID of the reader
- `ip_address`: The IP address of the reader (optional)
- `port`: The port number of the reader (optional)
- `auth_key`: The encrypted authentication key for the reader
- `location`: The location where the reader is installed
- `reader_type`: The type of reader (ENTRY, EXIT, OTHER)
- `company`: The company that owns the reader

### ReaderAuthAttempt

Tracks authentication attempts for readers:

- `reader`: The reader being authenticated
- `device_id`: The device ID used for authentication
- `ip_address`: The IP address of the client
- `timestamp`: When the authentication attempt occurred
- `success`: Whether the authentication was successful
- `failure_reason`: The reason for failure (if applicable)

### AssetScan

Stores asset scan data from readers:

- `reader`: The reader that scanned the asset
- `asset`: The asset that was scanned
- `epc_id`: The EPC ID of the asset
- `timestamp`: When the scan occurred
- `is_vehicle`: Whether the asset is a vehicle
- `vehicle_type`: The type of vehicle (if applicable)

### ReaderActivityLog

Tracks reader activity:

- `reader`: The reader that generated the activity
- `activity_type`: The type of activity (CONNECT, DISCONNECT, AUTH_SUCCESS, AUTH_FAILURE, DATA_RECEIVED, ERROR)
- `timestamp`: When the activity occurred
- `details`: Additional details about the activity

### AssetMovement

Tracks asset movements based on reader scans:

- `asset`: The asset that moved
- `reader`: The reader that detected the movement
- `location`: The location where the movement occurred
- `timestamp`: When the movement occurred
- `movement_type`: The type of movement (ENTRY, EXIT, PRESENCE)

### RFIDTransaction

Stores RFID transactions received from the middleware:

- `id`: UUID for the transaction
- `tag_id`: The EPC ID of the tag
- `reader_id`: The ID of the reader that detected the tag
- `timestamp`: When the tag was detected
- `event_type`: The type of event (ENTRY, EXIT, INVENTORY, TRANSFER)
- `status`: The processing status (PENDING, QUEUED, PROCESSING, COMPLETED, FAILED)
- `company`: The company/tenant context for the transaction
- `raw_data`: The raw data received from the middleware
- `metadata`: Additional metadata about the transaction
- `api_source`: The source of the API request (RAW, TRANSFER, BATCH)
- `created_at`: When the transaction was created
- `updated_at`: When the transaction was last updated
- `error_message`: Error message if processing failed
- `retry_count`: Number of processing retry attempts

## System Integration

The RFID Reader Master Backend is the final component in a three-tier RFID system:

1. **RFID Edge Application**: Interfaces with physical RFID readers and publishes tag readings to MQTT topics.

2. **RFID Middleware**: Processes MQTT messages from edge devices and forwards them to this Django backend.

3. **Django Backend RFID Module** (this component): Receives processed data from the middleware, stores it as transactions, and integrates it with the asset management system.

### Data Flow

1. **Middleware → Django Backend**:
   - Middleware sends processed RFID events to Django API endpoints
   - Events are received by middleware integration views
   - Company/tenant context is extracted from headers or payload
   - Events are stored as RFIDTransaction records with PENDING status

2. **Transaction Processing**:
   - Scheduled Celery tasks find and process pending transactions
   - Transactions are processed within the appropriate tenant context
   - Processing includes:
     - Matching tags to assets
     - Updating asset locations
     - Recording asset movements
     - Generating notifications for relevant events

3. **Multi-tenant Support**:
   - All processing respects tenant boundaries
   - The `company_context` manager ensures operations are performed in the correct tenant database
   - Transactions are grouped by company for processing
   - Each company can have specific configuration settings

### Middleware Integration Endpoints

The backend provides the following endpoints for middleware integration:

1. **Raw Events Endpoint**:
   - URL: `/api/rfid/middleware/events/raw/`
   - Method: POST
   - Receives raw RFID events from the middleware
   - Creates RFIDTransaction records with api_source='raw'

2. **Transfer Events Endpoint**:
   - URL: `/api/rfid/middleware/events/transfer/`
   - Method: POST
   - Receives transfer events from the middleware
   - Creates RFIDTransaction records with api_source='transfer'

3. **Batch Events Endpoint**:
   - URL: `/api/rfid/middleware/events/batch/`
   - Method: POST
   - Receives batches of events from the middleware
   - Creates multiple RFIDTransaction records

## API Endpoints

### Reader Authentication and Security

#### Reader Authentication

- **URL**: `/api/readers/authenticate/`
- **Method**: POST
- **Description**: Authenticates a reader with its device ID and authentication key
- **Request Body**:
  ```json
  {
    "device_id": "READER-001",
    "auth_key": "your-auth-key"
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "reader_id": "123e4567-e89b-12d3-a456-426614174000",
    "reader_name": "Entry Reader 1",
    "reader_type": "ENTRY",
    "location_id": "123e4567-e89b-12d3-a456-426614174001"
  }
  ```

#### Generate Authentication Key

- **URL**: `/api/readers/{reader_id}/generate-key/`
- **Method**: POST
- **Description**: Generates a new authentication key for a reader
- **Request Body**:
  ```json
  {
    "expires_in_days": 30
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "auth_key": "your-new-auth-key",
    "created_at": "2025-10-22T05:00:00Z",
    "expires_at": "2025-11-21T05:00:00Z"
  }
  ```

#### Revoke Authentication Key

- **URL**: `/api/readers/{reader_id}/revoke-key/`
- **Method**: POST
- **Description**: Revokes an authentication key for a reader
- **Request Body**:
  ```json
  {
    "reason": "Security breach"
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "revoked_at": "2025-10-22T05:00:00Z",
    "revoked_reason": "Security breach"
  }
  ```

#### List Authentication Attempts

- **URL**: `/api/reader-auth-attempts/`
- **Method**: GET
- **Description**: Lists authentication attempts for all readers
- **Query Parameters**:
  - `reader`: Filter by reader ID
  - `device_id`: Filter by device ID
  - `ip_address`: Filter by IP address
  - `success`: Filter by success status
  - `start_date`: Filter by start date
  - `end_date`: Filter by end date
- **Response**: List of authentication attempts

#### List Authentication Attempts for a Reader

- **URL**: `/api/readers/{reader_id}/auth-attempts/`
- **Method**: GET
- **Description**: Lists authentication attempts for a specific reader
- **Query Parameters**:
  - `start_date`: Filter by start date
  - `end_date`: Filter by end date
  - `success`: Filter by success status
- **Response**: List of authentication attempts for the reader

### Reader Management

#### List Readers

- **URL**: `/api/readers/`
- **Method**: GET
- **Description**: Lists all readers
- **Query Parameters**:
  - `reader_type`: Filter by reader type
  - `is_active`: Filter by active status
  - `location`: Filter by location
  - `company`: Filter by company
  - `search`: Search by name, device ID, or IP address
- **Response**: List of readers

#### Create Reader

- **URL**: `/api/readers/`
- **Method**: POST
- **Description**: Creates a new reader
- **Request Body**:
  ```json
  {
    "name": "Entry Reader 1",
    "device_id": "READER-001",
    "ip_address": "192.168.1.100",
    "port": 8080,
    "location": "123e4567-e89b-12d3-a456-426614174001",
    "reader_type": "ENTRY",
    "company": "123e4567-e89b-12d3-a456-426614174002"
  }
  ```
- **Response**: The created reader

#### Retrieve Reader

- **URL**: `/api/readers/{reader_id}/`
- **Method**: GET
- **Description**: Retrieves a reader by ID
- **Response**: The reader details

#### Update Reader

- **URL**: `/api/readers/{reader_id}/`
- **Method**: PUT/PATCH
- **Description**: Updates a reader
- **Request Body**: Reader fields to update
- **Response**: The updated reader

#### Delete Reader

- **URL**: `/api/readers/{reader_id}/`
- **Method**: DELETE
- **Description**: Deletes a reader
- **Response**: 204 No Content

#### List Reader Activity Logs

- **URL**: `/api/readers/{reader_id}/activity-logs/`
- **Method**: GET
- **Description**: Lists activity logs for a reader
- **Query Parameters**:
  - `activity_type`: Filter by activity type
  - `start_date`: Filter by start date
  - `end_date`: Filter by end date
- **Response**: List of activity logs

#### Bulk Import Readers

- **URL**: `/api/readers/bulk-import/`
- **Method**: POST
- **Description**: Imports readers from a CSV or Excel file
- **Request Body**: Form data with a `file` field
- **Response**: Import results

### Reader Location Assignment

#### Get Location Hierarchy

- **URL**: `/api/locations/hierarchy/`
- **Method**: GET
- **Description**: Retrieves the complete location hierarchy
- **Response**: Hierarchical structure of locations

#### List Readers by Location

- **URL**: `/api/locations/{location_id}/readers/`
- **Method**: GET
- **Description**: Lists readers for a location and its descendants
- **Response**: List of readers

### Reader-based Reporting

#### List Asset Scans

- **URL**: `/api/asset-scans/`
- **Method**: GET
- **Description**: Lists asset scans
- **Query Parameters**:
  - `reader`: Filter by reader
  - `asset`: Filter by asset
  - `is_vehicle`: Filter by vehicle status
  - `vehicle_type`: Filter by vehicle type
  - `start_date`: Filter by start date
  - `end_date`: Filter by end date
  - `reader_type`: Filter by reader type
  - `include_other_readers`: Include readers of type OTHER
- **Response**: List of asset scans

#### Get Reader Scan Statistics

- **URL**: `/api/readers/{reader_id}/scan-statistics/`
- **Method**: GET
- **Description**: Retrieves scan statistics for a reader
- **Query Parameters**:
  - `start_date`: Filter by start date
  - `end_date`: Filter by end date
- **Response**:
  ```json
  {
    "total_scans": 100,
    "asset_count": 25,
    "vehicle_count": 5,
    "scans_by_hour": [...],
    "scans_by_day": [...]
  }
  ```

#### Export Asset Scans

- **URL**: `/api/asset-scans/export/`
- **Method**: GET
- **Description**: Exports asset scans in various formats
- **Query Parameters**:
  - `format`: Export format (csv, excel, pdf)
  - Other filter parameters as in List Asset Scans
- **Response**: File download

## Business Logic

The module includes business logic for:

- Processing asset scans from readers
- Tracking asset movements
- Matching asset movements with locations
- Generating reports on reader activity and asset movements
- Processing RFID transactions from middleware
- Matching RFID tags to assets
- Updating asset locations based on RFID events
- Handling multi-tenant operations

### Transaction Processing Flow

1. **Reception**: Events are received through the API endpoints and stored as transactions with "pending" status
2. **Scheduling**: A scheduled Celery task runs at configurable intervals to find pending transactions
3. **Queuing**: Pending transactions are marked as "queued" and sent to processing queues
4. **Processing**: Individual transactions are processed, with status updated to "processing" during execution
5. **Completion**: Successfully processed transactions are marked as "completed", failed ones as "failed"
6. **Monitoring**: A separate task monitors for stuck transactions and handles them appropriately

### Error Handling

The system includes comprehensive error handling:

- Automatic retries with exponential backoff for failed transactions
- Configurable maximum retry attempts
- Detailed error logging for troubleshooting
- Monitoring for stuck transactions

## Admin Interface

The module provides admin interfaces for:

- Managing readers
- Viewing authentication attempts
- Viewing asset scans
- Viewing reader activity logs
- Viewing asset movements
- Generating and revoking authentication keys
- Monitoring transaction processing

## Edge App Integration

The backend also provides endpoints for direct integration with the RFID Edge Application:

- **Edge App Authentication**: `/api/rfid/edge-app/authenticate/`
- **Reader Configuration**: `/api/rfid/edge-app/reader-configs/`

These endpoints allow the Edge App to authenticate and retrieve reader configurations directly from the backend, bypassing the middleware when necessary.

## Monitoring and Troubleshooting

The backend provides several tools for monitoring and troubleshooting:

1. **Transaction Logs**: All transactions are logged with detailed status information
2. **Processing Metrics**: Statistics on transaction processing performance
3. **Admin Interface**: Comprehensive admin views for monitoring and managing RFID components
4. **Error Reporting**: Detailed error reporting for failed transactions
5. **Tenant-specific Monitoring**: Monitoring tools respect tenant boundaries

## Security Considerations

The backend implements several security measures:

1. **API Authentication**: Optional authentication for middleware integration endpoints
2. **IP Restrictions**: Support for IP-based restrictions to only allow connections from trusted middleware servers
3. **Request Validation**: Comprehensive validation of incoming requests
4. **Tenant Isolation**: Strong isolation between tenant data
5. **Audit Logging**: Detailed logging of all RFID operations