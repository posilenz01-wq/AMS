#  Post tenant setup jobs management command
import logging
import io
from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command

from django.core.management import color
from django.core.management.base import OutputWrapper

from apps.multi_tenancy.tenant_context import tenant_context
from apps.multi_tenancy.service import setup_tenant_database
from apps.multi_tenancy.models import ClientOrganization
from asset_management_system.celery_app import app as celery_app

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = "Post tenant setup jobs command for multi-tenant setup with optional tenant UUID."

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

            self._run_jobs(organization, raise_exception=True)
                                
        else:
            # Get the list of active client organization
            organizations = ClientOrganization.objects.filter(is_active=True)
            
            for org in organizations:    
                self._run_jobs(org)


    def _run_jobs(self, organization, raise_exception=False):

        
        from apps.users.services.permission import PermissionService

        # Django command uses self.stdout and self.stderr for output
        # Create a no-color style
        self.style = color.no_style()
        
        try:

            with tenant_context(organization.id):
                
                self.stdout.write(f"Starting Post Tenant Setup for {organization.name} {organization.id}")
                # Setup the tenant database (add DB config to Django at runtime)
                setup_tenant_database(organization)
                
                # Place holder for post-tenant setup jobs

                # 1. Sync tenant permissions
                PermissionService.create_and_sync()
                
                # 2. Load countries and states
                call_command("mt_load_countries_states", tenant=str(organization.id))

                self.stdout.write(f"Post tenant setup jobs completed successfully for tenant: {organization.name} {organization.id}")
        

        except Exception as error:
            self.stdout.write(f"Error in Post Tenant Setup for {organization.name} {organization.id}: {str(error)}")
            if raise_exception:
                raise error