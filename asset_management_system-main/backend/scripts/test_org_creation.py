
import os
from venv import logger
import django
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
from django.utils import timezone


# ===================  Celery Import ========================
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings.development')

app = Celery('ams')
app.config_from_object('django.conf:settings', namespace='CELERY')

from apps.multi_tenancy.models import ClientOrganization, AdminUser
from apps.multi_tenancy.services.auditlog import AuditLogService
from apps.multi_tenancy.serializers import Auth0OrganizationWithAdminSerializer


payload = {
  "organization": {
    "name": "Samsung 25",
    "slug": "samsung-bpa-25",
    "description": "Samsung",
    "status": "active",
    "sso_enabled": False,
    "sso_settings": {},
    "infra_provider": "azure",
    "infra_region": "eastus",
    "infra_config": {
      "resources": {
        "database": {
          "compute_sku": "GP_Standard_D2s_v3",
          "backup_retention_days": 7,
          "storage_quota_gb": 32,
          "high_availability": True,
          "public_network_access": True,
          "geo_redundant_backup": True
        }
      }
    }
  },
  "admin": {
    "first_name": "Samsung 25",
    "last_name": "Admin",
    "email": "samsung.bpa.25@yopmail.com",
    "password": "5310Music@",
    "mobile_number": "9876543210"
  }
}

