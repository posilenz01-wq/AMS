# Asset Management System - DevOps Infrastructure Guide

## Executive Summary

This document provides a comprehensive overview of the Asset Management System's infrastructure, deployment architecture, technology stack, and cost analysis for client reproduction in their environment.

## Table of Contents

1. [System Architecture Overview](#system-architecture-overview)
2. [Technology Stack](#technology-stack)
3. [Azure Resources](#azure-resources)
4. [Infrastructure Components](#infrastructure-components)
5. [Deployment Architecture](#deployment-architecture)
6. [Cost Analysis](#cost-analysis)
7. [Reproduction Guide](#reproduction-guide)
8. [NGINX Ingress Controller Management](#nginx-ingress-controller-management)
9. [Monitoring and Maintenance](#monitoring-and-maintenance)

## System Architecture Overview

The Asset Management System is deployed using a modern cloud-native architecture on Microsoft Azure, leveraging containerization and Kubernetes orchestration for scalability and reliability.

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
        D[Ingress Controller]
        E[Frontend Pods<br/>React + Nginx]
        F[Backend Pods<br/>Django + Gunicorn]
        G[Celery Workers]
        H[Celery Beat Scheduler]
    end
    
    subgraph "Data Layer"
        J[(PostgreSQL<br/>Primary Database)]
        L[(Redis<br/>Cache & Message Broker)]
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
    
    A --> C
    B --> C
    C --> D
    D --> E
    D --> F
    E --> F
    F --> G
    F --> H
    
    F --> J
    F --> L
    G --> L
    H --> L
    
    E --> M
    F --> M
    F --> N
    F --> O
    F --> P
    
    F --> Q
    F --> R
```

## Technology Stack

### Frontend Technologies
- **React 18+** with TypeScript for modern UI development
- **Material-UI (MUI)** for enterprise-ready components
- **Redux Toolkit** for state management
- **Vite** as build tool for fast development
- **Nginx** for serving static files and reverse proxy

### Backend Technologies
- **Django 4.2+** with Python 3.10+ for robust web framework
- **Django REST Framework** for API development
- **Celery** for background task processing
- **Django Channels** for WebSocket real-time communication
- **Gunicorn** as WSGI server

### Database Technologies
- **PostgreSQL 16** as primary relational database
- **Redis 7** for caching and message brokering

### Infrastructure Technologies
- **Docker** for containerization
- **Kubernetes** for container orchestration
- **Terraform** for Infrastructure as Code
- **GitHub Actions** for CI/CD pipeline

### External Integrations
- **Auth0** for authentication and user management
- **RFID Hardware** integration for asset tracking

## Azure Resources

### Core Infrastructure Resources

#### 1. Azure Kubernetes Service (AKS)
- **Cluster Name**: `aks-assetmgmt-****`
- **Kubernetes Version**: 1.30.12
- **Node Configuration**:
  - VM Size: Standard_D2s_v3 (2 vCPU, 8GB RAM)
  - Node Count: 2 (auto-scaling: 1-5 nodes)
  - OS Disk: 128GB Managed SSD
- **Network Configuration**:
  - Network Plugin: Azure CNI
  - Network Policy: Azure
  - Service CIDR: 172.16.0.0/16
  - DNS Service IP: 172.16.0.10

#### 2. Azure Container Registry (ACR)
- **Registry Name**: `acrassetmgmt****`
- **SKU**: Standard
- **Features**:
  - Retention Policy: 7 days for untagged manifests
  - Geo-replication: Disabled (can be enabled for Premium SKU)
  - Admin User: Disabled (using service principal)

#### 3. Azure Storage Account
- **Account Name**: `stassetmgmt****`
- **Performance Tier**: Standard
- **Replication**: LRS (Locally Redundant Storage)
- **Access Tier**: Hot
- **Features**:
  - Blob soft delete: 7 days retention
  - Container soft delete: 7 days retention
  - File share quota: 100GB

#### 4. Azure Virtual Network
- **VNet Name**: `vnet-assetmgmt-****`
- **Address Space**: 10.0.0.0/16
- **Subnets**:
  - AKS Nodes: 10.0.1.0/24
  - Private Endpoints: 10.0.2.0/24

#### 5. Azure Log Analytics Workspace
- **Workspace Name**: `log-assetmgmt-****-aks`
- **SKU**: PerGB2018
- **Retention**: 30 days
- **Purpose**: AKS monitoring and logging

### Additional Resources (Not Managed by Terraform)
- **PostgreSQL Database**: Managed separately
- **Redis Cache**: Managed separately
- **Azure Key Vault**: Referenced but not currently provisioned

## Infrastructure Components

### Kubernetes Workloads

#### Frontend Deployment
```yaml
# 2 replicas of React application
# Resources: 256Mi memory, 100m CPU (requests)
# Resources: 512Mi memory, 200m CPU (limits)
# Horizontal Pod Autoscaler: 2-10 replicas based on CPU/Memory
```

#### Backend Deployment
```yaml
# 2 replicas of Django application
# Resources: 512Mi memory, 250m CPU (requests)
# Resources: 1Gi memory, 500m CPU (limits)
# Init container for database migrations
```

#### Celery Workers
```yaml
# 2 replicas for background task processing
# Resources: 256Mi memory, 100m CPU (requests)
# Resources: 512Mi memory, 300m CPU (limits)
# Concurrency: 4 workers per pod
```

#### Celery Beat Scheduler
```yaml
# 1 replica for task scheduling
# Resources: 128Mi memory, 50m CPU (requests)
# Resources: 256Mi memory, 100m CPU (limits)
```

### Database Deployments

#### PostgreSQL
```yaml
# 1 replica (StatefulSet recommended for production)
# Resources: 256Mi memory, 250m CPU (requests)
# Resources: 1Gi memory, 500m CPU (limits)
# Persistent Volume: Default storage class
```

#### Redis
```yaml
# 1 replica for caching and message broker
# Resources: 256Mi memory, 200m CPU (requests)
# Resources: 512Mi memory, 400m CPU (limits)
# Persistence enabled with appendonly
```

### Networking Configuration

#### Ingress Configuration
- **Ingress Controller**: NGINX Ingress Controller
- **Version**: controller-v1.3.0 (configurable)
- **Installation Method**: Direct kubectl apply or Helm chart
- **TLS Termination**: Enabled with Let's Encrypt
- **Domain**: your-domain.example.com
- **Routes**:
  - `/` → Frontend Service
  - `/backend/*` → Backend Service

**Installation Command**:
```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.3.0/deploy/static/provider/cloud/deploy.yaml
```

**Key Features**:
- LoadBalancer service type for cloud environments
- SSL redirect enabled
- Rewrite target configuration for backend API routes
- Admission webhooks for validation
- Resource limits: 500m CPU, 512Mi memory

#### Service Configuration
- **Frontend Service**: ClusterIP on port 80
- **Backend Service**: ClusterIP on port 8000
- **Database Services**: ClusterIP on respective ports

## Deployment Architecture

### CI/CD Pipeline

The deployment uses GitHub Actions with the following stages:

#### 1. Change Detection
- Detects changes in frontend, backend, or infrastructure
- Optimizes builds by only building changed components

#### 2. Build Stage
- **Frontend**: Docker build with Vite optimization
- **Backend**: Multi-stage Docker build with Python dependencies
- **Image Tagging**: Branch-based tagging (main, develop)

#### 3. Deployment Stage
- **Development**: Auto-deploy on develop branch
- **Production**: Manual approval required for main branch
- **Strategy**: Rolling updates with zero downtime

#### 4. Post-Deployment
- Health checks and smoke tests
- Cleanup of old container images (keep last 10)

### Environment Configuration

#### Development Environment
- **Namespace**: development
- **Replicas**: Minimal for cost optimization
- **Resources**: Lower limits for development workloads
- **Monitoring**: Basic logging and metrics

#### Production Environment
- **Namespace**: production
- **Replicas**: Higher for availability and performance
- **Resources**: Production-grade resource allocation
- **Monitoring**: Comprehensive monitoring and alerting
- **Backup**: Automated backup strategies

## Cost Analysis

### Monthly Cost Breakdown (USD)

#### Azure Kubernetes Service
- **AKS Cluster Management**: $0 (Free tier)
- **Worker Nodes (2x Standard_D2s_v3)**:
  - Compute: ~$140/month
  - Storage (OS Disks): ~$25/month
- **Load Balancer**: ~$20/month
- **Total AKS**: ~$185/month

#### Azure Container Registry
- **Standard SKU**: ~$20/month
- **Storage (estimated 10GB)**: ~$2/month
- **Total ACR**: ~$22/month

#### Azure Storage Account
- **Standard LRS**: ~$5/month (for 100GB)
- **Transactions**: ~$2/month
- **Total Storage**: ~$7/month

#### Azure Virtual Network
- **VNet**: Free
- **Private Endpoints**: ~$7/month (if used)
- **Total Networking**: ~$7/month

#### Azure Log Analytics
- **Data Ingestion (5GB/month)**: ~$12/month
- **Data Retention (30 days)**: ~$3/month
- **Total Monitoring**: ~$15/month

#### External Services
- **Auth0**: ~$23/month (Essential plan for 1000 MAU)
- **Domain/DNS**: ~$2/month
- **Total External**: ~$25/month

### Total Monthly Cost Estimate
- **Base Infrastructure**: ~$261/month
- **With High Availability**: ~$400/month (additional nodes, premium services)
- **Annual Cost**: ~$3,132 - $4,800/year

### Cost Optimization Recommendations
1. **Use Azure Reserved Instances**: 30-40% savings on compute
2. **Implement Auto-scaling**: Scale down during off-hours
3. **Use Spot Instances**: For non-critical workloads (up to 90% savings)
4. **Optimize Storage**: Use appropriate storage tiers
5. **Monitor and Right-size**: Regular resource utilization review

## Reproduction Guide

### Prerequisites
1. **Azure Subscription** with appropriate permissions
2. **Azure CLI** installed and configured
3. **Terraform** (>= 1.0) installed
4. **kubectl** installed
5. **Docker** installed
6. **GitHub Account** for CI/CD

### Step 1: Infrastructure Provisioning

```bash
# Clone the repository
git clone <repository-url>
cd asset_management_system/Infrastructure/IaC/terraform

# Copy and customize variables
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your specific values

# Initialize and deploy infrastructure
terraform init
terraform plan
terraform apply
```

### Step 2: Configure kubectl

```bash
# Get AKS credentials
az aks get-credentials --resource-group rg-assetmgmt-**** --name aks-assetmgmt-****
```

### Step 3: Install NGINX Ingress Controller

The NGINX Ingress Controller is required for routing external traffic to your applications. Install it before deploying the applications:

#### Option 1: Using the Installation Script (Recommended)

```bash
cd ../kubernetes/ingress

# Install NGINX Ingress Controller
./install-ingress-controller.sh install

# Verify installation
./install-ingress-controller.sh verify
```

#### Option 2: Direct kubectl Installation

```bash
# Install NGINX Ingress Controller directly
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.3.0/deploy/static/provider/cloud/deploy.yaml

# Wait for the controller to be ready
kubectl wait --for=condition=available deployment/ingress-nginx-controller -n ingress-nginx --timeout=300s

# Verify installation
kubectl get pods -n ingress-nginx
kubectl get services -n ingress-nginx
```

#### Ingress Controller Configuration

The ingress controller can be customized using the values file:

```bash
# View current configuration
cat ingress-nginx-values.yaml

# For advanced configurations, you can use Helm instead:
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm repo update
helm install ingress-nginx ingress-nginx/ingress-nginx -f ingress-nginx-values.yaml -n ingress-nginx --create-namespace
```

### Step 4: Deploy Applications

```bash
cd ../kubernetes

# Deploy to development environment (ingress controller will be installed automatically)
./deploy-unified.sh development deploy

# Deploy to production environment (ingress controller will be installed automatically)
./deploy-unified.sh production deploy

# If ingress controller is already installed, skip the installation step
SKIP_INGRESS_INSTALL=true ./deploy-unified.sh production deploy
```

**Note**: The deployment script now automatically checks for and installs the NGINX Ingress Controller if it's not already present. You can skip this step by setting `SKIP_INGRESS_INSTALL=true`.

### Step 5: Configure CI/CD

Set up the following GitHub Secrets:
- `AZURE_CREDENTIALS`: Service principal JSON
- `AZURE_SUBSCRIPTION_ID`: Azure subscription ID
- `AZURE_CONTAINER_REGISTRY`: ACR login server
- `AZURE_ACR_USERNAME`: ACR username
- `AZURE_ACR_PASSWORD`: ACR password
- `AZURE_RESOURCE_GROUP`: Resource group name
- `AZURE_AKS_CLUSTER`: AKS cluster name

### Step 6: Configure External Services

#### Auth0 Setup
1. Create Auth0 account and application
2. Configure callback URLs and CORS settings
3. Update environment variables in Kubernetes secrets

#### Domain Configuration
1. Configure DNS for your domain
2. Update ingress configuration with your domain
3. Configure SSL certificates

## NGINX Ingress Controller Management

### Installation Methods

The Asset Management System supports multiple methods for installing the NGINX Ingress Controller:

#### Method 1: Automated Installation (Recommended)
The deployment script automatically installs the ingress controller if not present:

```bash
# Automatic installation during deployment
./deploy-unified.sh production deploy

# Skip ingress installation if already present
SKIP_INGRESS_INSTALL=true ./deploy-unified.sh production deploy
```

#### Method 2: Standalone Installation Script
Use the dedicated installation script for more control:

```bash
# Navigate to ingress directory
cd Infrastructure/IaC/kubernetes/ingress

# Install with default settings
./install-ingress-controller.sh install

# Install specific version
INGRESS_NGINX_VERSION=controller-v1.4.0 ./install-ingress-controller.sh install

# Install for specific cloud provider
CLOUD_PROVIDER=azure ./install-ingress-controller.sh install

# Verify installation
./install-ingress-controller.sh verify

# Uninstall if needed
./install-ingress-controller.sh uninstall
```

#### Method 3: Direct kubectl Command
For quick installations or CI/CD pipelines:

```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.3.0/deploy/static/provider/cloud/deploy.yaml
```

### Configuration Options

#### Environment Variables
- `INGRESS_NGINX_VERSION`: Controller version (default: controller-v1.3.0)
- `CLOUD_PROVIDER`: Target platform (cloud, baremetal, aws, gce, azure)
- `SKIP_INGRESS_INSTALL`: Skip installation in deployment script

#### Supported Cloud Providers
- **cloud**: Generic cloud provider (default)
- **aws**: Amazon Web Services
- **gce**: Google Cloud Engine
- **azure**: Microsoft Azure
- **baremetal**: On-premises installations

### Troubleshooting

#### Common Issues

**1. Ingress Controller Not Ready**
```bash
# Check pod status
kubectl get pods -n ingress-nginx

# Check logs
kubectl logs -n ingress-nginx deployment/ingress-nginx-controller

# Check service status
kubectl get svc -n ingress-nginx
```

**2. LoadBalancer Pending**
```bash
# Check service events
kubectl describe svc ingress-nginx-controller -n ingress-nginx

# For cloud providers, ensure proper permissions and quotas
```

**3. SSL/TLS Issues**
```bash
# Check ingress resource
kubectl describe ingress frontend-ingress -n production

# Check certificate status
kubectl get certificates -n production

# Check cert-manager logs (if using cert-manager)
kubectl logs -n cert-manager deployment/cert-manager
```

**4. Routing Issues**
```bash
# Test ingress controller directly
kubectl port-forward -n ingress-nginx svc/ingress-nginx-controller 8080:80

# Check ingress class
kubectl get ingressclass

# Verify ingress annotations
kubectl get ingress -n production -o yaml
```

#### Health Checks

```bash
# Check ingress controller health
kubectl get pods -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx

# Check ingress resources
kubectl get ingress --all-namespaces

# Test connectivity
curl -H "Host: your-domain.com" http://EXTERNAL-IP/
```

### Maintenance Tasks

#### Regular Maintenance
- Monitor ingress controller logs for errors
- Check LoadBalancer external IP stability
- Verify SSL certificate renewal
- Review ingress resource configurations

#### Updates and Upgrades
```bash
# Check current version
kubectl get deployment ingress-nginx-controller -n ingress-nginx -o jsonpath='{.metadata.labels.app\.kubernetes\.io/version}'

# Upgrade to new version
INGRESS_NGINX_VERSION=controller-v1.4.0 ./install-ingress-controller.sh install

# Verify upgrade
./install-ingress-controller.sh verify
```

## Monitoring and Maintenance

### Monitoring Stack
- **Azure Monitor**: Infrastructure monitoring
- **Container Insights**: AKS monitoring
- **Application Insights**: Application performance monitoring
- **Log Analytics**: Centralized logging

### Key Metrics to Monitor
- **Infrastructure**: CPU, Memory, Disk, Network utilization
- **Application**: Response times, error rates, throughput
- **Database**: Connection counts, query performance
- **Business**: Active users, asset operations, RFID events

### Maintenance Tasks

#### Daily
- Monitor system health and alerts
- Review application logs for errors
- Check backup status

#### Weekly
- Review resource utilization and scaling
- Update security patches
- Performance optimization review

#### Monthly
- Cost analysis and optimization
- Security audit and compliance check
- Disaster recovery testing
- Documentation updates

### Backup and Disaster Recovery

#### Database Backups
- **PostgreSQL**: Daily automated backups with 30-day retention
- **Redis**: Persistence enabled with AOF

#### Application Backups
- **Container Images**: Stored in ACR with retention policy
- **Configuration**: Version controlled in Git
- **Secrets**: Backed up securely in Azure Key Vault

#### Disaster Recovery Plan
- **RTO (Recovery Time Objective)**: 4 hours
- **RPO (Recovery Point Objective)**: 1 hour
- **Failover Strategy**: Multi-region deployment (for critical environments)

### Security Considerations

#### Network Security
- **Private AKS cluster**: Recommended for production
- **Network Security Groups**: Restrictive rules
- **Private endpoints**: For storage and databases

#### Application Security
- **Container scanning**: Automated vulnerability scanning
- **Secret management**: Azure Key Vault integration
- **RBAC**: Role-based access control
- **TLS encryption**: End-to-end encryption

#### Compliance
- **Data protection**: GDPR compliance measures
- **Audit logging**: Comprehensive audit trails
- **Access controls**: Multi-factor authentication
- **Regular security assessments**: Penetration testing

## Conclusion

This infrastructure provides a robust, scalable, and cost-effective foundation for the Asset Management System. The architecture supports high availability, automatic scaling, and comprehensive monitoring while maintaining security best practices.

The estimated monthly cost of $261-400 provides excellent value for a production-ready system with enterprise-grade features. The modular design allows for easy scaling and customization based on specific requirements.

For successful reproduction, follow the step-by-step guide and ensure all prerequisites are met. Regular monitoring and maintenance will ensure optimal performance and security.

## Support and Contact

For technical support or questions regarding this infrastructure:
- Review the troubleshooting section in the main README
- Check Azure Monitor logs and alerts
- Contact the DevOps team with detailed error information

---

*Document Version: 1.0*  
*Last Updated: January 2024*  
*Next Review: Quarterly*