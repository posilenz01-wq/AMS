#!/bin/bash

# populate-postgres-secrets.sh
# Script to populate PostgreSQL credentials into Azure Key Vault
# Usage: ./populate-postgres-secrets.sh <environment> <keyvault-name> <tenant-id>
# Example: ./populate-postgres-secrets.sh development kv-ams-dev-001 12345678-90ab-cdef-1234-567890abcdef

set -e  # Exit on error
set -u  # Exit on undefined variable

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored messages
print_info() {
    echo -e "${BLUE}ℹ ${NC}$1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_header() {
    echo ""
    echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
    echo ""
}

# Validate arguments
if [ "$#" -ne 3 ]; then
    print_error "Usage: $0 <environment> <keyvault-name> <tenant-id>"
    print_error "Example: $0 development kv-ams-dev-001 12345678-90ab-cdef-1234-567890abcdef"
    exit 1
fi

ENVIRONMENT=$1
KEYVAULT_NAME=$2
TENANT_ID=$3

# Validate environment
if [[ ! "$ENVIRONMENT" =~ ^(development|production)$ ]]; then
    print_error "Environment must be either 'development' or 'production'"
    exit 1
fi

# Function to check if Azure CLI is installed
check_azure_cli() {
    if ! command -v az &> /dev/null; then
        print_error "Azure CLI is not installed. Please install it first."
        echo "Visit: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli"
        exit 1
    fi
    print_success "Azure CLI is installed"
}

# Function to check if logged in to Azure
check_azure_login() {
    if ! az account show &> /dev/null; then
        print_error "Not logged in to Azure. Please run 'az login' first."
        exit 1
    fi

    ACCOUNT_NAME=$(az account show --query name -o tsv)
    print_success "Logged in to Azure account: $ACCOUNT_NAME"
}

# Function to check if Key Vault exists and is accessible
check_key_vault() {
    print_info "Verifying Key Vault exists..."
    if ! az keyvault show --name "$KEYVAULT_NAME" &> /dev/null; then
        print_error "Key Vault '$KEYVAULT_NAME' not found or not accessible"
        exit 1
    fi
    print_success "Key Vault '$KEYVAULT_NAME' is accessible"
}

# Function to add a secret to Key Vault with tags
add_secret() {
    local secret_name=$1
    local secret_value=$2
    local description=$3

    print_info "Adding secret: $secret_name"

    if az keyvault secret set \
        --vault-name "$KEYVAULT_NAME" \
        --name "$secret_name" \
        --value "$secret_value" \
        --description "$description" \
        --tags \
            environment="$ENVIRONMENT" \
            category="database" \
            service="postgres" \
            rotation-policy="90-days" \
            tenant-id="$TENANT_ID" \
        --output none 2>/dev/null; then
        print_success "Successfully added: $secret_name"
    else
        print_error "Failed to add: $secret_name"
        return 1
    fi
}

# Function to verify a secret exists in Key Vault
verify_secret() {
    local secret_name=$1

    if az keyvault secret show \
        --vault-name "$KEYVAULT_NAME" \
        --name "$secret_name" \
        --query "value" \
        --output tsv &> /dev/null; then
        print_success "Secret '$secret_name' verified"
        return 0
    else
        print_error "Secret '$secret_name' verification failed"
        return 1
    fi
}

# Main execution
main() {
    print_header "PostgreSQL Secrets Population for Azure Key Vault"

    print_info "Starting PostgreSQL secrets population for environment: $ENVIRONMENT"
    print_info "Target Key Vault: $KEYVAULT_NAME"
    echo ""

    # Pre-flight checks
    print_info "Running pre-flight checks..."
    check_azure_cli
    check_azure_login
    check_key_vault
    echo ""

    # Warn and confirm before proceeding
    print_warning "This script will create/update PostgreSQL secrets in Key Vault '$KEYVAULT_NAME'."
    print_warning "Existing secrets with the same names will be overwritten."
    echo ""
    read -p "Do you want to continue? (yes/no): " -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
        print_info "Operation cancelled by user."
        exit 0
    fi

    # Prompt for PostgreSQL credentials
    print_warning "Please enter the PostgreSQL credentials for the $ENVIRONMENT environment:"
    echo ""

    read -p "PostgreSQL Host: " POSTGRES_HOST
    read -p "PostgreSQL Database Name: " POSTGRES_DATABASE
    read -p "PostgreSQL Username: " POSTGRES_USERNAME
    read -s -p "PostgreSQL Password: " POSTGRES_PASSWORD
    echo ""
    echo ""

    # Validate inputs
    if [ -z "$POSTGRES_HOST" ] || [ -z "$POSTGRES_DATABASE" ] || \
       [ -z "$POSTGRES_USERNAME" ] || [ -z "$POSTGRES_PASSWORD" ]; then
        print_error "All fields are required. Please provide all PostgreSQL credentials."
        exit 1
    fi

    print_info "All credentials provided. Starting secret population..."
    echo ""

    # Add secrets to Key Vault
    add_secret "postgres-host-${ENVIRONMENT}"     "$POSTGRES_HOST"     "PostgreSQL host for $ENVIRONMENT environment"
    add_secret "postgres-database-${ENVIRONMENT}" "$POSTGRES_DATABASE" "PostgreSQL database name for $ENVIRONMENT environment"
    add_secret "postgres-username-${ENVIRONMENT}" "$POSTGRES_USERNAME" "PostgreSQL username for $ENVIRONMENT environment"
    add_secret "postgres-password-${ENVIRONMENT}" "$POSTGRES_PASSWORD" "PostgreSQL password for $ENVIRONMENT environment"

    echo ""

    # Verify all secrets
    print_header "Verifying Created Secrets"

    SECRETS=(
        "postgres-host-${ENVIRONMENT}"
        "postgres-database-${ENVIRONMENT}"
        "postgres-username-${ENVIRONMENT}"
        "postgres-password-${ENVIRONMENT}"
    )

    FAILED=0
    for secret in "${SECRETS[@]}"; do
        if ! verify_secret "$secret"; then
            FAILED=$((FAILED + 1))
        fi
    done

    echo ""

    if [ $FAILED -eq 0 ]; then
        print_header "All Secrets Created Successfully"
        print_success "Environment: $ENVIRONMENT"
        print_success "Key Vault: $KEYVAULT_NAME"
        print_success "Total secrets added: ${#SECRETS[@]}"
        echo ""
        print_info "Next steps:"
        echo "  1. Apply SecretProviderClass resources:"
        echo "     kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secret-provider-class-postgres-${ENVIRONMENT}.yaml"
        echo ""
        echo "  2. Test with a test pod:"
        echo "     kubectl apply -f Infrastructure/IaC/kubernetes/secrets/test-pod-postgres-${ENVIRONMENT}.yaml"
        echo "     kubectl logs -n ${ENVIRONMENT} test-postgres-secrets"
        echo ""
        print_info "To verify secrets (without values), run:"
        echo "  az keyvault secret list --vault-name $KEYVAULT_NAME --query \"[?tags.service=='postgres' && tags.environment=='$ENVIRONMENT'].name\" -o table"
        echo ""
        print_info "To inspect a specific secret (metadata only):"
        echo "  az keyvault secret show --vault-name $KEYVAULT_NAME --name postgres-host-$ENVIRONMENT --query \"{name:name, tags:tags}\" -o json"
    else
        print_error "Failed to create/verify $FAILED secret(s)"
        exit 1
    fi
}

# Run main function
main

exit 0
