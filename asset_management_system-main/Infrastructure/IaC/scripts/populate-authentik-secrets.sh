#!/bin/bash

# populate-authentik-secrets.sh
# Populates Authentik OIDC credentials into Azure Key Vault.
# Replaces the old populate-auth0-secrets.sh.
#
# Usage:
#   ./populate-authentik-secrets.sh <environment> <keyvault-name> <tenant-id>
#
# Example:
#   ./populate-authentik-secrets.sh development kv-assetmgmt-8wiskw 76015437-c81b-4212-bb16-d81ed693aa5f
#
# Key Vault secret names written (per environment):
#   authentik-base-url-<env>         e.g. https://auth.example.com
#   authentik-oidc-app-slug-<env>    e.g. voyage-ams
#   authentik-client-id-<env>        OAuth2 client ID from the Authentik provider
#   authentik-client-secret-<env>    OAuth2 client secret from the Authentik provider
#   authentik-api-token-<env>        Static service-account API token (from Admin → Service Accounts)
#   authentik-public-url-<env>       Public-facing Authentik URL (may differ from internal base URL)
#
# These are consumed by:
#   Infrastructure/IaC/kubernetes/secrets/secret-provider-class-authentik-<env>.yaml
#   → projected into the K8s Secret "authentik-backend-secret"
#   → injected as env vars into the Django backend, Celery worker, and Celery Beat pods.

set -e

# ── Colour helpers ─────────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_info()    { echo -e "${GREEN}[INFO]${NC}    $1"; }
print_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
print_error()   { echo -e "${RED}[ERROR]${NC}   $1"; }

# ── Argument validation ────────────────────────────────────────────────────────
if [[ "$#" -ne 3 ]]; then
    print_error "Usage: $0 <environment> <keyvault-name> <tenant-id>"
    print_error "Example: $0 development kv-assetmgmt-8wiskw 76015437-c81b-4212-bb16-d81ed693aa5f"
    exit 1
fi

ENVIRONMENT="$1"
KEYVAULT_NAME="$2"
TENANT_ID="$3"

if [[ ! "$ENVIRONMENT" =~ ^(development|uat|production)$ ]]; then
    print_error "Environment must be one of: development, uat, production"
    exit 1
fi

print_info "Environment : $ENVIRONMENT"
print_info "Key Vault   : $KEYVAULT_NAME"

# ── Prerequisite checks ────────────────────────────────────────────────────────
if ! command -v az &> /dev/null; then
    print_error "Azure CLI is not installed. Please install it first."
    exit 1
fi

if ! az account show &> /dev/null; then
    print_error "Not logged in to Azure. Run 'az login' first."
    exit 1
fi

print_info "Verifying Key Vault exists..."
if ! az keyvault show --name "$KEYVAULT_NAME" &> /dev/null; then
    print_error "Key Vault '$KEYVAULT_NAME' not found or not accessible."
    exit 1
fi
print_info "Key Vault verified."

# ── Secret writer ──────────────────────────────────────────────────────────────
add_secret() {
    local name="$1"
    local value="$2"
    local description="$3"

    print_info "Writing: $name"
    if az keyvault secret set \
        --vault-name "$KEYVAULT_NAME" \
        --name "$name" \
        --value "$value" \
        --description "$description" \
        --tags \
            environment="$ENVIRONMENT" \
            category="authentication" \
            service="authentik" \
            rotation-policy="180-days" \
            tenant-id="$TENANT_ID" \
        --output none 2>/dev/null; then
        print_info "  ✓ $name"
    else
        print_error "  ✗ Failed to write: $name"
        return 1
    fi
}

# ── Prompt for values ──────────────────────────────────────────────────────────
print_warning "Enter Authentik credentials for the '$ENVIRONMENT' environment:"
echo ""

