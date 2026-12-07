import logging
from django.core.management import call_command
from apps.multi_tenancy.helper import get_tenant_db_alias

from collections import defaultdict
from django.conf import settings
from django.db import connections
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.recorder import MigrationRecorder


logger = logging.getLogger(__name__)



class MigrationService:
    """
    Utility service for handling Django migrations programmatically.
    """

    @staticmethod
    def migrate(tenant="default", app_label=None, migration_name=None, fake=False):
        """
        Apply migrations.

        Args:
            tenant (str): Tenant UUID or "default".
            app_label (str): If provided, only migrate this app.
            migration_name (str): If provided, migrate up to this migration.
            fake (bool): Mark migrations as run without actually running them.
        """
        try:
            
            if app_label and migration_name:
                logger.info(f"Applying migration {migration_name} for app {app_label} on {tenant}...")
                call_command("ams_migrate", app_label, migration_name, tenant=tenant, fake=fake)
            elif app_label:
                logger.info(f"Applying all migrations for app {app_label} on {tenant}...")
                call_command("ams_migrate", app_label, tenant=tenant, fake=fake)
            else:
                logger.info(f"Applying all migrations on {tenant}...")
                call_command("ams_migrate", tenant=tenant, fake=fake)

            logger.info("Migration completed successfully.")
        except Exception as e:
            logger.exception(f"Migration failed: {e}")
            raise

    @staticmethod
    def rollback(app_label, migration_name, tenant="default", fake=False):
        """
        Rollback (undo) migrations by migrating backwards.

        Args:
            app_label (str): The app to rollback.
            migration_name (str): The migration name or "zero" to rollback all.
            tenant (str): Tenant UUID or "default".
            fake (bool): Mark as unapplied without actually running.
        """
        try:
            logger.info(f"Rolling back to migration {migration_name} for app {app_label} on {tenant}...")
            call_command("ams_migrate", app_label, migration_name, tenant=tenant, fake=fake)
            logger.info("Rollback completed successfully.")
        except Exception as e:
            logger.exception(f"Rollback failed: {e}")
            raise

    @staticmethod
    def show_migrations(app_label=None, tenant="default"):
        """
        Show migration status.

        Args:
            app_label (str): If provided, show for a specific app.
            tenant (str): Tenant UUID or "default".
        """
        try:
            if app_label:
                call_command("ams_showmigrations", app_label, tenant=tenant)
            else:
                call_command("ams_showmigrations", tenant=tenant)
        except Exception as e:
            logger.exception(f"Failed to show migrations: {e}")
            raise

    @staticmethod
    def make_migrations(app_label=None):
        """
        Create new migration files.

        Args:
            app_label (str): If provided, only for a specific app.
        """
        try:
            if app_label:
                call_command("makemigrations", app_label)
            else:
                call_command("makemigrations")
        except Exception as e:
            logger.exception(f"Failed to make migrations: {e}")
            raise


"""
Pythonic way to check unapplied migrations for tenant databases.
"""

