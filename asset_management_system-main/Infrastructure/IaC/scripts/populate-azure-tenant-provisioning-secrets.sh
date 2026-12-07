#!/bin/bash
# populate-azure-tenant-provisioning-secrets.sh
#
# Seeds Azure Key Vault with the 5 secrets required by
# secret-provider-class-azure-tenant-provisioning-production.yaml
#
# These are the same service-principal credentials stored in GitLab CI variables.
# Run this once (or re-run idempotently) when the Key Vault already exists.
#
# Usage:
#   export AZURE_CLIENT_ID=...
#   export AZURE_CLIENT_SECRET=...
#   export AZURE_TENANT_ID=...
#   export AZURE_SUBSCRIPTION_ID=...
#   export AZURE_KEY_VAULT_URL=https://kv-ams-westeu-p0kstd.vault.azure.net/
#   ./populate-azure-tenant-provisioning-secrets.sh [production|uat|development]
#
# Prerequisites: az CLI logged in with rights to write secrets to the Key Vault.

set -euo pipefail

ENVIRONMENT="${1:-production}"
KV_NAME="kv-ams-westeu-p0kstd"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
log_info()    { echo -e "${YELLOW}[INFO]${NC}  $1"; }
log_success() { echo -e "${GREEN}[OK]${NC}    $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# Validate required env vars
for var in AZURE_CLIENT_ID AZURE_CLIENT_SECRET AZURE_TENANT_ID AZURE_SUBSCRIPTION_ID AZURE_KEY_VAULT_URL; do
    [[ -z "${!var:-}" ]] && log_error "Environment variable $var is not set."
done

log_info "Populating Key Vault '$KV_NAME' for environment: $ENVIRONMENT"

set_secret() {
    local secret_name="$1"
    local secret_value="$2"
    log_info "Setting secret: $secret_name"
    az keyvault secret set \
        --vault-name "$KV_NAME" \
        --name "$secret_name" \
        --value "$secret_value" \
        --output none
    log_success "$secret_name set"
}

set_secret "azure-tenant-provisioning-subscription-id-${ENVIRONMENT}" "$AZURE_SUBSCRIPTION_ID"
set_secret "azure-tenant-provisioning-tenant-id-${ENVIRONMENT}"       "$AZURE_TENANT_ID"
set_secret "azure-tenant-provisioning-client-id-${ENVIRONMENT}"       "$AZURE_CLIENT_ID"
set_secret "azure-tenant-provisioning-client-secret-${ENVIRONMENT}"   "$AZURE_CLIENT_SECRET"
set_secret "azure-tenant-provisioning-key-vault-url-${ENVIRONMENT}"   "$AZURE_KEY_VAULT_URL"

echo ""
log_success "All 5 azure-tenant-provisioning secrets written to Key Vault '$KV_NAME'."
echo ""
echo "Next steps:"
echo "  1. Apply the SecretProviderClass:"
echo "     kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secret-provider-class-azure-tenant-provisioning-${ENVIRONMENT}.yaml"
echo "  2. Roll out backend to trigger CSI secret creation:"
echo "     kubectl rollout restart deployment/backend-deployment -n ${ENVIRONMENT}"
echo "     kubectl rollout restart deployment/celery-worker-deployment -n ${ENVIRONMENT}"
echo "     kubectl rollout restart deployment/celery-beat-deployment -n ${ENVIRONMENT}"
echo "  3. Verify the secret was created:"
echo "     kubectl get secret azure-tenant-provisioning-secrets -n ${ENVIRONMENT}"
