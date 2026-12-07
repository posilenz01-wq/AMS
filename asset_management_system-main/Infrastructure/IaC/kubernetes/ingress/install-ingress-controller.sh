#!/bin/bash

# NGINX Ingress Controller Installation Script
# This script installs the NGINX Ingress Controller for Kubernetes

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Configuration
INGRESS_NGINX_VERSION=${INGRESS_NGINX_VERSION:-"controller-v1.3.0"}
CLOUD_PROVIDER=${CLOUD_PROVIDER:-"cloud"}
NAMESPACE="ingress-nginx"
TIMEOUT="300s"

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed or not in PATH"
        exit 1
    fi
    
    # Check cluster connectivity
    if ! kubectl cluster-info &> /dev/null; then
        log_error "Cannot connect to Kubernetes cluster"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Check if ingress controller is already installed
check_existing_installation() {
    log_info "Checking for existing NGINX Ingress Controller installation..."
    
    if kubectl get namespace $NAMESPACE &> /dev/null; then
        if kubectl get deployment ingress-nginx-controller -n $NAMESPACE &> /dev/null; then
            log_warning "NGINX Ingress Controller is already installed in namespace $NAMESPACE"
            
            # Show current version
            local current_version=$(kubectl get deployment ingress-nginx-controller -n $NAMESPACE -o jsonpath='{.metadata.labels.app\.kubernetes\.io/version}' 2>/dev/null || echo "unknown")
            log_info "Current version: $current_version"
            
            read -p "Do you want to proceed with reinstallation? (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                log_info "Installation cancelled"
                exit 0
            fi
        fi
    fi
}

# Install NGINX Ingress Controller
install_ingress_controller() {
    log_info "Installing NGINX Ingress Controller version $INGRESS_NGINX_VERSION..."
    
    # Construct the URL based on version and cloud provider
    local install_url="https://raw.githubusercontent.com/kubernetes/ingress-nginx/$INGRESS_NGINX_VERSION/deploy/static/provider/$CLOUD_PROVIDER/deploy.yaml"
    
    log_info "Using installation URL: $install_url"
    
    # Apply the manifest
    if kubectl apply -f "$install_url"; then
        log_success "NGINX Ingress Controller manifest applied successfully"
    else
        log_error "Failed to apply NGINX Ingress Controller manifest"
        exit 1
    fi
    
    # Wait for the ingress controller to be ready
    log_info "Waiting for NGINX Ingress Controller to be ready..."
    
    # Wait for namespace to be created
    kubectl wait --for=condition=Ready namespace/$NAMESPACE --timeout=$TIMEOUT || true
    
    # Wait for deployment to be available
    if kubectl wait --for=condition=available deployment/ingress-nginx-controller -n $NAMESPACE --timeout=$TIMEOUT; then
        log_success "NGINX Ingress Controller is ready"
    else
        log_error "NGINX Ingress Controller failed to become ready within timeout"
        log_info "Checking pod status..."
        kubectl get pods -n $NAMESPACE
        exit 1
    fi
}

# Verify installation
verify_installation() {
    log_info "Verifying NGINX Ingress Controller installation..."
    
    echo "=== Namespace Status ==="
    kubectl get namespace $NAMESPACE
    
    echo "=== Deployment Status ==="
    kubectl get deployment -n $NAMESPACE
    
    echo "=== Pod Status ==="
    kubectl get pods -n $NAMESPACE
    
    echo "=== Service Status ==="
    kubectl get services -n $NAMESPACE
    
    echo "=== Ingress Class Status ==="
    kubectl get ingressclass
    
    # Check if the ingress controller is responding
    local controller_pod=$(kubectl get pods -n $NAMESPACE -l app.kubernetes.io/name=ingress-nginx -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    if [[ -n "$controller_pod" ]]; then
        log_info "NGINX Ingress Controller pod: $controller_pod"
        
        # Check pod logs for any errors
        log_info "Checking controller logs for errors..."
        if kubectl logs "$controller_pod" -n $NAMESPACE --tail=10 | grep -i error; then
            log_warning "Found errors in controller logs - please review"
        else
            log_success "No errors found in controller logs"
        fi
    fi
    
    log_success "NGINX Ingress Controller installation verified"
}

# Uninstall function
uninstall_ingress_controller() {
    log_warning "Uninstalling NGINX Ingress Controller..."
    
    read -p "Are you sure you want to uninstall the NGINX Ingress Controller? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        local install_url="https://raw.githubusercontent.com/kubernetes/ingress-nginx/$INGRESS_NGINX_VERSION/deploy/static/provider/$CLOUD_PROVIDER/deploy.yaml"
        
        if kubectl delete -f "$install_url"; then
            log_success "NGINX Ingress Controller uninstalled successfully"
        else
            log_error "Failed to uninstall NGINX Ingress Controller"
            exit 1
        fi
    else
        log_info "Uninstallation cancelled"
    fi
}

# Show help
show_help() {
    echo "NGINX Ingress Controller Installation Script"
    echo ""
    echo "Usage: $0 [install|uninstall|verify|help]"
    echo ""
    echo "Commands:"
    echo "  install   - Install NGINX Ingress Controller (default)"
    echo "  uninstall - Uninstall NGINX Ingress Controller"
    echo "  verify    - Verify existing installation"
    echo "  help      - Show this help message"
    echo ""
    echo "Environment Variables:"
    echo "  INGRESS_NGINX_VERSION - Version to install (default: controller-v1.3.0)"
    echo "  CLOUD_PROVIDER        - Cloud provider type (default: cloud)"
    echo "                          Options: cloud, baremetal, aws, gce, azure"
    echo ""
    echo "Examples:"
    echo "  $0 install"
    echo "  INGRESS_NGINX_VERSION=controller-v1.4.0 $0 install"
    echo "  CLOUD_PROVIDER=azure $0 install"
    echo "  $0 verify"
    echo "  $0 uninstall"
}

# Main function
main() {
    local command="${1:-install}"
    
    case "$command" in
        "install")
            check_prerequisites
            check_existing_installation
            install_ingress_controller
            verify_installation
            ;;
        "uninstall")
            check_prerequisites
            uninstall_ingress_controller
            ;;
        "verify")
            check_prerequisites
            verify_installation
            ;;
        "help"|"-h"|"--help")
            show_help
            ;;
        *)
            log_error "Unknown command: $command"
            echo "Use '$0 help' for usage information"
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"