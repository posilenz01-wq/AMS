# RFID Implementation Architecture

This document provides an architectural overview of the RFID implementation, showing how the different components interact and the data flow through the system.

## System Architecture Diagram

```mermaid
graph TD
    subgraph "Edge Devices"
        A1[Fixed RFID Reader] --> B
        A2[Handheld RFID Reader] --> B
        B[Edge Device Software]
        M[Mobile Application] <--> A2
    end

    subgraph "Middleware Layer"
        C[MQTT Subscriber]
        D[Redis Deduplication]
        E[Data Normalization]
        F[JSON Converter]
        G1[Event Classification]
        G2[Event Routing]
        G3[RabbitMQ Broker]
        G4[Async Worker]
        G5[Dead Letter Queue]
        N[Mobile Request Processor]
        O[Vehicle Movement Processing]
        P[Asset Movement Processing]
        Q[Schedule Activity Processing]
        
        C --> D
        D --> E
        E --> F
        F --> G1
        G1 --> G2
        G2 --> G3
        G3 --> G4
        G4 -->|AsyncAPIClient| H
        G4 --> G5
        G5 -->|Retry| G3
        N --> F
        O --> F
        P --> F
        Q --> F
    end

    subgraph "Django Integration"
        H[Django REST API]
        I[Event Processor]
        J[Asset Record Manager]
        K[Workflow Engine]
        L[Reporting & Analytics]
        R[Reader Management]
        S[Vehicle Management]
        T[Movement Tracking]
        U[Force Completion Handling]
        V[Location Hierarchy Matching]
        
        H --> I
        I --> J
        I --> K
        I --> T
        J --> L
        K --> L
        R --> L
        S --> T
        T --> L
        U --> T
        V --> T
    end
    
    B -->|MQTT Messages| C
    M -->|Asset Operations| N
    G3 -->|HTTP POST| H
    K -->|Status Updates| N
    N -->|Status| M

    style A1 fill:#d0e0ff,stroke:#0066cc
    style A2 fill:#d0e0ff,stroke:#0066cc
    style B fill:#d0e0ff,stroke:#0066cc
    style M fill:#d0e0ff,stroke:#0066cc
    
    style C fill:#ffe0b2,stroke:#ff9800
    style D fill:#ffe0b2,stroke:#ff9800
    style E fill:#ffe0b2,stroke:#ff9800
    style F fill:#ffe0b2,stroke:#ff9800
    style G1 fill:#ffe0b2,stroke:#ff9800
    style G2 fill:#ffe0b2,stroke:#ff9800
    style G3 fill:#ffe0b2,stroke:#ff9800
    style G4 fill:#ffe0b2,stroke:#ff9800
    style N fill:#ffe0b2,stroke:#ff9800
    style O fill:#ffe0b2,stroke:#ff9800
    style P fill:#ffe0b2,stroke:#ff9800
    style Q fill:#ffe0b2,stroke:#ff9800
    
    style H fill:#c8e6c9,stroke:#4caf50
    style I fill:#c8e6c9,stroke:#4caf50
    style J fill:#c8e6c9,stroke:#4caf50
    style K fill:#c8e6c9,stroke:#4caf50
    style L fill:#c8e6c9,stroke:#4caf50
    style R fill:#c8e6c9,stroke:#4caf50
    style S fill:#c8e6c9,stroke:#4caf50
    style T fill:#c8e6c9,stroke:#4caf50
    style U fill:#c8e6c9,stroke:#4caf50
    style V fill:#c8e6c9,stroke:#4caf50
```

## Component Descriptions

### Edge Devices
- **Fixed RFID Reader**: Physical hardware devices installed at entry/exit points to monitor vehicle check-in/check-out
- **Handheld RFID Reader**: Mobile RFID readers used with the mobile app for field operations
- **Edge Device Software**: Software running on or connected to the readers that configures the devices, implements the SDK (US-RFID-EDGE-02), and transmits data to middleware (US-RFID-EDGE-03)
- **Mobile Application**: App running on mobile devices that integrates with handheld RFID readers (US-RFID-EDGE-10) to initiate asset operations like transfer (US-RFID-EDGE-11), disposal (US-RFID-EDGE-12), and audit (US-RFID-EDGE-13)

### Middleware Layer
- **MQTT Subscriber**: Subscribes to MQTT topics and receives RFID data from edge devices
- **Redis Deduplication**: Uses Redis to remove duplicate tag reads within a configurable time window (US-RFID-MID-01)
- **Data Normalization**: Standardizes data formats and enriches with additional context (US-RFID-MID-01)
- **JSON Converter**: Transforms processed data into JSON format for consumption (US-RFID-MID-02)
- **Event Classification**: Classifies events as movement, location verification, or handheld scan based on reader and event type (US-RFID-MID-30)
- **Event Routing**: Routes events to appropriate queues based on classification
- **RabbitMQ Broker**: Message broker that stores and routes messages between components
- **Async Worker**: Processes events asynchronously using aio-pika and sends data to Django REST API
- **Dead Letter Queue**: Handles failed message processing with retry mechanism
- **Mobile Request Processor**: Handles requests from the mobile application for asset operations (US-RFID-MIDDLEWARE-10, US-RFID-MIDDLEWARE-11)
- **Vehicle Movement Data Processing**: Processes vehicle movement data from RFID readers (US-RFID-MIDDLEWARE-20)
- **Asset Movement Data Processing**: Processes asset movement data from RFID readers (US-RFID-MIDDLEWARE-21)
- **Schedule Activity Data Processing**: Processes schedule activity data from RFID readers (US-RFID-MIDDLEWARE-22)

