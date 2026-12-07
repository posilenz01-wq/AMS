#!/bin/bash

# Asset Management System Deployment Script
# This script deploys the complete infrastructure and application to Azure

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
TERRAFORM_DIR="$PROJECT_ROOT/Infrastructure/IaC/terraform"
KUBERNETES_DIR="$PROJECT_ROOT/Infrastructure/IaC/kubernetes"

# Default values
ENVIRONMENT="development"
LOCATION="East US"
PROJECT_NAME="asset-mgmt"
SKIP_TERRAFORM=false
SKIP_KUBERNETES=false
DRY_RUN=false

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to show usage
show_usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Deploy Asset Management System infrastructure and application to Azure.

OPTIONS:
    -e, --environment ENVIRONMENT    Environment to deploy (dev, staging, prod) [default: dev]
    -l, --location LOCATION         Azure region [default: East US]
    -p, --project-name NAME         Project name prefix [default: asset-mgmt]
    -s, --skip-terraform           Skip Terraform infrastructure deployment
    -k, --skip-kubernetes          Skip Kubernetes application deployment
    -d, --dry-run                  Show what would be deployed without making changes
    -h, --help                     Show this help message

EXAMPLES:
    $0                                          # Deploy to dev environment
    $0 -e prod -l "West US 2"                  # Deploy to prod in West US 2
    $0 --skip-terraform                        # Only deploy Kubernetes manifests
    $0 --dry-run                               # Show deployment plan

PREREQUISITES:
    - Azure CLI installed and logged in
    - Terraform installed (>= 1.0)
    - kubectl installed
    - Docker installed (for local testing)
    - Required environment variables set (see README.md)

EOF
}

# Function to check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check Azure CLI
    if ! command -v az &> /dev/null; then
        print_error "Azure CLI is not installed. Please install it first."
        exit 1
    fi
    
    # Check if logged in to Azure
    if ! az account show &> /dev/null; then
        print_error "Not logged in to Azure. Please run 'az login' first."
        exit 1
    fi
    
    # Check Terraform
    if ! command -v terraform &> /dev/null; then
        print_error "Terraform is not installed. Please install it first."
        exit 1
    fi
    
    # Check kubectl
    if ! command -v kubectl &> /dev/null; then
        print_error "kubectl is not installed. Please install it first."
        exit 1
    fi
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        print_warning "Docker is not installed. Some features may not work."
    fi
    
    print_success "Prerequisites check passed!"
}