def main(payload, payload_user):
    from apps.multi_tenancy.serializers import Auth0OrganizationWithAdminSerializer, ClientOrganizationSerializer
    from middleware.auth0_management import get_auth0_management_client
    from apps.multi_tenancy.models import ClientOrganization, AdminUser, InfraProvider, ConnectionConfiguration, ClientAdminUser

    serializer = Auth0OrganizationWithAdminSerializer(data=payload)
    
    if not serializer.is_valid():
        return {
            "error": serializer.errors
        }

    auth0_org_id = None
    sso_connection_id = None
    auth0_user_id = None
    organization = None
    user = None
    
    try:
        # Extract validated data
        org_data = serializer.validated_data['organization']
        admin_data = serializer.validated_data['admin']
        
        # Log the organization and admin creation attempt
        logger.info("Auth0 organization and admin creation attempt")

        # return Response({
        #     "message": "Serializer validation is successful. Creation is in development",
        # }, status=status.HTTP_201_CREATED)
        
        # Create in Auth0
        auth0_client = get_auth0_management_client()
        
        # Create organization in Auth0
        auth0_org = auth0_client.create_auth0_organization(
            org_data["slug"],
            org_data["name"]
        )
        auth0_org_id = auth0_org["id"]
        
        # Check if SSO is enabled
        sso_enabled = org_data.get('sso_enabled', False)
        # Convert string 'true'/'false' to boolean if needed
        if isinstance(sso_enabled, str):
            sso_enabled = sso_enabled.lower() == 'true'
            
        sso_connection_id = None
        
        if sso_enabled:
            sso_settings = org_data.get('sso_settings', None)
            if sso_settings:
                # Ensure sso_settings is a dictionary
                if isinstance(sso_settings, str):
                    import json
                    try:
                        sso_settings = json.loads(sso_settings)
                    except json.JSONDecodeError:
                        raise ValueError("SSO settings must be a valid JSON object")
                
                # Create WAAD connection in Auth0
                connection_data = {
                    "name": sso_settings["connection_name"],
                    "strategy": "waad",
                    "display_name": sso_settings["display_name"],
                    "tenant_domain": sso_settings["tenant_domain"],
                    "client_id": sso_settings["client_id"],
                    "client_secret": sso_settings["client_secret"],
                    "use_common_endpoint": sso_settings.get("use_common_endpoint", False),
                    "identity_api_version": sso_settings.get("identity_api_version", "microsoft-identity-platform-v2.0"),
                }
                
                # Create connection in Auth0
                logger.info("Creating WAAD connection")
                
                connection = auth0_client.create_waad_connection(connection_data, auth0_org_id)
                sso_connection_id = connection["id"]
                
                logger.info("WAAD connection created successfully")
        
        # Create user in Auth0
        auth0_user = auth0_client.create_auth0_user(
            admin_data["email"],
            admin_data["password"],
            admin_data["first_name"],
            admin_data["last_name"]
        )
        logger.info("Auth0 user created successfully")
        auth0_user_id = auth0_user["user_id"]
        
        with transaction.atomic():
            
            # Create user in local database
            user = AdminUser.objects.create(
                email=admin_data["email"],
                first_name=admin_data["first_name"],
                last_name=admin_data["last_name"],
                username=admin_data["email"],
                phone_number=admin_data.get("mobile_number", ""),
                auth0_user_id=auth0_user_id,
                is_active=True,
            )
            logger.info("Local admin user created successfully")
            
            # Create organization in local database with only the fields that exist in the model
            company_data = {
                'name': org_data["name"],
                'description': org_data.get("description", ""),
                'slug': org_data.get("slug"),
                'is_active': False, # New orgs are inactive by default
                'organization_id': auth0_org_id,
                'created_at': timezone.now(),
                'updated_at': timezone.now(),
                'created_by': payload_user,
                'updated_by': payload_user
            }
            
            # Add SSO fields if SSO is enabled
            if sso_enabled and sso_connection_id:
                company_data['sso_enabled'] = True
                company_data['sso_provider'] = 'waad'
                company_data['sso_connection_id'] = sso_connection_id
                company_data['sso_settings'] = org_data.get('sso_settings')
            
            # Create the company
            organization = ClientOrganization.objects.create(**company_data)
            logger.info("Client Organization created successfully")
            
            # create 1-to-1 relationship models
            # 1. Create InfraProvider
            infra_provider, _ip_created = InfraProvider.objects.get_or_create(
                client_organization= organization,
                defaults={
                    "provider": org_data.get("infra_provider"),  # Default provider, can be made dynamic
                    "display_name": f"{org_data.get("infra_provider").capitalize()} Provider",
                    "region": org_data.get("infra_region"),  # From settings
                    "is_active": True
                }
            )

            for resource_name, resource_config in org_data.get("infra_config", {}).get("resources", {}).items():
                infra_provider.set_resource(resource_name, resource_config)

            infra_provider.save()
            logger.info("InfraProvider created successfully")

            # 2. Create ConnectionConfiguration
            connection_config, _cc_created = ConnectionConfiguration.objects.get_or_create(
                client_organization=organization,
                defaults={
                    "is_active": True,
                    "created_at": timezone.now(),
                    "updated_at": timezone.now(),
                    "created_by": payload_user,
                    "updated_by": payload_user
                }
            )
            logger.info("ConnectionConfiguration created successfully")

            # Assigning Admin relationship to the user and organization
            ClientAdminUser.objects.create(
                user=user,
                client_organization=organization,
                is_active=True,
                created_by=payload_user,
                updated_by=payload_user
            )
            logger.info("ClientAdminUser relationship created successfully")

        # Trigger the celery task to provision default resources
        # PLACEHOLDER 

        # Queue the provisioning task
        from apps.multi_tenancy.tasks import auto_tenant_provisioning
        task = auto_tenant_provisioning.delay(str(organization.id), str(payload_user.id))
        
        # Log successful organization and admin creation
        logger.info("Auth0 organization and admin created successfully")
        
        # Return response
        response_data = {
            "organization": ClientOrganizationSerializer(organization).data,
            "message": "Organization and admin user created successfully",
            "task_id": str(task.id)
        }
        
        return response_data
        
    except Exception as e:
        # Handle errors
        error_message = str(e)
        import traceback
        traceback.print_exc()

        logger.error(f"Auth0 organization and admin creation failed: {error_message}")
        
        return {
            "error": error_message
        }


if __name__ == "__main__":
    print(main(payload, AdminUser.objects.all().first()))