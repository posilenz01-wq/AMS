#!/bin/bash

# Asset Management System Kubernetes Deployment Script
# This script handles the proper deployment order and namespace management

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
ENVIRONMENT=${1:-production}
NAMESPACE=${ENVIRONMENT}
KUSTOMIZE_DIR="."
TIMEOUT="300s"

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed or not in PATH"
        exit 1
    fi
    
    if ! command -v kustomize &> /dev/null; then
        log_error "kustomize is not installed or not in PATH"
        exit 1
    fi
    
    # Check cluster connectivity
    if ! kubectl cluster-info &> /dev/null; then
        log_error "Cannot connect to Kubernetes cluster"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# cert-manager version — bump here to upgrade cluster-wide
CERT_MANAGER_VERSION="v1.14.5"

# ── Install cert-manager (idempotent) ─────────────────────────────────────────
install_cert_manager() {
    log_info "Checking cert-manager installation..."

    # Already installed if namespace + deployment + CRDs all exist
    if kubectl get namespace cert-manager &>/dev/null \
       && kubectl get deployment cert-manager -n cert-manager &>/dev/null \
       && kubectl get crd certificates.cert-manager.io &>/dev/null; then
        log_success "cert-manager is already installed — skipping"
        return 0
    fi

    log_warning "cert-manager not found. Installing ${CERT_MANAGER_VERSION}..."
    kubectl apply -f "https://github.com/cert-manager/cert-manager/releases/download/${CERT_MANAGER_VERSION}/cert-manager.yaml"

    log_info "Waiting for cert-manager components to be ready (up to 3 min)..."
    kubectl wait --for=condition=available deployment/cert-manager           -n cert-manager --timeout=180s
    kubectl wait --for=condition=available deployment/cert-manager-webhook   -n cert-manager --timeout=180s
    kubectl wait --for=condition=available deployment/cert-manager-cainjector -n cert-manager --timeout=180s

    log_success "cert-manager ${CERT_MANAGER_VERSION} installed and ready"
}

# ── Apply Let's Encrypt ClusterIssuer (idempotent) ────────────────────────────
apply_cluster_issuer() {
    log_info "Applying Let's Encrypt ClusterIssuer..."

    local issuer_file="./cert/cluster-issuer.yaml"
    if [[ ! -f "$issuer_file" ]]; then
        log_warning "ClusterIssuer file not found at ${issuer_file} — skipping"
        return 0
    fi

    # LETSENCRYPT_EMAIL must be set (injected by GitLab CI from scoped variable)
    if [[ -z "${LETSENCRYPT_EMAIL:-}" ]]; then
        log_error "LETSENCRYPT_EMAIL is not set. Add it to GitLab CI/CD variables (scoped per environment)."
        exit 1
    fi

    # envsubst replaces ${LETSENCRYPT_EMAIL} in the YAML before applying
    if ! command -v envsubst &>/dev/null; then
        log_info "Installing envsubst (gettext)..."
        apk add --no-cache gettext 2>/dev/null || apt-get install -y gettext-base 2>/dev/null || true
    fi

    log_info "Applying ClusterIssuer with email: ${LETSENCRYPT_EMAIL}"
    envsubst '${LETSENCRYPT_EMAIL}' < "$issuer_file" | kubectl apply -f -

    # Verify the issuer becomes Ready
    log_info "Waiting for ClusterIssuer to become Ready..."
    local retries=0
    until kubectl get clusterissuer letsencrypt-prod -o jsonpath='{.status.conditions[0].status}' 2>/dev/null | grep -q "True"; do
        retries=$((retries + 1))
        if [[ $retries -ge 30 ]]; then
            log_warning "ClusterIssuer not Ready after 60s — continuing (ACME account registration may take a moment)"
            break
        fi
        sleep 2
    done

    log_success "ClusterIssuer letsencrypt-prod applied"
}

# Install ingress controller if needed
install_ingress_controller() {
    log_info "Checking NGINX Ingress Controller installation..."
    
    if kubectl get namespace ingress-nginx &> /dev/null && kubectl get deployment ingress-nginx-controller -n ingress-nginx &> /dev/null; then
        log_success "NGINX Ingress Controller is already installed"
        return 0
    fi
    
    log_warning "NGINX Ingress Controller not found. Installing..."
    
    # Check if the installation script exists
    if [[ -f "./ingress/install-ingress-controller.sh" ]]; then
        log_info "Using local installation script..."
        ./ingress/install-ingress-controller.sh install
    else
        log_info "Using direct kubectl apply method..."
        kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.3.0/deploy/static/provider/cloud/deploy.yaml
        
        # Wait for the ingress controller to be ready
        log_info "Waiting for NGINX Ingress Controller to be ready..."
        kubectl wait --for=condition=available deployment/ingress-nginx-controller -n ingress-nginx --timeout=300s
    fi
    
    log_success "NGINX Ingress Controller installation completed"
}

