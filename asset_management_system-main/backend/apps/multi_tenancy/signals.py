import logging
from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver, Signal
from django.utils import timezone
from apps.multi_tenancy.helper import get_tenant_db_alias
from apps.multi_tenancy.models import ClientOrganization, ProvisioningStep, AuditLog, AdminUser
from apps.multi_tenancy.enums import ProvisioningStatus, REQUIRED_TENANT_PROVISIONING_STEPS
from django.forms.models import model_to_dict

logger = logging.getLogger(__name__)

# Custom signal for Terraform Manager events
# You can define what arguments the signal will provide
terraform_manager = Signal()


@receiver(terraform_manager)
def terraform_event_handler(sender, config, action_type, message='', *args, **kwargs):
    """
    Handle Terraform Manager events.
    """
    from apps.multi_tenancy.services.auditlog import AuditLogService

    logger.info(f"Terraform Event - Action: {action_type}, Message: {message}")

    if not config or not config.provisioning_step:
        logger.warning("Invalid TerraformConfig provided (without provisioning_step).")
        
        return

    action_type = f"{config.provider}_{config.resource_type}"

    details = {
        'args': args,
        'kwargs': kwargs,
    }

    AuditLogService.log_terraform_event(
        client_org=config.provisioning_step.client_organization,
        action_type=action_type,
        message=message,
        details=details,
    )
 

@receiver(post_save, sender=ClientOrganization)
def handle_organization_update(sender, instance, created, **kwargs):
    """Trigger organization sync when ClientOrganization is updated."""

    from apps.multi_tenancy.enums import ProvisioningStepName, ProvisioningStepStatus
    from apps.multi_tenancy.models import ProvisioningStep
    from apps.multi_tenancy.tasks import sync_organization_to_tenant

    # if not instance.is_active:
    #     return

    if created:
        # Skipping the new organization creation sync.
        return

    initial_migration_step = ProvisioningStep.objects.filter(
        client_organization=instance,
        step_name=ProvisioningStepName.DB_SCHEMA_SETUP
    ).first()

    if initial_migration_step and initial_migration_step.status == ProvisioningStepStatus.COMPLETED:
        
        transaction.on_commit(lambda: sync_organization_to_tenant.delay(str(instance.id)))

@receiver(post_save, sender=ClientOrganization)
def handle_organization_audit_log(sender, instance, created, **kwargs):
    """Trigger organization sync when ClientOrganization is updated."""
    
    from apps.multi_tenancy.services.auditlog import AuditLogService

    if created:
        AuditLogService.log_client_organization_created(instance)
    else:

        #  get the changes made to the instance [it has history]
        # Check if history exists (should always exist on update)
        try:
            previous_record = instance.history.earliest('history_date') if instance.history.count() == 1 else instance.history.all().order_by('-history_date')[1]
        except IndexError:
            # Should not happen on an update if history is configured correctly
            return 
            
        current_data = model_to_dict(instance)
        previous_data = model_to_dict(previous_record, fields=current_data.keys())
        
        # Determine the changes
        changed_details = {}
        for field_name, current_value in current_data.items():
            
            # Skip fields that don't need auditing or are automatically updated
            if field_name in ['updated_at', 'id', 'created_at', 'history_id', 'history_date', 'history_type', 'history_user']:
                continue
                
            previous_value = previous_data.get(field_name)
            
            # Simple comparison. Note: For complex fields (JSON, FKs), you may need deeper logic
            if current_value != previous_value:
                # Store the change in a structured way
                changed_details[field_name] = {
                    'old_value': previous_value,
                    'new_value': current_value
                }
        
        # Pass the structured changes dictionary to the service
        AuditLogService.log_client_organization_updated(instance, details=changed_details)

