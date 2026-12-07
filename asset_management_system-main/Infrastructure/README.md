# Asset Management System - Infrastructure as Code

This directory contains the complete Infrastructure as Code (IaC) setup for the Asset Management System on Microsoft Azure. The infrastructure is designed to be scalable, secure, and production-ready.

## 🏗️ Architecture Overview

The Asset Management System is deployed using a modern cloud-native architecture:

- **Frontend**: React application served by Nginx, deployed in Kubernetes
- **Backend**: Django REST API with Celery workers, deployed in Kubernetes
- **Container Registry**: Azure Container Registry (ACR) ✅ *Managed by Terraform*
- **Orchestration**: Azure Kubernetes Service (AKS) ✅ *Managed by Terraform*
- **Storage**: Azure Storage Account for media files ✅ *Managed by Terraform*
- **Secrets**: Azure Key Vault for secure secret management ✅ *Managed by Terraform*
- **Database**: Azure Database for PostgreSQL Flexible Server ❌ *Managed separately*
- **Cache**: Azure Cache for Redis ❌ *Managed separately*
- **Monitoring**: Azure Monitor, Application Insights, and Log Analytics ❌ *Managed separately*

## 🚫 Terraform Refactoring Notice

**IMPORTANT**: This Terraform configuration has been refactored by the DevOps team to manage only core infrastructure components:

### ✅ Components Managed by Terraform:
- **Kubernetes Cluster (AKS)** - Container orchestration platform
- **Container Registry (ACR)** - Docker image storage
- **Storage Account** - Blob storage, file shares, and application data
- **Networking** - VNet, subnets, and network security
- **Key Vault** - Secrets management

### ❌ Components NOT Managed by Terraform:
- **Database (PostgreSQL)** - Managed outside of Terraform
- **Redis Cache** - Managed outside of Terraform
- **Monitoring Solutions** - Managed separately

## � Directory Structure

```
Infrastructure/
├── IaC/
│   ├── terraform/                 # Terraform infrastructure code
│   │   ├── main.tf               # Main Terraform configuration (REFACTORED)
│   │   ├── variables.tf          # Input variables (REFACTORED)
│   │   ├── outputs.tf            # Output values (REFACTORED)
│   │   ├── terraform.tfvars.example # Example configuration
│   │   └── modules/              # Terraform modules (REFACTORED)
│   │       ├── container-registry/ ✅ Managed by Terraform
│   │       ├── networking/         ✅ Managed by Terraform
│   │       ├── kubernetes/         ✅ Managed by Terraform
│   │       ├── key-vault/          ✅ Managed by Terraform
│   │       └── storage/            ✅ Managed by Terraform
│   │       # REMOVED: database/, redis/, monitoring/
│   ├── kubernetes/               # Kubernetes manifests
│   │   ├── namespace-rbac.yaml   # Namespaces and RBAC
│   │   ├── secrets.yaml          # Secret templates
│   │   ├── frontend-deployment.yaml
│   │   └── backend-deployment.yaml
│   ├── docker/                   # Optimized Dockerfiles
│   │   ├── frontend/
│   │   └── backend/
│   └── scripts/                  # Deployment scripts
│       └── deploy.sh
└── README.md                     # This file
```

## 🚀 Quick Start

### Prerequisites

Before deploying the infrastructure, ensure you have:

1. **Azure CLI** installed and configured
2. **Terraform** (>= 1.0) installed
3. **kubectl** installed
4. **Docker** installed (for local testing)
5. **jq** installed (for JSON processing)

### Required Environment Variables

Set the following environment variables for Terraform deployment:

```bash
# Azure Configuration
export AZURE_SUBSCRIPTION_ID="your-subscription-id"
export AZURE_TENANT_ID="your-tenant-id"

# Note: Database and Redis credentials are managed separately
# Only storage and application secrets are managed by this Terraform configuration
```

### Deployment

1. **Clone the repository and navigate to the infrastructure directory:**
   ```bash
   cd Infrastructure/IaC/scripts
   chmod +x deploy.sh
   ```

2. **Deploy to development environment:**
   ```bash
   ./deploy.sh --environment dev
   ```

3. **Deploy to production environment:**
   ```bash
   ./deploy.sh --environment prod --location "West US 2"
   ```

4. **Dry run to see what will be deployed:**
   ```bash
   ./deploy.sh --dry-run
   ```

