import logging
from django.core.management.base import BaseCommand

from apps.users.services.permission import PermissionService
from apps.multi_tenancy.tenant_context import tenant_context
from apps.multi_tenancy.service import setup_tenant_database
from apps.multi_tenancy.models import ClientOrganization
from asset_management_system.celery_app import app as celery_app

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = "Custom permission command for multi-tenant setup with optional tenant UUID."

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            '--tenant',
            type=str,
            help='Tenant UUID. If provided, tenant migrations will run on the tenant DB.'
        )

    def handle(self, *args, **options):
        tenant_uuid = options.get("tenant")

        if tenant_uuid and tenant_uuid != "default":

            # Get the list of active client organization
            organization = ClientOrganization.objects.get(id=tenant_uuid)

            with tenant_context(organization.id):

                # Setup the tenant database (add DB config to Django at runtime)
                setup_tenant_database(organization)
                
                PermissionService.create_and_sync(raise_exception=True)

                logger.info(f"Tenant permissions synced successfully for tenant: {organization.name}")

        else:
            # Get the list of active client organization
            organizations = ClientOrganization.objects.filter(is_active=True)
            for org in organizations:
                try:
                    with tenant_context(org.id):

                        # Setup the tenant database (add DB config to Django at runtime)
                        setup_tenant_database(org)
                        
                        PermissionService.create_and_sync(raise_exception=True)

                        logger.info(f"Multi-tenant permissions synced successfully for tenant {org.name}")    
                
                except Exception as error:
                    logger.error(f"Error syncing permissions for tenant {org.name}: {str(error)}")
                    continue

