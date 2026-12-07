#!/bin/bash
# =============================================================================
# deploy-observability.sh
# Deploys the observability stack using Kustomize overlays.
#
# Usage:
#   ./scripts/deploy-observability.sh production   # deploy to production
#   ./scripts/deploy-observability.sh uat          # deploy to UAT
#   ./scripts/deploy-observability.sh production --dry-run   # preview manifests
# =============================================================================

set -euo pipefail

# ── Colours ──────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'

log_info()  { echo -e "${GREEN}[INFO]${NC}  $1"; }
log_warn()  { echo -e "${YELLOW}[WARN]${NC}  $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }
log_step()  { echo -e "\n${CYAN}${BOLD}══ $1 ══${NC}"; }

# ── Arguments ─────────────────────────────────────────────────────────────────
ENV="${1:-}"
DRY_RUN="${2:-}"

if [[ -z "$ENV" ]]; then
    log_error "Environment argument required."
    echo "  Usage: $0 <environment> [--dry-run]"
    echo "  Example: $0 production"
    echo "  Example: $0 uat --dry-run"
    exit 1
fi

if [[ "$ENV" != "production" && "$ENV" != "uat" ]]; then
    log_error "Unknown environment: '$ENV'. Valid values: production | uat"
    exit 1
fi

OVERLAY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/overlays/$ENV"

if [[ ! -d "$OVERLAY_DIR" ]]; then
    log_error "Overlay directory not found: $OVERLAY_DIR"
    exit 1
fi

# ── Prerequisites check ───────────────────────────────────────────────────────
check_prerequisites() {
    log_step "Checking prerequisites"

    local missing=0

    if ! command -v kubectl &>/dev/null; then
        log_error "kubectl not found. Install kubectl first."
        missing=1
    fi

    if ! kubectl version --client &>/dev/null; then
        log_error "kubectl client error."
        missing=1
    fi

    # kubectl kustomize is built-in since kubectl v1.14
    if ! kubectl kustomize --help &>/dev/null; then
        log_error "kubectl kustomize not available. Upgrade kubectl to v1.14+."
        missing=1
    fi

    if ! kubectl cluster-info &>/dev/null; then
        log_error "Cannot connect to Kubernetes cluster. Check your kubeconfig."
        missing=1
    fi

    if [[ $missing -ne 0 ]]; then
        exit 1
    fi

    local context
    context=$(kubectl config current-context)
    log_info "Cluster context : $context"
    log_info "Target overlay  : $ENV"
    log_info "Overlay path    : $OVERLAY_DIR"
}

# ── Dry-run / preview ─────────────────────────────────────────────────────────
dry_run() {
    log_step "Dry-run — rendered manifests for '$ENV'"
    kubectl kustomize "$OVERLAY_DIR"
    echo ""
    log_info "Dry-run complete. Use without --dry-run to apply."
}

# ── Confirm before applying to production ────────────────────────────────────
confirm_production() {
    if [[ "$ENV" == "production" ]]; then
        # In CI (GitLab sets CI=true automatically) skip the interactive prompt.
        if [[ "${CI:-false}" == "true" ]]; then
            log_info "CI environment detected — skipping production confirmation prompt."
            return 0
        fi
        echo ""
        log_warn "You are about to deploy to PRODUCTION."
        read -rp "  Type 'yes' to continue: " confirm
        if [[ "$confirm" != "yes" ]]; then
            log_info "Deployment cancelled."
            exit 0
        fi
    fi
}

# ── Apply ──────────────────────────────────────────────────────────────────────
deploy() {
    log_step "Deploying observability stack — environment: $ENV"

    log_info "Applying Kustomize overlay: $OVERLAY_DIR"
    kubectl apply -k "$OVERLAY_DIR"

    log_step "Waiting for deployments to be ready"

    local deployments=(
        "grafana"
        "prometheus"
        "loki"
        "tempo"
        "alertmanager"
        "kube-state-metrics"
        "postgres-exporter"
        "redis-exporter"
    )

    for deployment in "${deployments[@]}"; do
        log_info "Waiting for $deployment ..."
        kubectl wait --for=condition=available --timeout=300s \
            deployment/"$deployment" -n observability \
            || log_warn "$deployment not ready within 300s — check: kubectl describe deployment/$deployment -n observability"
    done

    log_info "Waiting for Promtail DaemonSet ..."
    kubectl rollout status daemonset/promtail -n observability --timeout=300s \
        || log_warn "Promtail DaemonSet not ready — check: kubectl describe daemonset/promtail -n observability"
}

# ── Post-deploy access info ───────────────────────────────────────────────────
display_access_info() {
    log_step "Deployment complete"

    local grafana_url prometheus_url alertmanager_url
    if [[ "$ENV" == "production" ]]; then
        grafana_url="https://grafana.gwcassetvision.com"
        prometheus_url="https://prometheus.gwcassetvision.com"
        alertmanager_url="https://alerts.gwcassetvision.com"
    else
        grafana_url="https://grafana.uat.gwcassetvision.com"
        prometheus_url="https://prometheus.uat.gwcassetvision.com"
        alertmanager_url="https://alerts.uat.gwcassetvision.com"
    fi

    echo ""
    echo -e "${BOLD}  Environment   : $ENV${NC}"
    echo -e "  Grafana        : $grafana_url"
    echo -e "  Prometheus     : $prometheus_url"
    echo -e "  Alertmanager   : $alertmanager_url"
    echo ""
    echo -e "${BOLD}  Port-forward (local access):${NC}"
    echo "    kubectl port-forward -n observability svc/grafana      3000:3000"
    echo "    kubectl port-forward -n observability svc/prometheus   9090:9090"
    echo "    kubectl port-forward -n observability svc/alertmanager 9093:9093"
    echo ""
    echo -e "${BOLD}  Quick status check:${NC}"
    echo "    kubectl get pods -n observability"
    echo "    kubectl get pvc  -n observability"
    echo "    kubectl get ingress -n observability"
    echo ""
}

# ── Main ──────────────────────────────────────────────────────────────────────
main() {
    check_prerequisites

    if [[ "$DRY_RUN" == "--dry-run" ]]; then
        dry_run
        exit 0
    fi

    confirm_production
    deploy
    display_access_info
}

main
