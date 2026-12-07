# setup the environment variables before running the script
# 1.  Script to replicate the tenant creation process locally for testing purposes.
# 2.  This script is intended for local development and testing only.

# 3. Credentials of organization & its admin user
# 4. This is intended to run in docker environment as db's hostname mapped to do so in Azure KV.
# 5. Adjust the DB_HOST if running outside docker.
# 6. for those who doesn't have nr.admin@yopmail.com as a admin user for default company. Please run the initialize_admin.py script first.
# 7. Make sure to have the local db up and running and accessible.
# 8. Ensure you've running the docker-compose.admin.yml to have the required services up.
# make sure to have the tenant_db settings in the base.py as per the tenant_id -> tenant_{uuid of the company from the local db}
# Azure Key Vault service will map the local db setup credentials to the secrets which is not same across the all dev
# If any modifications you can push the required changes to Azure KV using the script -> update_azure_kv.py
# 

# tenant_id which is also can be passed in args too else it creates a new one.
# if the all the peocess already done, try to skip those. ensure company and admin user are created in the tenant with assigned roles.

# script workflow
# 1. create organization & admin in admin db
# 2. setup the db credentials to azure keyvault
# 3. setup the tenant database
# 4. run migration 
# 5. create company & user in tenant db 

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

# ===================  Celery Import ========================
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings.development')

app = Celery('ams')
app.config_from_object('django.conf:settings', namespace='CELERY')


from django.db import transaction
from django.conf import settings
from django.utils import timezone
from dataclasses import asdict

from apps.multi_tenancy.service import (
    ClientOrganizationService,
    setup_tenant_database,
)
from apps.multi_tenancy.services.tenant import TenantService
from apps.multi_tenancy.services import (
    MigrationService,
)
from apps.core.infrastructure.utils import get_vault
from apps.multi_tenancy.models import AdminUser, ConnectionConfiguration, InfraProvider, ProvisioningStep
from django.db import connections
from apps.multi_tenancy.enums import AzureDatabaseResource, AzureStorageResource

from apps.multi_tenancy.enums import REQUIRED_TENANT_PROVISIONING_STEPS
from apps.multi_tenancy.service import ProvisioningStepManager

logger = logging.getLogger(__name__)

# Organization
ORG_NAME = "NR"
ORG_ID = "org_vDqXUn4aykCpN4nu"

# Organisation's Admin
ORG_ADMIN_EMAIL = "rephy@posilenz.com"
ORG_ADMIN_PASSWORD = "Admin@123"
ORG_ADMIN_AUTH0_USER_ID = "auth0|6b0ff1be2f36b9dd603d247a"
TENANT_ID = "321cedb2-2511-4358-8326-95e47f4b483d"  # will be set during tenant creation [company the uuid of nr company from the local db ]

# Tenant Database
DB_HOST = "postgres_ams_instance"
DB_PORT = 5432
DB_NAME = "asset_management"
DB_USER = "postgres"
DB_PASSWORD = "postgres"

# New Infra Provider configuration
INFRA_PROVIDER = "azure"
INFRA_REGION = "eastus"
INFRA_CONFIG = {
    "database": {
        'compute_sku': "Standard_DS1_v2",
        'backup_retention_days': 7,
        'storage_quota_gb': 32,
        'high_availability': False,
        'public_network_access': True,
        'geo_redundant_backup': False,
    },
    "storage": {
        'account_tier': "Standard",
        'account_replication_type': "LRS",
        'blob_soft_delete_retention_days': 7,
        'container_soft_delete_retention_days': 7,
        'enable_public_access': False,
    }
}