# Function to validate environment variables
validate_environment() {
    print_status "Validating environment variables..."
    
    required_vars=(
        "AZURE_SUBSCRIPTION_ID"
        "AZURE_TENANT_ID"
    )
    
    missing_vars=()
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var}" ]]; then
            missing_vars+=("$var")
        fi
    done
    
    if [[ ${#missing_vars[@]} -gt 0 ]]; then
        print_error "Missing required environment variables:"
        for var in "${missing_vars[@]}"; do
            echo "  - $var"
        done
        print_error "Please set these variables and try again."
        exit 1
    fi
    
    print_success "Environment validation passed!"
}

# Function to deploy Terraform infrastructure
deploy_terraform() {
    if [[ "$SKIP_TERRAFORM" == "true" ]]; then
        print_warning "Skipping Terraform deployment as requested."
        return 0
    fi
    
    print_status "Deploying Terraform infrastructure..."
    
    cd "$TERRAFORM_DIR"
    
    # Initialize Terraform
    print_status "Initializing Terraform..."
    terraform init
    
    # Create workspace if it doesn't exist
    if ! terraform workspace list | grep -q "$ENVIRONMENT"; then
        print_status "Creating Terraform workspace: $ENVIRONMENT"
        terraform workspace new "$ENVIRONMENT"
    else
        print_status "Selecting Terraform workspace: $ENVIRONMENT"
        terraform workspace select "$ENVIRONMENT"
    fi
    
    # Create terraform.tfvars file
    cat > terraform.tfvars << EOF
project_name = "$PROJECT_NAME"
environment = "$ENVIRONMENT"
location = "$LOCATION"
owner = "DevOps Team"

# Database configuration
postgresql_version = "13"
database_sku_name = "GP_Standard_D2s_v3"
database_storage_mb = 32768

# Redis configuration
redis_capacity = 1
redis_family = "C"
redis_sku_name = "Standard"

# AKS configuration
kubernetes_version = "1.27"
aks_node_count = 3
aks_node_vm_size = "Standard_D2s_v3"

# Networking
vnet_address_space = ["10.0.0.0/16"]
aks_subnet_address_prefixes = ["10.0.1.0/24"]
database_subnet_address_prefixes = ["10.0.2.0/24"]
redis_subnet_address_prefixes = ["10.0.3.0/24"]
EOF
    
    # Plan deployment
    print_status "Planning Terraform deployment..."
    if [[ "$DRY_RUN" == "true" ]]; then
        terraform plan -var-file=terraform.tfvars
        print_warning "Dry run mode - not applying changes."
        return 0
    else
        terraform plan -var-file=terraform.tfvars -out=tfplan
    fi
    
    # Apply deployment
    print_status "Applying Terraform deployment..."
    terraform apply tfplan
    
    # Save outputs
    terraform output -json > terraform-outputs.json
    
    print_success "Terraform infrastructure deployed successfully!"
    
    cd "$PROJECT_ROOT"
}

# Function to configure kubectl
configure_kubectl() {
    print_status "Configuring kubectl..."
    
    # Get AKS credentials from Terraform outputs
    if [[ -f "$TERRAFORM_DIR/terraform-outputs.json" ]]; then
        RESOURCE_GROUP=$(jq -r '.resource_group_name.value' "$TERRAFORM_DIR/terraform-outputs.json")
        AKS_CLUSTER=$(jq -r '.kubernetes_cluster_name.value' "$TERRAFORM_DIR/terraform-outputs.json")
    else
        RESOURCE_GROUP="rg-$PROJECT_NAME-$ENVIRONMENT"
        AKS_CLUSTER="aks-$PROJECT_NAME-$ENVIRONMENT"
    fi
    
    # Get AKS credentials
    az aks get-credentials --resource-group "$RESOURCE_GROUP" --name "$AKS_CLUSTER" --overwrite-existing
    
    # Verify connection
    if kubectl cluster-info &> /dev/null; then
        print_success "kubectl configured successfully!"
    else
        print_error "Failed to configure kubectl. Please check your AKS cluster."
        exit 1
    fi
}

# Function to create Kubernetes secrets
create_kubernetes_secrets() {
    print_status "Creating Kubernetes secrets..."
    
    # Create namespace if it doesn't exist
    kubectl create namespace "$ENVIRONMENT" --dry-run=client -o yaml | kubectl apply -f -
    
    # Get values from Terraform outputs
    if [[ -f "$TERRAFORM_DIR/terraform-outputs.json" ]]; then
        DATABASE_HOST=$(jq -r '.database_server_fqdn.value' "$TERRAFORM_DIR/terraform-outputs.json")
        DATABASE_NAME=$(jq -r '.database_name.value' "$TERRAFORM_DIR/terraform-outputs.json")
        DATABASE_USER=$(jq -r '.database_config.value.username' "$TERRAFORM_DIR/terraform-outputs.json")
        REDIS_HOST=$(jq -r '.redis_cache_hostname.value' "$TERRAFORM_DIR/terraform-outputs.json")
        STORAGE_ACCOUNT=$(jq -r '.storage_account_name.value' "$TERRAFORM_DIR/terraform-outputs.json")
        ACR_SERVER=$(jq -r '.container_registry_login_server.value' "$TERRAFORM_DIR/terraform-outputs.json")
        
        # Create database secret
        kubectl create secret generic database-secret \
            --from-literal=host="$DATABASE_HOST" \
            --from-literal=database="$DATABASE_NAME" \
            --from-literal=username="$DATABASE_USER" \
            --from-literal=password="$DATABASE_PASSWORD" \
            --namespace="$ENVIRONMENT" \
            --dry-run=client -o yaml | kubectl apply -f -
        
        # Create Redis secret
        kubectl create secret generic redis-secret \
            --from-literal=host="$REDIS_HOST" \
            --from-literal=password="$REDIS_PASSWORD" \
            --namespace="$ENVIRONMENT" \
            --dry-run=client -o yaml | kubectl apply -f -
        
        # Create Django secret
        kubectl create secret generic django-secret \
            --from-literal=secret-key="$DJANGO_SECRET_KEY" \
            --namespace="$ENVIRONMENT" \
            --dry-run=client -o yaml | kubectl apply -f -
        
        # Create storage secret
        kubectl create secret generic storage-secret \
            --from-literal=account-name="$STORAGE_ACCOUNT" \
            --from-literal=account-key="$STORAGE_ACCOUNT_KEY" \
            --namespace="$ENVIRONMENT" \
            --dry-run=client -o yaml | kubectl apply -f -
        
        print_success "Kubernetes secrets created successfully!"
    else
        print_warning "Terraform outputs not found. Please create secrets manually."
    fi
}

# Function to deploy Kubernetes manifests
deploy_kubernetes() {
    if [[ "$SKIP_KUBERNETES" == "true" ]]; then
        print_warning "Skipping Kubernetes deployment as requested."
        return 0
    fi
    
    print_status "Deploying Kubernetes manifests..."
    
    # Configure kubectl
    configure_kubectl
    
    # Create secrets
    create_kubernetes_secrets
    
    # Apply namespace and RBAC
    print_status "Applying namespace and RBAC configuration..."
    kubectl apply -f "$KUBERNETES_DIR/namespace-rbac.yaml"
    
    # Apply secrets template (will be overridden by actual secrets)
    print_status "Applying secrets configuration..."
    kubectl apply -f "$KUBERNETES_DIR/secrets.yaml" --namespace="$ENVIRONMENT" || true
    
    if [[ "$DRY_RUN" == "true" ]]; then
        print_warning "Dry run mode - showing what would be deployed:"
        kubectl apply -f "$KUBERNETES_DIR/frontend-deployment.yaml" --namespace="$ENVIRONMENT" --dry-run=client
        kubectl apply -f "$KUBERNETES_DIR/backend-deployment.yaml" --namespace="$ENVIRONMENT" --dry-run=client
        return 0
    fi
    
    # Apply application manifests
    print_status "Deploying frontend..."
    kubectl apply -f "$KUBERNETES_DIR/frontend-deployment.yaml" --namespace="$ENVIRONMENT"
    
    print_status "Deploying backend..."
    kubectl apply -f "$KUBERNETES_DIR/backend-deployment.yaml" --namespace="$ENVIRONMENT"
    
    # Wait for deployments to be ready
    print_status "Waiting for deployments to be ready..."
    kubectl rollout status deployment/frontend-deployment --namespace="$ENVIRONMENT" --timeout=300s
    kubectl rollout status deployment/backend-deployment --namespace="$ENVIRONMENT" --timeout=300s
    
    print_success "Kubernetes manifests deployed successfully!"
}

# Function to show deployment status
show_status() {
    print_status "Deployment Status:"
    echo
    
    # Show Terraform outputs if available
    if [[ -f "$TERRAFORM_DIR/terraform-outputs.json" ]]; then
        echo "Infrastructure:"
        echo "  Resource Group: $(jq -r '.resource_group_name.value' "$TERRAFORM_DIR/terraform-outputs.json")"
        echo "  AKS Cluster: $(jq -r '.kubernetes_cluster_name.value' "$TERRAFORM_DIR/terraform-outputs.json")"
        echo "  Container Registry: $(jq -r '.container_registry_login_server.value' "$TERRAFORM_DIR/terraform-outputs.json")"
        echo "  Database: $(jq -r '.database_server_fqdn.value' "$TERRAFORM_DIR/terraform-outputs.json")"
        echo "  Redis: $(jq -r '.redis_cache_hostname.value' "$TERRAFORM_DIR/terraform-outputs.json")"
        echo
    fi
    

    
    # Show Kubernetes status
    if kubectl cluster-info &> /dev/null; then
        echo "Kubernetes Deployments:"
        kubectl get deployments --namespace="$ENVIRONMENT" 2>/dev/null || echo "  No deployments found"
        echo
        
        echo "Services:"
        kubectl get services --namespace="$ENVIRONMENT" 2>/dev/null || echo "  No services found"
        echo
        
        echo "Pods:"
        kubectl get pods --namespace="$ENVIRONMENT" 2>/dev/null || echo "  No pods found"
    fi
}

# Function to cleanup resources
cleanup() {
    print_warning "Cleaning up resources..."
    
    if [[ "$SKIP_KUBERNETES" != "true" ]]; then
        print_status "Removing Kubernetes resources..."
        kubectl delete namespace "$ENVIRONMENT" --ignore-not-found=true
    fi
    
    if [[ "$SKIP_TERRAFORM" != "true" ]]; then
        print_status "Destroying Terraform infrastructure..."
        cd "$TERRAFORM_DIR"
        terraform workspace select "$ENVIRONMENT"
        terraform destroy -var-file=terraform.tfvars -auto-approve
        cd "$PROJECT_ROOT"
    fi
    
    print_success "Cleanup completed!"
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -e|--environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -l|--location)
            LOCATION="$2"
            shift 2
            ;;
        -p|--project-name)
            PROJECT_NAME="$2"
            shift 2
            ;;
        -s|--skip-terraform)
            SKIP_TERRAFORM=true
            shift
            ;;
        -k|--skip-kubernetes)
            SKIP_KUBERNETES=true
            shift
            ;;
        -d|--dry-run)
            DRY_RUN=true
            shift
            ;;
        --cleanup)
            cleanup
            exit 0
            ;;
        -h|--help)
            show_usage
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Main execution
main() {
    print_status "Starting Asset Management System deployment..."
    print_status "Environment: $ENVIRONMENT"
    print_status "Location: $LOCATION"
    print_status "Project: $PROJECT_NAME"
    echo
    
    # Run checks
    check_prerequisites
    validate_environment
    
    # Deploy infrastructure
    deploy_terraform
    
    # Deploy application
    deploy_kubernetes
    
    # Show status
    show_status
    
    print_success "Deployment completed successfully!"
    print_status "You can now access your application using the service endpoints shown above."
}

# Run main function
main "$@"