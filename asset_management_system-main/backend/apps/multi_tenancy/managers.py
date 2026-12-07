import logging
import os
import sys
import time
import datetime
import subprocess
from django.conf import settings
from django.db import connections
from django.utils import timezone
from apps.multi_tenancy.helper import get_tenant_db_alias
from .models import ClientOrganization, ProvisioningStep, AuditLog

logger = logging.getLogger(__name__)


class MigrationManager:
    """
    Manager for handling zero-downtime schema migrations across tenant databases.
    """
    
    @staticmethod
    def run_migrations_for_tenant(client_org, executed_by=None):
        """
        Run migrations for a specific tenant database.
        
        Args:
            client_org (ClientOrganization): The client organization.
            executed_by (User): The user executing the migrations.
            
        Returns:
            bool: True if migrations were successful, False otherwise.
        """
        tenant_db = get_tenant_db_alias(client_org.id)
        
        # Check if the tenant database is configured
        if tenant_db not in connections.databases:
            logger.error(f"Tenant database not configured for client organization: {client_org.name} (ID: {client_org.id})")
            return False
        
        try:
            # Get the migration step
            try:
                step = client_org.provisioning_steps.get(step_name='initial_schema_setup')
                
                # Update the step status to in_progress
                step.status = 'in_progress'
                step.started_at = timezone.now()
                step.executed_by = executed_by
                step.save()
                
                # Log the action
                AuditLog.objects.create(
                    client_organization=client_org,
                    action=f"Migration started for client organization",
                    action_type="migration_start",
                    resource_type="ClientOrganization",
                    resource_id=str(client_org.id),
                    user=executed_by,
                    user_email=executed_by.email if executed_by else None,
                )
            except Exception as e:
                logger.warning(f"Error getting or updating provisioning step: {str(e)}")
            
            # Run the migrations
            logger.info(f"Running migrations for tenant database: {tenant_db}")
            
            # Use Django's management command to run migrations
            python_executable = sys.executable
            manage_py = os.path.join(settings.BASE_DIR, 'manage.py')
            
            # Run migrations for tenant-specific apps
            tenant_specific_apps = getattr(settings, 'TENANT_SPECIFIC_APPS', [])
            for app in tenant_specific_apps:
                command = [
                    python_executable,
                    manage_py,
                    'migrate',
                    app,
                    '--database',
                    tenant_db,
                ]
                
                logger.info(f"Running command: {' '.join(command)}")
                
                # Run the command
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                )
                
                # Check the result
                if result.returncode != 0:
                    logger.error(f"Migration failed for app {app} on tenant database {tenant_db}: {result.stderr}")
                    
                    # Update the step status to failed
                    try:
                        step.status = 'failed'
                        step.error_message = result.stderr
                        step.save()
                        
                        # Log the action
                        AuditLog.objects.create(
                            client_organization=client_org,
                            action=f"Migration failed for client organization",
                            action_type="migration_fail",
                            resource_type="ClientOrganization",
                            resource_id=str(client_org.id),
                            user=executed_by,
                            user_email=executed_by.email if executed_by else None,
                            details={"error": result.stderr},
                        )
                    except Exception as e:
                        logger.warning(f"Error updating provisioning step: {str(e)}")
                    
                    return False
                
                logger.info(f"Migration successful for app {app} on tenant database {tenant_db}")
            
            # Update the step status to completed
            try:
                step.status = 'completed'
                step.completed_at = timezone.now()
                step.save()
                
                # Log the action
                AuditLog.objects.create(
                    client_organization=client_org,
                    action=f"Migration completed for client organization",
                    action_type="migration_complete",
                    resource_type="ClientOrganization",
                    resource_id=str(client_org.id),
                    user=executed_by,
                    user_email=executed_by.email if executed_by else None,
                )
            except Exception as e:
                logger.warning(f"Error updating provisioning step: {str(e)}")
            
            return True
        
        except Exception as e:
            logger.error(f"Error running migrations for tenant database {tenant_db}: {str(e)}")
            
            # Update the step status to failed
            try:
                step = client_org.provisioning_steps.get(step_name='initial_schema_setup')
                step.status = 'failed'
                step.error_message = str(e)
                step.save()
                
                # Log the action
                AuditLog.objects.create(
                    client_organization=client_org,
                    action=f"Migration failed for client organization",
                    action_type="migration_fail",
                    resource_type="ClientOrganization",
                    resource_id=str(client_org.id),
                    user=executed_by,
                    user_email=executed_by.email if executed_by else None,
                    details={"error": str(e)},
                )
            except Exception as e2:
                logger.warning(f"Error updating provisioning step: {str(e2)}")
            
            return False
    
    @staticmethod
    def run_migrations_for_all_tenants(executed_by=None):
        """
        Run migrations for all tenant databases.
        
        Args:
            executed_by (User): The user executing the migrations.
            
        Returns:
            dict: A dictionary with client organization IDs as keys and success status as values.
        """
        results = {}
        
        # Get all active client organizations
        client_orgs = ClientOrganization.objects.filter(is_active=True)
        
        for client_org in client_orgs:
            # Run migrations for the tenant
            success = MigrationManager.run_migrations_for_tenant(client_org, executed_by)
            results[str(client_org.id)] = success
            
            # Add a small delay between migrations to avoid overloading the database
            time.sleep(1)
        
        return results
    
    @staticmethod
    def create_migration_history_table(tenant_db):
        """
        Create the migration history table in a tenant database.
        
        Args:
            tenant_db (str): The tenant database name.
            
        Returns:
            bool: True if the table was created successfully, False otherwise.
        """
        try:
            # Get the database connection
            connection = connections[tenant_db]
            
            # Create the migration history table
            with connection.cursor() as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS django_migrations (
                        id SERIAL PRIMARY KEY,
                        app VARCHAR(255) NOT NULL,
                        name VARCHAR(255) NOT NULL,
                        applied TIMESTAMP WITH TIME ZONE NOT NULL
                    )
                """)
                
                # Create index on app and name
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS django_migrations_app_name_idx
                    ON django_migrations (app, name)
                """)
            
            logger.info(f"Created migration history table in tenant database: {tenant_db}")
            return True
        
        except Exception as e:
            logger.error(f"Error creating migration history table in tenant database {tenant_db}: {str(e)}")
            return False
    
    @staticmethod
    def get_migration_status(client_org):
        """
        Get the migration status for a tenant database.
        
        Args:
            client_org (ClientOrganization): The client organization.
            
        Returns:
            list: A list of dictionaries with migration status information.
        """
        tenant_db = get_tenant_db_alias(client_org.id)
        
        # Check if the tenant database is configured
        if tenant_db not in connections.databases:
            logger.error(f"Tenant database not configured for client organization: {client_org.name} (ID: {client_org.id})")
            return []
        
        try:
            # Get the database connection
            connection = connections[tenant_db]
            
            # Get the migration status
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT app, name, applied
                    FROM django_migrations
                    ORDER BY app, name
                """)
                
                # Fetch all rows
                rows = cursor.fetchall()
                
                # Convert to list of dictionaries
                migrations = []
                for row in rows:
                    migrations.append({
                        'app': row[0],
                        'name': row[1],
                        'applied': row[2],
                    })
                
                return migrations
        
        except Exception as e:
            logger.error(f"Error getting migration status for tenant database {tenant_db}: {str(e)}")
            return []


class TenantConnectionManager:
    """
    Utility class for managing and cleaning up tenant DB connections.
    """

    @staticmethod
    def cleanup(tenant_db: str | None = None, max_age_seconds: int = 600):
        """
        Clean up tenant DB connections.
        - If tenant_db is given: clean only that connection.
        - If tenant_db is None: clean all available connections.
        """

        alias_list = [alias for alias in list(connections.databases.keys()) if alias.startswith("tenant_")]
        db_list = [tenant_db] if tenant_db else alias_list

        for db in db_list:
            try:
                conn = connections[db]

                if conn.connection is not None:
                    last_connected = getattr(conn, "last_connected", None)

                    if last_connected:
                        age = (timezone.now() - last_connected).total_seconds()
                        if age > max_age_seconds:
                            logger.info(
                                f"TenantConnectionManager: Closing stale connection for {db}, "
                                f"idle {age:.0f}s > {max_age_seconds}s"
                            )
                            conn.close()
                            del connections.databases[db]
                    else:
                        logger.debug(
                            f"TenantConnectionManager: {db} has no last_connected attribute."
                        )

            except Exception as e:
                logger.error(
                    f"TenantConnectionManager: Error cleaning DB {db}: {e}",
                    exc_info=True,
                )

    @staticmethod
    def cleanup_current_request(tenant_id: str, max_age_seconds: int = 600):
        """
        Helper method for middleware or tasks to clean up the current tenant connection.
        """
        tenant_db = get_tenant_db_alias(tenant_id)
        TenantConnectionManager.cleanup(tenant_db, max_age_seconds=max_age_seconds)

