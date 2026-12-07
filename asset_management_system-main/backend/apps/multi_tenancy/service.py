import logging
import os
import json
import traceback
from datetime import datetime
from django.utils import timezone
from django.conf import settings
from django.db import transaction, connections

from apps.multi_tenancy.connection_cache import connection_string_cache

from apps.multi_tenancy.enums import (
    PROVISIONING_STEPS,
    AzureInfraStorageConstants,
    ProvisioningStepStatus,
    ProvisioningStatus,
    CloudProvider,
    ProvisioningStepName,
    UserCreationMode,
    MCP_ENABLED_FLAG,
)

from apps.multi_tenancy.helper import get_tenant_db_alias

from apps.multi_tenancy.models import (
    ClientOrganization,
    ConnectionConfiguration,
    ProvisioningStep,
    ClientAdminUser,
    AuditLog,
    AdminUser
)

logger = logging.getLogger(__name__)

class ProvisioningError(Exception):
    """Custom exception for provisioning errors."""
    pass

class ClientOrganizationService:
    """
    Service for managing client organizations.
    """
    
    @staticmethod
    def create_client_organization(data:dict, created_by=None):
        """
        Create a new client organization.
        
        Args:
            data (dict): The data for the new client organization.
            created_by (User): The user creating the organization.
            
        Returns:
            ClientOrganization: The created client organization.
        """
        with transaction.atomic():
            # Create the client organization

            name = data.pop('name')
            organization_id = data.pop('organization_id')
            slug = data.pop('slug')

            client_org, _created = ClientOrganization.objects.get_or_create(
                name=name,
                organization_id=organization_id,
                slug=slug,
                defaults= {k:v for k,v in data.items()},
            )

            client_org.created_by = created_by
            client_org.save()
            
            logger.info(f"Created client organization: {client_org.name} (ID: {client_org.id})")

            if not _created:
                logger.warning(f"Client organization already exists: {client_org.name} (ID: {client_org.id})")
                return client_org            
            
            # Log the action
            AuditLog.objects.create(
                client_organization=client_org,
                action="Client organization created",
                action_type="create",
                resource_type="ClientOrganization",
                resource_id=str(client_org.id),
                user=created_by,
                user_email=created_by.email if created_by else None,
            )

            # create a admin mapping to organization
            admin_mapping, _created = ClientAdminUser.objects.get_or_create(
                client_organization=client_org,
                user=created_by,
                defaults={
                    "created_at": timezone.now(),
                    "updated_at": timezone.now(),
                    "created_by": created_by,
                    "updated_by": created_by
                }
            )

            AuditLog.objects.create(
                client_organization=client_org,
                action="Client organization admin mapping created",
                action_type="create",
                resource_type="ClientAdminUser",
                resource_id=str(admin_mapping.id),
                user=created_by,
                user_email=created_by.email if created_by else None,
            )
            
            return client_org
    
    @staticmethod
    def update_client_organization(client_org, data, updated_by=None):
        """
        Update an existing client organization.
        
        Args:
            client_org (ClientOrganization): The client organization to update.
            data (dict): The updated data.
            updated_by (User): The user updating the organization.
            
        Returns:
            ClientOrganization: The updated client organization.
        """
        with transaction.atomic():
            # Update fields
            for field, value in data.items():
                if hasattr(client_org, field) and field not in ['id', 'created_at', 'updated_at', 'created_by', 'updated_by']:
                    setattr(client_org, field, value)
            
            client_org.updated_by = updated_by
            client_org.save()
            
            logger.info(f"Updated client organization: {client_org.name} (ID: {client_org.id})")
            
            # Log the action
            AuditLog.objects.create(
                client_organization=client_org,
                action="Client organization updated",
                action_type="update",
                resource_type="ClientOrganization",
                resource_id=str(client_org.id),
                user=updated_by,
                user_email=updated_by.email if updated_by else None,
                details=data,
            )
            
            return client_org
    
    @staticmethod
    def archive_client_organization(client_org, archived_by=None):
        """
        Archive a client organization.
        
        Args:
            client_org (ClientOrganization): The client organization to archive.
            archived_by (User): The user archiving the organization.
            
        Returns:
            ClientOrganization: The archived client organization.
        """
        with transaction.atomic():
            client_org.is_active = False
            client_org.provisioning_status = 'archived'
            client_org.updated_by = archived_by
            client_org.save()
            
            logger.info(f"Archived client organization: {client_org.name} (ID: {client_org.id})")
            
            # Log the action
            AuditLog.objects.create(
                client_organization=client_org,
                action="Client organization archived",
                action_type="archive",
                resource_type="ClientOrganization",
                resource_id=str(client_org.id),
                user=archived_by,
                user_email=archived_by.email if archived_by else None,
            )
            
            return client_org

    @staticmethod
    def disable_client_organization(client_org):
        """
        Disable a client organization.
        
        Args:
            client_org (ClientOrganization): The client organization to disable.
            
        Returns:
            ClientOrganization: The disabled client organization.
        """
        with transaction.atomic():
            client_org.is_active = False
            client_org.save()
            
            logger.info(f"Disabled client organization: {client_org.name} (ID: {client_org.id})")
            
            # Log the action
            # AuditLog.objects.create(
            #     client_organization=client_org,
            #     action="Client organization disabled",
            #     action_type="disable",
            #     resource_type="ClientOrganization",
            #     resource_id=str(client_org.id),
            # )
            
            return client_org
        
    @staticmethod
    def enable_client_organization(client_org):
        """
        Enable a client organization.
        
        Args:
            client_org (ClientOrganization): The client organization to enable.
            
        Returns:
            ClientOrganization: The enabled client organization.
        """
        if client_org.provisioning_status != ProvisioningStatus.COMPLETED:
            raise ProvisioningError(
                f"Organization cannot be enabled until provisioning is completed "
                f"(current status: {client_org.get_provisioning_status_display()})."
            )

        with transaction.atomic():
            client_org.is_active = True
            client_org.save()

            logger.info(f"Enabled client organization: {client_org.name} (ID: {client_org.id})")
            
            # Log the action
            # AuditLog.objects.create(
            #     client_organization=client_org,
            #     action="Client organization enabled",
            #     action_type="enable",
            #     resource_type="ClientOrganization",
            #     resource_id=str(client_org.id),
            # )
            
            return client_org

    @staticmethod
    def check_provisioning_state(client_org):
        """
        Check if provisioning is currently running for this tenant.
        
        Args:
            client_org: The client organization to check.
            
        Returns:
            tuple: (is_running, message)
        """
            
        if client_org.provisioning_status == ProvisioningStatus.IN_PROGRESS:
            return True, "Provisioning is currently in progress. Cannot run manual provisioning."
            
        return False, "Ready for provisioning"
    
    @staticmethod
    def get_supported_currencies():
        """
        Get the list of supported currencies.
        
        Returns:
            list: List of supported currency codes.
        
        Example:
            [
                {
                    "code": "USD",
                    "name": "US Dollar",
                    "symbol": "$"
                }
            ]
            
        """
        
        # List only the app supported currencies from settings

        from apps.core.utils.currency import get_all_currencies

        return get_all_currencies(locale_identifier='en_US')
    
    @staticmethod
    def set_default_currency_ifnot(client_org: ClientOrganization, currency_code: str = 'USD'):
        """
        Set the default currency for a client organization if not already set.
        
        Args:
            client_org (ClientOrganization): The client organization.
            currency_code (str): The currency code to set as default.
        Returns:
            ClientOrganization: The updated client organization.
        
        """

        supported_currencies = ClientOrganizationService.get_supported_currencies()
        currency_codes = [c['code'] for c in supported_currencies]
        
        if currency_code not in currency_codes:
            raise ValueError(f"Currency code {currency_code} is not supported.")
        
        previous_state = client_org.get_profile_field('currency_code')
        if not previous_state:
            client_org.set_profile_field('currency_code', currency_code)
            client_org.save()

            logger.info(f"Set default currency to {currency_code} for client organization: {client_org.name} (ID: {client_org.id})")
        else:
            logger.info(f"Currency already set to {previous_state} for client organization: {client_org.name} (ID: {client_org.id})")
        
        return client_org



class ProvisioningStepManager:
    """Context manager for handling provisioning step status updates"""

    def __init__(self, step: ProvisioningStep, executed_by=None):
        """
        Initialize the context manager.
        
        Args:
            step (ProvisioningStep): The provisioning step to manage.
            executed_by (User): The user executing the step.
        """
        self.step = step
        self.executed_by = executed_by
    
    def __enter__(self):
        """Mark step as in-progress when entering context"""
        self.step.status = ProvisioningStepStatus.IN_PROGRESS
        self.step.started_at = timezone.now()
        if self.executed_by:
            self.step.executed_by = self.executed_by
        self.step.save()
        return self.step
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Mark step as completed or failed when exiting context.
        
        Args:
            exc_type: Exception type (None if no exception)
            exc_val: Exception value (None if no exception)
            exc_tb: Exception traceback (None if no exception)
        
        Returns:
            False: Always returns False to re-raise any exception
        """
        if exc_type is None:
            # Success - no exception occurred
            self.step.status = ProvisioningStepStatus.COMPLETED
            self.step.completed_at = timezone.now()
            self.step.error_message = None
        else:
            # Failure - exception occurred
            self.step.status = ProvisioningStepStatus.FAILED
            self.step.completed_at = timezone.now()
            # Capture both the exception message and full traceback
            self.step.error_message = f"{exc_type.__name__}: {str(exc_val)}\n\n{traceback.format_exc()}"
        
        self.step.save()
        
        # Return False to re-raise the exception
        # If we returned True, it would suppress the exception
        return False


class ProvisioningService:
    """
    Service for managing provisioning of client organizations.
    """
    
    @staticmethod
    def start_provisioning(client_org, started_by=None):
        """
        Start the provisioning process for a client organization.
        
        Args:
            client_org (ClientOrganization): The client organization to provision.
            started_by (User): The user starting the provisioning.
            
        Returns:
            ClientOrganization: The client organization with updated provisioning status.
        """
        with transaction.atomic():
            # Update the client organization status
            client_org.provisioning_status = ProvisioningStatus.IN_PROGRESS
            client_org.provisioning_started_at = timezone.now()
            client_org.updated_by = started_by
            client_org.save()
            
            logger.info(f"Started provisioning for client organization: {client_org.name} (ID: {client_org.id})")
            
            # Log the action
            AuditLog.objects.create(
                client_organization=client_org,
                action="Provisioning started",
                action_type="provisioning_start",
                resource_type="ClientOrganization",
                resource_id=str(client_org.id),
                user=started_by,
                user_email=started_by.email if started_by else None,
            )
            
            return client_org
    
    @staticmethod
    def update_step_status(step, status, executed_by=None, error_message=None):
        """
        Update the status of a provisioning step.
        
        Args:
            step (ProvisioningStep): The provisioning step to update.
            status (str): The new status.
            executed_by (User): The user executing the step.
            error_message (str): Error message if the step failed.
            
        Returns:
            ProvisioningStep: The updated provisioning step.
        """
        with transaction.atomic():
            # Update the step status
            step.status = status
            step.executed_by = executed_by
            
            # Set timestamps based on status
            if status == ProvisioningStepStatus.IN_PROGRESS and not step.started_at:
                step.started_at = timezone.now()
            elif status == ProvisioningStepStatus.COMPLETED and not step.completed_at:
                step.completed_at = timezone.now()
            
            # Set error message if provided
            if error_message:
                step.error_message = error_message
            
            # If retrying a failed step, increment retry count
            if status == ProvisioningStepStatus.IN_PROGRESS and step.error_message:
                step.retry_count += 1
                step.error_message = ''
            
            step.save()
            
            logger.info(f"Updated provisioning step '{step.step_name}' status to '{status}' for client organization: {step.client_organization.name}")
            
            return step

    @staticmethod
    def create_provisioning_steps(client_org: ClientOrganization):
        """
        Create provisioning steps for a client organization.
        Args:
            client_org (ClientOrganization): The client organization.
        Returns:
            None
        """   

        with transaction.atomic():

            for step in PROVISIONING_STEPS:
                step, _created = ProvisioningStep.objects.get_or_create(
                    client_organization=client_org,
                    step_name=step['name'],
                    step_description=step['description'],
                    defaults={
                        'created_at': timezone.now(),
                        'updated_at': timezone.now(),
                        }
                    )
                logger.info(f"Provisioning step '{step.step_name}' created successfully")

    @staticmethod
    def check_dependencies_solved(step: ProvisioningStep) -> tuple[bool, list[str]]:
        """
        Check if all dependencies for a given step are solved.
       
        Args:
            step (ProvisioningStep): The step to check dependencies for
           
        Returns:
            Tuple[bool, list[str]]: (is_solved, list of unsolved dependency step names)
            
        Raises:
            ProvisioningStep.DoesNotExist: If any dependency is missing from the database
        """
        try:
            # Use the model's dependencies property which already validates existence
            dependency_instances = step.dependencies
        except ProvisioningStep.DoesNotExist:
            # Re-raise with context
            raise
        
        if not dependency_instances:
            return True, []
       
        # Check if all dependencies are completed or skipped
        unsolved_deps = []
        for dep in dependency_instances:
            if dep.status not in [ProvisioningStepStatus.COMPLETED, ProvisioningStepStatus.SKIPPED]:
                unsolved_deps.append(dep.step_name)
       
        return len(unsolved_deps) == 0, unsolved_deps
    
    @staticmethod
    def get_ready_steps(client_organization_id: str) -> list[ProvisioningStep]:
        """
        Get all steps that are ready to be executed (all dependencies solved).
       
        Args:
            client_organization_id (str): The client organization ID
           
        Returns:
            list[ProvisioningStep]: List of steps ready for execution
        """
        pending_steps = ProvisioningStep.objects.filter(
            client_organization_id=client_organization_id,
            status=ProvisioningStepStatus.PENDING
        ).order_by('step_name')
       
        ready_steps = []
        for step in pending_steps:
            try:
                is_solved, _ = ProvisioningService.check_dependencies_solved(step)
                if is_solved:
                    ready_steps.append(step)
            except ProvisioningStep.DoesNotExist:
                # Skip steps with missing dependencies (data integrity issue)
                continue
       
        return ready_steps
    
    @staticmethod
    def get_blocking_steps(step: ProvisioningStep) -> list[str]:
        """
        Get list of step names that are blocking this step from starting.
       
        Args:
            step (ProvisioningStep): The step to check
           
        Returns:
            list[str]: List of blocking step names (dependencies that are not completed/skipped)
            
        Raises:
            ProvisioningStep.DoesNotExist: If any dependency is missing from the database
        """
        _, unsolved_deps = ProvisioningService.check_dependencies_solved(step)
        return unsolved_deps
    
    @staticmethod
    def can_execute(step: ProvisioningStep) -> bool:
        """
        Quick check if a step can be executed right now.
        
        Args:
            step (ProvisioningStep): The step to check
            
        Returns:
            bool: True if step is PENDING and all dependencies are solved
        """
        if step.status != ProvisioningStepStatus.PENDING:
            return False
        
        try:
            is_solved, _ = ProvisioningService.check_dependencies_solved(step)
            return is_solved
        except ProvisioningStep.DoesNotExist:
            return False

    @staticmethod
    def get_failed_steps(client_organization_id: str) -> list[ProvisioningStep]:
        """
        Get all failed steps for an organization.
        
        Args:
            client_organization_id: The organization ID
            
        Returns:
            list[ProvisioningStep]: List of failed steps
        """
        return list(
            ProvisioningStep.objects.filter(
                client_organization_id=client_organization_id,
                status=ProvisioningStepStatus.FAILED
            ).order_by('step_name')
        )

    @staticmethod
    def retry_all_failed(client_organization_id: str, executed_by=None) -> dict:
        """
        Retry all failed steps for an organization.
        
        Args:
            client_organization_id: The organization ID
            executed_by: AdminUser who initiated the retry
            
        Returns:
            dict: {'count': int, 'steps': list[ProvisioningStep]}
        """
        failed_steps = ProvisioningService.get_failed_steps(client_organization_id)
        
        reset_steps = []
        for step in failed_steps:
            try:
                step.retry(executed_by=executed_by)
                reset_steps.append(step)
            except ValueError:
                # Skip if somehow not in FAILED state
                continue
        
        return {
            'count': len(reset_steps),
            'steps': reset_steps
        }

    @staticmethod
    def retry_steps(client_organization_id: str, step_names: list[str], executed_by=None):
        """
        Retry specific failed steps for an organization.
        
        Args:
            client_organization_id: The organization ID
            step_names: List of step names to retry
            executed_by: AdminUser who initiated the retry
        Returns:
            dict: {'count': int, 'steps': list[ProvisioningStep]}
        """

        for step_name in step_names:
            try:
                step = ProvisioningStep.objects.get(
                    client_organization_id=client_organization_id,
                    step_name=step_name,
                    status=ProvisioningStepStatus.FAILED
                )
                
                step.retry(executed_by=executed_by)
            except (ProvisioningStep.DoesNotExist, ValueError):
                # Skip if step not found or not in FAILED state
                continue

    @staticmethod
    def get_step_to_execute(client_organization_id):
        """
        PURPOSE: Auto-detect which step should run next (smart resume logic).
        
        WHAT IT DOES:
        - Goes through ALL provisioning steps in order (AP_TENANT → DB → SCHEMA → etc.)
        - Skips COMPLETED and SKIPPED steps
        - Returns the FIRST step that is either PENDING or FAILED AND has all dependencies met
        - This ensures we always start from the earliest incomplete step
        
        WHEN TO USE: Called when user triggers manual provision WITHOUT specifying a step
        
        Example Flow:
            Step 1: COMPLETED ✓
            Step 2: COMPLETED ✓
            Step 3: FAILED ✗     ← This will be returned
            Step 4: PENDING
            Step 5: PENDING
        
        Returns: ProvisioningStep object or None
        """
        from apps.multi_tenancy.models import ProvisioningStep
        from apps.multi_tenancy.enums import ProvisioningStepStatus, PROVISIONING_STEPS
        
        # Get all steps for this tenant in the order defined in PROVISIONING_STEPS
        step_names = [step['name'] for step in PROVISIONING_STEPS]
        
        for step_name in step_names:
            try:
                step = ProvisioningStep.objects.get(
                    client_organization_id=client_organization_id,
                    step_name=step_name
                )
                
                # Skip if already completed
                if step.status in [ProvisioningStepStatus.COMPLETED]:   # or ProvisioningStepStatus.SKIPPED also considered to re-run
                    continue
                
                # If failed or pending, check if dependencies are met
                if step.status in [ProvisioningStepStatus.PENDING, ProvisioningStepStatus.FAILED]:
                    # Check if dependencies are satisfied
                    is_ready, unsolved_deps = ProvisioningService.check_dependencies_solved(step)
                    
                    if is_ready:
                        return step  # Found it! This is the next step to run
                    else:
                        # Dependencies not met - keep looking for earlier steps
                        logger.warning(
                            f"Step {step_name} cannot be executed. "
                            f"Unsolved dependencies: {', '.join(unsolved_deps)}"
                        )
                        continue
                
                # If in progress, cannot execute anything (another process is running)
                if step.status == ProvisioningStepStatus.IN_PROGRESS:
                    logger.warning(f"Step {step_name} is currently in progress")
                    return None
                    
            except ProvisioningStep.DoesNotExist:
                logger.error(f"Provisioning step {step_name} not found for tenant {client_organization_id}")
                continue
        
        # All steps are completed or skipped
        return None

    @staticmethod
    def adjust_storage_provisioning_variables(client_org: ClientOrganization):
        """
        Adjust storage provisioning variables for a client organization if not available.
        
        Args:
            client_org (ClientOrganization): The client organization.
        Returns:
            None
        """
        from apps.multi_tenancy.enums import CloudProvider
        from apps.multi_tenancy.models import InfraProvider

        logger.info(f"Adjusting storage provisioning variables for client organization: {client_org.name} (ID: {client_org.id})")
        
        infra_provider:InfraProvider = client_org.infra_provider

        if infra_provider.provider == CloudProvider.AZURE:
            logger.info(f"Checking storage provisioning variables for client organization: {client_org.name} (ID: {client_org.id})")
            storage_config = infra_provider.get_resource('storage')
            
            if not storage_config:
                default_storage_config = {}

                # Set default storage config if missing
                default_storage_config.update({
                    "account_tier": AzureInfraStorageConstants.account_tier[0],
                    "account_replication_type": AzureInfraStorageConstants.account_replication_type[0],
                    "blob_soft_delete_retention_days": AzureInfraStorageConstants.blob_soft_delete_retention_days,
                    "container_soft_delete_retention_days": AzureInfraStorageConstants.container_soft_delete_retention_days,
                    "enable_public_access": AzureInfraStorageConstants.enable_public_access,
                })
                
                infra_provider.set_resource('storage', default_storage_config)
                infra_provider.save()
            
                logger.info(f"Adjusted storage provisioning variables for client organization: {client_org.name} (ID: {client_org.id})")

        # Add more providers as needed
        # Placeholder for AWS, GCP, etc.

    @staticmethod
    def reset_storage_provisioning_step(client_org: ClientOrganization):
        """
        Reset the storage provisioning step from SKIPPED to PENDING.
        
        Args:
            client_org (ClientOrganization): The client organization.
        Returns:
            None
        """

        try:
            step = ProvisioningStep.objects.get(
                client_organization=client_org,
                step_name= ProvisioningStepName.STORAGE_CREATION
            )
            
            if step.status == ProvisioningStepStatus.SKIPPED:
                step.status = ProvisioningStepStatus.PENDING
                step.started_at = None
                step.completed_at = None
                step.save()
                
                logger.info(f"Reset storage provisioning step to PENDING for client organization: {client_org.name} (ID: {client_org.id})")
            else:
                logger.info(f"Storage provisioning step is not SKIPPED; no reset needed for client organization: {client_org.name} (ID: {client_org.id})")
        
        except ProvisioningStep.DoesNotExist:
            logger.warning(f"Storage provisioning step does not exist for client organization: {client_org.name} (ID: {client_org.id})")

    @staticmethod
    def reset_steps_for_reprovision(client_org: ClientOrganization, step_names: list) -> list:
        """Reset the given provisioning steps to PENDING so they re-run on the next
        provisioning pass — used after an on-prem infra edit.

        Unlike ProvisioningStep.retry() (FAILED-only) and
        reset_storage_provisioning_step() (SKIPPED-only), this flips
        COMPLETED / FAILED / SKIPPED → PENDING and clears the error/timing fields.

        BY DESIGN, only the named steps are reset — never their downstream
        dependents. Any cross-step compatibility (e.g. repointing to a fresh DB
        that also needs schema-setup/migration to re-run) is the devops admin's
        manual responsibility.

        Returns the list of step names that were actually reset.
        """
        resettable = {
            ProvisioningStepStatus.COMPLETED,
            ProvisioningStepStatus.FAILED,
            ProvisioningStepStatus.SKIPPED,
        }
        reset = []
        for step_name in step_names:
            try:
                step = ProvisioningStep.objects.get(
                    client_organization=client_org,
                    step_name=step_name,
                )
            except ProvisioningStep.DoesNotExist:
                logger.warning(
                    f"Cannot reset step '{step_name}': not found for organization "
                    f"{client_org.name} (ID: {client_org.id})"
                )
                continue

            if step.status in resettable:
                step.status = ProvisioningStepStatus.PENDING
                step.started_at = None
                step.completed_at = None
                step.error_message = None
                step.save()
                reset.append(step_name)
                logger.info(
                    f"Reset provisioning step '{step_name}' to PENDING for "
                    f"organization {client_org.name} (ID: {client_org.id})"
                )
        return reset


class ConnectionService:
    """
    Service for managing database connections.
    Implements hybrid connection string management with caching.
    """
    
    @staticmethod
    def create_connection_configuration(client_org, database_key_vault_uri, storage_key_vault_uri=None, created_by=None):
        """
        Create a connection configuration for a client organization.
        
        Args:
            client_org (ClientOrganization): The client organization.
            database_key_vault_uri (str): The URI to the database connection string in Key Vault.
            storage_key_vault_uri (str): The URI to the storage connection string in Key Vault.
            created_by (User): The user creating the connection configuration.
            
        Returns:
            ConnectionConfiguration: The created connection configuration.
        """
        with transaction.atomic():
            # Create the connection configuration
            connection_config = ConnectionConfiguration.objects.create(
                client_organization=client_org,
                database_key_vault_uri=database_key_vault_uri,
                storage_key_vault_uri=storage_key_vault_uri,
                created_by=created_by,
            )
            
            logger.info(f"Created connection configuration for client organization: {client_org.name} (ID: {client_org.id})")
            
            # Log the action
            AuditLog.objects.create(
                client_organization=client_org,
                action="Connection configuration created",
                action_type="connection_configuration_create",
                resource_type="ConnectionConfiguration",
                resource_id=str(connection_config.id),
                user=created_by,
                user_email=created_by.email if created_by else None,
            )
            
            return connection_config
    
    @staticmethod
    def get_connection_string_from_key_vault(key_vault_uri)->str:
        """
        Get a connection string from Azure Key Vault.
        
        Args:
            key_vault_uri (str): The URI to the connection string in Key Vault.
            
        Returns:
            str: The connection string.
            
        Raises:
            Exception: If the connection string cannot be retrieved.
        """

        from apps.core.infrastructure.utils import get_vault

        # Provider-agnostic read: the vault manager resolves the secret name from
        # the URI and returns the latest value (Azure Key Vault on cloud,
        # HashiCorp Vault on-prem). Matches the legacy Azure decode_uri behavior.
        return get_vault().get_secret_by_uri(key_vault_uri)
    
    @staticmethod
    def get_connection_string_kvuri(key_vault_uri:str)->str:
        """
        Get a connection string from Azure Key Vault using the cache.
        
        Args:
            key_vault_uri (str): The URI to the connection string in Key Vault.
        Returns:
            str: The connection string.
        """
        return connection_string_cache.get_or_fetch(
            key_vault_uri,
            ConnectionService.get_connection_string_from_key_vault
        )
    
    @staticmethod
    def get_database_connection_string(connection_config):
        """
        Get the database connection string for a client organization using the cache.
        
        Args:
            connection_config (ConnectionConfiguration): The connection configuration.
            
        Returns:
            str: The database connection string.
            
        Raises:
            Exception: If the connection string cannot be retrieved.
        """
        
        # Get the database connection string from the cache or Key Vault
        return connection_string_cache.get_or_fetch(
            connection_config.database_key_vault_uri,
            ConnectionService.get_connection_string_from_key_vault
        )
    
    @staticmethod
    def get_database_connection_string_kvuri(kv_uri:str):
        """
        Get the database connection string for a client organization using the cache.
        
        Args:
            kv_uri  (str): The URI to the database connection string in Azure Key Vault.
            
        Returns:
            str: The database connection string.
            
        Raises:
            Exception: If the connection string cannot be retrieved.
        """
        
        # Get the database connection string from the cache or Key Vault
        return connection_string_cache.get_or_fetch(
            kv_uri,
            ConnectionService.get_connection_string_from_key_vault
        )
    
    @staticmethod
    def get_storage_connection_string(connection_config: ConnectionConfiguration):
        """
        Get the storage connection string for a client organization using the cache.
        
        Args:
            connection_config (ConnectionConfiguration): The connection configuration.
            
        Returns:
            str: The storage connection string.
            
        Raises:
            Exception: If the connection string cannot be retrieved.
        """
        if not connection_config.storage_key_vault_uri:
            return None
        
        # Get the storage connection string from the cache or Key Vault
        return connection_string_cache.get_or_fetch(
            connection_config.storage_key_vault_uri,
            ConnectionService.get_connection_string_from_key_vault
        )
    
    @staticmethod
    def invalidate_connection_string_cache(connection_config):
        """
        Invalidate the cached connection strings for a client organization.
        
        Args:
            connection_config (ConnectionConfiguration): The connection configuration.
        """
        
        # Invalidate the database connection string
        connection_string_cache.invalidate(connection_config.database_key_vault_uri)
        
        # Invalidate the storage connection string if it exists
        if connection_config.storage_key_vault_uri:
            connection_string_cache.invalidate(connection_config.storage_key_vault_uri)
        
        logger.info(f"Invalidated connection string cache for client organization: {connection_config.client_organization.name}")
    
    @staticmethod
    def get_connection_cache_metrics():
        """
        Get metrics for the connection string cache.
        
        Returns:
            dict: Cache metrics.
        """
        return connection_string_cache.get_metrics()
    
    @staticmethod
    def get_storage_connections(connection_config: ConnectionConfiguration)-> dict:
        """
        Get both database and storage connection strings for a client organization.
        
        Args:
            connection_config (ConnectionConfiguration): The connection configuration.
        Returns:
            dict: Dictionary of connection strings with types.
        """

        existing_connections = {}

        # if no storage KV URI, return empty list
        if not connection_config.storage_key_vault_uri:
            logger.info("No storage Key Vault URI found; returning empty storage connections dictionary.")
            return existing_connections

        # Get the storage connection string [get/fetch]
        kv_string = ConnectionService.get_storage_connection_string(connection_config)

        if not kv_string:
            logger.info("No storage connection string found; returning empty storage connections list.")
            return existing_connections

        import json
        try:
            tmp = json.loads(kv_string)
            if not isinstance(tmp, dict):
                raise ValueError("Storage connection string JSON must be a dictionary of connection objects")

            existing_connections = tmp
        
        except Exception as e:
            logger.error(f"Failed to parse existing connections JSON: {str(e)}", exc_info=True)
            logger.info("Returning empty storage connections dictionary due to parsing error.")
        return existing_connections

    get_storage_connection_string_kvuri = get_connection_string_kvuri
        

class SuperAdminService:
    """
    Services for managing super admin users.
    """

    pass


# Storage fields locked when the bucket was auto-provisioned on the system MinIO
# (no user-supplied credentials) — those resources are system-managed and must
# not be repointed via a tenant edit. Bring-your-own-credentials buckets are not
# affected. Adjust this set to change the restriction.
STORAGE_AUTOPROV_LOCKED_FIELDS = {"endpoint", "bucket_name", "access_key", "secret_key"}


def apply_infra_editability(schema: dict, context: dict) -> dict:
    """Stamp a computed ``editable`` bool on every field of a form-builder schema.

    Pure function: all editability decision logic lives here. Callers only pass
    the schema and a plain ``context`` of datapoints — no DB/model access here.

    Returns a DEEP COPY — the schema builders hand back references to class-level
    dicts (e.g. AZURE_DATABASE_RESOURCE), so we must not mutate them in place.

    context = {
        "org_enabled": bool,                       # org.is_active — enabled orgs are read-only
        "resources": {
            "<resource>": {"provisioned": bool, "auto_provisioned": bool},
            ...
        },
    }

    Rules (in order):
      * org enabled              → every field locked (cannot edit infra while enabled)
      * resource not provisioned → every field editable (pre-provision)
      * resource provisioned     → field's declarative ``editable_after_provision``
      * storage auto-provisioned → additionally lock STORAGE_AUTOPROV_LOCKED_FIELDS
    """
    import copy

    schema = copy.deepcopy(schema)
    org_enabled = bool(context.get("org_enabled"))
    res_ctx = context.get("resources") or {}

    resources = schema.get("resources") or {}
    for resource_name, resource_schema in resources.items():
        state = res_ctx.get(resource_name) or {}
        provisioned = bool(state.get("provisioned"))
        auto_provisioned = bool(state.get("auto_provisioned"))

        for field_key, field in (resource_schema.get("properties") or {}).items():
            if org_enabled:
                editable = False
            elif not provisioned:
                editable = True
            else:
                editable = bool(field.get("editable_after_provision", False))

            if (
                resource_name == "storage"
                and auto_provisioned
                and field_key in STORAGE_AUTOPROV_LOCKED_FIELDS
            ):
                editable = False

            field["editable"] = editable

    return schema


class InfraProviderService:
    """
    Service for managing infrastructure providers.
    """
    
    from apps.multi_tenancy.enums import (
        AzureInfraDatabaseConstants,
        AzureInfraStorageConstants,
        OnPremInfraDatabaseConstants,
        OnPremInfraStorageConstants,
        )

    # NOTE: `editable_after_provision` is the DECLARATIVE base flag consumed by
    # apply_infra_editability(). Cloud (Azure) resources stay fully locked once
    # provisioned, so every field is False here.
    AZURE_DATABASE_RESOURCE = {
            "type": "object",
            "properties": {
                "compute_sku": {
                    "type": "list",
                    "enum": AzureInfraDatabaseConstants.compute_sku,
                    "title": "Compute SKU",
                    "hint": "Azure Database for PostgreSQL compute size (vCores/memory). Determines performance and cost.",
                    "editable_after_provision": False
                },
                "backup_retention_days": {
                    "type": "integer",
                    "min": 7,
                    "max": 35,
                    "default": AzureInfraDatabaseConstants.backup_retention_days,
                    "title": "Backup Retention (Days)",
                    "hint": "Number of days automated backups are retained (7–35).",
                    "editable_after_provision": False
                },
                "storage_quota_gb": {
                    "type": "list",
                    "enum": AzureInfraDatabaseConstants.storage_quota_gb,
                    "title": "Storage Quota (GB)",
                    "hint": "Provisioned storage for the database server, in GB.",
                    "editable_after_provision": False
                },
                "high_availability": {
                    "type": "boolean",
                    "default": AzureInfraDatabaseConstants.high_availability,
                    "title": "High Availability",
                    "hint": "Enable zone-redundant high availability (a standby replica). Increases cost.",
                    "editable_after_provision": False
                },
                "public_network_access": {
                    "type": "boolean",
                    "default": AzureInfraDatabaseConstants.public_network_access,
                    "title": "Public Network Access",
                    "hint": "Allow connections over the public endpoint. Disable to restrict to private networking.",
                    "editable_after_provision": False
                },
                "geo_redundant_backup": {
                    "type": "boolean",
                    "default": AzureInfraDatabaseConstants.geo_redundant_backup,
                    "title": "Geo-Redundant Backup",
                    "hint": "Store backups in a paired secondary region for disaster recovery.",
                    "editable_after_provision": False
                }
            },
            "required": ["compute_sku"]
        }

    AZURE_STORAGE_RESOURCE = {
        "type": "object",
        "properties": {
            "account_tier": {
                "type": "list",
                "enum": AzureInfraStorageConstants.account_tier,
                "title": "Account Tier",
                "hint": "Storage account performance tier (Standard = HDD-backed, Premium = SSD-backed).",
                "editable_after_provision": False
            },
            "account_replication_type": {
                "type": "list",
                "enum": AzureInfraStorageConstants.account_replication_type,
                "title": "Account Replication Type",
                "hint": "Redundancy strategy (e.g. LRS = local, GRS = geo-redundant). Higher redundancy costs more.",
                "editable_after_provision": False
            },
            "blob_soft_delete_retention_days": {
                "type": "integer",
                "min": 2,
                "max": 30,
                "default": AzureInfraStorageConstants.blob_soft_delete_retention_days,
                "title": "Blob Soft Delete Retention (Days)",
                "hint": "Days a deleted blob can be recovered before permanent removal (2–30).",
                "editable_after_provision": False
            },
            "container_soft_delete_retention_days": {
                "type": "integer",
                "min": 2,
                "max": 30,
                "default": AzureInfraStorageConstants.container_soft_delete_retention_days,
                "title": "Container Soft Delete Retention (Days)",
                "hint": "Days a deleted container can be recovered before permanent removal (2–30).",
                "editable_after_provision": False
            },
            "enable_public_access": {
                "type": "boolean",
                "default": AzureInfraStorageConstants.enable_public_access,
                "title": "Enable Public Access",
                "hint": "Allow public (anonymous) read access to blobs. Leave off unless explicitly required.",
                "editable_after_provision": False
            }
        },
        "required": ["account_tier", "account_replication_type"]
    }

    # ------------------------------------------------------------------
    # On-prem schemas
    #
    # On-prem does NOT provision infrastructure — the admin points the tenant
    # at an existing PostgreSQL instance and a MinIO/S3 bucket. These fields
    # therefore collect CONNECTION details. Sensitive fields use type
    # "password" and are written to the vault only — never persisted in the
    # InfraProvider.resources JSON. Each field carries a "hint" that the admin
    # portal renders as helper text.
    #
    # `editable_after_provision` is the DECLARATIVE base flag consumed by
    # apply_infra_editability(). It answers "once this resource is provisioned,
    # may the admin still change this field and re-provision?". To change which
    # DB fields stay editable, flip the flags below — currently host/port/user/
    # password are editable; database_name is locked (repointing to a different
    # DB is a full re-provision, handled manually by devops).
    # ------------------------------------------------------------------
    ONPREM_DATABASE_RESOURCE = {
        "type": "object",
        "properties": {
            "host": {
                "type": "text",
                "title": "Database Host",
                "hint": "Hostname or IP of the PostgreSQL server reachable from the application (e.g. postgres.internal or 10.0.0.5).",
                "editable_after_provision": True
            },
            "port": {
                "type": "text",
                "default": OnPremInfraDatabaseConstants.port,
                "title": "Port",
                "hint": "PostgreSQL port. Defaults to 5432.",
                "editable_after_provision": True
            },
            "database_name": {
                "type": "text",
                "title": "Database Name",
                "hint": "Name of the database dedicated to this tenant. It is created automatically during provisioning if it does not already exist. Locked after provisioning.",
                "editable_after_provision": False
            },
            "user": {
                "type": "text",
                "title": "Database User",
                "hint": "Database username with full privileges (create/alter) on the tenant database, and the CREATEDB privilege so the database can be created automatically if it does not exist.",
                "editable_after_provision": True
            },
            "password": {
                "type": "password",
                "title": "Database Password",
                "hint": "Password for the database user. Stored securely in the vault; never persisted in plain text.",
                "editable_after_provision": True
            },
        },
        "required": ["host", "database_name", "user", "password"]
    }

    # Storage: connection/credential fields are editable-after-provision only for
    # bring-your-own-credentials buckets. When the bucket was auto-provisioned on
    # the system MinIO (no user creds), apply_infra_editability() additionally
    # locks endpoint/bucket_name/access_key/secret_key (see
    # STORAGE_AUTOPROV_LOCKED_FIELDS) since those are system-managed.
    ONPREM_STORAGE_RESOURCE = {
        "type": "object",
        "properties": {
            "auto_provisioned": {
                "type": "boolean",
                "default": True,
                "title": "Auto-provision storage (use system MinIO)",
                "hint": "When ON, the bucket is created on the system MinIO using the server's admin credentials (any keys below are ignored). When OFF, provide the Access Key and Secret Key for an existing bucket. Cannot be changed after provisioning.",
                "editable_after_provision": False
            },
            "endpoint": {
                "type": "text",
                "title": "Storage Endpoint",
                "hint": "MinIO/S3 endpoint reachable from the application (e.g. minio:9000). Leave blank to use the system default MinIO.",
                "editable_after_provision": True
            },
            "region": {
                "type": "text",
                "default": "default",
                "title": "Region",
                "hint": "S3 region for the bucket. MinIO ignores it, but S3-compatible stores may require it.",
                "editable_after_provision": True
            },
            "bucket_name": {
                "type": "text",
                "title": "Bucket Name",
                "hint": "Bucket dedicated to this tenant. If it does not exist and no credentials are supplied, it is created on the system MinIO.",
                "editable_after_provision": True
            },
            "secure": {
                "type": "boolean",
                "default": OnPremInfraStorageConstants.secure,
                "title": "Use TLS (HTTPS)",
                "hint": "Enable if the storage endpoint is served over HTTPS.",
                "editable_after_provision": True
            },
            "access_key": {
                "type": "text",
                "title": "Access Key",
                "hint": "Access key for the bucket. Required only when auto-provision is OFF; ignored when ON.",
                "editable_after_provision": True
            },
            "secret_key": {
                "type": "password",
                "title": "Secret Key",
                "hint": "Optional. Secret key paired with the access key. Stored securely in the vault.",
                "editable_after_provision": True
            },
        },
        "required": []
    }

    @staticmethod
    def azure_form_builder_schema():
        """
        Build the Azure infrastructure form.
        """
        
        from apps.multi_tenancy.enums import AzureInfraDatabaseConstants
        
        return {
            "resources": {
                "database": InfraProviderService.AZURE_DATABASE_RESOURCE,
                "storage": InfraProviderService.AZURE_STORAGE_RESOURCE
            },
            "required": [
                "database",
                "storage"
            ],
            "region": {
                "type": "list",
                "enum": AzureInfraDatabaseConstants.region,
                "title": "Region",
                "hint": "Azure region where the tenant's resources are provisioned."
            },
        }

    @staticmethod
    def onprem_form_builder_schema():
        """
        Build the on-prem infrastructure form.

        On-prem has a single logical region ("default"). Storage credentials are
        optional (blank → auto-provision on system MinIO).
        """
        from apps.multi_tenancy.enums import OnPremInfraDatabaseConstants

        return {
            "resources": {
                "database": InfraProviderService.ONPREM_DATABASE_RESOURCE,
                "storage": InfraProviderService.ONPREM_STORAGE_RESOURCE
            },
            "required": [
                "database",
                "storage"
            ],
            "region": {
                "type": "list",
                "enum": OnPremInfraDatabaseConstants.region,
                "title": "Region",
                "hint": "On-prem has a single logical region ('default')."
            },
        }

    @staticmethod
    def form_builder_schema_for(provider: str, infra_provider=None):
        """Return the form-builder schema for the given provider (or {} if none).

        When ``infra_provider`` (an InfraProvider instance) is supplied — i.e. the
        EDIT flow — each field is stamped with a computed ``editable`` bool via
        apply_infra_editability() using that org's provisioned/enabled state. When
        omitted — i.e. the CREATE flow — every field is editable.
        """
        if provider == CloudProvider.AZURE:
            schema = InfraProviderService.azure_form_builder_schema()
        elif provider == CloudProvider.ONPREM:
            schema = InfraProviderService.onprem_form_builder_schema()
        else:
            return {}

        context = InfraProviderService._build_editability_context(infra_provider)
        return apply_infra_editability(schema, context)

    @staticmethod
    def _build_editability_context(infra_provider) -> dict:
        """Gather the datapoints apply_infra_editability() needs from an
        InfraProvider instance. Returns the "nothing provisioned, not enabled"
        baseline when no instance is given (CREATE flow)."""
        if infra_provider is None:
            return {"org_enabled": False, "resources": {}}

        resources = {}
        for resource_name in ("database", "storage"):
            data = infra_provider.get_resource(resource_name) or {}
            resources[resource_name] = {
                "provisioned": bool(data.get("provisioned")),
                "auto_provisioned": bool(data.get("auto_provisioned")),
            }

        org = getattr(infra_provider, "client_organization", None)
        return {
            "org_enabled": bool(getattr(org, "is_active", False)),
            "resources": resources,
        }

    @staticmethod
    def get_infra_constants(provider:str, resource_type:str='database'):
        """
        Get infrastructure constants for a given provider.
        
        Args:
            provider (str): The cloud provider (e.g., 'azure').
        Returns:
            object: The infrastructure constants class.
        """

        if provider == CloudProvider.AZURE:
            if resource_type == 'database':
                return InfraProviderService.AzureInfraDatabaseConstants
            if resource_type == 'storage':
                return InfraProviderService.AzureInfraStorageConstants

            raise NotImplementedError(f"Infra constants not implemented for resource type: {resource_type}")

        elif provider == CloudProvider.ONPREM:
            from apps.multi_tenancy.enums import (
                OnPremInfraDatabaseConstants,
                OnPremInfraStorageConstants,
            )
            if resource_type == 'database':
                return OnPremInfraDatabaseConstants
            if resource_type == 'storage':
                return OnPremInfraStorageConstants

            raise NotImplementedError(f"Infra constants not implemented for resource type: {resource_type}")
        # Add more providers as needed
        #       Placeholder for AWS, GCP, etc.

        else:
            raise NotImplementedError(f"Infra constants not implemented for provider: {provider}")
        
    @staticmethod
    def validate_infra_config(provider:str, config:dict, enforce_required:bool=False):
        """
        Validate the infrastructure configuration for a given provider.

        Args:
            provider (str): The cloud provider (e.g., 'azure').
            config (dict): The infrastructure configuration to validate.
            enforce_required (bool): When True (create flow), every required
                field must be present AND non-blank. When False (edit flow),
                only the fields actually submitted are validated — the edit form
                does not resend vault-only secrets (e.g. the DB user/password),
                so enforcing presence there would wrongly reject valid edits.

        Returns:
            bool: True if valid, raises exception if invalid.
            dict: Validation errors if any.
                  example: {"compute_sku": "Invalid SKU selected"}
        """

        form_builder_schema = InfraProviderService.form_builder_schema_for(provider)
        if form_builder_schema:

            # Validate required resources
            required_resources = form_builder_schema.get("required",[])
            for resource in required_resources:
                if resource not in config:
                    return False, {resource: "This resource is required"}                

            # Validate each resource in the config
            for resource, rvalue in config.items():
                if resource not in form_builder_schema['resources']:
                    return False, {resource: "Invalid resource type"}

                resource_schema = form_builder_schema['resources'][resource]
                properties = resource_schema.get('properties', {})
                required_fields = resource_schema.get('required', [])

                # Enforce required fields FIRST (create flow only): a required
                # key may be missing entirely from rvalue (so the per-field loop
                # below would never see it) or present but blank. Both must be
                # rejected, otherwise provisioning fails later inside the Celery
                # task instead of at validation time. For text/password,
                # whitespace-only counts as missing.
                if enforce_required:
                    for field in required_fields:
                        fvalue = rvalue.get(field)
                        field_type = properties.get(field, {}).get('type')
                        if fvalue is None:
                            return False, {field: "This field is required"}
                        if field_type in ('text', 'password', 'string') and str(fvalue).strip() == "":
                            return False, {field: "This field is required"}

                # Validate each field in the resource
                for field, fvalue in rvalue.items():
                    if field not in properties:
                        return False, {field: "Invalid field for resource"}

                    field_schema = properties[field]

                    # Check required fields (present-but-null)
                    if field in required_fields and fvalue is None:
                        return False, {field: "This field is required"}

                    # Type validation
                    expected_type = field_schema['type']
                    if expected_type == 'list':
                        valid_values = field_schema.get('enum', [])
                        if fvalue not in valid_values:
                            return False, {field: f"Value must be one of {valid_values}"}
                    elif expected_type == 'integer':
                        if not isinstance(fvalue, int):
                            return False, {field: "Expected an integer"}
                        if 'min' in field_schema and fvalue < field_schema['min']:
                            return False, {field: f"Value must be at least {field_schema['min']}"}
                        if 'max' in field_schema and fvalue > field_schema['max']:
                            return False, {field: f"Value must be at most {field_schema['max']}"}
                    elif expected_type == 'boolean':
                        if not isinstance(fvalue, bool):
                            return False, {field: "Expected a boolean value"}
                    elif expected_type == 'object':
                        if not isinstance(fvalue, dict):
                            return False, {field: "Expected an object"}
                    elif expected_type in ('text', 'password', 'string'):
                        if fvalue is not None and not isinstance(fvalue, str):
                            return False, {field: "Expected a string"}
                    else:
                        return False, {field: f"Unsupported field type: {expected_type}"}

        return True, {}
    
    @staticmethod
    def sanitize_infra_config(provider:str, config:dict):
        """
        Set default values for missing fields in the infrastructure configuration.
        
        Args:
            provider (str): The cloud provider (e.g., 'azure').
            config (dict): The infrastructure configuration to set defaults for.

        Returns:
            dict: The configuration with defaults set.
        """
        print("Sanitizing config:", config)

        form_builder_schema = InfraProviderService.form_builder_schema_for(provider)
        if form_builder_schema:

            # Set defaults for each resource in the config
            for resource, rvalue in config.items():
                if resource not in form_builder_schema['resources']:
                    continue  # Skip invalid resources

                resource_schema = form_builder_schema['resources'][resource]
                properties = resource_schema.get('properties', {})

                # Set defaults for each field in the resource
                for field, field_schema in properties.items():
                    if field not in rvalue or rvalue[field] is None:
                        if 'default' in field_schema:
                            rvalue[field] = field_schema['default']

        print("Sanitized config:", config)

        return config


def apply_feature_flag_editability(schema: dict, context: dict) -> dict:
    """Stamp a computed ``editable`` bool on every field of a feature-flags schema.

    Mirrors apply_infra_editability() but for the flat (non resource-nested)
    feature-flags schema shape. Returns a deep copy — schema builders hand back
    references to class-level dicts.

    context = {"locked_fields": set-of-field-names}
    """
    import copy

    schema = copy.deepcopy(schema)
    locked_fields = context.get("locked_fields") or set()

    for field_key, field in (schema.get("properties") or {}).items():
        field["editable"] = field_key not in locked_fields

    return schema


class FeatureFlagService:
    """
    Service for managing organization-level feature flags: schema, validation,
    and defaults. Mirrors the InfraProviderService form-builder-schema pattern
    (schema dict -> per-provider builder -> validate/sanitize) so the admin
    portal can render feature flags with the same dynamic-form mechanism used
    for infra config.
    """

    # `editable_after_provision` is the DECLARATIVE base flag consumed by
    # apply_feature_flag_editability() — same convention as InfraProviderService.
    USER_CREATION_MODE_FIELD = {
        "type": "list",
        "title": "User Creation Mode",
        "hint": "How admins add users to this organization: send an email invite, "
                "create the account directly with a password, or allow either.",
        "editable_after_provision": True,
    }

    # Per-tenant switch for the MCP server (AI assistant access). Off by default; when off,
    # every MCP call for the tenant is refused (see apps.mcp_server.runtime). Optional (not in
    # `required`) so existing orgs without the key simply resolve to OFF.
    MCP_ENABLED_FIELD = {
        "type": "boolean",
        "title": "Enable MCP",
        "hint": "Allow this organization's users to connect AI assistants through the MCP "
                "server. When unchecked, all MCP requests for this organization are rejected.",
        # Rendered as a chip next to the label by the admin portal (DynamicField).
        "badge": "Under Development",
        "default": False,
        "editable_after_provision": True,
    }

    @staticmethod
    def cloud_feature_flags_schema():
        field = {
            **FeatureFlagService.USER_CREATION_MODE_FIELD,
            "enum": [UserCreationMode.INVITE.value, UserCreationMode.DIRECT.value],
            "default": UserCreationMode.INVITE.value,
        }
        return {
            "properties": {
                "user_creation_mode": field,
                MCP_ENABLED_FLAG: dict(FeatureFlagService.MCP_ENABLED_FIELD),
            },
            "required": ["user_creation_mode"],
        }

    @staticmethod
    def onprem_feature_flags_schema():
        # On-prem only supports direct creation for now — there's no working
        # invitation flow on-prem (see docs/onprem/authentik_initial_setup.md,
        # which explicitly disables Authentik's invitation mechanism). Locked
        # rather than just defaulted, so the admin portal can't set it to
        # invite for an on-prem org.
        field = {
            **FeatureFlagService.USER_CREATION_MODE_FIELD,
            "enum": [UserCreationMode.DIRECT.value],
            "default": UserCreationMode.DIRECT.value,
            "editable_after_provision": True,
        }
        return {
            "properties": {
                "user_creation_mode": field,
                MCP_ENABLED_FLAG: dict(FeatureFlagService.MCP_ENABLED_FIELD),
            },
            "required": ["user_creation_mode"],
        }

    @staticmethod
    def feature_flags_schema_for(provider: str, client_org=None):
        """Return the feature-flags schema for the given provider (or {} if none).

        Mirrors InfraProviderService.form_builder_schema_for(): on the CREATE
        flow (client_org=None) every field is editable; on EDIT, fields declared
        editable_after_provision=False are stamped non-editable.
        """
        if provider == CloudProvider.ONPREM:
            schema = FeatureFlagService.onprem_feature_flags_schema()
        elif CloudProvider.is_valid_provider(provider):
            schema = FeatureFlagService.cloud_feature_flags_schema()
        else:
            return {}

        locked_fields = set()
        if client_org is not None:
            locked_fields = {
                key for key, field in schema["properties"].items()
                if not field.get("editable_after_provision", True)
            }

        return apply_feature_flag_editability(schema, {"locked_fields": locked_fields})

    @staticmethod
    def validate_feature_flags(provider: str, flags: dict) -> tuple:
        """Validate a feature_flags payload against the provider's schema.

        Returns (True, {}) if valid, else (False, {field: "error message"}).
        """
        schema = FeatureFlagService.feature_flags_schema_for(provider)
        if not schema:
            return True, {}

        properties = schema.get("properties", {})
        for field, fvalue in (flags or {}).items():
            if field not in properties:
                return False, {field: "Unknown feature flag"}

            field_schema = properties[field]
            if field_schema["type"] == "list":
                valid_values = field_schema.get("enum", [])
                if fvalue not in valid_values:
                    return False, {field: f"Value must be one of {valid_values}"}
            elif field_schema["type"] == "boolean":
                if not isinstance(fvalue, bool):
                    return False, {field: "Expected a boolean value"}

        return True, {}

    @staticmethod
    def sanitize_feature_flags(provider: str, flags: dict) -> dict:
        """Fill in default values for any feature flags missing from ``flags``,
        and hard-enforce the on-prem lock regardless of what was submitted."""
        schema = FeatureFlagService.feature_flags_schema_for(provider)
        flags = dict(flags or {})

        for field, field_schema in schema.get("properties", {}).items():
            if flags.get(field) is None and "default" in field_schema:
                flags[field] = field_schema["default"]

        if provider == CloudProvider.ONPREM:
            flags["user_creation_mode"] = UserCreationMode.DIRECT.value

        return flags


def setup_tenant_database(client_org:ClientOrganization):
    """
    Set up the tenant database connection using the connection string cache.
    
    Args:
        client_org (ClientOrganization): The client organization.
    """
    # Check if the tenant database is already configured
    tenant_db = get_tenant_db_alias(client_org.id)
    logger.info(f"setup_tenant_database: Setting up tenant database: {tenant_db}")

    
    # Get the connection configuration for the client organization
    try:
        # safe connection exists check
        if hasattr(connections._connections, tenant_db):
            try:
                conn = connections[tenant_db]
        
                # 1. Ensure the internal .connection is not None
                if conn.connection is None:
                    conn.ensure_connection()
                    
                # 2. Now is_usable() can safely access self.connection.cursor()
                if conn.is_usable():
                    logger.debug(f"Tenant database connection is healthy: {tenant_db}")
                    return
                else:
                    logger.warning(f"Connection {tenant_db} exists but is unusable. Reconnecting...")
                    conn.close() # Explicitly close to cleanup the stale object
            except Exception as e:
                logger.error(f"Error checking existing connection for {tenant_db}: {str(e)}. Reconnecting...", exc_info=True)

        connection_config:ConnectionConfiguration = client_org.connection_configuration
        logger.debug(f"setup_tenant_database: Found connection configuration for {client_org.name}")
        if not connection_config.database_key_vault_uri:
            raise ValueError("Database Key Vault URI is not set in the connection configuration.")
        
        # Get the database connection string from cache or Key Vault
        logger.debug(f"setup_tenant_database: Getting database connection string from key vault URI: {connection_config.database_key_vault_uri}")
        conn_str = ConnectionService.get_database_connection_string(connection_config)
        logger.debug(f"setup_tenant_database: Got connection string (masked): {conn_str[:10]}...")
        
        # Parse the connection string to get the database settings
        conn_dict = json.loads(conn_str)
        
        # Configure the tenant database
        # Start with a copy of the default database settings
        from django.conf import settings
        db_config = settings.DATABASES['default'].copy()
        
        # Override with tenant-specific settings
        db_config.update({
            'ENGINE': conn_dict.get('ENGINE','django.db.backends.postgresql'),
            'NAME': conn_dict.get('NAME',''),
            'USER': conn_dict.get('USER',''),
            'PASSWORD': conn_dict.get('PASSWORD',''),
            'HOST': conn_dict.get('HOST','localhost'),
            'PORT': conn_dict.get('PORT','5432'),
            'CONN_MAX_AGE': 600,
            'ATOMIC_REQUESTS': False
        })
        
        logger.info(f"setup_tenant_database: Configuring tenant database with settings")
        connections.databases[tenant_db] = db_config
        
        # Ensure the connection is established
        try:
            connections[tenant_db].ensure_connection()
            logger.debug(f"setup_tenant_database: Ensured connection to new tenant database: {tenant_db}")
        except Exception as e:
            logger.error(f"setup_tenant_database: Error ensuring connection to new tenant database: {str(e)}")
            # Remove the faulty configuration from cache
            connection_string_cache.invalidate(connection_config.database_key_vault_uri)
            raise
        
        logger.info(f"setup_tenant_database: Successfully set up tenant database connection for client organization: {client_org.name} (ID: {client_org.id})")
    except ConnectionConfiguration.DoesNotExist:
        logger.warning(f"setup_tenant_database: No connection configuration found for client organization: {client_org.name} (ID: {client_org.id})")
        raise 
    except Exception as e:
        logger.error(f"setup_tenant_database: Error setting up tenant database connection: {str(e)}")
        raise
