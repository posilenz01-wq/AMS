import os
import io
import traceback
from django.conf import settings
from django.core.management.commands.migrate import Command as MigrateCommand
from django.core.management import color
from django.core.management.base import OutputWrapper
from apps.multi_tenancy.helper import get_tenant_db_alias
from apps.multi_tenancy.tenant_context import tenant_context
from asset_management_system.celery_app import app as celery_app


# Additionally, remove the tenant apps from the migration modules
def _get_tenant_related_apps_names():
    """
    Retrieve the list of tenant-related app names from settings.

    Returns:
        list: List of tenant-related app names.
    """
    tenant_apps = getattr(settings, 'TENANT_SPECIFIC_APPS', [])
    tenant_app_names = [app.split('.')[-1] for app in tenant_apps]
    return tenant_app_names

def _get_admin_related_apps_names():
        """
        Retrieve the list of admin-related app names from settings.

        Returns:
            list: List of admin-related app names.
        """
        admin_apps = getattr(settings, 'ADMIN_SPECIFIC_APPS', [])

        # get the last part of the app name after the last dot
        admin_app_names = [app.split('.')[-1] for app in admin_apps]
        return admin_app_names

class Command(MigrateCommand):
    help = "Custom migrate command for multi-tenant setup with optional tenant UUID."

    def add_arguments(self, parser):
        super().add_arguments(parser)

    def handle(self, *args, **options):

        import traceback
        from apps.multi_tenancy.models import ClientOrganization
        from apps.multi_tenancy.service import setup_tenant_database
        from apps.multi_tenancy.services.auditlog import AuditLogService

        organizations = ClientOrganization.objects.all()

        for org in organizations:

            try:
                with tenant_context(org.id):

                    tenant_uuid = org.id

                    # Tenant migration
                    print(f"Running tenant migrations for tenant: {tenant_uuid}...")
                    settings.INSTALLED_APPS = getattr(settings, "TENANT_SPECIFIC_APPS", [])

                    # Override database to tenant DB
                    # Replace this function with your logic to map UUID -> DB name
                    tenant_db = self.get_tenant_db_name(tenant_uuid)

                    # Ensure the tenant database config exists
                    if tenant_db not in settings.DATABASES:
                        print("Setting up tenant database... as it is not in settings.py")
                        setup_tenant_database(org)   # will add to connections.databases
                        
                    # Check for Migration Lock and Acquire Lock
                    state, message = org.can_run_migration()
                    if not state:
                        raise Exception(f"Cannot run migration for tenant {tenant_uuid} : {message}")
                    
                    if org.is_migration_locked():
                        raise Exception(f"Cannot run migration for tenant {tenant_uuid} as it is locked.")

                    # Create a buffer to capture terminal output
                    output_buffer = io.StringIO()
                    wrapped_output = OutputWrapper(output_buffer)
                    
                    try:
                        org.acquire_migration_lock(20)

                        ADMIN_FAKE_MIGRATIONS = {x: None for x in _get_admin_related_apps_names() }

                        settings.MIGRATION_MODULES = ADMIN_FAKE_MIGRATIONS
                            
                        options['database'] = tenant_db
                        options['no_color'] = True

                        AuditLogService.log_migration_started(client_org=org)

                        # Django command uses self.stdout and self.stderr for output
                        # Create a no-color style
                        self.style = color.no_style()
                        self.stdout = wrapped_output
                        self.stderr = wrapped_output
                        
                        # Call the original migrate command
                        super().handle(*args, **options)

                        AuditLogService.log_migration_completed(client_org=org, message=output_buffer.getvalue())
                    
                    except Exception as e:
                        error_message = output_buffer.getvalue()
                        error_message += "\n" + traceback.format_exc()
                        AuditLogService.log_migration_failed(client_org=org, message=error_message)
                        raise e
                    
                    finally:
                        print(output_buffer.getvalue())

                        output_buffer.close()
                        org.release_migration_lock()
            
            except Exception as e:
                import traceback
                traceback.print_exc()
                print(f"Error migrating tenant {org.id}: {e}")

    def get_tenant_db_name(self, tenant_uuid):
        """
        Map tenant UUID to database name.
        Modify this function according to your multi-tenant DB naming logic.
        """
        return get_tenant_db_alias(tenant_uuid)
