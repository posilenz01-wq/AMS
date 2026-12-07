#!/bin/bash

# Frontend Deployment Script for Asset Management System
# This script deploys the frontend to different environments using environment-specific configurations

set -e

# Default values
ENVIRONMENT="development"
NAMESPACE=""
DRY_RUN=false
VERBOSE=false

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_debug() {
    if [ "$VERBOSE" = true ]; then
        echo -e "${BLUE}[DEBUG]${NC} $1"
    fi
}

# Function to show usage
show_usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Deploy frontend to Kubernetes with environment-specific configurations.

OPTIONS:
    -e, --environment ENV    Target environment (development|staging|production) [default: development]
    -n, --namespace NS       Override namespace (optional)
    -d, --dry-run           Show what would be deployed without actually deploying
    -v, --verbose           Enable verbose output
    -h, --help              Show this help message

EXAMPLES:
    $0 -e development                    # Deploy to development environment
    $0 -e production -n custom-prod      # Deploy to production with custom namespace
    $0 -e staging --dry-run              # Preview staging deployment
    $0 -e production -v                  # Deploy to production with verbose output

ENVIRONMENTS:
    development    - Single replica, minimal resources, ClusterIP service
    staging        - 2 replicas, moderate resources, LoadBalancer service
    production     - 3+ replicas, full resources, LoadBalancer service

EOF
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -e|--environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -n|--namespace)
            NAMESPACE="$2"
            shift 2
            ;;
        -d|--dry-run)
            DRY_RUN=true
            shift
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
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

# Validate environment
if [[ ! "$ENVIRONMENT" =~ ^(development|staging|production)$ ]]; then
    print_error "Invalid environment: $ENVIRONMENT"
    print_error "Valid environments: development, staging, production"
    exit 1
fi

print_status "Starting frontend deployment for environment: $ENVIRONMENT"

# Set environment-specific values
case $ENVIRONMENT in
    development)
        NAMESPACE_PLACEHOLDER=${NAMESPACE:-"asset-mgmt-dev"}
        FRONTEND_IMAGE="your-registry/asset-mgmt-frontend:dev-latest"
        FRONTEND_REPLICAS="1"
        FRONTEND_MIN_REPLICAS="1"
        FRONTEND_MAX_REPLICAS="3"
        NODE_ENV_VALUE="development"
        ENVIRONMENT_VALUE="development"
        BACKEND_URL_VALUE="http://backend-service.asset-mgmt-dev.svc.cluster.local:8000"
        API_BASE_URL_VALUE="http://backend-service.asset-mgmt-dev.svc.cluster.local:8000/api"
        SERVICE_TYPE="ClusterIP"
        FRONTEND_MEMORY_REQUEST="64Mi"
        FRONTEND_CPU_REQUEST="50m"
        FRONTEND_MEMORY_LIMIT="128Mi"
        FRONTEND_CPU_LIMIT="100m"
        ;;
    staging)
        NAMESPACE_PLACEHOLDER=${NAMESPACE:-"asset-mgmt-staging"}
        FRONTEND_IMAGE="your-registry/asset-mgmt-frontend:staging-latest"
        FRONTEND_REPLICAS="2"
        FRONTEND_MIN_REPLICAS="2"
        FRONTEND_MAX_REPLICAS="5"
        NODE_ENV_VALUE="production"
        ENVIRONMENT_VALUE="staging"
        BACKEND_URL_VALUE="http://backend-service.asset-mgmt-staging.svc.cluster.local:8000"
        API_BASE_URL_VALUE="http://backend-service.asset-mgmt-staging.svc.cluster.local:8000/api"
        SERVICE_TYPE="LoadBalancer"
        FRONTEND_MEMORY_REQUEST="128Mi"
        FRONTEND_CPU_REQUEST="100m"
        FRONTEND_MEMORY_LIMIT="256Mi"
        FRONTEND_CPU_LIMIT="200m"
        ;;
    production)
        NAMESPACE_PLACEHOLDER=${NAMESPACE:-"asset-mgmt-prod"}
        FRONTEND_IMAGE="your-registry/asset-mgmt-frontend:prod-latest"
        FRONTEND_REPLICAS="3"
        FRONTEND_MIN_REPLICAS="3"
        FRONTEND_MAX_REPLICAS="10"
        NODE_ENV_VALUE="production"
        ENVIRONMENT_VALUE="production"
        BACKEND_URL_VALUE="http://backend-service.asset-mgmt-prod.svc.cluster.local:8000"
        API_BASE_URL_VALUE="http://backend-service.asset-mgmt-prod.svc.cluster.local:8000/api"
        SERVICE_TYPE="LoadBalancer"
        FRONTEND_MEMORY_REQUEST="128Mi"
        FRONTEND_CPU_REQUEST="100m"
        FRONTEND_MEMORY_LIMIT="256Mi"
        FRONTEND_CPU_LIMIT="200m"
        ;;
esac

print_debug "Configuration values:"
print_debug "  Namespace: $NAMESPACE_PLACEHOLDER"
print_debug "  Image: $FRONTEND_IMAGE"
print_debug "  Replicas: $FRONTEND_REPLICAS"
print_debug "  Service Type: $SERVICE_TYPE"
print_debug "  Resources: ${FRONTEND_CPU_REQUEST}/${FRONTEND_CPU_LIMIT} CPU, ${FRONTEND_MEMORY_REQUEST}/${FRONTEND_MEMORY_LIMIT} Memory"

# Export environment variables for envsubst
export NAMESPACE_PLACEHOLDER
export FRONTEND_IMAGE
export FRONTEND_REPLICAS
export FRONTEND_MIN_REPLICAS
export FRONTEND_MAX_REPLICAS
export NODE_ENV_VALUE
export ENVIRONMENT_VALUE
export BACKEND_URL_VALUE
export API_BASE_URL_VALUE
export SERVICE_TYPE
export FRONTEND_MEMORY_REQUEST
export FRONTEND_CPU_REQUEST
export FRONTEND_MEMORY_LIMIT
export FRONTEND_CPU_LIMIT

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    print_error "kubectl is not installed or not in PATH"
    exit 1
fi

# Check if envsubst is available
if ! command -v envsubst &> /dev/null; then
    print_error "envsubst is not installed or not in PATH"
    print_error "Please install gettext package"
    exit 1
fi

# Create namespace if it doesn't exist
print_status "Ensuring namespace '$NAMESPACE_PLACEHOLDER' exists..."
if [ "$DRY_RUN" = false ]; then
    kubectl create namespace "$NAMESPACE_PLACEHOLDER" --dry-run=client -o yaml | kubectl apply -f -
else
    print_debug "DRY RUN: Would create namespace '$NAMESPACE_PLACEHOLDER'"
fi

# Process the deployment template
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOYMENT_FILE="$SCRIPT_DIR/frontend-deployment.yaml"

if [ ! -f "$DEPLOYMENT_FILE" ]; then
    print_error "Deployment file not found: $DEPLOYMENT_FILE"
    exit 1
fi

print_status "Processing deployment template..."
PROCESSED_YAML=$(envsubst < "$DEPLOYMENT_FILE")

if [ "$DRY_RUN" = true ]; then
    print_status "DRY RUN: Generated Kubernetes manifests:"
    echo "---"
    echo "$PROCESSED_YAML"
    echo "---"
    print_status "DRY RUN: Would apply to namespace '$NAMESPACE_PLACEHOLDER'"
else
    print_status "Applying deployment to namespace '$NAMESPACE_PLACEHOLDER'..."
    echo "$PROCESSED_YAML" | kubectl apply -f -
    
    print_status "Waiting for deployment to be ready..."
    kubectl rollout status deployment/frontend-deployment -n "$NAMESPACE_PLACEHOLDER" --timeout=300s
    
    print_status "Deployment completed successfully!"
    
    # Show service information
    print_status "Service information:"
    kubectl get service frontend-service -n "$NAMESPACE_PLACEHOLDER" -o wide
    
    # Show pod status
    print_status "Pod status:"
    kubectl get pods -n "$NAMESPACE_PLACEHOLDER" -l app=asset-mgmt-frontend
fi

print_status "Frontend deployment process completed for environment: $ENVIRONMENT"