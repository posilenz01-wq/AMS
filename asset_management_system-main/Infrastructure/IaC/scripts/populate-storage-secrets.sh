#!/bin/bash

# populate-storage-secrets.sh
# Script to populate Azure Storage credentials into Azure Key Vault
# Usage: ./populate-storage-secrets.sh <environment> <keyvault-name> <tenant-id>
# Example: ./populate-storage-secrets.sh development kv-ams-dev-001 12345678-90ab-cdef-1234-567890abcdef

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored messages
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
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
if [[ ! "$ENVIRONMENT" =~ ^(development|uat|production)$ ]]; then
    print_error "Environment must be 'development', 'uat', or 'production'"
    exit 1
fi

print_info "Starting Azure Storage secrets population for environment: $ENVIRONMENT"
print_info "Target Key Vault: $KEYVAULT_NAME"

# Check if Azure CLI is installed
if ! command -v az &> /dev/null; then
    print_error "Azure CLI is not installed. Please install it first."
    exit 1
fi

# Check if logged in to Azure
if ! az account show &> /dev/null; then
    print_error "Not logged in to Azure. Please run 'az login' first."
    exit 1
fi

# Verify Key Vault exists
print_info "Verifying Key Vault exists..."
if ! az keyvault show --name "$KEYVAULT_NAME" &> /dev/null; then
    print_error "Key Vault '$KEYVAULT_NAME' not found or not accessible"
    exit 1
fi

print_info "Key Vault verified successfully"

# Function to add secret to Key Vault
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
            category="storage" \
            service="azure-storage" \
            rotation-policy="180-days" \
            tenant-id="$TENANT_ID" \
        --output none 2>/dev/null; then
        print_info "✓ Successfully added: $secret_name"
    else
        print_error "✗ Failed to add: $secret_name"
        return 1
    fi
}

# Prompt for secrets
print_warning "Please enter the Azure Storage credentials for $ENVIRONMENT environment:"
echo ""

read -p "Azure Storage Account Name: " AZURE_STORAGE_ACCOUNT_NAME
read -p "Azure Storage Account Key: " AZURE_STORAGE_ACCOUNT_KEY
echo ""
read -p "Default Container Name (e.g. assets): " AZURE_DEFAULT_CONTAINER
read -p "Public Container Name (e.g. assets-public): " AZURE_PUBLIC_CONTAINER
echo ""

# Validate inputs
if [ -z "$AZURE_STORAGE_ACCOUNT_NAME" ] || [ -z "$AZURE_STORAGE_ACCOUNT_KEY" ] || \
   [ -z "$AZURE_DEFAULT_CONTAINER" ] || [ -z "$AZURE_PUBLIC_CONTAINER" ]; then
    print_error "All fields are required. Please provide all Azure Storage credentials."
    exit 1
fi

print_info "All credentials provided. Starting secret population..."
echo ""

# Add secrets to Key Vault
add_secret "azure-storage-account-name-${ENVIRONMENT}" "$AZURE_STORAGE_ACCOUNT_NAME" "Azure Storage account name for $ENVIRONMENT environment"
add_secret "azure-storage-account-key-${ENVIRONMENT}"  "$AZURE_STORAGE_ACCOUNT_KEY"  "Azure Storage account key for $ENVIRONMENT environment"
add_secret "azure-storage-default-container-${ENVIRONMENT}" "$AZURE_DEFAULT_CONTAINER" "Azure Storage default container for $ENVIRONMENT environment"
add_secret "azure-storage-public-container-${ENVIRONMENT}"  "$AZURE_PUBLIC_CONTAINER"  "Azure Storage public container for $ENVIRONMENT environment"

echo ""
print_info "=========================================="
print_info "Azure Storage secrets population completed!"
print_info "Environment: $ENVIRONMENT"
print_info "Key Vault: $KEYVAULT_NAME"
print_info "Total secrets added: 4"
print_info "=========================================="
echo ""
print_info "To verify secrets, run:"
echo "  az keyvault secret list --vault-name $KEYVAULT_NAME --query \"[?tags.service=='azure-storage' && tags.environment=='$ENVIRONMENT'].name\" -o table"
echo ""
print_info "To view a specific secret (without value):"
echo "  az keyvault secret show --vault-name $KEYVAULT_NAME --name azure-storage-account-name-$ENVIRONMENT --query \"{name:name, tags:tags}\" -o json"
