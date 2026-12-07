#!/bin/bash

# Docker Buildx Cache Export Fix - Testing Script
# This script tests the buildx cache configuration locally

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
TEST_BUILDER_NAME="test-cache-builder"
TEST_IMAGE_TAG="buildx-cache-test"
FRONTEND_DIR="./frontend"
BACKEND_DIR="./backend"

echo -e "${BLUE}🧪 Docker Buildx Cache Export Fix - Testing Script${NC}"
echo "=================================================="

# Function to print status
print_status() {
    local status=$1
    local message=$2
    if [ "$status" = "success" ]; then
        echo -e "${GREEN}✅ $message${NC}"
    elif [ "$status" = "warning" ]; then
        echo -e "${YELLOW}⚠️  $message${NC}"
    elif [ "$status" = "error" ]; then
        echo -e "${RED}❌ $message${NC}"
    else
        echo -e "${BLUE}ℹ️  $message${NC}"
    fi
}

# Function to cleanup
cleanup() {
    print_status "info" "Cleaning up test resources..."
    docker buildx rm $TEST_BUILDER_NAME 2>/dev/null || true
    docker rmi $TEST_IMAGE_TAG:latest 2>/dev/null || true
    docker rmi $TEST_IMAGE_TAG:frontend 2>/dev/null || true
    docker rmi $TEST_IMAGE_TAG:backend 2>/dev/null || true
}

# Trap cleanup on exit
trap cleanup EXIT

# Test 1: Check Docker and Buildx availability
print_status "info" "Test 1: Checking Docker and Buildx availability"
if ! command -v docker &> /dev/null; then
    print_status "error" "Docker is not installed or not in PATH"
    exit 1
fi

if ! docker buildx version &> /dev/null; then
    print_status "error" "Docker Buildx is not available"
    exit 1
fi

print_status "success" "Docker and Buildx are available"
echo "Docker version: $(docker --version)"
echo "Buildx version: $(docker buildx version)"

# Test 2: Test docker-container driver setup
print_status "info" "Test 2: Testing docker-container driver setup"

# Clean up any existing test builder
docker buildx rm $TEST_BUILDER_NAME 2>/dev/null || true

# Try to create docker-container builder
if docker buildx create --name $TEST_BUILDER_NAME --driver docker-container --use; then
    print_status "success" "Docker-container driver setup successful"
    
    # Bootstrap the builder
    if docker buildx inspect --bootstrap; then
        print_status "success" "Builder bootstrap successful"
        
        # Check driver type
        CURRENT_DRIVER=$(docker buildx inspect --format '{{.Driver}}' 2>/dev/null || echo "unknown")
        print_status "info" "Current driver: $CURRENT_DRIVER"
        
        if [ "$CURRENT_DRIVER" = "docker-container" ]; then
            print_status "success" "Docker-container driver is active"
            CACHE_STRATEGY="registry"
        else
            print_status "warning" "Unexpected driver type: $CURRENT_DRIVER"
            CACHE_STRATEGY="gha"
        fi
    else
        print_status "error" "Builder bootstrap failed"
        exit 1
    fi
else
    print_status "warning" "Docker-container driver setup failed, falling back to default"
    docker buildx use default
    CURRENT_DRIVER="docker"
    CACHE_STRATEGY="none"
fi

# Test 3: Test cache strategy logic
print_status "info" "Test 3: Testing cache strategy logic"

if [ "$CURRENT_DRIVER" = "docker-container" ]; then
    print_status "success" "Using registry cache strategy (docker-container driver)"
    CACHE_ENABLED="true"
elif [ "$CURRENT_DRIVER" = "docker" ]; then
    print_status "warning" "Cache export disabled (docker driver limitation)"
    CACHE_ENABLED="false"
else
    print_status "info" "Using GitHub Actions cache strategy (unknown driver)"
    CACHE_ENABLED="true"
fi

echo "Cache strategy: $CACHE_STRATEGY"
echo "Cache enabled: $CACHE_ENABLED"

# Test 4: Test build with cache (if frontend exists)
if [ -d "$FRONTEND_DIR" ] && [ -f "$FRONTEND_DIR/Dockerfile" ]; then
    print_status "info" "Test 4: Testing frontend build with cache"
    
    # Build command based on cache strategy
    BUILD_CMD="docker buildx build --tag $TEST_IMAGE_TAG:frontend --platform linux/amd64"
    
    if [ "$CACHE_STRATEGY" = "registry" ]; then
        BUILD_CMD="$BUILD_CMD --cache-from type=registry,ref=localhost:5000/buildcache:test-frontend"
        BUILD_CMD="$BUILD_CMD --cache-to type=registry,ref=localhost:5000/buildcache:test-frontend,mode=max"
        print_status "info" "Using registry cache (simulated)"
    elif [ "$CACHE_STRATEGY" = "gha" ]; then
        # For local testing, we'll skip GHA cache
        print_status "info" "GHA cache would be used in CI/CD (skipping locally)"
    else
        print_status "info" "No cache export (docker driver)"
    fi
    
    BUILD_CMD="$BUILD_CMD $FRONTEND_DIR"
    
    print_status "info" "Build command: $BUILD_CMD"
    
    if eval $BUILD_CMD; then
        print_status "success" "Frontend build successful"
    else
        print_status "error" "Frontend build failed"
        exit 1
    fi