read -rp "Authentik Base URL (internal, e.g. http://authentik-service:9000): " AUTHENTIK_BASE_URL
read -rp "Authentik OIDC App Slug — user frontend (e.g. voyage-ams): "        AUTHENTIK_OIDC_APP_SLUG
read -rp "Authentik OAuth2 Client ID — user frontend (e.g. gwc): "            AUTHENTIK_CLIENT_ID
read -rsp "Authentik OAuth2 Client Secret — user frontend: "                  AUTHENTIK_CLIENT_SECRET; echo
read -rsp "Authentik API Token (service account token): "                     AUTHENTIK_API_TOKEN; echo
read -rp "Authentik Public URL (browser-facing, e.g. https://auth.example.com): " AUTHENTIK_PUBLIC_URL
echo ""
print_info "Admin frontend provider (backend must also validate gwc-admin tokens):"
read -rp "Authentik Admin Client ID (e.g. gwc-admin): "                       AUTHENTIK_ADMIN_CLIENT_ID
read -rp "Authentik Admin OIDC App Slug (e.g. voyage-ams-admin): "            AUTHENTIK_ADMIN_OIDC_APP_SLUG

echo ""

# ── Validation ─────────────────────────────────────────────────────────────────
if [[ -z "$AUTHENTIK_BASE_URL" || -z "$AUTHENTIK_OIDC_APP_SLUG" || \
      -z "$AUTHENTIK_CLIENT_ID" || -z "$AUTHENTIK_CLIENT_SECRET" || \
      -z "$AUTHENTIK_API_TOKEN" || -z "$AUTHENTIK_PUBLIC_URL" || \
      -z "$AUTHENTIK_ADMIN_CLIENT_ID" || -z "$AUTHENTIK_ADMIN_OIDC_APP_SLUG" ]]; then
    print_error "All fields are required. Please provide every value."
    exit 1
fi

print_info "All values provided. Writing secrets to Key Vault..."
echo ""

# ── Write secrets ──────────────────────────────────────────────────────────────
add_secret "authentik-base-url-${ENVIRONMENT}"             "$AUTHENTIK_BASE_URL"            "Authentik internal base URL for $ENVIRONMENT"
add_secret "authentik-oidc-app-slug-${ENVIRONMENT}"        "$AUTHENTIK_OIDC_APP_SLUG"       "Authentik OIDC app slug (user frontend) for $ENVIRONMENT"
add_secret "authentik-client-id-${ENVIRONMENT}"            "$AUTHENTIK_CLIENT_ID"           "Authentik OAuth2 client ID (user frontend) for $ENVIRONMENT"
add_secret "authentik-client-secret-${ENVIRONMENT}"        "$AUTHENTIK_CLIENT_SECRET"       "Authentik OAuth2 client secret (user frontend) for $ENVIRONMENT"
add_secret "authentik-api-token-${ENVIRONMENT}"            "$AUTHENTIK_API_TOKEN"           "Authentik static API token for $ENVIRONMENT"
add_secret "authentik-public-url-${ENVIRONMENT}"           "$AUTHENTIK_PUBLIC_URL"          "Authentik public-facing URL for $ENVIRONMENT"
add_secret "authentik-admin-client-id-${ENVIRONMENT}"      "$AUTHENTIK_ADMIN_CLIENT_ID"     "Authentik OAuth2 client ID (admin frontend) for $ENVIRONMENT"
add_secret "authentik-admin-oidc-app-slug-${ENVIRONMENT}"  "$AUTHENTIK_ADMIN_OIDC_APP_SLUG" "Authentik OIDC app slug (admin frontend) for $ENVIRONMENT"

# ── Summary ────────────────────────────────────────────────────────────────────
echo ""
print_info "════════════════════════════════════════════════"
print_info "Authentik secrets populated successfully!"
print_info "Environment : $ENVIRONMENT"
print_info "Key Vault   : $KEYVAULT_NAME"
print_info "Secrets     : 8 written"
print_info "════════════════════════════════════════════════"
echo ""
print_info "Next steps:"
echo "  1. Apply the SecretProviderClass:"
echo "     kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secret-provider-class-authentik-${ENVIRONMENT}.yaml"
echo ""
echo "  2. Verify secrets are visible in Key Vault:"
echo "     az keyvault secret list --vault-name $KEYVAULT_NAME \\"
echo "       --query \"[?tags.service=='authentik' && tags.environment=='${ENVIRONMENT}'].name\" -o table"
echo ""
echo "  3. To view a secret's metadata (without value):"
echo "     az keyvault secret show --vault-name $KEYVAULT_NAME \\"
echo "       --name authentik-api-token-${ENVIRONMENT} \\"
echo "       --query '{name:name, tags:tags}' -o json"
