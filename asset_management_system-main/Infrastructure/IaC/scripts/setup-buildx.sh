#!/bin/bash

# Docker Buildx Setup Script for Cache Export Support
# This script resolves the "Cache export is not supported for the docker driver" error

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

# Function to check if buildx is available
check_buildx_availability() {
    log_info "Checking Docker buildx availability..."
    
    if ! docker buildx version >/dev/null 2>&1; then
        log_error "Docker buildx is not available. Please install Docker with buildx support."
        exit 1
    fi
    
    log_success "Docker buildx is available"
}

# Function to create a new buildx builder with container driver
create_buildx_builder() {
    local builder_name="${1:-asset-mgmt-builder}"
    
    log_info "Creating buildx builder: $builder_name"
    
    # Remove existing builder if it exists
    if docker buildx ls | grep -q "$builder_name"; then
        log_warning "Builder $builder_name already exists. Removing..."
        docker buildx rm "$builder_name" || true
    fi
    
    # Create new builder with docker-container driver
    docker buildx create \
        --name "$builder_name" \
        --driver docker-container \
        --driver-opt image=moby/buildkit:latest \
        --driver-opt network=host \
        --use \
        --bootstrap
    
    log_success "Created and activated buildx builder: $builder_name"
}

# Function to configure buildx for GitHub Actions cache
configure_github_actions_cache() {
    log_info "Configuring buildx for GitHub Actions cache support..."
    
    # Inspect the current builder
    docker buildx inspect --bootstrap
    
    # List all builders
    docker buildx ls
    
    log_success "Buildx configured for GitHub Actions cache support"
}

# Function to test cache functionality
test_cache_functionality() {
    log_info "Testing cache functionality..."
    
    # Create a simple test Dockerfile
    cat > /tmp/test-dockerfile << 'EOF'
FROM alpine:latest
RUN echo "Testing cache functionality" > /tmp/test.txt
RUN apk add --no-cache curl
CMD ["cat", "/tmp/test.txt"]
EOF
    
    # Test build with cache
    docker buildx build \
        --file /tmp/test-dockerfile \
        --tag test-cache:latest \
        --cache-from type=local,src=/tmp/buildx-cache \
        --cache-to type=local,dest=/tmp/buildx-cache,mode=max \
        --load \
        /tmp
    
    # Clean up
    rm -f /tmp/test-dockerfile
    rm -rf /tmp/buildx-cache
    docker rmi test-cache:latest || true
    
    log_success "Cache functionality test completed successfully"
}

# Function to setup buildx for CI/CD environments
setup_ci_cd_buildx() {
    log_info "Setting up buildx for CI/CD environments..."
    
    # Export buildx configuration
    cat > buildx-config.toml << 'EOF'
# BuildKit configuration for CI/CD
debug = true

[worker.oci]
  enabled = true
  platforms = ["linux/amd64", "linux/arm64"]

[worker.containerd]
  enabled = true
  platforms = ["linux/amd64", "linux/arm64"]

[registry."docker.io"]
  mirrors = ["mirror.gcr.io"]

[registry."ghcr.io"]
  http = false
  insecure = false
EOF
    
    log_success "Created buildx configuration for CI/CD"
}

# Function to display usage information
show_usage() {
    cat << EOF
Docker Buildx Setup Script

Usage: $0 [OPTIONS]

Options:
    --builder-name NAME    Set custom builder name (default: asset-mgmt-builder)
    --test-cache          Run cache functionality test
    --ci-cd-setup         Setup configuration for CI/CD environments
    --help                Show this help message

Examples:
    $0                                    # Basic setup
    $0 --builder-name my-builder          # Custom builder name
    $0 --test-cache                       # Setup and test cache
    $0 --ci-cd-setup                      # Setup for CI/CD

This script resolves the Docker buildx cache export error by:
1. Creating a buildx builder with docker-container driver
2. Configuring it for GitHub Actions cache support
3. Testing cache functionality (optional)
EOF
}

# Main function
main() {
    local builder_name="asset-mgmt-builder"
    local test_cache=false
    local ci_cd_setup=false
    
    # Parse command line arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            --builder-name)
                builder_name="$2"
                shift 2
                ;;
            --test-cache)
                test_cache=true
                shift
                ;;
            --ci-cd-setup)
                ci_cd_setup=true
                shift
                ;;
            --help)
                show_usage
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                show_usage
                exit 1
                ;;
        esac
    done
    
    log_info "Starting Docker buildx setup for cache export support..."
    
    # Execute setup steps
    check_buildx_availability
    create_buildx_builder "$builder_name"
    configure_github_actions_cache
    
    if [[ "$test_cache" == true ]]; then
        test_cache_functionality
    fi
    
    if [[ "$ci_cd_setup" == true ]]; then
        setup_ci_cd_buildx
    fi
    
    log_success "Docker buildx setup completed successfully!"
    log_info "You can now use cache export features like:"
    log_info "  --cache-from type=gha,scope=backend"
    log_info "  --cache-to type=gha,mode=max,scope=backend"
    log_info "  --cache-from type=local,src=/path/to/cache"
    log_info "  --cache-to type=local,dest=/path/to/cache,mode=max"
}

# Run main function if script is executed directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi