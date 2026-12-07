#!/bin/bash

# populate-auth0-secrets.sh
# Script to populate Auth0 credentials into Azure Key Vault
# Usage: ./populate-auth0-secrets.sh <environment> <keyvault-name>
# Example: ./populate-auth0-secrets.sh development kv-ams-dev-001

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
# Tenant ID for tags
TENANT_ID=$3

# Validate environment
if [[ ! "$ENVIRONMENT" =~ ^(development|production)$ ]]; then
    print_error "Environment must be either 'development' or 'production'"
    exit 1
fi

print_info "Starting Auth0 secrets population for environment: $ENVIRONMENT"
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
    
    # Add secret with tags
    if az keyvault secret set \
        --vault-name "$KEYVAULT_NAME" \
        --name "$secret_name" \
        --value "$secret_value" \
        --description "$description" \
        --tags \
            environment="$ENVIRONMENT" \
            category="authentication" \
            service="auth0" \
            rotation-policy="180-days" \
            tenant-id="$TENANT_ID" \
        --output none 2>/dev/null; then
        print_info "✓ Successfully added: $secret_name"
    else
        print_error "✗ Failed to add: $secret_name"
        return 1
    fi
}

# Prompt for secrets based on environment
print_warning "Please enter the Auth0 credentials for $ENVIRONMENT environment:"
echo ""

read -p "Auth0 Domain: " AUTH0_DOMAIN
read -p "Auth0 Client ID: " AUTH0_CLIENT_ID
read -p "Auth0 Client Secret: " AUTH0_CLIENT_SECRET
echo ""
read -p "Auth0 API Identifier: " AUTH0_API_IDENTIFIER
read -p "Auth0 Management Client ID: " AUTH0_MANAGEMENT_CLIENT_ID
read -p "Auth0 Management Client Secret: " AUTH0_MANAGEMENT_CLIENT_SECRET
echo ""

# Validate inputs
if [ -z "$AUTH0_DOMAIN" ] || [ -z "$AUTH0_CLIENT_ID" ] || [ -z "$AUTH0_CLIENT_SECRET" ] || \
   [ -z "$AUTH0_API_IDENTIFIER" ] || [ -z "$AUTH0_MANAGEMENT_CLIENT_ID" ] || [ -z "$AUTH0_MANAGEMENT_CLIENT_SECRET" ]; then
    print_error "All fields are required. Please provide all Auth0 credentials."
    exit 1
fi

print_info "All credentials provided. Starting secret population..."
echo ""

# Add secrets to Key Vault
add_secret "auth0-domain-${ENVIRONMENT}" "$AUTH0_DOMAIN" "Auth0 domain for $ENVIRONMENT environment"
add_secret "auth0-client-id-${ENVIRONMENT}" "$AUTH0_CLIENT_ID" "Auth0 client ID for $ENVIRONMENT environment"
add_secret "auth0-client-secret-${ENVIRONMENT}" "$AUTH0_CLIENT_SECRET" "Auth0 client secret for $ENVIRONMENT environment"
add_secret "auth0-api-identifier-${ENVIRONMENT}" "$AUTH0_API_IDENTIFIER" "Auth0 API identifier for $ENVIRONMENT environment"
add_secret "auth0-management-client-id-${ENVIRONMENT}" "$AUTH0_MANAGEMENT_CLIENT_ID" "Auth0 management client ID for $ENVIRONMENT environment"
add_secret "auth0-management-client-secret-${ENVIRONMENT}" "$AUTH0_MANAGEMENT_CLIENT_SECRET" "Auth0 management client secret for $ENVIRONMENT environment"

echo ""
print_info "=========================================="
print_info "Auth0 secrets population completed!"
print_info "Environment: $ENVIRONMENT"
print_info "Key Vault: $KEYVAULT_NAME"
print_info "Total secrets added: 6"
print_info "=========================================="
echo ""
print_info "To verify secrets, run:"
echo "  az keyvault secret list --vault-name $KEYVAULT_NAME --query \"[?tags.service=='auth0' && tags.environment=='$ENVIRONMENT'].name\" -o table"
echo ""
print_info "To view a specific secret (without value):"
echo "  az keyvault secret show --vault-name $KEYVAULT_NAME --name auth0-domain-$ENVIRONMENT --query \"{name:name, tags:tags, contentType:contentType}\" -o json"