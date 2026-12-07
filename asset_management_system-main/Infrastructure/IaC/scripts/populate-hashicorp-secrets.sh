#!/bin/bash
# populate-hashicorp-secrets.sh
# ─────────────────────────────
# Populates ALL application secrets into HashiCorp Vault (KV v2).
# This is the on-premises equivalent of the individual populate-*.sh scripts
# which target Azure Key Vault.
#
# Usage:
#   ./populate-hashicorp-secrets.sh <environment> [--vault-addr <addr>] [--token <token>]
#
# Examples:
#   # Token auth (local / CI)
#   ./populate-hashicorp-secrets.sh development --vault-addr http://vault:8200 --token s.xxxx
#
#   # Kubernetes auth (in-cluster, uses $VAULT_TOKEN set by Vault Agent)
#   ./populate-hashicorp-secrets.sh production --vault-addr http://vault.vault.svc.cluster.local:8200
#
# Secret path layout (KV v2, mount: secret):
#   secret/assetmgmt/<environment>/postgres
#   secret/assetmgmt/<environment>/auth0
#   secret/assetmgmt/<environment>/storage
#   secret/assetmgmt/observability/grafana
#   secret/assetmgmt/observability/alertmanager
#   secret/assetmgmt/observability/postgres-exporter
#   secret/assetmgmt/observability/redis-exporter
#   secret/assetmgmt/observability/ingress

set -euo pipefail

# ── Colours ──────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
log_info()    { echo -e "${BLUE}[INFO]${NC}    $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC}   $1"; }
log_header()  { echo -e "\n${BLUE}══════════════════════════════════════════${NC}"; echo -e "${BLUE}  $1${NC}"; echo -e "${BLUE}══════════════════════════════════════════${NC}\n"; }

# ── Defaults ─────────────────────────────────────────────────────────────────
ENVIRONMENT=""
VAULT_ADDR="${VAULT_ADDR:-http://vault.vault.svc.cluster.local:8200}"
VAULT_TOKEN="${VAULT_TOKEN:-}"
MOUNT="secret"

