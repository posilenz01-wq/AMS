#!/bin/bash

# Azure Asset Management System - Terraform Deployment Script
# This script helps deploy the infrastructure using Terraform

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if required tools are installed
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check if Terraform is installed
    if ! command -v terraform &> /dev/null; then
        print_error "Terraform is not installed. Please install Terraform first."
        exit 1
    fi
    
    # Check if Azure CLI is installed
    if ! command -v az &> /dev/null; then
        print_error "Azure CLI is not installed. Please install Azure CLI first."
        exit 1
    fi
    
    # Check if logged into Azure
    if ! az account show &> /dev/null; then
        print_error "Not logged into Azure. Please run 'az login' first."
        exit 1
    fi
    
    print_success "Prerequisites check passed"
}

# Function to initialize Terraform
terraform_init() {
    print_status "Initializing Terraform..."
    terraform init
    print_success "Terraform initialized"
}

# Function to validate Terraform configuration
terraform_validate() {
    print_status "Validating Terraform configuration..."
    terraform validate
    print_success "Terraform configuration is valid"
}

# Function to format Terraform files
terraform_format() {
    print_status "Formatting Terraform files..."
    terraform fmt -recursive
    print_success "Terraform files formatted"
}

# Function to plan Terraform deployment
terraform_plan() {
    print_status "Creating Terraform plan..."
    terraform plan -out=tfplan
    print_success "Terraform plan created"
}

# Function to apply Terraform deployment
terraform_apply() {
    print_status "Applying Terraform configuration..."
    terraform apply tfplan
    print_success "Terraform configuration applied"
}

# Function to destroy infrastructure
terraform_destroy() {
    print_warning "This will destroy all infrastructure resources!"
    read -p "Are you sure you want to continue? (yes/no): " confirm
    
    if [ "$confirm" = "yes" ]; then
        print_status "Destroying infrastructure..."
        terraform destroy
        print_success "Infrastructure destroyed"
    else
        print_status "Destroy operation cancelled"
    fi
}

# Function to show help
show_help() {
    echo "Azure Asset Management System - Terraform Deployment Script"
    echo ""
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  init      Initialize Terraform"
    echo "  validate  Validate Terraform configuration"
    echo "  format    Format Terraform files"
    echo "  plan      Create Terraform plan"
    echo "  apply     Apply Terraform configuration"
    echo "  deploy    Full deployment (init, validate, format, plan, apply)"
    echo "  destroy   Destroy infrastructure"
    echo "  help      Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 deploy    # Full deployment"
    echo "  $0 plan      # Create plan only"
    echo "  $0 destroy   # Destroy infrastructure"
}

# Function to perform full deployment
full_deploy() {
    check_prerequisites
    terraform_init
    terraform_validate
    terraform_format
    terraform_plan
    
    print_warning "Review the plan above before proceeding with deployment."
    read -p "Do you want to apply this plan? (yes/no): " confirm
    
    if [ "$confirm" = "yes" ]; then
        terraform_apply
        print_success "Full deployment completed successfully!"
    else
        print_status "Deployment cancelled"
    fi
}

# Main script logic
case "${1:-help}" in
    init)
        check_prerequisites
        terraform_init
        ;;
    validate)
        terraform_validate
        ;;
    format)
        terraform_format
        ;;
    plan)
        check_prerequisites
        terraform_init
        terraform_validate
        terraform_plan
        ;;
    apply)
        terraform_apply
        ;;
    deploy)
        full_deploy
        ;;
    destroy)
        terraform_destroy
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        print_error "Unknown command: $1"
        show_help
        exit 1
        ;;
esac