class TenantMigrationChecker:
    """Check migration status across tenant databases."""
    
    def __init__(self):
        self.tenant_apps = self._get_tenant_app_names()
    
    def _get_tenant_app_names(self):
        """Get list of tenant-specific app names from settings."""
        tenant_apps = getattr(settings, 'TENANT_SPECIFIC_APPS', [])
        return [app.split('.')[-1] for app in tenant_apps]
    
    def get_tenant_databases(self):
        """
        Get all configured tenant databases.
        
        Returns:
            list: List of tenant database aliases (e.g., ['tenant_1', 'tenant_2'])
        """
        return [
            db_alias for db_alias in connections.databases.keys()
            if db_alias.startswith('tenant_')
        ]
    
    def get_applied_migrations(self, database) -> list[tuple[str, str]]:
        """
        Get applied migrations for a specific database.
        
        Args:
            database (str): Database alias

        Returns:
            list: List of tuples (app_label, migration_name)
        """
        loader = MigrationLoader(connections[database])
    
        # Convert nodes to list of tuples
        migration_tuples = [(app_label, name) 
                        for (app_label, name) in loader.graph.nodes.keys()]
        
        # Sort for consistent ordering
        return sorted(migration_tuples)
    
    def get_applied_migrations_with_order(self, database) -> list[tuple[str, str]]:
        """
        Get list of applied migrations with their application order from the database.
        
        Args:
            database (str): Database alias

        Returns:
            list[tuple[str, str]]: List of tuples (app_label, migration_name)
        """
        connection = connections[database]
        recorder = MigrationRecorder(connection)
        
        # Get applied migrations with their IDs in order of application
        applied_migrations = recorder.Migration.objects.all().order_by('id').values_list(
            'app', 'name'
        )
        
        return list(applied_migrations)
    
    def get_unapplied_migrations(self, database):
        """
        Get unapplied migrations for a specific database.
        
        Args:
            database (str): Database alias
            
        Returns:
            list: List of tuples (app_label, migration_name)
        """
        connection = connections[database]
        executor = MigrationExecutor(connection)
        targets = executor.loader.graph.leaf_nodes()
        plan = executor.migration_plan(targets)
        
        # Filter for tenant-specific apps only
        unapplied = [
            (migration.app_label, migration.name)
            for migration, is_backwards in plan
            if migration.app_label in self.tenant_apps
        ]
        
        return unapplied
    
    def get_migration_state(self, database) -> list[tuple[str, str, str]]:
        """
        Get current migration state for a specific database.
        
        Args:
            database (str): Database alias

        Returns:
            list: List of tuples (app_label, migration_name, state)
                
        """

        alias = get_tenant_db_alias(database)

        applied_migrations = set(self.get_applied_migrations_with_order(alias))
        unapplied_migrations = set(self.get_unapplied_migrations(alias))


        all_migrations = []
        for app_label, migration_name in applied_migrations:
            all_migrations.append([app_label, migration_name, 'applied'])

        for app_label, migration_name in unapplied_migrations:
            all_migrations.append([app_label, migration_name, 'unapplied'])

        return all_migrations

    # def get_all_migrations_status(self):
    #     """
    #     Get migration status for all tenant databases.
        
    #     Returns:
    #         dict: Dictionary mapping database alias to list of unapplied migrations
    #     """
    #     status = {}
        
    #     for db_alias in self.get_tenant_databases():
    #         try:
    #             unapplied = self.get_unapplied_migrations(db_alias)
    #             status[db_alias] = unapplied
    #         except Exception as e:
    #             logger.error(f"Error checking migrations for {db_alias}: {e}")
    #             status[db_alias] = None
        
    #     return status
    
    def get_migrations_by_app(self, database):
        """
        Get unapplied migrations grouped by app for a specific database.
        
        Args:
            database (str): Database alias
            
        Returns:
            dict: Dictionary mapping app labels to list of migration names
        """
        unapplied = self.get_unapplied_migrations(database)
        
        by_app = defaultdict(list)
        for app_label, migration_name in unapplied:
            by_app[app_label].append(migration_name)
        
        return dict(by_app)
    
    def has_unapplied_migrations(self, database):
        """
        Check if a database has any unapplied migrations.
        
        Args:
            database (str): Database alias
            
        Returns:
            bool: True if there are unapplied migrations
        """
        return bool(self.get_unapplied_migrations(database))
    
    # def get_summary(self):
    #     """
    #     Get a summary of migration status across all tenant databases.
        
    #     Returns:
    #         dict: Summary with counts and details
    #     """
    #     all_status = self.get_all_migrations_status()
        
    #     summary = {
    #         'total_tenants': len(all_status),
    #         'tenants_with_pending': sum(
    #             1 for migrations in all_status.values() 
    #             if migrations and len(migrations) > 0
    #         ),
    #         'tenants_up_to_date': sum(
    #             1 for migrations in all_status.values() 
    #             if migrations is not None and len(migrations) == 0
    #         ),
    #         'tenants_with_errors': sum(
    #             1 for migrations in all_status.values() 
    #             if migrations is None
    #         ),
    #         'details': all_status
    #     }
        
    #     return summary
    
    # def print_status(self, database=None):
    #     """
    #     Print migration status in a readable format.
        
    #     Args:
    #         database (str, optional): Specific database to check, or None for all
    #     """
    #     if database:
    #         databases = [database]
    #     else:
    #         databases = self.get_tenant_databases()
        
    #     for db_alias in databases:
    #         print(f"\n{'='*60}")
    #         print(f"Database: {db_alias}")
    #         print('='*60)
            
    #         try:
    #             unapplied = self.get_unapplied_migrations(db_alias)
                
    #             if not unapplied:
    #                 print("✓ All migrations are up to date!")
    #             else:
    #                 print(f"⚠ Found {len(unapplied)} unapplied migration(s):\n")
                    
    #                 by_app = self.get_migrations_by_app(db_alias)
    #                 for app_label, migrations in sorted(by_app.items()):
    #                     print(f"  {app_label}:")
    #                     for migration_name in migrations:
    #                         print(f"    • {migration_name}")
            
    #         except Exception as e:
    #             print(f"✗ Error: {e}")