@receiver(post_save, sender=AdminUser)
def handle_admin_update(sender, instance, created, **kwargs):
    """Trigger admin user sync when AdminUser is updated."""

    from apps.multi_tenancy.enums import ProvisioningStepName, ProvisioningStepStatus
    from apps.multi_tenancy.models import ClientAdminUser, ProvisioningStep
    from apps.multi_tenancy.tasks import sync_admin_to_tenant

    # if not instance.is_active:
    #     return

    if created:
        # Skipping the new admin user creation sync.
        return
    
    # Get all client organizations where this admin user has access
    client_admin_users = ClientAdminUser.objects.filter(
        user=instance,
        is_active=True,
        client_organization__is_active=True
    ).select_related('client_organization')

    # Trigger sync task for each organization
    for client_admin in client_admin_users:
        initial_migration_step = ProvisioningStep.objects.filter(
            client_organization=client_admin.client_organization,
            step_name=ProvisioningStepName.DB_SCHEMA_SETUP
        ).first()

        if initial_migration_step and initial_migration_step.status == ProvisioningStepStatus.COMPLETED:

            sync_admin_to_tenant.delay(
                str(client_admin.client_organization.id),  # First arg: client_org_id
                str(instance.id)                            # Second arg: admin_user_id
            )


@receiver(post_save, sender=ClientOrganization)
def create_default_provisioning_steps(sender, instance, created, **kwargs):
    """
    Create default provisioning steps when a new client organization is created.
    """

    from apps.multi_tenancy.service import ProvisioningService

    if created:
        logger.info(f"Creating default provisioning steps for {instance.name}")

        ProvisioningService.create_provisioning_steps(instance)


@receiver(pre_save, sender=ClientOrganization)
def update_provisioning_timestamps(sender, instance, **kwargs):
    """
    Update provisioning timestamps when provisioning status changes in client organization.
    """
    if not instance.pk:
        # This is a new instance, so no status change to track
        return
    
    try:
        # Get the current instance from the database
        current_instance = ClientOrganization.objects.get(pk=instance.pk)
        
        # Check if provisioning status has changed
        if current_instance.provisioning_status != instance.provisioning_status:
            logger.info(f"Provisioning status changed for {instance.name}: "
                       f"{current_instance.provisioning_status} -> {instance.provisioning_status}")
            
            # If status changed to 'in_progress' and no start time is set, set it now
            if instance.provisioning_status == ProvisioningStatus.IN_PROGRESS and not instance.provisioning_started_at:
                instance.provisioning_started_at = timezone.now()
                
            # If status changed to 'completed', set the completion time
            if instance.provisioning_status == ProvisioningStatus.COMPLETED and not instance.provisioning_completed_at:
                instance.provisioning_completed_at = timezone.now()
                
    except ClientOrganization.DoesNotExist:
        # This is a new instance being created
        pass


@receiver(post_save, sender=ProvisioningStep)
def track_organization_provisioning_status(sender, instance, **kwargs):
    """
    Update the client organization's provisioning status based on the status of all steps.
    
    Priority order:
    1. If any step is in_progress -> 'in_progress'
    2. If all steps are completed -> 'completed'
    3. If any step is failed -> 'failed'
    4. Otherwise -> 'pending'
    """

    from apps.multi_tenancy.enums import ProvisioningStatus, ProvisioningStepStatus

    client_org = instance.client_organization
   
    # Get all steps for this organization
    all_steps = ProvisioningStep.objects.filter(
        client_organization=client_org,
        step_name__in=REQUIRED_TENANT_PROVISIONING_STEPS
        )
    total_steps = all_steps.count()
   
    # If there are no steps, keep it as pending
    if total_steps == 0:
        return
   
    # Count steps by status
    completed_steps = all_steps.filter(status=ProvisioningStepStatus.COMPLETED).count()
    failed_steps = all_steps.filter(status=ProvisioningStepStatus.FAILED).count()
    in_progress_steps = all_steps.filter(status=ProvisioningStepStatus.IN_PROGRESS).count()
    skipped_steps = all_steps.filter(status=ProvisioningStepStatus.SKIPPED).count()

    # Determine the overall status (priority order matters)
    if in_progress_steps > 0:
        # If any step is in progress, mark as in progress (highest priority)
        new_status = ProvisioningStatus.IN_PROGRESS
    elif (completed_steps + skipped_steps) == total_steps:
        # If all steps are completed (which includes skipped), mark the organization as completed
        new_status = ProvisioningStatus.COMPLETED
    elif failed_steps > 0:
        # If any step failed, mark the organization as failed
        new_status = ProvisioningStatus.FAILED
    else:
        # Otherwise, it's still pending
        new_status = ProvisioningStatus.PENDING
   
    # Update the organization status if it's different
    if client_org.provisioning_status != new_status:
        logger.info(f"Updating provisioning status for {client_org.name} to {new_status}")
        
        # Prepare update fields
        client_org.provisioning_status = new_status
        
        # Set timestamps if needed
        if new_status == ProvisioningStatus.IN_PROGRESS and not client_org.provisioning_started_at:
            client_org.provisioning_started_at = timezone.now()

        if new_status == ProvisioningStatus.COMPLETED and not client_org.provisioning_completed_at:
            client_org.provisioning_completed_at = timezone.now()

        # Save without triggering signals again
        ClientOrganization.objects.filter(pk=client_org.pk).update(
            provisioning_status=client_org.provisioning_status,
            provisioning_started_at=client_org.provisioning_started_at,
            provisioning_completed_at=client_org.provisioning_completed_at
        )

        logger.info(f"Provisioning status for {client_org.name} updated to {new_status}")