# Deploy in proper order
deploy_ordered() {
    log_info "Starting ordered deployment to namespace: $NAMESPACE (environment: $ENVIRONMENT)"
    
    # Step 0a: Install NGINX Ingress Controller if needed
    if [[ "${SKIP_INGRESS_INSTALL:-false}" != "true" ]]; then
        install_ingress_controller
    else
        log_info "Skipping ingress controller installation (SKIP_INGRESS_INSTALL=true)"
    fi

    # Step 0b: Install cert-manager + apply ClusterIssuer (Let's Encrypt TLS)
    # Runs every deployment — both functions are idempotent (skip if already present).
    # Ensures TLS is never missing after a fresh cluster build or IP change.
    if [[ "${SKIP_CERT_MANAGER_INSTALL:-false}" != "true" ]]; then
        install_cert_manager
        apply_cluster_issuer
    else
        log_info "Skipping cert-manager installation (SKIP_CERT_MANAGER_INSTALL=true)"
    fi

    # Step 1: Replace namespace and image placeholders
    log_info "Step 1: Replacing namespace placeholders for environment: $ENVIRONMENT"
    
    # Replace deployment timestamp and build version if provided
    DEPLOYMENT_TIMESTAMP=$(date -u +"%Y%m%d%H%M%S")
    BUILD_VERSION=${BUILD_VERSION:-"latest"}
    sed -i "s|{{DEPLOYMENT_TIMESTAMP}}|$DEPLOYMENT_TIMESTAMP|g" ./frontend/frontend-$ENVIRONMENT.yaml
    sed -i "s|{{BUILD_VERSION}}|$BUILD_VERSION|g" ./frontend/frontend-$ENVIRONMENT.yaml
    sed -i "s|{{DEPLOYMENT_TIMESTAMP}}|$DEPLOYMENT_TIMESTAMP|g" ./frontend/admin-frontend-$ENVIRONMENT.yaml
    sed -i "s|{{BUILD_VERSION}}|$BUILD_VERSION|g" ./frontend/admin-frontend-$ENVIRONMENT.yaml
    if [[ -f "./docs/docs-$ENVIRONMENT.yaml" ]]; then
        sed -i "s|{{DEPLOYMENT_TIMESTAMP}}|$DEPLOYMENT_TIMESTAMP|g" ./docs/docs-$ENVIRONMENT.yaml
        sed -i "s|{{BUILD_VERSION}}|$BUILD_VERSION|g" ./docs/docs-$ENVIRONMENT.yaml
    fi
    
    # Replace image placeholders if they exist (for CI/CD usage)
    if [[ -n "${FRONTEND_IMAGE:-}" ]]; then
        log_info "Replacing frontend image placeholder with: $FRONTEND_IMAGE"
        sed -i "s|{{FRONTEND_IMAGE}}|$FRONTEND_IMAGE|g" ./frontend/frontend-$ENVIRONMENT.yaml
    fi
    
    if [[ -n "${ADMIN_FRONTEND_IMAGE:-}" ]]; then
        log_info "Replacing admin-frontend image placeholder with: $ADMIN_FRONTEND_IMAGE"
        sed -i "s|{{ADMIN_FRONTEND_IMAGE}}|$ADMIN_FRONTEND_IMAGE|g" ./frontend/admin-frontend-$ENVIRONMENT.yaml
    fi
    
    if [[ -n "${BACKEND_IMAGE:-}" ]]; then
        log_info "Replacing backend image placeholder with: $BACKEND_IMAGE"
        sed -i "s|{{BACKEND_IMAGE}}|$BACKEND_IMAGE|g" ./backend/backend-$ENVIRONMENT.yaml
    fi

    # MCP server runs the backend image (different command) - same image, same rollout
    if [[ -n "${BACKEND_IMAGE:-}" ]] && [[ -f "./mcp/mcp-$ENVIRONMENT.yaml" ]]; then
        log_info "Replacing MCP backend image placeholder with: $BACKEND_IMAGE"
        sed -i "s|{{BACKEND_IMAGE}}|$BACKEND_IMAGE|g" ./mcp/mcp-$ENVIRONMENT.yaml
    fi

    if [[ -n "${RFID_MIDDLEWARE_IMAGE:-}" ]] && [[ -f "./rfid/rfid-middleware-$ENVIRONMENT.yaml" ]]; then
        log_info "Replacing RFID middleware image placeholder with: $RFID_MIDDLEWARE_IMAGE"
        sed -i "s|{{RFID_MIDDLEWARE_IMAGE}}|$RFID_MIDDLEWARE_IMAGE|g" \
            ./rfid/rfid-middleware-$ENVIRONMENT.yaml
    fi

    if [[ -n "${BACKEND_IMAGE:-}" ]] && [[ -f "./rfid/rfid-async-worker-$ENVIRONMENT.yaml" ]]; then
        log_info "Replacing RFID async worker backend image placeholder with: $BACKEND_IMAGE"
        sed -i "s|{{BACKEND_IMAGE}}|$BACKEND_IMAGE|g" \
            ./rfid/rfid-async-worker-$ENVIRONMENT.yaml
    fi

    if [[ -n "${FRONTEND_BASE_URL:-}" ]]; then
        log_info "Replacing FRONTEND_BASE_URL placeholder with: $FRONTEND_BASE_URL"
        sed -i "s|{{FRONTEND_BASE_URL}}|$FRONTEND_BASE_URL|g" ./backend/backend-$ENVIRONMENT.yaml
        [[ -f "./mcp/mcp-$ENVIRONMENT.yaml" ]] && sed -i "s|{{FRONTEND_BASE_URL}}|$FRONTEND_BASE_URL|g" ./mcp/mcp-$ENVIRONMENT.yaml || true
    fi

    if [[ -n "${ADMIN_FRONTEND_URL:-}" ]]; then
        log_info "Replacing ADMIN_FRONTEND_URL placeholder with: $ADMIN_FRONTEND_URL"
        sed -i "s|{{ADMIN_FRONTEND_URL}}|$ADMIN_FRONTEND_URL|g" ./backend/backend-$ENVIRONMENT.yaml
        [[ -f "./mcp/mcp-$ENVIRONMENT.yaml" ]] && sed -i "s|{{ADMIN_FRONTEND_URL}}|$ADMIN_FRONTEND_URL|g" ./mcp/mcp-$ENVIRONMENT.yaml || true
    fi

    if [[ -n "${DOCS_IMAGE:-}" ]] && [[ -f "./docs/docs-$ENVIRONMENT.yaml" ]]; then
        log_info "Replacing docs image placeholder with: $DOCS_IMAGE"
        sed -i "s|{{DOCS_IMAGE}}|$DOCS_IMAGE|g" ./docs/docs-$ENVIRONMENT.yaml
    fi

    log_success "Namespace and image placeholders replaced"
    
    # Step 2: Create namespace and network policies
    log_info "Step 2: Creating namespace and network policies..."
    kubectl apply -f ./namespace/namespace-$ENVIRONMENT.yaml --timeout=$TIMEOUT
    kubectl wait --for=condition=Ready namespace/$NAMESPACE --timeout=$TIMEOUT || true
    log_success "Namespace and network policies created"
    
    # Step 3: Create RBAC resources
    log_info "Step 3: Creating RBAC resources..."
    kubectl apply -f ./rbac/rbac-$ENVIRONMENT.yaml --timeout=$TIMEOUT
    log_success "RBAC resources created"
    
    # Step 4: Create secrets (should be done manually or via external secret management)
    log_warning "Step 4: Secrets need to be created manually or via external secret management"
    log_info "Checking if secrets exist..."

    REQUIRED_SECRETS=("database-secret" "redis-secret" "django-secret" "storage-secret")
    for secret in "${REQUIRED_SECRETS[@]}"; do
        if kubectl get secret $secret -n $NAMESPACE &> /dev/null; then
            log_success "Secret $secret exists"
        else
            log_warning "Secret $secret does not exist - creating placeholder"
            kubectl apply -f ./secrets/secrets-$ENVIRONMENT.yaml --timeout=$TIMEOUT || true
        fi
    done

    # Step 4b: Deploy SecretProviderClass manifests
    # ── The active provider is read from vault-provider.conf (ONE PLACE to change). ──
    log_info "Step 4b: Deploying SecretProviderClass manifests..."

    # Load vault provider configuration
    VAULT_CONF="$(dirname "$0")/vault-provider.conf"
    if [[ -f "$VAULT_CONF" ]]; then
        # shellcheck source=vault-provider.conf
        source "$VAULT_CONF"
        log_info "Vault provider: ${SECRETS_PROVIDER:-azure} (from vault-provider.conf)"
    else
        log_warning "vault-provider.conf not found — defaulting to SECRETS_PROVIDER=azure"
        SECRETS_PROVIDER="azure"
    fi

    # SecretProviderClass manifests live under secrets/providers/<provider>/
    SPC_DIR="./secrets/providers/${SECRETS_PROVIDER}"
    if [[ ! -d "$SPC_DIR" ]]; then
        log_error "SecretProviderClass directory '$SPC_DIR' not found."
        log_error "Valid providers: azure, hashicorp"
        exit 1
    fi
    log_info "Using SecretProviderClass manifests from: $SPC_DIR"

    # Check CSI driver is running
    log_info "Checking if Secrets Store CSI Driver is available on the cluster..."
    if ! kubectl get daemonset -n kube-system -l app=secrets-store-csi-driver &> /dev/null || \
       [[ "$(kubectl get pods -n kube-system -l app=secrets-store-csi-driver --no-headers 2>/dev/null | grep -c Running)" -eq 0 ]]; then
        log_warning "Secrets Store CSI Driver DaemonSet not found or no pods Running in kube-system."
        if [[ "$SECRETS_PROVIDER" == "azure" ]]; then
            log_warning "For Azure: az aks enable-addons --addons azure-keyvault-secrets-provider --resource-group <RG> --name <CLUSTER>"
        else
            log_warning "For HashiCorp: helm install vault hashicorp/vault --set 'csi.enabled=true' -n vault --create-namespace"
        fi
        log_warning "Continuing — SecretProviderClass objects will be applied but pods may fail until the CSI driver is ready."
    else
        log_success "Secrets Store CSI Driver is running (provider: $SECRETS_PROVIDER)"
    fi

    # Apply all SecretProviderClass manifests for this environment
    for group in auth0 storage postgres; do
        SPC_FILE="${SPC_DIR}/secret-provider-class-${group}-${ENVIRONMENT}.yaml"
        if [[ -f "$SPC_FILE" ]]; then
            kubectl apply -f "$SPC_FILE" --timeout=$TIMEOUT
            log_success "SecretProviderClass (${group}) applied for ${ENVIRONMENT} [${SECRETS_PROVIDER}]"
        else
            log_warning "${SPC_FILE} not found — skipping"
        fi
    done

    # Step 5: Create Databse, Cache, ConfigMaps.
    log_info "Step 5: Creating ConfigMaps and Secrets..."

    # Apply ConfigMap if it exists (production configmap removed due to sensitive data)
    if [[ -f "configmap/configmap-$ENVIRONMENT.yaml" ]]; then
        kubectl apply -f configmap/configmap-$ENVIRONMENT.yaml --timeout=$TIMEOUT
        log_success "ConfigMap applied"
    else
        log_warning "ConfigMap file configmap/configmap-$ENVIRONMENT.yaml not found - skipping"
        log_info "Note: ConfigMaps with sensitive data should be managed via Azure Key Vault or external secret management"
    fi

    kubectl apply -f databases/postgres-$ENVIRONMENT.yaml
    kubectl apply -f cache/redis-$ENVIRONMENT.yaml

    # UAT / Development / Production Mosquitto MQTT broker
    if [[ "$ENVIRONMENT" == "uat" || "$ENVIRONMENT" == "development" || "$ENVIRONMENT" == "production" ]] && [[ -f "./mqtt/mqtt-$ENVIRONMENT.yaml" ]]; then
        log_info "Deploying $ENVIRONMENT Mosquitto MQTT broker..."
        kubectl apply -f "./mqtt/mqtt-$ENVIRONMENT.yaml" --timeout=$TIMEOUT
        log_success "$ENVIRONMENT Mosquitto MQTT broker deployed"
    fi

    # UAT / Development / Production RabbitMQ for RFID ingestion
    if [[ "$ENVIRONMENT" == "uat" || "$ENVIRONMENT" == "development" || "$ENVIRONMENT" == "production" ]] && [[ -f "./rabbitmq/rabbitmq-$ENVIRONMENT.yaml" ]]; then
        log_info "Creating/updating RabbitMQ secret..."

        kubectl create secret generic rabbitmq-secret \
            --namespace "$NAMESPACE" \
            --from-literal=username="$RABBITMQ_USERNAME" \
            --from-literal=password="$RABBITMQ_PASSWORD" \
            --from-literal=vhost="$RABBITMQ_VHOST" \
            --dry-run=client -o yaml | kubectl apply -f -

        log_success "RabbitMQ secret configured"

        log_info "Deploying $ENVIRONMENT RabbitMQ..."
        kubectl apply -f "./rabbitmq/rabbitmq-$ENVIRONMENT.yaml" --timeout=$TIMEOUT
        log_success "$ENVIRONMENT RabbitMQ deployed"
    fi

    # MQTT credentials: two distinct secrets, matching apps.core.mqtt_security's
    # own separation - the dynsec ADMIN account (creates/revokes reader and
    # consumer credentials; used by backend/celery/rfid-async-worker, all of
    # which share the Django settings module that reads MQTT_ADMIN_USERNAME/
    # PASSWORD) vs. the CONSUMER account (read-only subscribe; used only by
    # rfid-middleware). Never combine these into one secret - the consumer
    # credential intentionally can't administer the broker.
    if [[ "$ENVIRONMENT" == "uat" || "$ENVIRONMENT" == "development" || "$ENVIRONMENT" == "production" ]] && [[ -f "./mqtt/mqtt-$ENVIRONMENT.yaml" ]]; then
        if [[ -z "${MQTT_ADMIN_USERNAME:-}" || -z "${MQTT_ADMIN_PASSWORD:-}" || -z "${MQTT_USERNAME:-}" || -z "${MQTT_PASSWORD:-}" ]]; then
            log_error "MQTT_ADMIN_USERNAME/MQTT_ADMIN_PASSWORD/MQTT_USERNAME/MQTT_PASSWORD not set for $ENVIRONMENT - refusing to write empty MQTT secrets"
            exit 1
        fi
        log_info "Creating/updating MQTT admin secret..."

        kubectl create secret generic mqtt-admin-secret \
            --namespace "$NAMESPACE"  \
            --from-literal=username="$MQTT_ADMIN_USERNAME" \
            --from-literal=password="$MQTT_ADMIN_PASSWORD" \
            --dry-run=client -o yaml | kubectl apply -f -

        log_success "MQTT admin secret configured"

        log_info "Creating/updating MQTT consumer secret..."

        kubectl create secret generic mqtt-consumer-secret \
            --namespace "$NAMESPACE"  \
            --from-literal=username="$MQTT_USERNAME" \
            --from-literal=password="$MQTT_PASSWORD" \
            --dry-run=client -o yaml | kubectl apply -f -

        log_success "MQTT consumer secret configured"
    fi

    # UAT / Development / Production RFID Middleware
    if [[ "$ENVIRONMENT" == "uat" || "$ENVIRONMENT" == "development" || "$ENVIRONMENT" == "production" ]] && [[ -f "./rfid/rfid-middleware-$ENVIRONMENT.yaml" ]]; then
        log_info "Deploying $ENVIRONMENT RFID Middleware..."
        kubectl apply -f "./rfid/rfid-middleware-$ENVIRONMENT.yaml" --timeout=$TIMEOUT
        log_success "$ENVIRONMENT RFID Middleware deployed"
    fi

    # UAT / Development / Production RFID Async Worker
    if [[ "$ENVIRONMENT" == "uat" || "$ENVIRONMENT" == "development" || "$ENVIRONMENT" == "production" ]] && [[ -f "./rfid/rfid-async-worker-$ENVIRONMENT.yaml" ]]; then
        log_info "Deploying $ENVIRONMENT RFID Async Worker..."
        kubectl apply -f "./rfid/rfid-async-worker-$ENVIRONMENT.yaml" --timeout=$TIMEOUT
        log_success "$ENVIRONMENT RFID Async Worker deployed"
    fi

    log_success "Database, Cache, and ConfigMaps deployment completed"

    # Step 6: Deploy applications using kustomize
    log_info "Step 6: Deploying applications using kustomize..."
    kubectl apply -f ./frontend/frontend-$ENVIRONMENT.yaml --timeout=$TIMEOUT
    kubectl apply -f ./frontend/admin-frontend-$ENVIRONMENT.yaml --timeout=$TIMEOUT
    kubectl apply -f ./backend/backend-$ENVIRONMENT.yaml --timeout=$TIMEOUT
    if [[ -f "./mcp/mcp-$ENVIRONMENT.yaml" ]]; then
        kubectl apply -f ./mcp/mcp-$ENVIRONMENT.yaml --timeout=$TIMEOUT
        log_info "MCP server deployed"
    fi
    if [[ -f "./docs/docs-$ENVIRONMENT.yaml" ]]; then
        kubectl apply -f ./docs/docs-$ENVIRONMENT.yaml --timeout=$TIMEOUT
        log_info "Docs (user guide) deployed"
    else
        log_warning "docs/docs-$ENVIRONMENT.yaml not found — skipping docs deployment"
    fi
    log_success "Applications deployed"

    # Step 7: Deploy ingress resources
    log_info "Step 7: Deploying ingress resources..."
    if [[ -f "./ingress/ingress-$ENVIRONMENT.yaml" ]]; then
        kubectl apply -f ./ingress/ingress-$ENVIRONMENT.yaml --timeout=$TIMEOUT
        log_success "Ingress resources deployed"
    else
        log_warning "Ingress file ./ingress/ingress-$ENVIRONMENT.yaml not found"
    fi

    # UAT/ Production- MQTT TCP routing
    if [[ "$ENVIRONMENT" == "uat" || "$ENVIRONMENT" == "production" ]] && [[ -f "./ingress/mqtt-tcp-$ENVIRONMENT.yaml" ]]; then
        log_info "Configuring $ENVIRONMENT MQTT TCP routing on port 1883..."

        # 1. Create/update TCP services mapping
        kubectl apply -f "./ingress/mqtt-tcp-$ENVIRONMENT.yaml" --timeout=$TIMEOUT

        # 2. Configure ingress-nginx controller to read the TCP services ConfigMap
        if ! kubectl get deployment ingress-nginx-controller \
            -n ingress-nginx \
            -o jsonpath='{.spec.template.spec.containers[0].args}' \
            | grep -q "tcp-services-configmap"; then

            kubectl patch deployment ingress-nginx-controller \
                -n ingress-nginx \
                --type='json' \
                -p='[
                  {
                    "op": "add",
                    "path": "/spec/template/spec/containers/0/args/-",
                    "value": "--tcp-services-configmap=ingress-nginx/tcp-services"
                  }
                ]'
        fi

        # 3. Expose MQTT port 1883 on the ingress-nginx LoadBalancer Service
        if ! kubectl get service ingress-nginx-controller \
            -n ingress-nginx \
            -o jsonpath='{.spec.ports[*].port}' \
            | grep -qw "1883"; then

            kubectl patch service ingress-nginx-controller \
                -n ingress-nginx \
                --type='json' \
                -p='[
                  {
                    "op": "add",
                    "path": "/spec/ports/-",
                    "value": {
                      "name": "mqtt",
                      "port": 1883,
                      "protocol": "TCP",
                      "targetPort": 1883
                    }
                  }
                ]'
        fi

        kubectl rollout status deployment/ingress-nginx-controller \
            -n ingress-nginx \
            --timeout=$TIMEOUT

        log_success "$ENVIRONMENT MQTT TCP routing configured"
    fi
    
    # TODO(follow-up): replace this custom-port step with a normal sub-domain Ingress on 443
    # (mcp.dev / mcp.uat.gwcassetvision.com) - see the TODO at the top of mcp/mcp-*.yaml.
    # Dev/UAT - MCP server public TCP port (TLS is terminated in the MCP pod, not by nginx).
    # Dev and UAT use different ports so they cannot collide if they share one ingress controller.
    # The tcp-services ConfigMap is shared with MQTT (mqtt-tcp-*.yaml), so a key is MERGED in here
    # (never `kubectl apply` a second file with the same ConfigMap name - it would drop the other keys).
    if [[ -f "./mcp/mcp-$ENVIRONMENT.yaml" ]]; then
        case "$ENVIRONMENT" in
            development) MCP_PUBLIC_PORT=8002 ;;
            uat)         MCP_PUBLIC_PORT=8001 ;;
            *)           MCP_PUBLIC_PORT="" ;;
        esac
        if [[ -n "$MCP_PUBLIC_PORT" ]]; then
            log_info "Exposing MCP on public TCP port $MCP_PUBLIC_PORT..."

            kubectl get configmap tcp-services -n ingress-nginx &> /dev/null ||                 kubectl create configmap tcp-services -n ingress-nginx
            kubectl patch configmap tcp-services -n ingress-nginx --type merge                 -p "{\"data\":{\"$MCP_PUBLIC_PORT\":\"$NAMESPACE/mcp-service:$MCP_PUBLIC_PORT\"}}"

            if ! kubectl get deployment ingress-nginx-controller -n ingress-nginx                 -o jsonpath='{.spec.template.spec.containers[0].args}' | grep -q "tcp-services-configmap"; then
                kubectl patch deployment ingress-nginx-controller -n ingress-nginx --type='json'                     -p='[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--tcp-services-configmap=ingress-nginx/tcp-services"}]'
            fi

            if ! kubectl get service ingress-nginx-controller -n ingress-nginx                 -o jsonpath='{.spec.ports[*].port}' | grep -qw "$MCP_PUBLIC_PORT"; then
                kubectl patch service ingress-nginx-controller -n ingress-nginx --type='json'                     -p="[{\"op\":\"add\",\"path\":\"/spec/ports/-\",\"value\":{\"name\":\"mcp-$ENVIRONMENT\",\"port\":$MCP_PUBLIC_PORT,\"protocol\":\"TCP\",\"targetPort\":$MCP_PUBLIC_PORT}}]"
            fi
            log_success "MCP exposed on port $MCP_PUBLIC_PORT"
        fi
    fi

    # Step 8: Wait for deployments to be ready
    log_info "Step 8: Waiting for deployments to be ready..."

    kubectl rollout restart deployment/frontend-deployment -n $NAMESPACE
    kubectl rollout restart deployment/admin-frontend-deployment -n $NAMESPACE
    kubectl rollout restart deployment/backend-deployment -n $NAMESPACE
    kubectl rollout restart deployment/celery-worker-deployment -n $NAMESPACE
    kubectl rollout restart deployment/celery-beat-deployment -n $NAMESPACE
    kubectl get deployment/mcp-deployment -n $NAMESPACE &> /dev/null && \
        kubectl rollout restart deployment/mcp-deployment -n $NAMESPACE || true
    kubectl get deployment/docs-deployment -n $NAMESPACE &> /dev/null && \
        kubectl rollout restart deployment/docs-deployment -n $NAMESPACE || true
    # RFID async worker (dev/uat): restart so it picks up rotated Secret values
    if [[ "$ENVIRONMENT" == "uat" || "$ENVIRONMENT" == "development" ]] && \
       kubectl get deployment/rfid-async-worker-deployment -n $NAMESPACE &> /dev/null; then
        kubectl rollout restart deployment/rfid-async-worker-deployment -n $NAMESPACE
    fi

    kubectl rollout status deployment/backend-deployment -n $NAMESPACE --timeout=$TIMEOUT \
    || echo "WARN: backend rollout didn't finish within timeout; continuing pipeline."
    kubectl rollout status deployment/frontend-deployment -n $NAMESPACE --timeout=$TIMEOUT \
    || echo "WARN: frontend rollout didn't finish within timeout; continuing pipeline."
    kubectl rollout status deployment/admin-frontend-deployment -n $NAMESPACE --timeout=$TIMEOUT \
    || echo "WARN: admin-frontend rollout didn't finish within timeout; continuing pipeline."
    kubectl rollout status deployment/celery-worker-deployment -n $NAMESPACE --timeout=$TIMEOUT \
    || echo "WARN: celery-worker rollout didn't finish within timeout; continuing pipeline."
    kubectl rollout status deployment/celery-beat-deployment -n $NAMESPACE --timeout=$TIMEOUT \
    || echo "WARN: celery-beat rollout didn't finish within timeout; continuing pipeline."
    kubectl get deployment/mcp-deployment -n $NAMESPACE &> /dev/null && \
        { kubectl rollout status deployment/mcp-deployment -n $NAMESPACE --timeout=$TIMEOUT \
          || echo "WARN: mcp rollout didn't finish within timeout; continuing pipeline."; } || true
    kubectl get deployment/docs-deployment -n $NAMESPACE &> /dev/null && \
        { kubectl rollout status deployment/docs-deployment -n $NAMESPACE --timeout=$TIMEOUT \
          || echo "WARN: docs rollout didn't finish within timeout; continuing pipeline."; } || true
    # RFID async worker (dev/uat): fail the job so a crash-looping worker isn't hidden
    if [[ "$ENVIRONMENT" == "uat" || "$ENVIRONMENT" == "development" ]] && \
       kubectl get deployment/rfid-async-worker-deployment -n $NAMESPACE &> /dev/null; then
        kubectl rollout status deployment/rfid-async-worker-deployment -n $NAMESPACE --timeout=$TIMEOUT \
        || { log_error "rfid-async-worker rollout failed"; exit 1; }
    fi

    log_success "All deployments are ready"
}

