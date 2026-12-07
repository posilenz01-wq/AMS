# Asset Management System - Architecture Diagram

## System Architecture Overview

```mermaid
graph TB
    subgraph "Client Layer"
        A[Web Browser] 
        B[Mobile App]
    end
    
    subgraph "Azure Load Balancer"
        C[Azure Load Balancer]
    end
    
    subgraph "Azure Kubernetes Service (AKS)"
        D[NGINX Ingress Controller]
        E[Frontend Pods<br/>React + Nginx<br/>2 replicas]
        F[Backend Pods<br/>Django + Gunicorn<br/>2 replicas]
        G[Celery Workers<br/>2 replicas]
        H[Celery Beat Scheduler<br/>1 replica]
    end
    
    subgraph "Data Layer"
        J[(PostgreSQL<br/>Primary Database<br/>1 replica)]
        L[(Redis<br/>Cache & Message Broker<br/>1 replica)]
    end
    
    subgraph "Azure Services"
        M[Azure Container Registry<br/>ACR]
        N[Azure Storage Account<br/>File Storage]
        O[Azure Key Vault<br/>Secrets Management]
        P[Azure Monitor<br/>Logging & Metrics]
    end
    
    subgraph "External Services"
        Q[Auth0<br/>Authentication]
        R[RFID Hardware<br/>Integration]
    end
    
    %% Client connections
    A --> C
    B --> C
    
    %% Load balancer to ingress
    C --> D
    
    %% Ingress routing
    D --> E
    D --> F
    
    %% Internal service communication
    E --> F
    F --> G
    F --> H
    
    %% Database connections
    F --> J
    F --> L
    G --> L
    H --> L
    
    %% Azure service connections
    E --> M
    F --> M
    F --> N
    F --> O
    F --> P
    
    %% External service connections
    F --> Q
    F --> R
    
    %% Styling
    classDef clientLayer fill:#e1f5fe
    classDef azureInfra fill:#fff3e0
    classDef aksLayer fill:#f3e5f5
    classDef dataLayer fill:#e8f5e8
    classDef azureServices fill:#fff8e1
    classDef externalServices fill:#fce4ec
    
    class A,B clientLayer
    class C azureInfra
    class D,E,F,G,H aksLayer
    class J,L dataLayer
    class M,N,O,P azureServices
    class Q,R externalServices
```

## Current Infrastructure Status

Based on your running pods, here's what's currently deployed:

### **Production Environment Status:**
- ✅ **Frontend**: 2 pods running (89 minutes uptime)
- ✅ **Backend**: 2 pods running (88-89 minutes uptime)  
- ✅ **Celery Workers**: 2 pods running (2d9h uptime)
- ✅ **Celery Beat**: 1 pod running (2d9h uptime)
- ✅ **PostgreSQL**: 1 pod running (2d9h uptime)
- ✅ **Redis**: 1 pod running (2d9h uptime)
- ✅ **NGINX Ingress**: 1 pod running (2d9h uptime)

### **System Health:**
- All pods are in `Running` status
- No failed restarts detected
- Infrastructure has been stable for 2+ days
- Recent deployments: Frontend/Backend updated ~90 minutes ago

## Component Details

### **Frontend Layer**
- **Technology**: React 18+ with TypeScript
- **Web Server**: Nginx for static file serving
- **Replicas**: 2 for high availability
- **Resources**: 256Mi-512Mi memory, 100m-200m CPU

### **Backend Layer**
- **Framework**: Django 4.2+ with Python 3.10+
- **API**: Django REST Framework
- **Server**: Gunicorn WSGI server
- **Replicas**: 2 for load distribution
- **Resources**: 512Mi-1Gi memory, 250m-500m CPU

### **Background Processing**
- **Celery Workers**: Handle async tasks (2 replicas)
- **Celery Beat**: Task scheduler (1 replica)
- **Message Broker**: Redis for task queuing

### **Data Storage**
- **PostgreSQL**: Primary application database
- **Redis**: Caching and message brokering

### **External Integrations**
- **Auth0**: User authentication and authorization
- **RFID Hardware**: Asset tracking integration
- **Azure Services**: Container registry, storage, monitoring

## Network Flow

1. **Client Requests** → Azure Load Balancer
2. **Load Balancer** → NGINX Ingress Controller
3. **Ingress Controller** → Routes to Frontend/Backend services
4. **Frontend** → Serves React application
5. **Backend** → Processes API requests
6. **Background Tasks** → Celery workers process async operations
7. **Data Persistence** → PostgreSQL, Redis

## No Restart Required

Your system appears to be running optimally:
- All services are healthy and responsive
- No error states or crash loops detected
- Recent deployments completed successfully
- Infrastructure has been stable for days

Unless you're experiencing specific issues, **no restart is necessary**.