@receiver(post_save, sender=ProvisioningStep)
def handle_provisioning_step_audit_log(sender, instance, created, **kwargs):
    """Trigger organization sync when ClientOrganization is updated."""
    
    from apps.multi_tenancy.services.auditlog import AuditLogService

    if created:
        AuditLogService.log_client_provisioning_step_created(instance.client_organization, instance)
    else:

        #  get the changes made to the instance [it has history]
        # Check if history exists (should always exist on update)
        try:
            previous_record = instance.history.earliest('history_date') if instance.history.count() == 1 else instance.history.all().order_by('-history_date')[1]
        except IndexError:
            # Should not happen on an update if history is configured correctly
            return 
            
        current_data = model_to_dict(instance)
        previous_data = model_to_dict(previous_record, fields=current_data.keys())
        
        # Determine the changes
        changed_details = {}
        for field_name, current_value in current_data.items():
            
            # Skip fields that don't need auditing or are automatically updated
            if field_name in ['updated_at', 'id', 'created_at', 'history_id', 'history_date', 'history_type', 'history_user']:
                continue
                
            previous_value = previous_data.get(field_name)
            
            # Simple comparison. Note: For complex fields (JSON, FKs), you may need deeper logic
            if current_value != previous_value:
                # Store the change in a structured way
                changed_details[field_name] = {
                    'old_value': previous_value,
                    'new_value': current_value
                }
        
        # Pass the structured changes dictionary to the service
        AuditLogService.log_client_provisioning_step_updated(instance.client_organization, instance, details=changed_details)


@receiver(post_save, sender=ClientOrganization)
def handle_organization_logo_upload(sender, instance, created, **kwargs):
    """
    Trigger async logo upload when a ClientOrganization is saved with a pending logo in
    custom_metadata. Skips brand-new organizations that are not yet provisioned.

    Conditions to trigger:
    - Not a newly created record (created=False)
    - custom_metadata['logo_handling_data']['status'] == 'pending'
    - Both TENANT_SETUP and STORAGE_CREATION provisioning steps are COMPLETED
    """
    from apps.multi_tenancy.enums import ProvisioningStepName, ProvisioningStepStatus
    from apps.multi_tenancy.tasks import upload_organization_logo

    # Brand-new organizations are not yet provisioned — skip.
    if created:
        return

    logo_handling_data = instance.get_custom_metadata_field('logo_handling_data')
    if not logo_handling_data or logo_handling_data.get('status') != 'pending':
        return

    # Ensure both tenant DB and storage are ready before queuing the upload.
    required_steps = [
        ProvisioningStepName.TENANT_SETUP,
        ProvisioningStepName.STORAGE_CREATION,
    ]
    for step_name in required_steps:
        step = ProvisioningStep.objects.filter(
            client_organization=instance,
            step_name=step_name,
        ).first()
        if not step or step.status != ProvisioningStepStatus.COMPLETED:
            logger.info(
                f"Logo upload deferred for '{instance.name}': "
                f"provisioning step '{step_name}' not yet completed."
            )
            return

    transaction.on_commit(lambda: upload_organization_logo.delay(str(instance.id)))
    logger.info(f"Logo upload task queued for organization '{instance.name}' ({instance.id})")