# Rollback function
rollback() {
    log_warning "Rolling back deployment..."
    kubectl rollout undo deployment/frontend-deployment -n $NAMESPACE
    kubectl rollout undo deployment/admin-frontend-deployment -n $NAMESPACE
    kubectl rollout undo deployment/backend-deployment -n $NAMESPACE
    kubectl rollout undo deployment/celery-worker-deployment -n $NAMESPACE
    kubectl rollout undo deployment/celery-beat-deployment -n $NAMESPACE
    kubectl get deployment/mcp-deployment -n $NAMESPACE &> /dev/null && \
        kubectl rollout undo deployment/mcp-deployment -n $NAMESPACE || true
    log_success "Rollback completed"
}

# Status check
check_status() {
    log_info "Checking deployment status..."
    
    echo "=== Namespace Status ==="
    kubectl get namespace $NAMESPACE
    
    echo "=== Pod Status ==="
    kubectl get pods -n $NAMESPACE
    
    echo "=== Service Status ==="
    kubectl get services -n $NAMESPACE
    
    echo "=== Deployment Status ==="
    kubectl get deployments -n $NAMESPACE
    
    echo "=== HPA Status ==="
    kubectl get hpa -n $NAMESPACE
    
    echo "=== Events ==="
    kubectl get events -n $NAMESPACE --sort-by='.lastTimestamp' | tail -10
}

