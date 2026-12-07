import logging
import sys
from io import StringIO
import tempfile
from celery import shared_task, chain
from django.utils import timezone
from django.db import transaction
from django.conf import settings
from typing import Optional
from dataclasses import asdict
from django.core.management import call_command

from apps.multi_tenancy.enums import ProvisioningStepName, ProvisioningStepStatus

from apps.multi_tenancy.tenant_context import tenant_context
from apps.multi_tenancy.models import (
    ClientOrganization, 
    ProvisioningStep, 
    InfraProvider,
    AdminUser,
    AuditLog,

    CloudProvider, 
    CloudIdentifierType,

    AzureDatabaseResource
)
from apps.multi_tenancy.service import (
    ProvisioningService,
    ConnectionService,
    ProvisioningStepManager
)
from apps.multi_tenancy.services.terraform import (
    TerraformExecutionError,
    TerraformNotFoundError
)

logger = logging.getLogger(__name__)

def get_task_for_provisioning_step(step_name):
    """
    Map step name to corresponding Celery task.
    
    Args:
        step_name: The step name
        
    Returns:
        Celery task function
    """
    task_mapping = {
        ProvisioningStepName.AP_TENANT_CREATION: ap_tenant_creation,
        ProvisioningStepName.DB_CREATION: database_creation,
        ProvisioningStepName.STORAGE_CREATION: storage_creation,
        ProvisioningStepName.DB_SCHEMA_SETUP: database_schema_setup,
        ProvisioningStepName.DB_MIGRATION: database_migration,
        ProvisioningStepName.TENANT_SETUP: tenant_setup,
        ProvisioningStepName.POST_TENANT_SETUP_JOBS: post_tenant_setup_jobs,
    }
    
    task = task_mapping.get(step_name)
    if task is None:
        raise Exception(f"No task found for step: {step_name}")
    
    return task


@shared_task(bind=True, max_retries=1)
def auto_tenant_provisioning(self, tenant_id:str, user_id=None):
    """
    Main task to provision a tenant.
    This task initiates the provisioning process and queues the individual steps.
    """
    try:
        logger.info(f"Starting provisioning for tenant {tenant_id}")
        
        # Get the client organization
        client_org = ClientOrganization.objects.get(id=tenant_id)
                
        # Queue the provisioning steps in a chain
        provisioning_chain = chain(
            ap_tenant_creation.si(tenant_id, user_id),
            database_creation.si(tenant_id, user_id),
            storage_creation.si(tenant_id, user_id),
            database_schema_setup.si(tenant_id, user_id),
            tenant_setup.si(tenant_id, user_id),
            post_tenant_setup_jobs.si(tenant_id, user_id)
        )
        
        # Execute the chain
        provisioning_chain.apply_async()

        return f"Provisioning started for tenant {tenant_id}"

    except Exception as exc:
        logger.error(f"Error starting provisioning for tenant {tenant_id}: {str(exc)}")
        raise


@shared_task(bind=True, max_retries=3)
def manual_tenant_provisioning(self, tenant_id, user_id=None, requested_step_name=None, *args, **kwargs):
    """
    Manually trigger tenant provisioning with automatic dependency resolution and ordering.
    
    This task provides flexible provisioning control with two operational modes:
    1. Auto-mode: Automatically executes all required provisioning steps
    2. Targeted-mode: Executes a specific step along with its unsolved dependencies
    
    OPERATIONAL MODES:
    ==================
    
    Mode A - Auto Provisioning (requested_step_name=None):
        - Executes ALL required tenant provisioning steps defined in REQUIRED_TENANT_PROVISIONING_STEPS
        - Automatically resolves and includes all dependencies for each step
        - Skips already completed or skipped steps
        - Validates that sequential provisioning is not already in progress
        
        Example:
            manual_tenant_provisioning.delay(tenant_id="abc-123")
            → Executes: [ap_tenant_creation, database_creation, database_schema_setup, ...]
    
    Mode B - Targeted Provisioning (requested_step_name="database_migration"):
        - Executes the specified step and all its unsolved dependencies
        - Validates that the step exists and is not already completed
        - Automatically includes dependency steps that are pending or failed
        - Does NOT check if other provisioning is in progress (focused execution)
        
        Example:
            manual_tenant_provisioning.delay(tenant_id="abc-123", requested_step_name="database_migration")
            → Executes: [database_creation, database_schema_setup, database_migration]
    
    DEPENDENCY RESOLUTION:
    ======================
    - Automatically detects unsolved dependencies using ProvisioningService.check_dependencies_solved()
    - Collects all dependency steps recursively
    - Orders steps using topological sort to ensure dependencies execute before dependent steps
    - Prevents execution if dependencies cannot be satisfied
    
    STEP ORDERING:
    ==============
    - Uses order_provisioning_steps() to sort steps based on dependency graph
    - Ensures correct execution order regardless of input order
    - Handles parallel-capable steps (steps with same dependencies)
    - Detects and prevents circular dependencies
    
    EXECUTION RULES:
    ================
    1. Failed Steps: Will be retried automatically if included in execution scope
    2. Skipped Steps: Treated as completed, their dependents can proceed
    3. Completed Steps: Excluded from execution, will not be re-run
    4. In-Progress Steps: Not handled (could cause conflicts if manually triggered)
    5. Provisioning Lock: Only checked in auto-mode, not in targeted mode
    
    VALIDATION CHECKS:
    ==================
    Auto-Mode:
        ✓ Provisioning is not IN_PROGRESS (prevents parallel execution)
        ✓ At least one required step needs execution
        ✓ All steps exist in database
    
    Targeted-Mode:
        ✓ Requested step exists
        ✓ Requested step is not already completed
        ✓ All dependencies can be resolved
    
    Args:
        tenant_id (str): UUID of the ClientOrganization to provision
        user_id (str, optional): UUID of the AdminUser triggering the provisioning (for audit)
        requested_step_name (str, optional): Specific ProvisioningStepName to execute
            - If None: Auto-mode, executes all required steps
            - If specified: Targeted-mode, executes that step + dependencies

    """
    from apps.multi_tenancy.models import ProvisioningStep, ClientOrganization
    from apps.multi_tenancy.enums import ProvisioningStepStatus, REQUIRED_TENANT_PROVISIONING_STEPS
    from apps.multi_tenancy.helper import order_provisioning_steps
    from apps.multi_tenancy.service import ClientOrganizationService, ProvisioningError
    
    client_org = ClientOrganization.objects.get(id=tenant_id)

    steps_to_execute = []
    
    # If specific step requested, validate it
    if requested_step_name:
        try:
            step = ProvisioningStep.objects.get(
                client_organization_id=client_org.id,
                step_name=requested_step_name
            )
            
            # Check if step is already completed
            if step.status == ProvisioningStepStatus.COMPLETED:
                return {
                    'success': False,
                    'message': f'Step {requested_step_name} is already completed. Nothing to do.',
                    'chain_id': None
                }
            
            # Check if dependencies are met
            is_ready, unsolved_deps = ProvisioningService.check_dependencies_solved(step)
            if not is_ready:
                steps_to_execute.extend(unsolved_deps)
            
            steps_to_execute.append(step.step_name)
            
        except ProvisioningStep.DoesNotExist:
            raise Exception(f"Step {requested_step_name} not found")

    else: 
        # Check if tenant sequential provisioning is running
        is_running, msg = ClientOrganizationService.check_provisioning_state(client_org)
        if is_running:
            raise Exception(f"Cannot start manual provisioning: {msg}")
        
        # Check & Run the Required Tenant Provisioning Step
        for step_name in REQUIRED_TENANT_PROVISIONING_STEPS:
            try:
                step = ProvisioningStep.objects.get(
                    client_organization_id=client_org.id,
                    step_name=step_name
                )
                
                # Check if step is already completed
                if step.status == ProvisioningStepStatus.COMPLETED:
                    continue
                
                # Check if dependencies are met
                is_ready, unsolved_deps = ProvisioningService.check_dependencies_solved(step)
                if not is_ready:
                    steps_to_execute.extend(unsolved_deps)

                steps_to_execute.append(step.step_name)
                
            except ProvisioningStep.DoesNotExist:
                raise Exception(f"Step {step_name} not found")

        if not steps_to_execute:
            raise Exception("No steps available to execute. All steps are completed or in progress.")
        
    # Get unique steps
    steps_to_execute = list(set(steps_to_execute))

    # Order the steps to execute based on predefined order  
    ordered_steps = order_provisioning_steps(steps_to_execute)
    if not ordered_steps:
        raise Exception("No valid steps to execute after ordering.")
    
    # Retry all the failed steps
    ProvisioningService.retry_steps(str(client_org.id), steps_to_execute)
    
    try:
        logger.info(f"Manual provisioning triggered for tenant {tenant_id}")
        
        def temp_func(s, tenant_id, user_id ):
            task = get_task_for_provisioning_step(s)
            return task.si(tenant_id, user_id)
        
        task_chain_list = []
        for s in ordered_steps:
            task_chain_list.append(temp_func(s, tenant_id, user_id))
        
        # Create the chain
        provisioning_chain = chain(*task_chain_list)
        
        # Execute the chain
        result = provisioning_chain.apply_async()
        
        return {
            'success': True,
            'message': f'Manual provisioning started',
            'chain_id': result.id
        }
        
    except ProvisioningError as exc:
        logger.error(f"Provisioning error for tenant {tenant_id}: {str(exc)}", exc_info=True)
        raise
    except Exception as exc:
        logger.error(f"Error in manual provisioning for tenant {tenant_id}: {str(exc)}", exc_info=True)
        raise


@shared_task(bind=True, max_retries=1)
def ap_tenant_creation(self, tenant_id, user_id=None, *args, **kwargs):
    """
    1. Create a Infra Identifier for the tenant in the InfraProvider.
    """

    from apps.multi_tenancy.services.infra import InfraManagementService

    STEP_NAME = ProvisioningStepName.AP_TENANT_CREATION
    
    try:
        logger.info(f"Creating AP tenant for tenant {tenant_id}")

        # Get the client organization
        client_org = ClientOrganization.objects.get(id=tenant_id)

        # Get the user who initiated the provisioning
        user = None
        if user_id:
            user = AdminUser.objects.get(id=user_id)

        # get the provisioning step else exits with error
        step = ProvisioningStep.objects.get(
            client_organization=client_org,
            step_name=STEP_NAME
        )

        # Skip if already completed
        if step.status == ProvisioningStepStatus.COMPLETED:
            logger.info(f"AP tenant creation already completed for tenant {tenant_id}, skipping.")
            return tenant_id
        
        if not ProvisioningService.can_execute(step):
            raise Exception(f"Cannot execute step '{STEP_NAME}' for tenant {tenant_id} at this time.")

        with ProvisioningStepManager(step, user):
        
            IDENTIFIER = f"{client_org.infra_provider.provider}-{client_org.slug}-{client_org.id}"

            mgmt_service = InfraManagementService(client_org.infra_provider.provider)

            mgmt_kwargs = {
                "tags":{
                    "ClientOrganization": client_org.name,
                    "TenantID": str(client_org.id),
                    "TenantSlug": client_org.slug
                }
            }

            if not mgmt_service.create_identifier(IDENTIFIER, client_org.infra_provider.region, **mgmt_kwargs):
                raise Exception(f"Failed to create identifier '{IDENTIFIER}' for tenant {tenant_id}")      

            # Update the infra provider
            infra_provider = client_org.infra_provider
            infra_provider.identifier = IDENTIFIER
            infra_provider.identifier_type = mgmt_service.service.IDENTIFIER_TYPE

            infra_provider.save(update_fields=['identifier', 'identifier_type', 'updated_at'])

            ProvisioningService.update_step_status(step, ProvisioningStepStatus.COMPLETED, user)
                
            logger.info(f"Created identifier '{IDENTIFIER}' for tenant {tenant_id}")
        

    except Exception as exc:
        logger.error(f"Error in AP tenant creation for tenant {tenant_id}: {str(exc)}")
        # self.retry(exc=exc, countdown=60*5)  # Retry after 5 minutes


@shared_task(
    bind=True,
    max_retries=1,
    soft_time_limit=settings.TENANT_DB_PROVISIONING_SOFT_TIME_LIMIT,
    time_limit=settings.TENANT_DB_PROVISIONING_TIME_LIMIT,
)
def database_creation(self, tenant_id, user_id=None, *args, **kwargs):
    
    import tempfile
    from apps.multi_tenancy.models import ConnectionConfiguration
    from apps.multi_tenancy.enums import DjangoDatabaseConfig
    from apps.multi_tenancy.service import (
        setup_tenant_database
    )
    from apps.core.infrastructure.utils import get_vault
    from apps.multi_tenancy.services.terraform import (
        TerraformManager,
        TerraformService,

        TerraformConfig,
        DatabaseOutput,
        TenantInfoOutput
        )

    STEP_NAME = ProvisioningStepName.DB_CREATION

    try:
        logger.info(f"Creating database for tenant {tenant_id}")
        
        # Get the client organization
        client_org = ClientOrganization.objects.get(id=tenant_id)
        
        # Get the user who initiated the provisioning
        user = None
        if user_id:
            user = AdminUser.objects.get(id=user_id)
        
        # Get or create the provisioning step
        step = ProvisioningStep.objects.get(
            client_organization=client_org,
            step_name=STEP_NAME
        )

        # Skip if already completed
        if step.status == ProvisioningStepStatus.COMPLETED:
            logger.info(f"AP tenant creation already completed for tenant {tenant_id}, skipping.")
            return tenant_id
        
        if not ProvisioningService.can_execute(step):
            raise Exception(f"Cannot execute step '{STEP_NAME}' for tenant {tenant_id} at this time.")

        conn_config, _cc_created = ConnectionConfiguration.objects.get_or_create(
            client_organization=client_org )

        with ProvisioningStepManager(step, user):

            infra_provider:InfraProvider = client_org.infra_provider

            # On-prem: no cloud provisioning — connect to and bind the
            # admin-supplied PostgreSQL, saving creds to the vault.
            if infra_provider.provider == CloudProvider.ONPREM:
                from apps.multi_tenancy.services.onprem import bind_onprem_database
                bind_onprem_database(client_org, infra_provider, conn_config, user)
                logger.info(f"On-prem database bind completed for tenant {client_org.name}")
                return tenant_id

            if infra_provider.provider != CloudProvider.AZURE:
                raise Exception(f"Unsupported infra provider '{infra_provider.provider}' for tenant {tenant_id}. Now !!!")

            kv_service = get_vault()

            # Test keyvault service for smoke test
            kv_service.test_connection(raise_exception=True)

            # TODO: Implement actual database creation logic here
            # This would typically involve:
            # 1. Creating a new database in PostgreSQL
            # 2. Storing the connection string in Azure Key Vault
            # 3. Creating a ConnectionConfiguration object
            
            with tempfile.TemporaryDirectory() as temp_dir:
                # database_resource:AzureDatabaseResource = infra_provider.get_database()
                
                # config = TerraformConfig(
                #     tenant_id= str(client_org.id),
                #     temp_dir=temp_dir,
                #     provider=infra_provider.provider,
                #     resource_type="database",
                #     variables={
                #         "tenant_id": str(client_org.id),
                #         "tenant_slug": client_org.slug,
                #         "cloud_provider": CloudProvider.AZURE,
                #         "identifier": infra_provider.identifier,
                #         "identifier_type": infra_provider.identifier_type,
                #         "location": infra_provider.region,
                #         "compute_sku": database_resource.compute_sku,
                #         "postgresql_version": database_resource.postgres_version,
                #         "backup_retention_days": database_resource.backup_retention_days,
                #         "geo_redundant_backup": database_resource.geo_redundant_backup,
                #         "storage_quota_gb": database_resource.storage_quota_gb,
                #         "database_name": "asset_management",   # likely to be stable not change wo consent
                #         "environment": settings.ENVIRONMENT,
                #     },
                #     provisioning_step=step
                # )

                config:TerraformConfig = TerraformService.get_terraform_config(client_org, infra_provider, "database", include_tfstate=False)

                config.temp_dir = temp_dir
                config.provisioning_step = step

                manager = TerraformManager(config)
                provisioning_state = manager.provision()

                configs: Optional[dict] = provisioning_state.get('outputs')
                tf_state: Optional[dict] = provisioning_state.get('state')
                log: str = provisioning_state.get('provisioning_log', '')

                if not configs:
                    raise Exception("Terraform provisioning failed: No outputs returned")

                if not tf_state:
                    raise Exception("Terraform provisioning failed: No state returned")

                database_config:DatabaseOutput = TerraformService.parse_dataclass(configs, DatabaseOutput)
                if not database_config:
                    raise Exception("Failed to parse DatabaseConfig from Terraform outputs")

                # save the terraform state in azure key vault
                tfstate_kv_uri = None
                try:
                    
                    # Generate a unique secret name for the tenant
                    secret_name = f"tenant-tfstate-database-{client_org.id}"

                    tfstate_kv_uri = kv_service.set_secret(secret_name, tf_state)
                
                except Exception as e:
                    error_msg = f"Failed to get Azure credentials: {str(e)}"
                    raise Exception(error_msg)

                # save the database config in database resource
                infra_provider.set_resource("database", {
                    "server_id": database_config.server_id,
                    "database_name": database_config.database_name,
                    "server_fqdn": database_config.server_fqdn,
                    "server_name": database_config.server_name,
                    "tf_state_kv_uri": tfstate_kv_uri,
                    "provisioned" : True,
                })
                infra_provider.save()


                # data to be stored in key vault
                database_secrets = {
                    "NAME": database_config.database_name,
                    "USER": database_config.admin_username,
                    "PASSWORD": database_config.admin_password,
                    "HOST": database_config.host,
                }

                django_database_config = DjangoDatabaseConfig(**database_secrets)
                
                database_key_vault_uri = None
                try:
                    
                    # Generate a unique secret name for the tenant
                    secret_name = f"tenant-django-database-{client_org.id}"

                    database_key_vault_uri = kv_service.set_secret(secret_name, asdict(django_database_config))
                
                except Exception as e:
                    error_msg = f"Failed to get Azure credentials: {str(e)}"
                    raise Exception(error_msg)
                
                
                logger.info(f"Updating existing connection configuration for tenant {client_org.name}")
                conn_config.database_key_vault_uri = database_key_vault_uri
                conn_config.updated_by = user
                conn_config.save()
                logger.info(f"Connection configuration updated successfully")
                
                client_org.refresh_from_db()

                # Verify database connectivity
                logger.info(f"Verifying database connectivity...")
                try:
                    setup_tenant_database(client_org)
                    logger.info(f"Database connectivity verified successfully")
                except Exception as e:
                    error_msg = f"Failed to connect to database: {str(e)}"
                    raise 

                logger.info(f"Database creation and initialization completed for tenant {client_org.name}")
                
                return tenant_id
    
    except Exception as exc:
        logger.error(f"Error creating database for tenant {tenant_id}: {str(exc)}")
        raise                
        # self.retry(exc=exc, countdown=60*5)  # Retry after 5 minutes


@shared_task(bind=True)
def database_schema_setup(self, tenant_id, user_id=None, *args, **kwargs):
    """
    Create the tenant database in Azure using Terraform.
    
    This task provisions a PostgreSQL Flexible Server in Azure for the tenant
    using the Terraform module in Infrastructure/IaC/terraform/modules/tenant-database.
    It stores the connection string in Azure Key Vault and updates the tenant's
    connection configuration.
    
    Args:
        tenant_id (str): The ID of the tenant to create a database for.
        user_id (str, optional): The ID of the user who initiated the provisioning.
        
    Returns:
        str: The tenant ID if successful.
        
    Raises:
        Exception: If there's an error creating the database.
    """
    from apps.multi_tenancy.enums import ProvisioningStepName
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.multi_tenancy.services import MigrationService

    STEP_NAME = ProvisioningStepName.DB_SCHEMA_SETUP

    try:
        logger.info(f"Applying initial schema for tenant {tenant_id}")
        
        # Get the client organization
        client_org = ClientOrganization.objects.get(id=tenant_id)
        
        # Get the user who initiated the provisioning
        user = None
        if user_id:
            user = AdminUser.objects.get(id=user_id)
        
        # Get or create the provisioning step
        step = ProvisioningStep.objects.get(
            client_organization=client_org,
            step_name=STEP_NAME
        )

        # Skip if already completed
        if step.status == ProvisioningStepStatus.COMPLETED:
            logger.info(f"AP tenant creation already completed for tenant {tenant_id}, skipping.")
            return tenant_id

        if not ProvisioningService.can_execute(step):
            raise Exception(f"Cannot execute step '{STEP_NAME}' for tenant {tenant_id} at this time.")
        
        with ProvisioningStepManager(step, user):
            
            # Setup the tenant database (add DB config to Django at runtime)
            logger.info("Setting up tenant database connection...")
            try:
                setup_tenant_database(client_org)
            except Exception as e:
                logger.error(f"Failed to setup tenant database: {e}")
                raise            
            # Run migration for the tenant database
            logger.info("Running migrations on tenant database...")
            
            # passing uuid is enough prefix will be added inside the service
            MigrationService.migrate(tenant=str(client_org.id))
            
            logger.info(f"Schema verification completed for tenant {client_org.name}")
            
        return tenant_id
    
    except Exception as exc:
        logger.error(f"Error applying initial schema for tenant {tenant_id}: {str(exc)}")
        raise


@shared_task(bind=True)
def database_migration(self, tenant_id, user_id=None, *args, **kwargs):
    """
    Apply initial schema migrations to the tenant database.
    """

    from apps.multi_tenancy.enums import ProvisioningStepName
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.multi_tenancy.services import MigrationService

    STEP_NAME = ProvisioningStepName.DB_MIGRATION

    try:
        logger.info(f"Applying initial schema for tenant {tenant_id}")
        
        # Get the client organization
        client_org = ClientOrganization.objects.get(id=tenant_id)
        
        # Get the user who initiated the provisioning
        user = None
        if user_id:
            user = AdminUser.objects.get(id=user_id)
        
        # Get or create the provisioning step
        step = ProvisioningStep.objects.get(
            client_organization=client_org,
            step_name=STEP_NAME
        )

        # Skip if already completed
        if step.status == ProvisioningStepStatus.COMPLETED:
            logger.info(f"AP tenant creation already completed for tenant {tenant_id}, skipping.")
            return tenant_id

        if not ProvisioningService.can_execute(step):
            raise Exception(f"Cannot execute step '{STEP_NAME}' for tenant {tenant_id} at this time.")
        
        # Implement actual schema migration logic
        with ProvisioningStepManager(step, user):

            # Setup the tenant database (add DB config to Django at runtime)
            logger.info("Setting up tenant database connection...")
            try:
                setup_tenant_database(client_org)
            except Exception as e:
                logger.error(f"Failed to setup tenant database: {e}")
                raise 

            # Run migration for the tenant database
            logger.info("Running migrations on tenant database...")
            
            # passing uuid is enough prefix will be added inside the service
            MigrationService.migrate(tenant=str(client_org.id))
            
            logger.info(f"Schema verification completed for tenant {client_org.name}")
        
        return tenant_id
    
    except Exception as exc:
        logger.error(f"Error applying initial schema for tenant {tenant_id}: {str(exc)}")
        raise


@shared_task(bind=True, max_retries=1)
def storage_creation(self, tenant_id, user_id=None, *args, **kwargs):
    """
    Create the tenant storage account.
    """
    from apps.multi_tenancy.enums import ProvisioningStepName
    from apps.multi_tenancy.models import ConnectionConfiguration
    from apps.core.infrastructure.utils import get_vault
    from apps.multi_tenancy.services.terraform import (
        TerraformManager,
        TerraformService,
        TerraformConfig,
    )

    STEP_NAME = ProvisioningStepName.STORAGE_CREATION
    try:
        logger.info(f"Creating storage account for tenant {tenant_id}")
        
        # Get the client organization
        client_org = ClientOrganization.objects.get(id=tenant_id)
        
        # Get the user who initiated the provisioning
        user = None
        if user_id:
            user = AdminUser.objects.get(id=user_id)
        
        # Get or create the provisioning step
        step = ProvisioningStep.objects.get(
            client_organization=client_org,
            step_name= STEP_NAME
        )

        # Skip if already completed
        if step.status == ProvisioningStepStatus.COMPLETED:
            logger.info(f"AP tenant creation already completed for tenant {tenant_id}, skipping.")
            return tenant_id

        if not ProvisioningService.can_execute(step):
            raise Exception(f"Cannot execute step '{STEP_NAME}' for tenant {tenant_id} at this time.")

        if not client_org.infra_provider.get_storage():
            logger.warning(f"Unable to proceed with storage creation for tenant {tenant_id}: No storage resource defined in InfraProvider.")

            # Update the step status
            ProvisioningService.update_step_status(step, ProvisioningStepStatus.SKIPPED)
            return tenant_id

        conn_config, _cc_created = ConnectionConfiguration.objects.get_or_create(
            client_organization=client_org 
            )

        with ProvisioningStepManager(step, user):

            infra_provider:InfraProvider = client_org.infra_provider

            # On-prem: MinIO test-or-provision — connect to (or create) the
            # bucket and save the connection to the vault. No cloud provisioning.
            if infra_provider.provider == CloudProvider.ONPREM:
                from apps.multi_tenancy.services.onprem import configure_onprem_storage
                configure_onprem_storage(client_org, infra_provider, conn_config, user)
                logger.info(f"On-prem storage configuration completed for tenant {client_org.name}")
                return tenant_id

            if infra_provider.provider != CloudProvider.AZURE:
                raise Exception(f"Unsupported infra provider '{infra_provider.provider}' for tenant {tenant_id}. Now !!!")

            kv_service = get_vault()

            # Test keyvault service for smoke test
            kv_service.test_connection(raise_exception=True)

            with tempfile.TemporaryDirectory() as temp_dir:

                config:TerraformConfig = TerraformService.get_terraform_config(client_org, infra_provider, "storage", include_tfstate=False)

                config.temp_dir = temp_dir
                config.provisioning_step = step

                manager = TerraformManager(config)
                provisioning_state = manager.provision()

                #  Error handling of already provisioned resources is done in terraform manager
                #  PLACEHOLDER

                configs: Optional[dict] = provisioning_state.get('outputs')
                tf_state: Optional[dict] = provisioning_state.get('state')
                log: str = provisioning_state.get('provisioning_log', '')

                if not configs:
                    raise Exception("Terraform provisioning failed: No outputs returned")

                if not tf_state:
                    raise Exception("Terraform provisioning failed: No state returned")

                # save the terraform state in azure key vault
                tfstate_kv_uri = None
                try:
                    
                    # Generate a unique secret name for the tenant
                    secret_name = f"tenant-tfstate-storage-{client_org.id}"

                    tfstate_kv_uri = kv_service.set_secret(secret_name, tf_state)
                
                except Exception as e:
                    error_msg = f"Failed to get Azure credentials: {str(e)}"
                    raise Exception(error_msg)
                
                # By priority we are saving the tf state kv uri in storage resource
                s_config = infra_provider.get_storage()

                s_config.tf_state_kv_uri = tfstate_kv_uri
                s_config.provisioned = True
                infra_provider.set_resource("storage", asdict(s_config))
                infra_provider.save()   

                infra_provider.refresh_from_db()

                # Parse storage config from outputs    
                storage_config = TerraformService.parse_storage_dataclass(configs, infra_provider)
                if not storage_config:
                    raise Exception("Failed to parse StorageConfig from Terraform outputs")

                storage_resource = TerraformService.get_infra_resource_from_storage_output(infra_provider, storage_config)

                # save the storage config in storage resource
                infra_provider.set_resource("storage", asdict(storage_resource))
                infra_provider.save()

                # Get existing connections if any
                existing_connections = ConnectionService.get_storage_connections(conn_config)

                # data to be stored in key vault
                new_connections = TerraformService.get_kv_from_storage_output(infra_provider.provider, storage_config, existing_connections)
                
                storage_key_vault_uri = None
                try:
                    
                    # Generate a unique secret name for the tenant
                    secret_name = f"tenant-{infra_provider.provider}-storage-{client_org.id}"

                    storage_key_vault_uri = kv_service.set_secret(secret_name, new_connections)
                
                except Exception as e:
                    error_msg = f"Failed to get Azure credentials: {str(e)}"
                    raise Exception(error_msg)
                
                logger.info(f"Updating existing connection configuration for tenant {client_org.name}")
                conn_config.storage_key_vault_uri = storage_key_vault_uri
                conn_config.updated_by = user
                conn_config.save()
                logger.info(f"Connection configuration updated successfully")
                
                client_org.refresh_from_db()
     
            return tenant_id
    
    except Exception as exc:
        logger.error(f"Error creating storage account for tenant {tenant_id}: {str(exc)}", exc_info=True)
        raise
        # self.retry(exc=exc, countdown=60*5)  # Retry after 5 minutes


@shared_task(bind=True, max_retries=1)
def tenant_setup(self, tenant_id, user_id=None, *args, **kwargs):
    """
    Finalize the provisioning process.
    """

    from apps.multi_tenancy.service import setup_tenant_database
    from apps.multi_tenancy.services import TenantService
    from apps.multi_tenancy.enums import ProvisioningStepName

    STEP_NAME = ProvisioningStepName.TENANT_SETUP

    try:
        
        # Get the client organization
        client_org = ClientOrganization.objects.get(id=tenant_id)

        # Get the user who initiated the provisioning
        user = None
        if user_id:
            user = AdminUser.objects.get(id=user_id)

        # Get or create the provisioning step
        step = ProvisioningStep.objects.get(
            client_organization=client_org,
            step_name=STEP_NAME
        )

        # Skip if already completed
        if step.status == ProvisioningStepStatus.COMPLETED:
            logger.info(f"AP tenant creation already completed for tenant {tenant_id}, skipping.")
            return tenant_id

        if not ProvisioningService.can_execute(step):
            raise Exception(f"Cannot execute step '{STEP_NAME}' for tenant {tenant_id} at this time.")

        with ProvisioningStepManager(step, user):

            # Setup the tenant database (add DB config to Django at runtime)
            logger.info("Setting up tenant database connection...")
            try:
                setup_tenant_database(client_org)
            except Exception as e:
                logger.error(f"Failed to setup tenant database: {e}")
                raise

            # Create company & user in tenant db (if needed, e.g. seed data)
            logger.info("Creating company & user in tenant DB...")
            # You can use the same services, but make sure to use the correct DB alias if needed

            TenantService.initiate_tenant_setup(client_org, raise_exception=True)

            logger.info("Tenant provisioning completed successfully.")
        
        return tenant_id
    
    except Exception as exc:
        logger.error(f"Error finalizing provisioning for tenant {tenant_id}: {str(exc)}", exc_info=True)
        self.retry(exc=exc, countdown=60*5)  # Retry after 5 minutes


@shared_task(bind=True, max_retries=1)
def post_tenant_setup_jobs(self, tenant_id, user_id=None, *args, **kwargs):
    """
    Finalize the provisioning process.
    """

    from apps.multi_tenancy.service import setup_tenant_database
    from apps.multi_tenancy.services import TenantService
    from apps.multi_tenancy.enums import ProvisioningStepName

    STEP_NAME = ProvisioningStepName.POST_TENANT_SETUP_JOBS

    
    stdout_capture = StringIO()
    stderr_capture = StringIO()

    
    # Save original stdout and stderr
    original_stdout = sys.stdout
    original_stderr = sys.stderr

    try:
        
        # Get the client organization
        client_org = ClientOrganization.objects.get(id=tenant_id)

        # Get the user who initiated the provisioning
        user = None
        if user_id:
            user = AdminUser.objects.get(id=user_id)

        # Get or create the provisioning step
        step = ProvisioningStep.objects.get(
            client_organization=client_org,
            step_name=STEP_NAME
        )

        # Raise Error on step completion
        # if not ProvisioningService.can_execute(step):
        #     raise Exception(f"Cannot execute step '{STEP_NAME}' for tenant {tenant_id} at this time.")

        with ProvisioningStepManager(step, user):

            # Redirect stdout and stderr to capture output
            sys.stdout = stdout_capture
            sys.stderr = stderr_capture

            # Example: Perform post-setup jobs here
            # Run the Django management command
            call_command('post_tenant_setup_jobs', tenant=tenant_id)
            
            print("Running post-tenant setup jobs...")

            # Get captured output for logging
            stdout_output = stdout_capture.getvalue()
            stderr_output = stderr_capture.getvalue()

            # Log the captured output
            if stdout_output:
                logger.info(f"Stdout for tenant {tenant_id}:\n{stdout_output}")
            if stderr_output:
                logger.warning(f"Stderr for tenant {tenant_id}:\n{stderr_output}")
        
        # If a logo was submitted during org creation, it's still pending because the
        # signal skips brand-new orgs. Now that both STORAGE_CREATION and TENANT_SETUP
        # are guaranteed complete, queue the upload.
        client_org.refresh_from_db()
        logo_handling_data = client_org.get_custom_metadata_field('logo_handling_data')
        if logo_handling_data and logo_handling_data.get('status') == 'pending':
            from django.db import transaction
            transaction.on_commit(lambda: upload_organization_logo.delay(tenant_id))
            logger.info(f"Logo upload task queued for '{client_org.name}' ({tenant_id}) after provisioning")

        return tenant_id

    except Exception as exc:
        logger.error(f"Error finalizing provisioning for tenant {tenant_id}: {str(exc)}", exc_info=True)

        stdout_output = stdout_capture.getvalue()
        stderr_output = stderr_capture.getvalue()
        # Log the error with captured output
        logger.error(
            f"Error finalizing provisioning for tenant {tenant_id}: {str(exc)}\n"
            f"Stdout: {stdout_output}\n"
            f"Stderr: {stderr_output}"
        )
        raise
                
    finally:
        # Always restore original stdout and stderr
        sys.stdout = original_stdout
        sys.stderr = original_stderr
        stdout_capture.close()
        stderr_capture.close()


@shared_task(bind=True, max_retries=3)
def tenant_permission_sync(self, tenant_id: str, *args, **kwargs):
    """
    Create & sync permissions for the tenant.
    """
    try:
        logger.info(f"Syncing tenant permissions for tenant: {tenant_id}")
        
        from apps.users.services.permission import PermissionService
        from apps.multi_tenancy.tenant_context import tenant_context
        from apps.multi_tenancy.service import setup_tenant_database

        # Get the list of active client organization
        organization = ClientOrganization.objects.get(id=tenant_id)
        
        with tenant_context(organization.id):

            # Setup the tenant database (add DB config to Django at runtime)
            setup_tenant_database(organization)
            
            PermissionService.create_and_sync(raise_exception=True)

            logger.info(f"Tenant permissions synced successfully for tenant: {organization.name}")


    except Exception as error:
        import traceback
        tb = traceback.format_exc()
        logger.error(f"Error syncing tenant permissions for tenant {tb}: {str(error)}")
        self.retry(exc=error, countdown=60*5)  # Retry after 5 minutes


@shared_task(bind=True, max_retries=3)
def multi_tenant_permission_sync(self, *args, **kwargs):
    """
    Sync multi-tenant permissions for the tenant.
    """
    try:
        logger.info(f"Syncing multi-tenant permissions for all tenants")
        
        from apps.users.services.permission import PermissionService
        from apps.multi_tenancy.tenant_context import tenant_context
        from apps.multi_tenancy.service import setup_tenant_database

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
    
    except Exception as error:
        import traceback
        tb = traceback.format_exc()
        logger.error(f"Error syncing multi-tenant permissions for tenant {tb}: {str(error)}")
        self.retry(exc=error, countdown=60*5)  # Retry after 5 minutes


@shared_task(bind=True, max_retries=1)
def apply_storage_cors_to_all_tenants(self, origins: list, user_id=None, *args, **kwargs):
    """
    Push a CORS allowed-origins list out to every active organization's storage backend,
    logging one audit-log entry per organization.
    """
    from apps.core.storage.manager import get_storage_manager
    from apps.multi_tenancy.services.auditlog import AuditLogService

    user = AdminUser.objects.get(id=user_id) if user_id else None

    results = []
    for org in ClientOrganization.objects.filter(is_active=True):
        try:
            get_storage_manager(str(org.id)).backend.setup_cors(allowed_origins=origins)
            org_status, detail = "applied", ""
        except NotImplementedError as error:
            org_status, detail = "unsupported", str(error)
        except Exception as error:
            logger.error(f"Failed to apply CORS configuration for organization {org.name}: {str(error)}")
            org_status, detail = "failed", str(error)

        results.append({"organization": org.name, "status": org_status, "detail": detail})
        AuditLogService.log_storage_cors_applied(
            org, status=org_status, origins=origins, detail=detail, user=user, async_log=False,
        )

    return {"results": results}


@shared_task(bind=True, max_retries=1)
def sync_organization_to_tenant(self, tenant_id: str, *args, **kwargs):
    """
    Sync ClientOrganization data to tenant's Company model.
    """
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.multi_tenancy.services.auditlog import AuditLogService
    from apps.company.models import Company, CompanyProfile
    try:
        # Get organization from admin database
        client_org = ClientOrganization.objects.get(id=tenant_id)
        
        with tenant_context(tenant_id):

            setup_tenant_database(client_org)

            # Update the common fields that are present in both models
            
            company = Company.objects.filter(
                id=client_org.id,
            ).first()
            if not company:
                raise Exception(f"Organization {tenant_id} not found in tenant database")

            company.name = client_org.name
            # company.slug = client_org.slug    # slug is not updated to avoid breaking links
            company.description = client_org.description
            company.sso_enabled = client_org.sso_enabled
            company.sso_provider = client_org.sso_provider
            company.sso_connection_id = client_org.sso_connection_id
            company.sso_settings = client_org.sso_settings
            company.is_active = client_org.is_active
            company.save()

            logger.info(
                f"Updated organization {company.name} in tenant database {tenant_id}"
            )

            # Sync Organization Profile to Tenant's Company Profile

            if hasattr(company, 'profile'):
                profile:CompanyProfile = company.profile

                # Update the currency code
                profile.currency_code = client_org.get_profile_field('currency_code') 
                profile.save()
                logger.info(
                    f"Updated organization profile for {company.name} in tenant database {tenant_id}"
                )

            AuditLogService.log_client_organization_synced(client_org)

    except Exception as e:
        logger.error(f"Error syncing organization {tenant_id}: {str(e)}", exc_info=True)
        raise


@shared_task(bind=True, max_retries=1)
def sync_admin_to_tenant(self, tenant_id: str, *args, **kwargs):
    """
    Sync AdminUser data to tenant's User model.
    """
    
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.multi_tenancy.services.auditlog import AuditLogService
    from apps.users.models import User
    
    try:
        client_org = ClientOrganization.objects.get(id=tenant_id)

        # Get admin from admin database
        admin = client_org.admin_user.user
        if not admin:
            raise Exception(f"No admin user found for tenant {tenant_id}")

        with tenant_context(tenant_id):

            setup_tenant_database(client_org)

            user = User.objects.get(id=admin.id)

            #  Update the common fields that are present in both models

            user.first_name = admin.first_name
            user.last_name = admin.last_name
            user.phone_number = admin.phone_number
            user.is_active = admin.is_active
            user.password = admin.password  # Ensure password is synced
            user.save()

            AuditLogService.log_client_admin_user_synced(client_org, str(admin.id))

            logger.info(f"Updated user {user.email} in tenant database {tenant_id}")

    except User.DoesNotExist as e:
        logger.error(f"Admin user {user_id} not found: {str(e)}", exc_info=True)
        raise
    except Exception as e:
        logger.error(f"Error syncing admin user {user_id}: {str(e)}", exc_info=True)
        raise


@shared_task(bind=True, max_retries=2)
def upload_organization_logo(self, tenant_id: str):
    """
    Upload the pending org logo (stored as base64 in custom_metadata) to cloud storage.
    Saves the document_id in ClientOrganization.profile['logo'] and CompanyProfile.logo (tenant DB).
    Triggered via post_save signal on ClientOrganization (updates only, not fresh creates).
    """
    import base64
    from django.core.files.uploadedfile import SimpleUploadedFile
    from apps.core.storage.manager import get_storage_manager
    from apps.documents.service import DocumentService
    from apps.multi_tenancy.service import setup_tenant_database

    logger.info(f"Uploading organization logo for tenant {tenant_id}")

    try:
        organization = ClientOrganization.objects.get(id=tenant_id)
    except ClientOrganization.DoesNotExist:
        logger.error(f"ClientOrganization {tenant_id} not found for logo upload")
        return

    logo_handling_data = organization.get_custom_metadata_field('logo_handling_data')
    if not logo_handling_data or logo_handling_data.get('status') != 'pending':
        logger.info(f"No pending logo upload for organization {tenant_id}")
        return

    logo_document = None

    # --- Block 1: Upload to storage + record document_id in ClientOrganization.profile ---
    try:
        file_data = base64.b64decode(logo_handling_data['data'])
        logo_file = SimpleUploadedFile(
            name=logo_handling_data['filename'],
            content=file_data,
            content_type=logo_handling_data['content_type'],
        )

        manager = get_storage_manager(str(organization.id))

        with tenant_context(organization.id):
            setup_tenant_database(organization)

            from apps.company.models import Company
            company = Company.objects.filter(id=organization.id).first()

            # The logo Document MUST be bound to Company. Its uploader is None
            # (admin-portal upload), so if it is left unbound the orphaned-document
            # cleanup (handle_case_unknown_uploader / handle_case_missing_binding)
            # will sweep it and delete the blob after a few days. If the tenant
            # Company row is not ready yet, raise so the outer handler retries
            # instead of uploading an unbound doc that cleanup will delete.
            if company is None:
                raise ValueError(
                    f"Company row not found for organization {tenant_id}; "
                    f"deferring logo upload to avoid an unbound document."
                )

            # Attribute the logo to the tenant admin instead of leaving the
            # uploader null. created_by/updated_by are the tenant User mirror of
            # the org admin (same tenant DB as Document.uploaded_by) and are set
            # during TENANT_SETUP, which gates this task — so they are populated.
            # A non-null uploader is what keeps handle_case_unknown_uploader from
            # ever sweeping the logo.
            uploaded_by = company.created_by or company.updated_by

            logo_document = DocumentService.upload_document(
                manager,
                logo_file,
                uploaded_by,  # Tenant admin (org creator); None only if admin was deleted
                raise_exception=True,
                related_object=company,
            )
            logo_document.company_id = organization.id
            logo_document.save(update_fields=['company'])

        # Mark the logo as uploaded and store doc id in profile / custom_metadata.
        # Use a direct DB update to avoid re-triggering post_save signal.
        logo_handling_data['status'] = 'uploaded'
        logo_handling_data['document_id'] = str(logo_document.id)
        organization.set_profile_field('logo', str(logo_document.id))
        organization.set_custom_metadata_field('logo_handling_data', logo_handling_data)
        ClientOrganization.objects.filter(pk=organization.pk).update(
            profile=organization.profile,
            custom_metadata=organization.custom_metadata,
        )

        logger.info(f"Logo uploaded for organization {tenant_id}: document_id={logo_document.id}")

    except Exception as e:
        logger.error(f"Failed to upload logo for organization {tenant_id}: {str(e)}", exc_info=True)
        raise self.retry(exc=e, countdown=60 * 5)

    # --- Block 2: Persist logo FK in tenant CompanyProfile (non-fatal) ---
    try:
        with tenant_context(organization.id):
            setup_tenant_database(organization)

            from apps.company.models import Company, CompanyProfile
            company = Company.objects.filter(id=organization.id).first()
            if company:
                profile, _ = CompanyProfile.objects.get_or_create(company=company)
                profile.logo_id = logo_document.id
                profile.save(update_fields=['logo'])
                logger.info(
                    f"Logo document {logo_document.id} saved to CompanyProfile "
                    f"for organization {tenant_id}"
                )

    except Exception as e:
        logger.error(
            f"Failed to save logo to CompanyProfile for organization {tenant_id}: {str(e)}",
            exc_info=True,
        )
        # Do NOT re-raise — the logo is already uploaded and stored in profile.
        # CompanyProfile update failure is secondary and should not block execution.


@shared_task
def process_webhook_async(method: str, data: dict, args: list, kwargs: dict):
    """
    Celery task to process webhooks asynchronously
    
    Args:
        method: Webhook method identifier
        data: Webhook data payload
        args: Positional arguments
        kwargs: Keyword arguments
    """

    from apps.multi_tenancy.services.webhook import WebhookRegistry

    handler_config = WebhookRegistry.get_handler(method)
    
    if not handler_config:
        logger.error(f"No handler found for method: {method}")
        return {'error': f'No handler found for method: {method}'}
    
    handler = handler_config['handler']
    
    try:
        result = handler(data=data, args=args, kwargs=kwargs)
        logger.info(f"Async webhook {method} processed successfully")
        return result
    except Exception as e:
        logger.error(f"Error processing async webhook {method}: {str(e)}")
        raise


@shared_task(bind=True, max_retries=1)
def create_audit_log_async(self, audit_data={}):
    """
    Create audit log asynchronously - completely independent of any transaction.
    """
    try:

        AuditLog.objects.create(**audit_data)
        
    except Exception as exc:
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)

