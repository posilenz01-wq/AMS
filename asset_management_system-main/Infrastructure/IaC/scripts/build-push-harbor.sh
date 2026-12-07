#!/usr/bin/env bash
# =============================================================================
# build-push-harbor.sh
#
# Builds the three application images (frontend, admin-frontend, backend)
# and pushes them to Harbor — the on-prem container registry.
#
# Run this ON THE ON-PREM VM (or via the GitHub Actions self-hosted runner
# registered on the VM). Harbor must be accessible at HARBOR_HOST.
#
# Usage:
#   ./build-push-harbor.sh [TAG]
#
# If TAG is omitted, defaults to the current short git SHA.
#
# Environment variables (can be set in the runner or exported beforehand):
#   HARBOR_HOST       Harbor registry hostname  (default: gwcharbor.duckdns.org)
#   HARBOR_PROJECT    Harbor project name        (default: asset-mgmt)
#   HARBOR_USER       Harbor login user          (default: admin)
#   HARBOR_PASSWORD   Harbor login password      (REQUIRED — set as CI secret)
#   REPO_ROOT         Absolute path to repo root (default: auto-detected)
# =============================================================================

set -euo pipefail

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
HARBOR_HOST="${HARBOR_HOST:-gwcharbor.duckdns.org}"
HARBOR_PROJECT="${HARBOR_PROJECT:-asset-mgmt}"
HARBOR_USER="${HARBOR_USER:-admin}"
REPO_ROOT="${REPO_ROOT:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}"

TAG="${1:-$(git -C "$REPO_ROOT" rev-parse --short HEAD)}"
TIMESTAMP="$(date -u +%Y%m%d%H%M%S)"

# ---------------------------------------------------------------------------
# Colours
# ---------------------------------------------------------------------------
GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; BLUE='\033[0;34m'; NC='\033[0m'
log_info()    { echo -e "${BLUE}[INFO]${NC}    $*"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $*"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC}    $*"; }
log_error()   { echo -e "${RED}[ERROR]${NC}   $*" >&2; }

# ---------------------------------------------------------------------------
# Pre-flight checks
# ---------------------------------------------------------------------------
: "${HARBOR_PASSWORD:?HARBOR_PASSWORD must be set (use a CI secret or export it).}"

if ! command -v docker &>/dev/null; then
  log_error "docker not found. Install Docker on the runner VM."
  exit 1
fi

log_info "Registry : https://${HARBOR_HOST}"
log_info "Project  : ${HARBOR_PROJECT}"
log_info "Tag      : ${TAG}"
log_info "Timestamp: ${TIMESTAMP}"

# ---------------------------------------------------------------------------
# Login to Harbor
# ---------------------------------------------------------------------------
log_info "Logging in to Harbor..."
echo "${HARBOR_PASSWORD}" | docker login "${HARBOR_HOST}" \
  --username "${HARBOR_USER}" \
  --password-stdin
log_success "Harbor login successful"

# ---------------------------------------------------------------------------
# Helper — build + tag + push one image
# build_and_push <context-dir> <image-name>
# ---------------------------------------------------------------------------
build_and_push() {
  local context_dir="$1"
  local image_name="$2"
  local full_tag="${HARBOR_HOST}/${HARBOR_PROJECT}/${image_name}"

  log_info "Building  ${image_name}..."
  docker build \
    --file "${context_dir}/Dockerfile" \
    --tag  "${full_tag}:${TAG}" \
    --tag  "${full_tag}:latest" \
    --label "build.timestamp=${TIMESTAMP}" \
    --label "build.git-sha=${TAG}" \
    "${context_dir}"

  log_info "Pushing   ${full_tag}:${TAG} ..."
  docker push "${full_tag}:${TAG}"

  log_info "Pushing   ${full_tag}:latest ..."
  docker push "${full_tag}:latest"

  log_success "Done: ${image_name}  →  ${full_tag}:${TAG}"
}

# ---------------------------------------------------------------------------
# Build & push all three images in parallel
# ---------------------------------------------------------------------------
log_info "Starting parallel builds..."

build_and_push "${REPO_ROOT}/frontend"       "frontend"       &
PID_FRONTEND=$!

build_and_push "${REPO_ROOT}/admin_frontend" "admin-frontend" &
PID_ADMIN=$!

build_and_push "${REPO_ROOT}/backend"        "backend"        &
PID_BACKEND=$!

# Wait and capture individual exit codes
FAIL=0
wait $PID_FRONTEND || { log_error "frontend build/push failed"; FAIL=1; }
wait $PID_ADMIN    || { log_error "admin-frontend build/push failed"; FAIL=1; }
wait $PID_BACKEND  || { log_error "backend build/push failed"; FAIL=1; }

if [[ $FAIL -ne 0 ]]; then
  log_error "One or more images failed. Check output above."
  exit 1
fi

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
cat <<EOF

${GREEN}======================================================================
 Harbor push complete!
======================================================================${NC}
 Images pushed to: https://${HARBOR_HOST}/${HARBOR_PROJECT}/

   ${HARBOR_HOST}/${HARBOR_PROJECT}/frontend:${TAG}
   ${HARBOR_HOST}/${HARBOR_PROJECT}/admin-frontend:${TAG}
   ${HARBOR_HOST}/${HARBOR_PROJECT}/backend:${TAG}

 Use these as image values in your on-prem Kubernetes manifests:
   FRONTEND_IMAGE       = ${HARBOR_HOST}/${HARBOR_PROJECT}/frontend:${TAG}
   ADMIN_FRONTEND_IMAGE = ${HARBOR_HOST}/${HARBOR_PROJECT}/admin-frontend:${TAG}
   BACKEND_IMAGE        = ${HARBOR_HOST}/${HARBOR_PROJECT}/backend:${TAG}
EOF