# Cleanup function
cleanup() {
    log_warning "Cleaning up resources..."
    read -p "Are you sure you want to delete all resources in namespace $NAMESPACE? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        kubectl delete namespace $NAMESPACE --timeout=$TIMEOUT
        log_success "Cleanup completed"
    else
        log_info "Cleanup cancelled"
    fi
}

# Main function
main() {
    # Handle command parameter (second argument or first if no environment specified)
    local command="${2:-${1:-deploy}}"
    
    # If first argument is a command, treat it as such (backward compatibility)
    if [[ "$1" =~ ^(deploy|rollback|status|cleanup|help|-h|--help)$ ]]; then
        ENVIRONMENT="production"
        NAMESPACE="production"
        command="$1"
    fi
    
    # Validate environment (only if not showing help)
    if [[ "$command" != "help" && "$command" != "-h" && "$command" != "--help" ]]; then
        if [[ ! "$ENVIRONMENT" =~ ^(development|uat|production)$ ]]; then
            log_error "Invalid environment: $ENVIRONMENT. Must be 'development', 'uat', or 'production'"
            exit 1
        fi
    fi
    
    case "$command" in
        "deploy")
            check_prerequisites
            deploy_ordered
            check_status
            ;;
        "rollback")
            rollback
            ;;
        "status")
            check_status
            ;;
        "cleanup")
            cleanup
            ;;
        "help"|"-h"|"--help")
            echo "Usage: $0 [environment] [deploy|rollback|status|cleanup|help]"
            echo "Environment:"
            echo "  development - Deploy to development namespace (triggered by develop branch)"
            echo "  uat         - Deploy to uat namespace (triggered by main branch merge)"
            echo "  production  - Deploy to production namespace (triggered by release tag, manual)"
            echo ""
            echo "Commands:"
            echo "  deploy   - Deploy the application (default)"
            echo "  rollback - Rollback to previous version"
            echo "  status   - Check deployment status"
            echo "  cleanup  - Delete all resources"
            echo "  help     - Show this help message"
            echo ""
            echo "Environment Variables:"
            echo "  SKIP_INGRESS_INSTALL - Skip ingress controller installation (default: false)"
            echo "  BUILD_VERSION        - Build version for image tagging (default: latest)"
            echo "  FRONTEND_IMAGE       - Override frontend image"
            echo "  ADMIN_FRONTEND_IMAGE - Override admin-frontend image"
            echo "  BACKEND_IMAGE        - Override backend image"
            echo "  DOCS_IMAGE           - Override docs (user guide) image"
            echo ""
            echo "Examples:"
            echo "  $0 development deploy"
            echo "  $0 uat deploy"
            echo "  $0 production deploy"
            echo "  $0 production status"
            echo "  $0 development cleanup"
            echo "  SKIP_INGRESS_INSTALL=true $0 uat deploy"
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