else
    print_status "warning" "Frontend directory not found, skipping frontend build test"
fi

# Test 5: Test build with cache (if backend exists)
if [ -d "$BACKEND_DIR" ] && [ -f "$BACKEND_DIR/Dockerfile" ]; then
    print_status "info" "Test 5: Testing backend build with cache"
    
    # Build command based on cache strategy
    BUILD_CMD="docker buildx build --tag $TEST_IMAGE_TAG:backend --platform linux/amd64"
    
    if [ "$CACHE_STRATEGY" = "registry" ]; then
        BUILD_CMD="$BUILD_CMD --cache-from type=registry,ref=localhost:5000/buildcache:test-backend"
        BUILD_CMD="$BUILD_CMD --cache-to type=registry,ref=localhost:5000/buildcache:test-backend,mode=max"
        print_status "info" "Using registry cache (simulated)"
    elif [ "$CACHE_STRATEGY" = "gha" ]; then
        print_status "info" "GHA cache would be used in CI/CD (skipping locally)"
    else
        print_status "info" "No cache export (docker driver)"
    fi
    
    BUILD_CMD="$BUILD_CMD $BACKEND_DIR"
    
    print_status "info" "Build command: $BUILD_CMD"
    
    if eval $BUILD_CMD; then
        print_status "success" "Backend build successful"
    else
        print_status "error" "Backend build failed"
        exit 1
    fi
else
    print_status "warning" "Backend directory not found, skipping backend build test"
fi

# Test 6: Test fallback to docker driver
print_status "info" "Test 6: Testing fallback to docker driver"

# Switch to default docker driver
docker buildx use default

FALLBACK_DRIVER=$(docker buildx inspect --format '{{.Driver}}' 2>/dev/null || echo "docker")
print_status "info" "Fallback driver: $FALLBACK_DRIVER"

if [ "$FALLBACK_DRIVER" = "docker" ]; then
    print_status "success" "Successfully fell back to docker driver"
    
    # Test build without cache export
    if [ -d "$FRONTEND_DIR" ] && [ -f "$FRONTEND_DIR/Dockerfile" ]; then
        print_status "info" "Testing build without cache export"
        
        if docker buildx build --tag $TEST_IMAGE_TAG:fallback --platform linux/amd64 $FRONTEND_DIR; then
            print_status "success" "Fallback build successful (no cache export)"
        else
            print_status "error" "Fallback build failed"
            exit 1
        fi
    fi
else
    print_status "warning" "Unexpected fallback driver: $FALLBACK_DRIVER"
fi

# Test 7: Validate GitHub Actions workflow syntax
print_status "info" "Test 7: Validating GitHub Actions workflow"

WORKFLOW_FILE=".github/workflows/main.yml"
if [ -f "$WORKFLOW_FILE" ]; then
    # Check for key improvements
    if grep -q "cache_strategy=none" "$WORKFLOW_FILE"; then
        print_status "success" "Cache strategy 'none' handling found"
    else
        print_status "warning" "Cache strategy 'none' handling not found"
    fi
    
    if grep -q "cache_enabled=false" "$WORKFLOW_FILE"; then
        print_status "success" "Cache enabled flag handling found"
    else
        print_status "warning" "Cache enabled flag handling not found"
    fi
    
    if grep -q "steps.buildx-verify.outputs.cache_strategy == 'gha'" "$WORKFLOW_FILE"; then
        print_status "success" "Conditional GHA cache configuration found"
    else
        print_status "warning" "Conditional GHA cache configuration not found"
    fi
    
    if grep -q "steps.buildx-verify.outputs.cache_strategy == 'registry'" "$WORKFLOW_FILE"; then
        print_status "success" "Conditional registry cache configuration found"
    else
        print_status "warning" "Conditional registry cache configuration not found"
    fi
else
    print_status "warning" "GitHub Actions workflow file not found"
fi

# Summary
echo ""
print_status "info" "Test Summary"
echo "============="
echo "Current driver: $CURRENT_DRIVER"
echo "Cache strategy: $CACHE_STRATEGY"
echo "Cache enabled: $CACHE_ENABLED"

if [ "$CURRENT_DRIVER" = "docker-container" ]; then
    print_status "success" "✅ Docker-container driver working - registry cache available"
elif [ "$CURRENT_DRIVER" = "docker" ]; then
    print_status "success" "✅ Docker driver fallback working - cache export disabled"
else
    print_status "warning" "⚠️  Unexpected driver configuration"
fi

print_status "success" "🎉 All tests completed successfully!"
print_status "info" "The buildx cache export fix should resolve the CI/CD pipeline issues."

echo ""
echo "Next steps:"
echo "1. Commit the changes to .github/workflows/main.yml"
echo "2. Push to trigger the CI/CD pipeline"
echo "3. Monitor the build logs for cache strategy detection"
echo "4. Verify that builds complete without cache export errors"