## 🔧 Manual Deployment Steps

If you prefer to deploy manually:

### 1. Deploy Infrastructure with Terraform (Refactored)

```bash
cd Infrastructure/IaC/terraform

# Copy and customize variables
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your specific values

# Initialize Terraform
terraform init

# Plan deployment (only AKS, ACR, Storage, Networking, Key Vault)
terraform plan

# Apply deployment
terraform apply
```

**Note**: This will deploy only the core infrastructure components. Database and Redis must be set up separately.

### 2. Configure kubectl

```bash
# Get AKS credentials
az aks get-credentials --resource-group rg-asset-mgmt-dev --name aks-asset-mgmt-dev
```

### 3. Deploy Kubernetes Manifests

```bash
cd Infrastructure/IaC/kubernetes

# Apply namespace and RBAC
kubectl apply -f namespace-rbac.yaml

# Create secrets (replace placeholders with actual values)
kubectl apply -f secrets.yaml

# Deploy applications
kubectl apply -f frontend-deployment.yaml --namespace=development
kubectl apply -f backend-deployment.yaml --namespace=development
```

## 🔐 Security Configuration

### Azure Key Vault Integration

The infrastructure uses Azure Key Vault for secure secret management:

1. **Database credentials** are stored in Key Vault
2. **Redis passwords** are managed through Key Vault
3. **Django secret keys** are rotated automatically
4. **Storage account keys** are secured in Key Vault

### Network Security

- **Private endpoints** for database and Redis
- **Network security groups** with restrictive rules
- **Azure Firewall** for outbound traffic control
- **Pod security policies** in Kubernetes

### RBAC Configuration

- **Azure AD integration** with AKS
- **Role-based access control** for different environments
- **Service accounts** with minimal required permissions
- **Pod security contexts** with non-root users

## 📊 Monitoring and Observability

### Azure Monitor Integration

- **Application Insights** for application performance monitoring
- **Log Analytics** for centralized logging
- **Container Insights** for AKS monitoring
- **Custom dashboards** for business metrics

### Health Checks

- **Liveness probes** for container health
- **Readiness probes** for traffic routing
- **Startup probes** for slow-starting containers

### Alerting

- **CPU and memory** usage alerts
- **Database connection** monitoring
- **Application error rate** tracking
- **Custom business metric** alerts

## 🔄 CI/CD Pipeline

The GitHub Actions workflow (`.github/workflows/ci-cd.yml`) provides:

### Pipeline Stages

1. **Code Quality & Testing**
   - Frontend linting and testing
   - Backend linting and testing
   - Security scanning with Trivy

2. **Build & Push**
   - Multi-stage Docker builds
   - Image scanning and vulnerability assessment
   - Push to Azure Container Registry

3. **Deploy**
   - Automated deployment to development (develop branch)
   - Manual approval for production (main branch)
   - Rolling updates with zero downtime

### Required GitHub Secrets

Configure these secrets in your GitHub repository:

```
AZURE_CREDENTIALS              # Azure service principal JSON
AZURE_SUBSCRIPTION_ID          # Azure subscription ID
AZURE_CONTAINER_REGISTRY       # ACR login server
AZURE_ACR_USERNAME            # ACR username
AZURE_ACR_PASSWORD            # ACR password
AZURE_RESOURCE_GROUP          # Resource group name
AZURE_AKS_CLUSTER            # AKS cluster name
DATABASE_PASSWORD            # Database password
REDIS_PASSWORD              # Redis password
DJANGO_SECRET_KEY           # Django secret key
STORAGE_ACCOUNT_KEY         # Storage account key
```

## 🌍 Environment Configuration

### Development Environment

- **Resource limits**: Lower CPU/memory limits
- **Replica count**: Minimal replicas for cost optimization
- **Monitoring**: Basic monitoring setup
- **Backup**: Daily backups with 7-day retention

### Production Environment

- **Resource limits**: Higher CPU/memory limits
- **Replica count**: Multiple replicas for high availability
- **Monitoring**: Comprehensive monitoring and alerting
- **Backup**: Multiple daily backups with 30-day retention
- **Disaster recovery**: Geo-redundant backups

## 🔧 Customization

### Terraform Variables (Refactored)

Customize the deployment by modifying variables in `terraform.tfvars`:

```hcl
# General configuration
resource_prefix = "assetmgmt-prod"
environment = "prod"
location = "West US 2"

# AKS configuration
kubernetes_version = "1.28"
aks_node_count = 3
aks_node_vm_size = "Standard_D4s_v3"
aks_enable_auto_scaling = true
aks_min_node_count = 2
aks_max_node_count = 10

# Container Registry configuration
acr_sku = "Premium"
acr_retention_policy_enabled = true

# Storage configuration
storage_account_tier = "Standard"
storage_account_replication_type = "GRS"
storage_enable_private_endpoint = true

# Note: Database and Redis configurations are managed separately
```

### Kubernetes Resources

Adjust resource requests and limits in the deployment manifests:

```yaml
resources:
  requests:
    memory: "512Mi"
    cpu: "250m"
  limits:
    memory: "1Gi"
    cpu: "500m"
```

## 🚨 Troubleshooting

### Common Issues

1. **Terraform State Lock**
   ```bash
   terraform force-unlock <lock-id>
   ```

2. **AKS Connection Issues**
   ```bash
   az aks get-credentials --resource-group <rg-name> --name <aks-name> --overwrite-existing
   ```

3. **Pod Startup Issues**
   ```bash
   kubectl describe pod <pod-name> --namespace=<namespace>
   kubectl logs <pod-name> --namespace=<namespace>
   ```

4. **Database Connection Issues**
   ```bash
   kubectl exec -it <backend-pod> --namespace=<namespace> -- python manage.py dbshell
   ```

### Debugging Commands

```bash
# Check cluster status
kubectl cluster-info

# View all resources
kubectl get all --namespace=<namespace>

# Check events
kubectl get events --namespace=<namespace> --sort-by='.lastTimestamp'

# View logs
kubectl logs -f deployment/<deployment-name> --namespace=<namespace>

# Port forward for local testing
kubectl port-forward service/<service-name> 8080:80 --namespace=<namespace>
```

## 📈 Scaling

### Horizontal Pod Autoscaling

The infrastructure includes HPA configurations:

- **Frontend**: Scales based on CPU (70%) and memory (80%) usage
- **Backend**: Scales based on CPU (70%) and memory (80%) usage
- **Celery Workers**: Scales based on queue length and CPU usage

### Vertical Scaling

To scale vertically, update the resource requests and limits in the deployment manifests and apply:

```bash
kubectl apply -f <deployment-file> --namespace=<namespace>
```

### Cluster Scaling

AKS cluster auto-scaling is configured to handle node-level scaling automatically.

## 🔄 Backup and Recovery

### Terraform-Managed Components

- **AKS Cluster**: Recreate using Terraform configuration
- **Storage Account**: Geo-redundant storage with soft delete enabled
- **Container Registry**: Geo-replication for Premium SKU
- **Key Vault**: Soft delete and purge protection enabled

### Non-Terraform Components (Managed Separately)

- **Database Backups**: Configure separately for PostgreSQL
- **Redis Persistence**: Configure separately for Redis Cache
- **Application Monitoring**: Set up separately

### Disaster Recovery

1. **Infrastructure**: Recreate core components using Terraform
2. **Database**: Restore from separately managed backups
3. **Redis**: Restore from separately managed persistence
4. **Application**: Deploy latest container images from ACR
5. **Configuration**: Apply from version control and Key Vault

## 📞 Support

For issues and questions:

1. Check the troubleshooting section above
2. Review Azure Monitor logs and alerts
3. Check Kubernetes events and pod logs
4. Contact the DevOps team with detailed error information

## 📝 Contributing

When making changes to the infrastructure:

1. **Test changes** in development environment first
2. **Update documentation** for any configuration changes
3. **Follow security best practices** for secrets and access
4. **Use pull requests** for all infrastructure changes
5. **Update version tags** for container images

## 📄 License

This infrastructure code is part of the Asset Management System project. Please refer to the main project license for usage terms.
## UAT SecretProviderClass Pipeline Validation - 12 October 2026

The UAT deployment previously failed while updating the
azure-auth0-secrets SecretProviderClass due to a resourceVersion error.

The stale last-applied-configuration annotation was removed.
The subsequent UAT pipeline completed successfully.

This documentation update supports repeat pipeline validation
to confirm that the issue does not recur.

No application code, CI/CD variables, or Kubernetes manifests
were modified as part of this validation.
