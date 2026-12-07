#!/bin/bash

# GitHub Actions Workflow Validation Script
# This script validates the buildx configuration in the GitHub Actions workflow

set -euo pipefail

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

# Function to validate workflow YAML syntax
validate_yaml_syntax() {
    log_info "Validating GitHub Actions workflow YAML syntax..."
    
    local workflow_file="../../../.github/workflows/main.yml"
    
    if [[ ! -f "$workflow_file" ]]; then
        log_error "Workflow file not found: $workflow_file"
        return 1
    fi
    
    # Check if yq is available for YAML validation
    if command -v yq &> /dev/null; then
        if yq eval '.' "$workflow_file" > /dev/null 2>&1; then
            log_success "YAML syntax is valid"
        else
            log_error "YAML syntax validation failed"
            return 1
        fi
    else
        log_warning "yq not available, skipping YAML syntax validation"
    fi
}

# Function to validate buildx configuration
validate_buildx_config() {
    log_info "Validating buildx configuration in workflow..."
    
    local workflow_file="../../../.github/workflows/main.yml"
    
    # Check for docker-container driver
    if grep -q "driver: docker-container" "$workflow_file"; then
        log_success "Docker-container driver is configured"
    else
        log_error "Docker-container driver not found in workflow"
        return 1
    fi
    
    # Check for buildkit image
    if grep -q "image=moby/buildkit:latest" "$workflow_file"; then
        log_success "Latest BuildKit image is configured"
    else
        log_warning "Latest BuildKit image not found"
    fi
    
    # Check for OCI and containerd workers
    if grep -q "worker.oci" "$workflow_file" && grep -q "worker.containerd" "$workflow_file"; then
        log_success "OCI and containerd workers are enabled"
    else
        log_warning "OCI or containerd workers not properly configured"
    fi
    
    # Check for cache configuration
    if grep -q "cache-from: type=gha" "$workflow_file" && grep -q "cache-to: type=gha" "$workflow_file"; then
        log_success "GitHub Actions cache is configured"
    else
        log_error "GitHub Actions cache configuration not found"
        return 1
    fi
    
    # Check for branch-specific cache scopes
    if grep -q "scope=.*-\${{ github.ref_name }}" "$workflow_file"; then
        log_success "Branch-specific cache scopes are configured"
    else
        log_warning "Branch-specific cache scopes not found"
    fi
}

# Function to validate Docker build configuration
validate_docker_build_config() {
    log_info "Validating Docker build configuration..."
    
    local workflow_file="../../../.github/workflows/main.yml"
    
    # Check for build-push-action version
    if grep -q "docker/build-push-action@v5" "$workflow_file"; then
        log_success "Using docker/build-push-action@v5"
    else
        log_warning "Consider updating to docker/build-push-action@v5"
    fi
    
    # Check for platform specification
    if grep -q "platforms: linux/amd64" "$workflow_file"; then
        log_success "Platform is specified (linux/amd64)"
    else
        log_warning "Platform specification not found"
    fi
    
    # Check for BUILDKIT_INLINE_CACHE
    if grep -q "BUILDKIT_INLINE_CACHE=1" "$workflow_file"; then
        log_success "BUILDKIT_INLINE_CACHE is enabled"
    else
        log_warning "BUILDKIT_INLINE_CACHE not found"
    fi
}

# Function to check for common issues
check_common_issues() {
    log_info "Checking for common buildx issues..."
    
    local workflow_file="../../../.github/workflows/main.yml"
    
    # Check for conflicting cache configurations
    if grep -q "cache-from.*type=local" "$workflow_file" && grep -q "cache-from.*type=gha" "$workflow_file"; then
        log_warning "Multiple cache types detected - ensure they don't conflict"
    fi
    
    # Check for missing bootstrap
    if grep -q "docker buildx inspect --bootstrap" "$workflow_file"; then
        log_success "Buildx bootstrap is configured"
    else
        log_info "Consider adding buildx bootstrap for better reliability"
    fi
    
    # Check for proper error handling
    if grep -q "set -e" "$workflow_file"; then
        log_success "Error handling is configured"
    else
        log_info "Consider adding proper error handling"
    fi
}

# Function to generate recommendations
generate_recommendations() {
    log_info "Generating optimization recommendations..."
    
    cat << 'EOF'

=== BUILDX OPTIMIZATION RECOMMENDATIONS ===

1. Cache Strategy:
   ✅ Use branch-specific cache scopes for better isolation
   ✅ Use mode=max for comprehensive cache coverage
   ✅ Consider registry cache for cross-workflow sharing

2. Performance Optimizations:
   ✅ Enable OCI and containerd workers
   ✅ Use latest BuildKit image
   ✅ Add registry mirrors for faster pulls

3. Monitoring:
   ✅ Add buildx inspect commands for debugging
   ✅ Monitor cache hit rates in logs
   ✅ Set up alerts for build failures

4. Security:
   ✅ Use branch-specific scopes for sensitive builds
   ✅ Avoid caching secrets or sensitive data
   ✅ Use private registries for proprietary code

5. Troubleshooting:
   ✅ Add debug output for buildx configuration
   ✅ Include fallback strategies for cache failures
   ✅ Document rollback procedures

EOF
}

# Function to create a test workflow
create_test_workflow() {
    log_info "Creating test workflow for validation..."
    
    cat > test-buildx-workflow.yml << 'EOF'
name: Test Buildx Configuration

on:
  workflow_dispatch:

jobs:
  test-buildx:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
        
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
        with:
          driver: docker-container
          install: true
          use: true
          driver-opts: |
            image=moby/buildkit:latest
            network=host
          config-inline: |
            [worker.oci]
              enabled = true
            [worker.containerd]
              enabled = true
            [registry."docker.io"]
              mirrors = ["mirror.gcr.io"]

      - name: Inspect buildx builder
        run: |
          docker buildx inspect --bootstrap
          docker buildx ls
          
      - name: Test cache functionality
        run: |
          # Create test Dockerfile
          cat > Dockerfile << 'DOCKERFILE'
          FROM alpine:latest
          RUN echo "Testing cache" > /tmp/test.txt
          DOCKERFILE
          
          # Test build with cache
          docker buildx build \
            --tag test:cache \
            --cache-from type=gha,scope=test \
            --cache-to type=gha,mode=max,scope=test \
            --load \
            .
            
          echo "✅ Cache test completed successfully"
EOF
    
    log_success "Test workflow created: test-buildx-workflow.yml"
    log_info "You can use this workflow to test buildx configuration"
}

# Main function
main() {
    log_info "Starting GitHub Actions workflow validation..."
    
    validate_yaml_syntax
    validate_buildx_config
    validate_docker_build_config
    check_common_issues
    generate_recommendations
    create_test_workflow
    
    log_success "Workflow validation completed!"
    log_info "Review the recommendations above for optimal performance"
}

# Run main function if script is executed directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi