#!/bin/bash

# Deploy Key Vault for Asset Management System
# This script deploys the Key Vault using Terraform in the VC_AMS subscription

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

# Usage function
usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Deploy Azure Key Vault for Asset Management System using Terraform.

OPTIONS:
    --subscription-id       Azure subscription ID (VC_AMS)
    --environment          Environment (dev/staging/prod, default: dev)
    --resource-prefix      Resource prefix (default: assetmgmt)
    --location             Azure location (default: East US)
    --plan-only            Only run terraform plan, don't apply
    --auto-approve         Auto approve terraform apply
    --help                 Show this help message

EXAMPLES:
    $0 --subscription-id "your-subscription-id"
    $0 --subscription-id "your-subscription-id" --environment prod --auto-approve
    $0 --subscription-id "your-subscription-id" --plan-only

PREREQUISITES:
    - Azure CLI installed and logged in
    - Terraform installed (>= 1.0)
    - Appropriate permissions in VC_AMS subscription
    - Terraform backend configured (if using remote state)

EOF
}

# Default values
SUBSCRIPTION_ID=""
ENVIRONMENT="development"
RESOURCE_PREFIX="assetmgmt"
LOCATION="East US"
PLAN_ONLY=false
AUTO_APPROVE=false

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --subscription-id)
            SUBSCRIPTION_ID="$2"
            shift 2
            ;;
        --environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        --resource-prefix)
            RESOURCE_PREFIX="$2"
            shift 2
            ;;
        --location)
            LOCATION="$2"
            shift 2
            ;;
        --plan-only)
            PLAN_ONLY=true
            shift
            ;;
        --auto-approve)
            AUTO_APPROVE=true
            shift
            ;;
        --help)
            usage
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            usage
            exit 1
            ;;
    esac
done

# Validate required parameters
if [[ -z "$SUBSCRIPTION_ID" ]]; then
    log_error "Azure subscription ID is required (--subscription-id)"
    exit 1
fi

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if Azure CLI is available
    if ! command -v az &> /dev/null; then
        log_error "Azure CLI is not installed or not in PATH"
        exit 1
    fi
    
    # Check if Terraform is available
    if ! command -v terraform &> /dev/null; then
        log_error "Terraform is not installed or not in PATH"
        exit 1
    fi
    
    # Check if logged into Azure
    if ! az account show &> /dev/null; then
        log_error "Not logged into Azure. Please run 'az login'"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Set Azure subscription
set_subscription() {
    log_info "Setting Azure subscription to: $SUBSCRIPTION_ID"
    
    if ! az account set --subscription "$SUBSCRIPTION_ID"; then
        log_error "Failed to set Azure subscription"
        exit 1
    fi
    
    # Verify subscription (normalize and clean both IDs for comparison)
    CURRENT_SUB=$(az account show --query id -o tsv | tr '[:upper:]' '[:lower:]' | tr -d '[:space:]' | tr -d '\r\n')
    EXPECTED_SUB=$(echo "$SUBSCRIPTION_ID" | tr '[:upper:]' '[:lower:]' | tr -d '[:space:]' | tr -d '\r\n')
    
    log_info "Verifying subscription: Expected '$EXPECTED_SUB', Current '$CURRENT_SUB'"
    
    if [[ "$CURRENT_SUB" != "$EXPECTED_SUB" ]]; then
        log_error "Failed to set correct subscription"
        log_error "Expected: '$EXPECTED_SUB' (length: ${#EXPECTED_SUB})"
        log_error "Current: '$CURRENT_SUB' (length: ${#CURRENT_SUB})"
        # Show character-by-character comparison for debugging
        log_error "Character comparison:"
        for ((i=0; i<${#EXPECTED_SUB} || i<${#CURRENT_SUB}; i++)); do
            expected_char="${EXPECTED_SUB:$i:1}"
            current_char="${CURRENT_SUB:$i:1}"
            if [[ "$expected_char" != "$current_char" ]]; then
                log_error "  Position $i: Expected '$expected_char' ($(printf '%d' "'$expected_char")), Got '$current_char' ($(printf '%d' "'$current_char"))"
            fi
        done
        exit 1
    fi
    
    log_success "Azure subscription set successfully"
}

# Initialize Terraform
init_terraform() {
    log_info "Initializing Terraform..."
    
    cd "$(dirname "$0")/../terraform"
    
    if ! terraform init; then
        log_error "Terraform initialization failed"
        exit 1
    fi
    
    log_success "Terraform initialized successfully"
}

# Plan Terraform deployment
plan_terraform() {
    log_info "Planning Terraform deployment..."
    
    terraform plan \
        -var="resource_prefix=$RESOURCE_PREFIX" \
        -var="location=$LOCATION" \
        -var="environment=$ENVIRONMENT" \
        -target=module.key_vault \
        -out=keyvault.tfplan
    
    if [[ $? -ne 0 ]]; then
        log_error "Terraform plan failed"
        exit 1
    fi
    
    log_success "Terraform plan completed successfully"
}

# Apply Terraform deployment
apply_terraform() {
    log_info "Applying Terraform deployment..."
    
    local apply_args=""
    if [[ "$AUTO_APPROVE" == "true" ]]; then
        apply_args="-auto-approve"
    fi
    
    terraform apply $apply_args keyvault.tfplan
    
    if [[ $? -ne 0 ]]; then
        log_error "Terraform apply failed"
        exit 1
    fi
    
    log_success "Terraform apply completed successfully"
}

# Get Key Vault information
get_keyvault_info() {
    log_info "Retrieving Key Vault information..."
    
    local kv_name=$(terraform output -raw key_vault_name 2>/dev/null || echo "")
    local kv_uri=$(terraform output -raw key_vault_uri 2>/dev/null || echo "")
    
    if [[ -n "$kv_name" && -n "$kv_uri" ]]; then
        log_success "Key Vault deployed successfully!"
        echo ""
        echo "Key Vault Details:"
        echo "  Name: $kv_name"
        echo "  URI: $kv_uri"
        echo "  Resource Group: rg-$RESOURCE_PREFIX"
        echo "  Location: $LOCATION"
        echo "  Environment: $ENVIRONMENT"
        echo ""
        echo "Next Steps:"
        echo "1. Configure service principal access policies if needed"
        echo "2. Add application secrets to the Key Vault"
        echo "3. Update Kubernetes secrets to reference Key Vault"
        echo "4. Test Key Vault access from applications"
    else
        log_warning "Could not retrieve Key Vault information from Terraform outputs"
    fi
}

# Main execution
main() {
    log_info "Starting Key Vault deployment for Asset Management System"
    log_info "Subscription: $SUBSCRIPTION_ID"
    log_info "Environment: $ENVIRONMENT"
    log_info "Resource Prefix: $RESOURCE_PREFIX"
    log_info "Location: $LOCATION"
    
    if [[ "$PLAN_ONLY" == "true" ]]; then
        log_warning "PLAN ONLY MODE - No resources will be created"
    fi
    
    # Check prerequisites
    check_prerequisites
    
    # Set Azure subscription
    set_subscription
    
    # Initialize Terraform
    init_terraform
    
    # Plan deployment
    plan_terraform
    
    # Apply deployment (unless plan-only)
    if [[ "$PLAN_ONLY" == "false" ]]; then
        apply_terraform
        get_keyvault_info
    else
        log_success "Plan completed successfully! Review the plan above."
        log_info "To apply the changes, run the same command without --plan-only"
    fi
    
    log_success "Key Vault deployment process completed!"
}

# Run main function
main "$@"