def main():

    with transaction.atomic():
        # 1. Create organization & admin in admin db
        logger.info("Step 1: Creating organization and admin user in admin DB...")
        org_data = {
            "name": ORG_NAME,
            "description": "Test organization for local tenant provisioning",
            "organization_id": ORG_ID,
            "slug": "nr",
            "is_active": True,
            "id": TENANT_ID,    # Auto-gen field, For Testing NR Company, we replicate
        }
        admin_user, created = AdminUser.objects.get_or_create(
            email=ORG_ADMIN_EMAIL,
            defaults={
                "username": ORG_ADMIN_EMAIL,
                "password": ORG_ADMIN_PASSWORD,
                "first_name": "NR",
                "last_name": "Admin",
                "is_active": True,
                "auth0_user_id": ORG_ADMIN_AUTH0_USER_ID,
            }
        )
        if created:
            admin_user.set_password(ORG_ADMIN_PASSWORD)
            admin_user.save()
    
        client_org = ClientOrganizationService.create_client_organization(org_data, created_by=admin_user)

        infra_provider, _ip_created = InfraProvider.objects.get_or_create(
            client_organization=client_org
        )
        infra_provider.provider = INFRA_PROVIDER
        infra_provider.region = INFRA_REGION
        infra_provider.display_name = "local-deployment"
        infra_provider.identifier = f"{INFRA_PROVIDER}-{client_org.id}"
        infra_provider.identifier_type = "resource_group"
        infra_provider.set_resource("database", asdict(AzureDatabaseResource(**INFRA_CONFIG['database'])))
        infra_provider.set_resource("storage", asdict(AzureStorageResource(**INFRA_CONFIG['storage'])))
        infra_provider.is_active = True
        infra_provider.created_at = timezone.now()
        infra_provider.updated_at = timezone.now()

        infra_provider.save()

        # 2. Setup the db credentials to Azure Key Vault (simulate or call your real function)
        logger.info("Step 2: Setting up DB credentials in Azure Key Vault...")
        # Here you would call your Azure Key Vault integration to store the connection string
        
        db_credentials = {
            'NAME': DB_NAME,
            'USER': DB_USER,
            'PASSWORD': DB_PASSWORD,
            'HOST': DB_HOST,
            'PORT': DB_PORT,
        }

        kv_service = get_vault()
        database_key_vault_uri = kv_service.set_secret(f"tenant-django-database-{client_org.id}", db_credentials)

        # ==========  Storage Credentials  ==================

        AZURE_STORAGE_ACCOUNT_NAME = os.environ.get("AZURE_STORAGE_ACCOUNT_NAME", "amsdevelopmentlocal")    # VC-DEV Azure Portal
        AZURE_STORAGE_ACCOUNT_KEY = os.environ.get("AZURE_STORAGE_ACCOUNT_KEY", "azure-storage-account-key-not-set")    # VC-DEV Azure Portal
        
        AZURE_CONNECTION_STRING = (
            f"DefaultEndpointsProtocol=https;"
            f"AccountName={AZURE_STORAGE_ACCOUNT_NAME};"
            f"AccountKey={AZURE_STORAGE_ACCOUNT_KEY};"
            f"EndpointSuffix=core.windows.net"
        )

        storage_credentials = {
            "azure": {
                "account_name" : AZURE_STORAGE_ACCOUNT_NAME,
                "primary_access_key" : AZURE_STORAGE_ACCOUNT_KEY,
                "secondary_access_key" : AZURE_STORAGE_ACCOUNT_KEY,
                "primary_connection_string" : AZURE_CONNECTION_STRING,
                "secondary_connection_string" : AZURE_CONNECTION_STRING,
                "primary_container" : "ams",
                "primary": True
            }
        }

        storage_key_vault_uri = kv_service.set_secret(f"tenant-{infra_provider.provider}-storage-{client_org.id}", storage_credentials)
        
        conn_config, _cc_created = ConnectionConfiguration.objects.get_or_create(client_organization=client_org)
        logger.info(f"Updating existing connection configuration for tenant {client_org.name}")
        conn_config.database_key_vault_uri = database_key_vault_uri
        conn_config.storage_key_vault_uri = storage_key_vault_uri
        conn_config.updated_by = admin_user
        conn_config.save()
        logger.info(f"Connection configuration updated successfully")


    # 3. Setup the tenant database (add DB config to Django at runtime)
    logger.info("Step 3: Setting up tenant database connection...")
    try:
        setup_tenant_database(client_org)
    except Exception as e:
        logger.error(f"Failed to setup tenant database: {e}")
        return

    # 4. Run migration for the tenant database
    logger.info("Step 4: Running migrations on tenant database...")
    
    # passing uuid is enough prefix will be added inside the service
    MigrationService.migrate(tenant=str(client_org.id))

    # 5. Create company & user in tenant db (if needed, e.g. seed data)
    logger.info("Step 5: Creating company & user in tenant DB...")
    # You can use the same services, but make sure to use the correct DB alias if needed

    print("DB connections right now", connections.databases)

    TenantService.initiate_tenant_setup(client_org, raise_exception=True)

    logger.info("Tenant provisioning completed successfully.")

    logging.info(f"Marking the provisioning task as complete for tenant {client_org.name}")

    for step in ProvisioningStep.objects.filter(client_organization=client_org, step_name__in=REQUIRED_TENANT_PROVISIONING_STEPS):
        
        with ProvisioningStepManager(step):
            logger.info(f"Provisioning step '{step.step_name}' marked as completed.")

    logging.info(f"All provisioning steps completed for tenant {client_org.name}.")


if __name__ == "__main__":
    main()