# ── Argument parsing ─────────────────────────────────────────────────────────
if [[ $# -lt 1 ]]; then
    log_error "Usage: $0 <environment> [--vault-addr <addr>] [--token <token>]"
    log_error "  environment: development | uat | production"
    exit 1
fi

ENVIRONMENT=$1; shift

while [[ $# -gt 0 ]]; do
    case $1 in
        --vault-addr) VAULT_ADDR="$2"; shift 2 ;;
        --token)      VAULT_TOKEN="$2"; shift 2 ;;
        *) log_error "Unknown argument: $1"; exit 1 ;;
    esac
done

if [[ ! "$ENVIRONMENT" =~ ^(development|uat|production)$ ]]; then
    log_error "Environment must be: development | uat | production"
    exit 1
fi

export VAULT_ADDR
[[ -n "$VAULT_TOKEN" ]] && export VAULT_TOKEN

PREFIX="assetmgmt/${ENVIRONMENT}"

# ── Prerequisites ─────────────────────────────────────────────────────────────
check_prerequisites() {
    log_info "Checking prerequisites..."
    if ! command -v vault &>/dev/null; then
        log_error "HashiCorp Vault CLI not found. Install from https://developer.hashicorp.com/vault/downloads"
        exit 1
    fi
    if ! vault status &>/dev/null; then
        log_error "Cannot reach Vault at $VAULT_ADDR — check --vault-addr"
        exit 1
    fi
    if ! vault token lookup &>/dev/null 2>&1; then
        log_error "Not authenticated. Provide --token or set VAULT_TOKEN."
        exit 1
    fi
    log_success "Prerequisites OK (Vault $VAULT_ADDR, env=$ENVIRONMENT)"
}

# Enable KV v2 if not already enabled
ensure_kv_engine() {
    if ! vault secrets list | grep -q "^${MOUNT}/"; then
        log_info "Enabling KV v2 engine at mount '${MOUNT}'..."
        vault secrets enable -version=2 -path="${MOUNT}" kv
        log_success "KV v2 enabled at '${MOUNT}'"
    else
        log_info "KV v2 engine already enabled at '${MOUNT}'"
    fi
}

# Helper: write a KV v2 secret, prompting for each value
write_secret() {
    local path=$1; shift
    local kv_pairs=("$@")  # "key=value" pairs

    log_info "Writing secret: ${MOUNT}/${path}"
    vault kv put "${MOUNT}/${path}" "${kv_pairs[@]}"
    log_success "  ✓ ${MOUNT}/${path}"
}

# Helper: prompt user for a value (masked)
prompt_secret() {
    local prompt_text=$1
    local var_name=$2
    local default_val=${3:-}

    if [[ -n "${!var_name:-}" ]]; then
        return  # already set in environment
    fi

    echo -n "$prompt_text [${default_val:+(has default)}press Enter to keep]: "
    read -rs value; echo
    if [[ -z "$value" && -n "$default_val" ]]; then
        value="$default_val"
    fi
    printf -v "$var_name" '%s' "$value"
}

# ── Secret group: PostgreSQL ──────────────────────────────────────────────────
populate_postgres() {
    log_header "PostgreSQL — ${ENVIRONMENT}"

    prompt_secret "Postgres host"     PG_HOST
    prompt_secret "Postgres database" PG_DATABASE
    prompt_secret "Postgres username" PG_USERNAME
    prompt_secret "Postgres password" PG_PASSWORD

    write_secret "${PREFIX}/postgres" \
        "host=${PG_HOST}" \
        "database=${PG_DATABASE}" \
        "username=${PG_USERNAME}" \
        "password=${PG_PASSWORD}"
}

# ── Secret group: Auth0 ───────────────────────────────────────────────────────
populate_auth0() {
    log_header "Auth0 — ${ENVIRONMENT}"

    prompt_secret "Auth0 domain"                    AUTH0_DOMAIN
    prompt_secret "Auth0 client ID"                 AUTH0_CLIENT_ID
    prompt_secret "Auth0 client secret"             AUTH0_CLIENT_SECRET
    prompt_secret "Auth0 API identifier (audience)" AUTH0_API_IDENTIFIER
    prompt_secret "Auth0 management client ID"      AUTH0_MGMT_CLIENT_ID
    prompt_secret "Auth0 management client secret"  AUTH0_MGMT_CLIENT_SECRET

    write_secret "${PREFIX}/auth0" \
        "domain=${AUTH0_DOMAIN}" \
        "client_id=${AUTH0_CLIENT_ID}" \
        "client_secret=${AUTH0_CLIENT_SECRET}" \
        "api_identifier=${AUTH0_API_IDENTIFIER}" \
        "management_client_id=${AUTH0_MGMT_CLIENT_ID}" \
        "management_client_secret=${AUTH0_MGMT_CLIENT_SECRET}"
}

# ── Secret group: Storage ─────────────────────────────────────────────────────
populate_storage() {
    log_header "Storage — ${ENVIRONMENT}"

    prompt_secret "Storage account name"       STORAGE_ACCOUNT_NAME
    prompt_secret "Storage account key"        STORAGE_ACCOUNT_KEY
    prompt_secret "Default container name"     STORAGE_DEFAULT_CONTAINER
    prompt_secret "Public container name"      STORAGE_PUBLIC_CONTAINER

    write_secret "${PREFIX}/storage" \
        "account_name=${STORAGE_ACCOUNT_NAME}" \
        "account_key=${STORAGE_ACCOUNT_KEY}" \
        "default_container=${STORAGE_DEFAULT_CONTAINER}" \
        "public_container=${STORAGE_PUBLIC_CONTAINER}"
}

# ── Secret group: Observability (only for production / uat) ───────────────────
populate_observability() {
    if [[ "$ENVIRONMENT" == "development" ]]; then
        log_info "Skipping observability secrets for development environment"
        return
    fi

    log_header "Observability — ${ENVIRONMENT}"

    prompt_secret "Grafana admin password"       OBS_GRAFANA_PASSWORD
    prompt_secret "Ingress htpasswd"             OBS_HTPASSWD
    prompt_secret "SMTP from address"            OBS_SMTP_FROM
    prompt_secret "SMTP username"                OBS_SMTP_USERNAME
    prompt_secret "SMTP password"                OBS_SMTP_PASSWORD
    prompt_secret "Postgres exporter DSN"        OBS_POSTGRES_DSN
    prompt_secret "Redis exporter password"      OBS_REDIS_PASSWORD

    write_secret "assetmgmt/observability/grafana" \
        "admin_password=${OBS_GRAFANA_PASSWORD}"

    write_secret "assetmgmt/observability/ingress" \
        "htpasswd=${OBS_HTPASSWD}"

    write_secret "assetmgmt/observability/alertmanager" \
        "smtp_from=${OBS_SMTP_FROM}" \
        "smtp_username=${OBS_SMTP_USERNAME}" \
        "smtp_password=${OBS_SMTP_PASSWORD}"

    write_secret "assetmgmt/observability/postgres-exporter" \
        "dsn=${OBS_POSTGRES_DSN}"

    write_secret "assetmgmt/observability/redis-exporter" \
        "password=${OBS_REDIS_PASSWORD}"
}

# ── Configure Vault Kubernetes auth (optional helper) ─────────────────────────
configure_k8s_auth() {
    log_header "Vault Kubernetes Auth Setup"
    log_info "This step configures the Kubernetes auth method in Vault so that"
    log_info "pods can authenticate using their service account tokens."

    # Get K8s API server address and CA cert from current context
    K8S_HOST=$(kubectl config view --raw -o jsonpath='{.clusters[0].cluster.server}')
    K8S_CA=$(kubectl config view --raw -o jsonpath='{.clusters[0].cluster.certificate-authority-data}' | base64 -d)
    SA_JWT=$(kubectl create token default -n production 2>/dev/null || echo "")

    vault auth enable kubernetes 2>/dev/null || log_warning "kubernetes auth already enabled"

    vault write auth/kubernetes/config \
        kubernetes_host="$K8S_HOST" \
        kubernetes_ca_cert="$K8S_CA"

    # Create a read-only policy for all assetmgmt paths
    vault policy write assetmgmt-read - <<'POLICY'
path "secret/data/assetmgmt/*" {
  capabilities = ["read", "list"]
}
POLICY

    # Create the Kubernetes auth role
    vault write auth/kubernetes/role/aks-role \
        bound_service_account_names="default" \
        bound_service_account_namespaces="development,uat,production,observability" \
        policies="assetmgmt-read" \
        ttl="1h"

    log_success "Kubernetes auth configured — role: aks-role, policy: assetmgmt-read"
}

# ── Main ──────────────────────────────────────────────────────────────────────
main() {
    log_header "HashiCorp Vault Secret Population"
    log_info "Environment : $ENVIRONMENT"
    log_info "Vault addr  : $VAULT_ADDR"
    log_info "KV mount    : $MOUNT"

    check_prerequisites
    ensure_kv_engine

    populate_postgres
    populate_auth0
    populate_storage
    populate_observability

    echo ""
    log_success "All secrets written to Vault for environment: $ENVIRONMENT"
    log_info ""
    log_info "Next steps:"
    log_info "  1. Ensure Vault Kubernetes auth is configured:"
    log_info "     $0 $ENVIRONMENT --vault-addr $VAULT_ADDR  (then run configure_k8s_auth manually)"
    log_info "  2. Set SECRETS_PROVIDER=hashicorp in vault-provider.conf"
    log_info "  3. Apply SecretProviderClass manifests:"
    log_info "     kubectl apply -f secrets/providers/hashicorp/ -n $ENVIRONMENT"
    log_info "  4. Set SECRETS_BACKEND=hashicorp in your backend pod env vars"
    log_info "  5. Restart pods to pick up the new SecretProviderClass"
}

main "$@"