### Django Integration
- **Django REST API**: Receives HTTP POST requests from Async workers and processes RFID events (US-RFID-DJANGO-01)
- **Event Processor**: Associates RFID events with system records and determines required actions (US-RFID-DJANGO-02)
- **Asset Record Manager**: Updates asset records based on RFID data (US-RFID-DJANGO-03)
- **Workflow Engine**: Completes workflows based on RFID events (US-RFID-DJANGO-04)
- **Reader Management**: Manages RFID reader registration and configuration (US-RFID-DJANGO-30, US-RFID-DJANGO-31, US-RFID-DJANGO-32)
- **Vehicle Management**: Manages vehicle registration and RFID tag association (US-RFID-DJANGO-33, US-RFID-DJANGO-34, US-RFID-DJANGO-35)
- **Movement Tracking**: Configures and automates asset movement tracking (US-RFID-DJANGO-36, US-RFID-DJANGO-37)
- **Force Completion Handling**: Handles manual completion of transfers when automatic scanning fails (US-RFID-DJANGO-20)
- **Location Hierarchy Matching**: Matches RFID scan locations with asset transfer locations (US-RFID-DJANGO-21)
- **Transfer Request Validation**: Validates asset transfer requests with RFID tracking (US-RFID-DJANGO-22)
- **Movement History Tracking**: Maintains comprehensive history of asset and vehicle movements (US-RFID-DJANGO-23)
- **Reporting & Analytics**: Provides insights and reports on RFID data (US-RFID-DJANGO-27, US-RFID-DJANGO-28, US-RFID-DJANGO-29)

## Data Flow

### Fixed Reader Flow
1. Fixed RFID readers scan vehicle tags at entry/exit points
2. Edge device software publishes MQTT messages with metadata (timestamp, location, device ID)
3. Middleware MQTT subscriber receives messages and passes to Redis for deduplication (US-RFID-MID-01)
4. Middleware normalizes and converts data to JSON format (US-RFID-MID-02)
5. Middleware classifies events based on reader and event type (US-RFID-MID-30)
6. Middleware routes events to appropriate queues based on classification
7. Async worker processes events and sends HTTP POST requests to Django REST API
7. Django Integration processes the requests and matches vehicle EPC-ID with open asset transfers (US-RFID-DJANGO-02, US-RFID-DJANGO-14)
8. Django Integration updates transfer status based on vehicle movement (US-RFID-DJANGO-03)
9. Reporting and analytics provide insights on the processed data (US-RFID-DJANGO-27, US-RFID-DJANGO-28)

### Mobile App Flow
1. Field personnel use the mobile app with connected handheld RFID reader (US-RFID-EDGE-10)
2. Mobile app allows scanning of asset tags and initiating operations (US-RFID-EDGE-11, US-RFID-EDGE-12, US-RFID-EDGE-13)
3. Mobile app sends operation requests to middleware (US-RFID-MIDDLEWARE-10)
4. Middleware processes requests and routes them to appropriate queues (US-RFID-MIDDLEWARE-11)
5. Async worker processes requests and sends HTTP POST requests to Django REST API
6. Django Integration processes the operations, updates asset records (US-RFID-DJANGO-03) and completes workflows (US-RFID-DJANGO-04)
7. Status updates are sent back through middleware to the mobile app (US-RFID-MIDDLEWARE-13)
8. Mobile app displays operation status to field personnel

## Implementation Considerations

### Modularity
The three-tier architecture allows for independent development and deployment of each component:
- Edge devices can be implemented and tested with a simulated middleware
- Middleware can be developed with simulated edge devices and a test message queue
- Django Integration components can be implemented with manually posted data for testing
- Mobile app can be developed with mock middleware responses

### Component Organization
The implementation is distributed across three main components:
- **RFID Edge Device**: Contains the hardware-related implementation for reader configuration, SDK integration, and data transmission
- **RFID Middleware**: Contains the MQTT subscriber, Redis deduplication, event classification, event routing, async worker, and API client implementation
- **RFID Django Integration**: Contains the backend implementation for reader management, vehicle management, movement tracking, reporting, and integration with transfers and activities

### Scalability
- Multiple edge devices can feed into the middleware via MQTT
- Middleware can be scaled horizontally to handle increased load
- Redis provides efficient deduplication for high-volume tag reads
- RabbitMQ provides buffering during peak loads
- Async workers can be scaled independently to process more events
- Event classification and routing provides efficient processing paths
- Dead letter queue with retry mechanism ensures reliable processing
- Django API can be scaled independently with multiple instances
- Mobile app requests can be processed in parallel

### Reliability
- Edge devices can operate in offline mode and buffer data
- Mobile app supports offline operation with later synchronization
- RabbitMQ ensures no data loss during processing
- Redis provides reliable deduplication even during high load
- Async worker with retry mechanism ensures delivery to Django API
- Dead letter queue captures failed messages for later analysis
- Idempotent processing in Django prevents duplicate processing

### Security
- Edge devices authenticate to middleware
- Mobile app uses secure authentication
- Secure data transmission between components
- Role-based access control for configuration and monitoring