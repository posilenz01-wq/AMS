#!/bin/bash

###############################################################################
# Observability Stack Deployment Script
# Deploys Prometheus, Grafana, Loki, Tempo, Alertmanager, and Exporters
###############################################################################

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
NAMESPACE="observability"
KUBECTL="kubectl"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl not found. Please install kubectl."
        exit 1
    fi
    
    if ! kubectl cluster-info &> /dev/null; then
        log_error "Cannot connect to Kubernetes cluster. Please check your kubeconfig."
        exit 1
    fi
    
    log_info "Prerequisites check passed"
}

create_namespace() {
    log_info "Creating observability namespace..."
    $KUBECTL apply -f namespace.yaml
    log_info "Namespace created"
}

deploy_prometheus() {
    log_info "Deploying Prometheus..."
    $KUBECTL apply -f prometheus/prometheus-config.yaml
    $KUBECTL apply -f prometheus/prometheus-rules.yaml
    $KUBECTL apply -f prometheus/prometheus-deployment.yaml
    log_info "Prometheus deployed"
}

deploy_grafana() {
    log_info "Deploying Grafana..."
    
    # Check if Grafana admin password secret exists
    if ! $KUBECTL get secret grafana-admin-secret -n $NAMESPACE &> /dev/null; then
        log_warn "Grafana admin secret not found. Using default from manifest."
        log_warn "IMPORTANT: Change the default password after deployment!"
    fi
    
    $KUBECTL apply -f grafana/grafana-deployment.yaml
    log_info "Grafana deployed"
}

deploy_loki() {
    log_info "Deploying Loki..."
    $KUBECTL apply -f loki/loki-config.yaml
    $KUBECTL apply -f loki/loki-deployment.yaml
    log_info "Loki deployed"
}

deploy_promtail() {
    log_info "Deploying Promtail..."
    $KUBECTL apply -f loki/promtail-config.yaml
    $KUBECTL apply -f loki/promtail-daemonset.yaml
    log_info "Promtail deployed"
}

deploy_tempo() {
    log_info "Deploying Tempo..."
    $KUBECTL apply -f tempo/tempo-config.yaml
    $KUBECTL apply -f tempo/tempo-deployment.yaml
    log_info "Tempo deployed"
}

deploy_alertmanager() {
    log_info "Deploying Alertmanager..."
    
    log_warn "IMPORTANT: Update alertmanager-config.yaml with your email/Slack settings before production use!"
    
    $KUBECTL apply -f alertmanager/alertmanager-config.yaml
    $KUBECTL apply -f alertmanager/alertmanager-deployment.yaml
    log_info "Alertmanager deployed"
}

deploy_exporters() {
    log_info "Deploying exporters..."
    
    # Deploy kube-state-metrics
    $KUBECTL apply -f exporters/kube-state-metrics.yaml
    log_info "kube-state-metrics deployed"
    
    # Deploy database exporters
    log_warn "Updating database exporter secrets with actual credentials..."
    log_warn "Please update the following secrets with your database credentials:"
    log_warn "  - postgres-exporter-secret in exporters/postgres-exporter.yaml"
    log_warn "  - redis-exporter-secret in exporters/redis-exporter.yaml"

    $KUBECTL apply -f exporters/postgres-exporter.yaml
    $KUBECTL apply -f exporters/redis-exporter.yaml

    log_info "Exporters deployed"
}

wait_for_deployments() {
    log_info "Waiting for deployments to be ready..."
    
    deployments=(
        "prometheus"
        "grafana"
        "loki"
        "tempo"
        "alertmanager"
        "kube-state-metrics"
        "postgres-exporter"
        "redis-exporter"
    )
    
    for deployment in "${deployments[@]}"; do
        log_info "Waiting for $deployment..."
        $KUBECTL wait --for=condition=available --timeout=300s \
            deployment/$deployment -n $NAMESPACE || log_warn "$deployment not ready yet"
    done
    
    # Wait for Promtail DaemonSet
    log_info "Waiting for Promtail DaemonSet..."
    $KUBECTL rollout status daemonset/promtail -n $NAMESPACE --timeout=300s || log_warn "Promtail not ready yet"
    
    log_info "All deployments are ready"
}

display_access_info() {
    log_info "=========================================="
    log_info "Observability Stack Deployment Complete!"
    log_info "=========================================="
    echo ""
    log_info "Access Information:"
    echo ""
    
    # Prometheus
    log_info "Prometheus:"
    log_info "  Port-forward: kubectl port-forward -n $NAMESPACE svc/prometheus 9090:9090"
    log_info "  Access: http://localhost:9090"
    echo ""
    
    # Grafana
    log_info "Grafana:"
    log_info "  Port-forward: kubectl port-forward -n $NAMESPACE svc/grafana 3000:3000"
    log_info "  Access: http://localhost:3000"
    log_info "  Default credentials: admin / ChangeThisPassword123!"
    log_warn "  CHANGE THE DEFAULT PASSWORD IMMEDIATELY!"
    echo ""
    
    # Alertmanager
    log_info "Alertmanager:"
    log_info "  Port-forward: kubectl port-forward -n $NAMESPACE svc/alertmanager 9093:9093"
    log_info "  Access: http://localhost:9093"
    echo ""
    
    log_info "Next Steps:"
    log_info "1. Update Grafana admin password"
    log_info "2. Configure Alertmanager with your email/Slack settings"
    log_info "3. Update database exporter secrets with actual credentials"
    log_info "4. Import Grafana dashboards"
    log_info "5. Configure ingress for external access (optional)"
    echo ""
}

# Main execution
main() {
    log_info "Starting observability stack deployment..."
    
    check_prerequisites
    create_namespace
    deploy_prometheus
    deploy_grafana
    deploy_loki
    deploy_promtail
    deploy_tempo
    deploy_alertmanager
    deploy_exporters
    wait_for_deployments
    display_access_info
    
    log_info "Deployment completed successfully!"
}

# Run main function
main
