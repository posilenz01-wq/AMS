import os
from django.conf import settings
from django.core.management.commands.showmigrations import Command as ShowMigrationsCommand
from apps.multi_tenancy.helper import get_tenant_db_alias
from apps.multi_tenancy.tenant_context import set_current_tenant_id, clear_current_tenant_id
from asset_management_system.celery_app import app as celery_app


class Command(ShowMigrationsCommand):
    help = "Custom showmigrations command for multi-tenant setup with optional tenant UUID."

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            '--tenant',
            type=str,
            help='Tenant UUID. If provided, showmigrations will run against the tenant DB.'
        )

    def handle(self, *args, **options):
        tenant_uuid = options.get("tenant")

        if tenant_uuid and tenant_uuid != "default":
            # Tenant context
            set_current_tenant_id(tenant_uuid)

            print(f"Showing migrations for tenant: {tenant_uuid}...")
            settings.INSTALLED_APPS = getattr(settings, "TENANT_SPECIFIC_APPS", [])

            # Map tenant → DB
            tenant_db = self.get_tenant_db_name(tenant_uuid)

            if tenant_db not in settings.DATABASES:
                print("Setting up tenant database... as it is not in settings.py")
                from apps.multi_tenancy.models import ClientOrganization
                from apps.multi_tenancy.service import setup_tenant_database

                try:
                    client_org = ClientOrganization.objects.get(id=tenant_uuid)
                    setup_tenant_database(client_org)
                except ClientOrganization.DoesNotExist:
                    raise Exception(f"No ClientOrganization found with id={tenant_uuid}")

            options['database'] = tenant_db

            # Run original showmigrations
            super().handle(*args, **options)

            clear_current_tenant_id()

        else:
            # Admin showmigrations
            print("Showing migrations for admin...")
            settings.INSTALLED_APPS = getattr(settings, "ADMIN_SPECIFIC_APPS", [])

            options['database'] = 'default'

            super().handle(*args, **options)

    def get_tenant_db_name(self, tenant_uuid):
        """
        Map tenant UUID to database name.
        Modify this function according to your multi-tenant DB naming logic.
        """
        return get_tenant_db_alias(tenant_uuid)
