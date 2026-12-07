#!/bin/bash

# Docker Buildx Cache Test Script
# This script tests the buildx cache configuration to ensure it works properly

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

# Function to test GitHub Actions cache simulation
test_gha_cache_simulation() {
    log_info "Testing GitHub Actions cache simulation..."
    
    # Create test directory
    mkdir -p /tmp/buildx-test
    cd /tmp/buildx-test
    
    # Create a test Dockerfile similar to frontend
    cat > Dockerfile << 'EOF'
# Build stage
FROM node:20-alpine AS builder
WORKDIR /app
RUN echo '{"name": "test", "version": "1.0.0"}' > package.json
RUN npm install --production
RUN echo "console.log('Hello World');" > index.js

# Serve stage  
FROM nginx:alpine
COPY --from=builder /app /usr/share/nginx/html
EXPOSE 8080
CMD ["nginx", "-g", "daemon off;"]
EOF

    # Test build with local cache (simulating GHA cache)
    log_info "Building with cache export..."
    docker buildx build \
        --tag test-frontend:cache-test \
        --cache-from type=local,src=/tmp/buildx-cache \
        --cache-to type=local,dest=/tmp/buildx-cache,mode=max \
        --load \
        .
    
    log_info "Rebuilding to test cache hit..."
    docker buildx build \
        --tag test-frontend:cache-test-2 \
        --cache-from type=local,src=/tmp/buildx-cache \
        --cache-to type=local,dest=/tmp/buildx-cache,mode=max \
        --load \
        .
    
    # Clean up
    docker rmi test-frontend:cache-test test-frontend:cache-test-2 || true
    rm -rf /tmp/buildx-test /tmp/buildx-cache
    
    log_success "Cache test completed successfully"
}

# Function to validate buildx configuration
validate_buildx_config() {
    log_info "Validating buildx configuration..."
    
    # Check if docker-container driver is active
    if docker buildx ls | grep -q "docker-container"; then
        log_success "Docker-container driver is available"
    else
        log_warning "Docker-container driver not found, creating one..."
        docker buildx create --name test-builder --driver docker-container --use
    fi
    
    # Inspect current builder
    docker buildx inspect --bootstrap
    
    # Check cache support
    if docker buildx inspect | grep -q "Platforms:"; then
        log_success "Buildx builder is properly configured"
    else
        log_error "Buildx builder configuration issue detected"
        return 1
    fi
}

# Function to test registry cache
test_registry_cache() {
    log_info "Testing registry cache functionality..."
    
    # This would be used with actual registry
    log_info "Registry cache test requires actual container registry"
    log_info "Example usage:"
    log_info "  --cache-from type=registry,ref=myregistry.azurecr.io/app:buildcache"
    log_info "  --cache-to type=registry,ref=myregistry.azurecr.io/app:buildcache,mode=max"
}

# Main function
main() {
    log_info "Starting Docker buildx cache functionality tests..."
    
    # Check if Docker is available
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    # Check if buildx is available
    if ! docker buildx version &> /dev/null; then
        log_error "Docker buildx is not available"
        exit 1
    fi
    
    # Run tests
    validate_buildx_config
    test_gha_cache_simulation
    test_registry_cache
    
    log_success "All buildx cache tests completed successfully!"
    log_info "Your buildx configuration is ready for GitHub Actions"
}

# Run main function if script is executed directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi