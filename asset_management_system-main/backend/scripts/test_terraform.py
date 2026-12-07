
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

# ===================  Celery Import ========================
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings.development')

app = Celery('ams')
app.config_from_object('django.conf:settings', namespace='CELERY')


from apps.multi_tenancy.services.terraform import TerraformManager, TerraformConfig, TerraformService, DatabaseOutput
from apps.multi_tenancy.models import CloudProvider, CloudIdentifierType


def tf_azure_database():

    with tempfile.TemporaryDirectory() as temp_dir:
        config = TerraformConfig(
            tenant_id="321cedb2-2511-4358-8326-95e47f4b483d",
            temp_dir=temp_dir,
            provider=CloudProvider.AZURE,
            resource_type="database",
            variables={
                "tenant_id": "321cedb2-2511-4358-8326-95e47f4b483d",
                "tenant_slug": "nr-test5",
                "cloud_provider": CloudProvider.AZURE,
                "identifier": "rg-assetmgmt",
                "identifier_type": CloudIdentifierType.RESOURCE_GROUP,
                "location": "eastus",
                "compute_sku": "GP_Standard_D4s_v3",
                "postgresql_version": "16",
                "backup_retention_days": 7,
                "geo_redundant_backup": False,
                "environment": settings.ENVIRONMENT,
                "storage_quota_gb": 32,
                "database_name": "asset_management"
            }
        )

        manager = TerraformManager(config)
        provisioning_state = manager.provision()

        configs = provisioning_state.get('outputs')
        tf_state = provisioning_state.get('state')
        log: str = provisioning_state.get('provisioning_log', '')

        if not configs:
            raise Exception("Terraform provisioning failed: No outputs returned")

        if not tf_state:
            raise Exception("Terraform provisioning failed: No state returned")

        django_database_config = TerraformService.parse_dataclass(configs, DatabaseOutput)
        if not django_database_config:
            raise Exception("Failed to parse DjangoDatabaseConfig from Terraform outputs")

        print("Provisioning log:\n", log, "\n\n")
        print("Django Database Config:\n", django_database_config, "\n\n")
        print("Terraform State:\n", tf_state, "\n\n")
        
def tf_azure_storage():

    with tempfile.TemporaryDirectory() as temp_dir:
        config = TerraformConfig(
            tenant_id="321cedb2-2511-4358-8326-95e47f4b483d",
            temp_dir=temp_dir,
            provider=CloudProvider.AZURE,
            resource_type="storage",
            variables={
                "tenant_id": "321cedb2-2511-4358-8326-95e47f4b483d",
                "tenant_slug": "nr-test5",
                "cloud_provider": CloudProvider.AZURE,
                "identifier": "rg-assetmgmt",
                "identifier_type": CloudIdentifierType.RESOURCE_GROUP,

                "location": "eastus",
                "account_tier": "Standard",
                "account_replication_type": "LRS",
                "blob_soft_delete_retention_days": 7,
                "container_soft_delete_retention_days": 7,
                "enable_public_access": True,
                "environment": settings.ENVIRONMENT,
            }
        )

        manager = TerraformManager(config)
        provisioning_state = manager.provision()

        configs = provisioning_state.get('outputs')
        tf_state = provisioning_state.get('state')
        log: str = provisioning_state.get('provisioning_log', '')

        if not configs:
            raise Exception("Terraform provisioning failed: No outputs returned")

        if not tf_state:
            raise Exception("Terraform provisioning failed: No state returned")

        print("Provisioning log:\n", log, "\n\n")
        print("Terraform Outputs:\n", configs, "\n\n")
        print("Terraform State:\n", tf_state, "\n\n")

        manager.destroy()


if __name__ == "__main__":
    print("Provisioning Azure resources...", tf_azure_storage())
    time.sleep(300)