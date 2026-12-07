import logging
from django.conf import settings
from apps.core.exceptions import TenantNotAvailableError
from apps.multi_tenancy.tenant_context import get_current_tenant_id
from apps.multi_tenancy.helper import get_tenant_db_alias

logger = logging.getLogger(__name__)


class TenantDatabaseRouter:
    """
    Database router for multi-tenant applications.
    Routes queries to the appropriate tenant database based on the current tenant context.
    """

    SPECIAL_DJANGO_INTERNAL_APPS = frozenset([
        'migrations'
    ])

    def __init__(self):
        self._admin_related_apps_names = None
        self._tenant_related_apps_names = None
        self._shared_apps_names = None

    @property
    def admin_related_apps_names(self):
        """
        Retrieve the list of admin-related app names from settings.

        Returns:
            list: List of admin-related app names.
        """

        if self._admin_related_apps_names is None:
            admin_apps = getattr(settings, 'ADMIN_SPECIFIC_APPS', [])
            # get the last part of the app name after the last dot
            self._admin_related_apps_names = frozenset([app.split('.')[-1] for app in admin_apps])

        return self._admin_related_apps_names

    @property
    def tenant_related_apps_names(self):
        """
        Retrieve the list of tenant-related app names from settings.

        Returns:
            list: List of tenant-related app names.
        """
        if self._tenant_related_apps_names is None:
            tenant_apps = getattr(settings, 'TENANT_SPECIFIC_APPS', [])
            self._tenant_related_apps_names = frozenset([app.split('.')[-1] for app in tenant_apps])
        return self._tenant_related_apps_names
    
    @property
    def shared_apps_names(self):
        """
        Retrieve the list of shared app names from settings.

        Returns:
            list: List of shared app names.
        """
        if self._shared_apps_names is None:
            shared_apps = getattr(settings, 'SHARED_APPS', [])
            self._shared_apps_names = frozenset([app.split('.')[-1] for app in shared_apps])
        return self._shared_apps_names
    
    def _is_django_internal_model(self, model):
        """
        Check if a model belongs to Django's internal apps.
        
        Args:
            model: The model to check.
            
        Returns:
            bool: True if the model is a Django internal model.
        """
        return model._meta.app_label in self.SPECIAL_DJANGO_INTERNAL_APPS
    
    def db_for_read(self, model, **hints):
        """
        Determine which database to use for read operations.
        
        Args:
            model: The model being queried.
            **hints: Additional hints.
            
        Returns:
            str: The database alias to use.
        """
        
        tenant_id = get_current_tenant_id()
        model_name = model.__name__
        
        # logger.info(f"TenantDatabaseRouter: db_for_read called for model {model_name}")
        # logger.info(f"TenantDatabaseRouter: Current tenant_id: {tenant_id}")

        # Check if the tenant database is configured
        tenant_db = get_tenant_db_alias(tenant_id)

        if model._meta.app_label in self.admin_related_apps_names:
            # logger.info(f"TenantDatabaseRouter: Model {model_name} belongs to admin-specific app, using default database")
            return 'default'
        
        elif tenant_id:
            
            if model._meta.app_label in self.tenant_related_apps_names:
                # logger.info(f"TenantDatabaseRouter: Routing read query for {model_name} to tenant database: {tenant_db}")
                return tenant_db
            elif self._is_django_internal_model(model):
                # logger.info(f"TenantDatabaseRouter: Model {model_name} is a Django internal model routing to tenant database {tenant_db}")
                return tenant_db
            else:
                logger.warning(f"TenantDatabaseRouter: Attempt to read to model {model_name} which is not tenant-specific")
                raise TenantNotAvailableError(f"Model {model_name} is not tenant-specific and cannot be read from tenant database.")
        
        logger.warning(f"TenantDatabaseRouter: Tenant database {tenant_db} not configured")
        raise TenantNotAvailableError(f"Tenant not available. Reference : {tenant_db}")
        
    def db_for_write(self, model, **hints):
        """
        Determine which database to use for write operations.
        
        Args:
            model: The model being written to.
            **hints: Additional hints.
            
        Returns:
            str: The database alias to use.
        """
        tenant_id = get_current_tenant_id()
        model_name = model.__name__
        
        # logger.info(f"TenantDatabaseRouter: db_for_write called for model {model_name}")
        # logger.info(f"TenantDatabaseRouter: Current tenant_id: {tenant_id}")

        # Check if the tenant database is configured
        tenant_db = get_tenant_db_alias(tenant_id)

        if model._meta.app_label in self.admin_related_apps_names:
            # logger.info(f"TenantDatabaseRouter: Model {model_name} belongs to admin-specific app, using default database")
            return 'default'
        
        elif tenant_id:
            
            if model._meta.app_label in self.tenant_related_apps_names:
                # logger.info(f"TenantDatabaseRouter: Routing write query for {model_name} to tenant database: {tenant_db}")
                return tenant_db
            elif self._is_django_internal_model(model):
                # logger.info(f"TenantDatabaseRouter: Model {model_name} is a Django internal model routing to tenant database {tenant_db}")
                return tenant_db
            else:
                logger.warning(f"TenantDatabaseRouter: Attempt to write to model {model_name} which is not tenant-specific")
                raise TenantNotAvailableError(f"Model {model_name} is not tenant-specific and cannot be written to tenant database.")
        
        logger.warning(f"TenantDatabaseRouter: Tenant database {tenant_db} not configured")
        raise TenantNotAvailableError(f"Tenant not available. Reference : {tenant_db}")
        
    def allow_relation(self, obj1, obj2, **hints):
        """
        Determine if a relationship should be allowed between two objects.
        
        Args:
            obj1: The first object.
            obj2: The second object.
            **hints: Additional hints.
            
        Returns:
            bool or None: True if the relation should be allowed, False if it should be denied, or None if the router has no opinion.
        """
        # Allow relations between objects in the same database
        db1 = self.db_for_read(obj1.__class__)
        db2 = self.db_for_read(obj2.__class__)
        
        if db1 and db2 and db1 == db2:
            return True
        
        # Allow relations between objects in the default database
        if db1 == 'default' and db2 == 'default':
            return True
        
        # Allow relations between tenant-specific objects and objects in the default database
        if (db1 == 'default' or db2 == 'default'):
            return False
        
        # Otherwise, let other routers decide
        return False
    
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """
        Determine if a migration should be run on a particular database.
        
        Args:
            db: The database alias.
            app_label: The application label.
            model_name: The model name.
            **hints: Additional hints.
            
        Returns:
            bool or None: True if the migration should be run, False if it should not be run, or None if the router has no opinion.
        """

        # 1. When Django runs system checks or introspection (such as during startup, migrations, or 
        # admin operations), it may call routers without specifying an app_label.
        # 2. Some migration commands or database operations (like makemigrations, showmigrations,
        # or when checking database compatibility) may invoke the router with incomplete hints, 
        # resulting in app_label being None.
        # if not app_label:
        #     return None

        # 1. Check if this is a tenant database
        if db.startswith('tenant_'):
            if app_label in self.tenant_related_apps_names:
                # Only allow migrations for tenant-specific apps on tenant databases
                logger.debug(f"TDR: Allowing migration for app {app_label} on tenant database {db}")
                return True
            else:
                logger.debug(f"TDR: Denying migration for app {app_label} on tenant database {db}")
                return False

        # 2. Allow migrations for admin-specific apps only on the default database
        elif db == "default":
            if app_label in self.admin_related_apps_names:
                logger.debug(f"TDR: Allowing migration for app {app_label} on default database {db}")
                return db == 'default'
            else:
                logger.debug(f"TDR: Denying migration for app {app_label} on default database {db}")
                return False

        # # Allow migrations on the default database
        # if db == 'default':
        #     return True

        # Let other routers decide for other databases
        logger.debug(f"TDR: Migration declined for db {db}, app_label {app_label}, model_name {model_name}, hints {hints}")
        return False