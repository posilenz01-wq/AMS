
import os
import django
import logging
import sys

# Load environment variables from .env file at the project root
from dotenv import load_dotenv
from pathlib import Path

# Set up Django environment
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Explicitly load environment variables from .env file
import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'))

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE", "settings.development"
)
django.setup()


from django.db import transaction
from django.conf import settings
import json
import time
import tempfile


# Setup Django environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings.development")
django.setup()

from apps.multi_tenancy.services.terraform import TerraformManager, TerraformConfig
from apps.multi_tenancy.models import CloudProvider, CloudIdentifierType
from apps.multi_tenancy.services.infra import AzureManagementService  # not backend.apps... - backend/ is the project root, not an importable package

# Example usage
if __name__ == "__main__":
    # Initialize the service
    service = AzureManagementService()
    
    # Create a resource group
    rg_name = "my-resource-group-nr-123456"
    location = "eastus"
    tags = {
        "Environment": "Development",
        "Project": "MyProject"
    }
    
    # Create resource group
    rg = service.create_resource_group(rg_name, location, tags)
    
    # Check if resource group exists
    exists = service.resource_group_exists(rg_name)
    print(f"Resource group exists: {exists}")
    
    # Get resource group details
    rg_details = service.get_resource_group(rg_name)
    if rg_details:
        print(f"Location: {rg_details.location}")
        print(f"Tags: {rg_details.tags}")
    
    # List all resource groups
    all_rgs = service.list_resource_groups()
    print(f"\nTotal resource groups: {len(all_rgs)}", all_rgs)
    
    # Update tags
    new_tags = {
        "Environment": "Production",
        "Owner": "TeamA"
    }
    print(service.update_resource_group_tags(rg_name, new_tags))

    print(service.delete_resource_group(rg_name))