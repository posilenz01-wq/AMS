import os
from django.conf import settings
from django.core.management.commands.makemigrations import Command as MakeMigrationsCommand
from apps.multi_tenancy.helper import get_tenant_db_alias
from apps.multi_tenancy.tenant_context import set_current_tenant_id, clear_current_tenant_id
from asset_management_system.celery_app import app as celery_app

class Command(MakeMigrationsCommand):
    help = "Custom makemigrations command for multi-tenant setup with optional tenant UUID."

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            '--tenant',
            type=str,
            help='Tenant UUID. If provided, makemigrations will run for tenant apps.'
        )

    def handle(self, *app_labels, **options):
        tenant_uuid = options.get("tenant")

        if tenant_uuid and tenant_uuid != "default":

            set_current_tenant_id(tenant_uuid)

            # Tenant migrations
            print(f"Running makemigrations for tenant {tenant_uuid}...")
            settings.INSTALLED_APPS = getattr(
                settings, "TENANT_SPECIFIC_APPS", []
            )
            # Override database to tenant DB
            # Replace this function with your logic to map UUID -> DB name
            tenant_db = self.get_tenant_db_name(tenant_uuid)
            options['database'] = tenant_db

            # Call the original makemigrations command
            super().handle(*app_labels, **options)

            clear_current_tenant_id()

        else:
            # Admin migrations
            print("Running makemigrations for admin...")
            settings.INSTALLED_APPS = getattr(
                settings, "ADMIN_SPECIFIC_APPS", []
            )

            # Default admin DB
            options['database'] = getattr(options, 'database', 'default')

            # Call the original makemigrations command
            super().handle(*app_labels, **options)

    def get_tenant_db_name(self, tenant_uuid):
        """
        Map tenant UUID to database name.
        Modify this function according to your multi-tenant DB naming logic.
        """
        return get_tenant_db_alias(tenant_uuid) 
