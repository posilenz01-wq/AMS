import logging
import json
# from django.core.serializers.json import DjangoJSONEncoder
from apps.multi_tenancy.helper import SafeJSONEncoder
from typing import Optional, Dict, Any
from apps.multi_tenancy.models import AuditLog, ClientOrganization, AdminUser, ProvisioningStep
from apps.multi_tenancy.tasks import create_audit_log_async

logger = logging.getLogger(__name__)

class AuditLogService:
    """
    Centralized service for managing audit logs across the application.
    Provides static methods for consistent audit logging.
    """

    class Action:
        ORGANIZATION = "organization"
        PROVISIONING = "provisioning"
        MIGRATION = "migration"
        AUTH0 = "auth0"
        CONNECTION = "connection"
        TENANT = "tenant"
        TERRAFORM = "terraform"
        ADMIN_USER = "admin_user"
        POST_TENANT_SETUP_JOBS = "post_tenant_setup_jobs"
        ADJUST_INCONSISTENCY = "adjust_inconsistency"
        STORAGE = "storage"


    # Action type constants
    class ActionTypes:

        CREATE = "create"
        UPDATE = "update"
        DELETE = "delete"
        PROCESSING = "processing"

        # Client Organization
        ORG_CREATE = "organization_create"
        ORG_UPDATE = "organization_update"
        ORG_ARCHIVE = "organization_archive"
        ORG_DELETE = "organization_delete"
        ORG_SYNCED = "organization_synced"

        # Provisioning
        PROVISIONING_STEP_CREATE = "provisioning_step_create"
        PROVISIONING_STEP_UPDATE = "provisioning_step_update"

        PROVISIONING_INIT = "provisioning_init"
        PROVISIONING_START = "provisioning_start"
        PROVISIONING_COMPLETE = "provisioning_complete"
        PROVISIONING_FAIL = "provisioning_fail"
        PROVISIONING_STATUS_CHANGE = "provisioning_status_change"
        PROVISIONING_STEP_STARTED = "provisioning_step_started"
        PROVISIONING_STEP_COMPLETED = "provisioning_step_completed"
        PROVISIONING_STEP_FAILED = "provisioning_step_failed"
        
        # Migration
        MIGRATION_START = "migration_start"
        MIGRATION_COMPLETE = "migration_complete"
        MIGRATION_FAIL = "migration_fail"
        MIGRATION_RUN = "migration_run"
        
        # Auth0
        AUTH0_ORGANIZATION_CREATE = "auth0_organization_create"
        AUTH0_ORGANIZATION_UPDATE = "auth0_organization_update"
        
        # Connection
        CONNECTION_CONFIGURATION_CREATE = "connection_configuration_create"
        CONNECTION_CONFIGURATION_UPDATE = "connection_configuration_update"
        
        # User Management
        ADMIN_USER_CREATE = "admin_user_create"
        ADMIN_USER_UPDATE = "admin_user_update"
        ADMIN_USER_DELETE = "admin_user_delete"

        CLIENT_ADMIN_USER_MAPPING = "client_admin_user_mapping"
        CLIENT_ADMIN_USER_SYNCED = "client_admin_user_synced"
        CLIENT_ADMIN_USER_ROLE_CHANGED = "client_admin_user_role_changed"

        # Terraform
        TF_INIT = "terraform_init"
        TF_PLAN = "terraform_plan"
        TF_APPLY = "terraform_apply"
        TF_DESTROY = "terraform_destroy"

        # Post Tenant Setup Jobs

        # Adjust Inconsistency
        AI_PROVISIONING_STEPS_CREATION = "ai_provisioning_steps_creation"
        AI_ADJUST_STORAGE_VARS = "ai_adjust_storage_vars"
        AI_RESET_STORAGE_STEP = "ai_reset_storage_step"
        AI_SYNC_PERMISSIONS = "ai_sync_permissions"
        AI_SYNC_SYSTEM_FIELD_MANDATORY = "ai_sync_system_field_mandatory"
        AI_RESET_SYSTEM_FIELD_NON_MANDATORY = "ai_reset_system_field_non_mandatory"
        AI_CREATE_SYSTEM_FIELD_VISIBILITY = "ai_create_system_field_visibility"
        AI_ADJUST_EXTRA_ASSET_STATUS = "ai_adjust_extra_asset_status"
        AI_ENSURE_MQTT_TENANT_GROUP = "ai_ensure_mqtt_tenant_group"
        AI_CLEANUP_REMOVED_ASSET_FIELDS = "ai_cleanup_removed_asset_fields"
        AI_REPORT_HIDDEN_FIELD_WORKFLOWS = "ai_report_hidden_field_workflows"

        # Storage
        STORAGE_CORS_APPLY = "storage_cors_apply"

    # Resource type constants
    class ResourceTypes:
        CLIENT_ORGANIZATION = "ClientOrganization"
        PROVISIONING_STEP = "ProvisioningStep"
        CONNECTION_CONFIGURATION = "ConnectionConfiguration"
        CLIENT_ADMIN_USER = "ClientAdminUser"
        SYSTEM = "System"
        ADMIN_USER = "AdminUser"

    @staticmethod
    def _create_log_async(audit_data: Dict[str, Any]) -> None:
        """
        Create audit log asynchronously using Celery.
        Converts ForeignKey objects to IDs for serialization.
        """
        try:
            # Serialize ForeignKey relationships
            serialized_data = audit_data.copy()
            
            # Queue the task
            create_audit_log_async.delay(serialized_data)

        except Exception as e:
            logger.error(f"Failed to queue async audit log creation: {str(e)}")
            logger.debug(f"Audit data: {audit_data}")
            # Handle the error (e.g., send a notification, retry, etc.)
            AuditLog.objects.create(**audit_data)

    @staticmethod
    def _create_log(
        action: str,
        action_type: str,
        message: str = '',
        client_organization: Optional[ClientOrganization] = None,
        **kwargs
    ) -> AuditLog | None:
        """
        Internal method to create an audit log entry.
        
        Args:
            
            action: Human-readable description of the action
            action_type: Type/category of the action
            message: Additional message or context
            resource_type: Type of resource being acted upon (optional)
            client_organization: Related client organization (optional)
            resource_id: ID of the specific resource
            user: AdminUser who performed the action
            user_email: Email of the user (fallback if user object not available)
            details: Additional JSON details

            kwargs:
                async_log: If True, creates log asynchronously via Celery
                ip_address: IP address of the request
                request: Django HttpRequest object (for IP extraction)
        
        Returns:
            Created AuditLog instance or None for async logging
        """
        try:

            resource_type = kwargs.pop("resource_type", None)
            resource_id = kwargs.pop("resource_id", None)

            user = kwargs.pop("user", None)
            user_email = kwargs.pop("user_email", None)
            details = kwargs.pop("details", {})
            async_log = kwargs.pop("async_log", True)
            ip_address = kwargs.pop("ip_address", None)
            if user and not user_email:
                user_email = getattr(user, 'email', None)

            if "request" in kwargs and not ip_address:
                ip_address = AuditLogService.get_ip_from_request(kwargs.pop("request"))

            # Ensure JSON-serializable data
            details = json.loads(
                    json.dumps(details, cls=SafeJSONEncoder)
                )

            audit_data = {
                'client_organization_id': str(client_organization.id) if isinstance(client_organization, ClientOrganization) else client_organization,
                'action': action,
                'action_type': action_type,
                'message': message,
                'resource_type': resource_type,
                'resource_id': str(resource_id) if resource_id else None,
                'user_id': str(user.id) if isinstance(user, AdminUser) else user,
                'user_email': user_email,
                'ip_address': ip_address,
                'details': details,
            }

            # Choose creation method
            if async_log:
                AuditLogService._create_log_async(audit_data)
                logger.debug(f"Audit log queued asynchronously: {action_type} - {action}")
                return None
            else:
                audit_log = AuditLog.objects.create(**audit_data)
            
            logger.debug(f"Audit log created: {action_type} - {action}")
            return audit_log
            
        except Exception as e:
            logger.error(f"Failed to create audit log: {str(e)}", exc_info=True)
        
        return None

    # ==================== Client Organization Logs ====================
    
    @staticmethod
    def log_client_organization_created(
        client_org: ClientOrganization,
        **kwargs
    ):
        """Log client organization creation."""
        return AuditLogService._create_log(
            action= AuditLogService.Action.ORGANIZATION,
            action_type= AuditLogService.ActionTypes.ORG_CREATE,
            message= "Client organization created",
            client_organization= client_org,
            resource_type= AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id= str(client_org.id),
            **kwargs
        )

    @staticmethod
    def log_client_organization_updated(
        client_org: ClientOrganization,
        **kwargs
    ):
        """Log client organization update."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.ORGANIZATION,
            action_type=AuditLogService.ActionTypes.ORG_UPDATE,
            message= "Client organization updated",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(client_org.id),
            **kwargs
        )

    @staticmethod
    def log_client_organization_archived(
        client_org: ClientOrganization,
        **kwargs
    ):
        """Log client organization archival."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.ORGANIZATION,
            action_type=AuditLogService.ActionTypes.ORG_ARCHIVE,
            message="Client organization archived",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(client_org.id),
            **kwargs
        )

    @staticmethod
    def log_client_organization_synced(
        client_org: ClientOrganization,
        **kwargs
    ):
        """Log client organization sync."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.TENANT,
            action_type=AuditLogService.ActionTypes.ORG_SYNCED,
            message= "Client organization synced with AMS system",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(client_org.id),
            **kwargs
        )

    @staticmethod
    def log_storage_cors_applied(
        client_org: ClientOrganization,
        status: str,
        origins: list,
        detail: str = '',
        **kwargs
    ):
        """Log a global CORS allowed-origins list being applied to a tenant's storage backend."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.STORAGE,
            action_type=AuditLogService.ActionTypes.STORAGE_CORS_APPLY,
            message=f"CORS configuration {status} for organization {client_org.name}",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(client_org.id),
            details={"origins": origins, "status": status, "detail": detail},
            **kwargs
        )

    # ==================== Provisioning Logs ====================

    @staticmethod
    def log_client_provisioning_step_created(
        client_org: ClientOrganization,
        step: ProvisioningStep,
        **kwargs
    ):
        """Log client provisioning step creation."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.PROVISIONING,
            action_type=AuditLogService.ActionTypes.PROVISIONING_STEP_CREATE,
            message="Client provisioning step created",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.PROVISIONING_STEP,
            resource_id=str(step.id),
            **kwargs
        )

    @staticmethod
    def log_client_provisioning_step_updated(
        client_org: ClientOrganization,
        step: ProvisioningStep,
        **kwargs
    ):
        """Log client provisioning step update."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.PROVISIONING,
            action_type=AuditLogService.ActionTypes.PROVISIONING_STEP_UPDATE,
            message="Client provisioning step updated",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.PROVISIONING_STEP,
            resource_id=str(step.id),
            **kwargs
        )


    @staticmethod
    def log_provisioning_initiated(
        client_org: ClientOrganization,
        step: ProvisioningStep,
        admin_email: Optional[str] = None,
        **kwargs
    ):
        """Log provisioning initiation."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.PROVISIONING,
            action_type=AuditLogService.ActionTypes.PROVISIONING_INIT,
            message="Provisioning initiated for client organization",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(step.id),
            details={"admin_email": admin_email} if admin_email else None,
            **kwargs
        )

    @staticmethod
    def log_provisioning_started(
        client_org: ClientOrganization,
        step: ProvisioningStep,
        **kwargs
    ):
        """Log provisioning start."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.PROVISIONING,
            action_type=AuditLogService.ActionTypes.PROVISIONING_START,
            message="Provisioning started for client organization",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(step.id),
            **kwargs
        )

    @staticmethod
    def log_provisioning_status_changed(
        client_org: ClientOrganization,
        step: ProvisioningStep,
        **kwargs
    ):
        """Log provisioning status change."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.PROVISIONING,
            action_type=AuditLogService.ActionTypes.PROVISIONING_STATUS_CHANGE,
            message= "Provisioning status changed for client organization",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.PROVISIONING_STEP,
            resource_id=str(step.id),
            **kwargs
        )


    # ==================== Migration Logs ====================
    
    @staticmethod
    def log_migration_started(
        client_org: ClientOrganization,
        **kwargs
    ):
        """Log migration start."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.MIGRATION,
            action_type=AuditLogService.ActionTypes.MIGRATION_START,
            message="Migration started for client organization",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(client_org.id),
            **kwargs
        )

    @staticmethod
    def log_migration_completed(
        client_org: ClientOrganization,
        message:str = '',
        **kwargs
    ):
        """Log migration completion."""


        return AuditLogService._create_log(
            action=AuditLogService.Action.MIGRATION,
            action_type=AuditLogService.ActionTypes.MIGRATION_COMPLETE,
            message= message or "Migration completed for client organization",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(client_org.id),
            **kwargs
        )

    @staticmethod
    def log_migration_failed(
        client_org: ClientOrganization,
        **kwargs
    ):
        """Log migration failure."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.MIGRATION,
            action_type=AuditLogService.ActionTypes.MIGRATION_FAIL,
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(client_org.id),
            **kwargs
        )

    # ==================== Auth0 Logs ====================
    
    @staticmethod
    def log_auth0_organization_created(
        client_org: ClientOrganization,
        organization_id: str,
        created_by: Optional[AdminUser] = None,
        **kwargs
    ):
        """Log Auth0 organization creation."""
        return AuditLogService._create_log(
            action="Auth0 organization created",
            action_type=AuditLogService.ActionTypes.AUTH0_ORGANIZATION_CREATE,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            client_organization=client_org,
            resource_id=str(client_org.id),
            user=created_by,
            details={"auth0_organization_id": organization_id},
            **kwargs
        )

    # ==================== Connection Configuration Logs ====================
    
    @staticmethod
    def log_connection_configuration_created(
        client_org: ClientOrganization,
        connection_config,  # ConnectionConfiguration instance
        created_by: Optional[AdminUser] = None,
        **kwargs
    ):
        """Log connection configuration creation."""
        return AuditLogService._create_log(
            action="Connection configuration created",
            action_type=AuditLogService.ActionTypes.CONNECTION_CONFIGURATION_CREATE,
            resource_type=AuditLogService.ResourceTypes.CONNECTION_CONFIGURATION,
            client_organization=client_org,
            resource_id=connection_config.id,
            user=created_by,
            **kwargs
        )

    # ==================== Client Admin User Logs ====================
    
    @staticmethod
    def log_client_admin_mapping_created(
        client_org: ClientOrganization,
        admin_mapping,  # ClientAdminUser instance
        created_by: Optional[AdminUser] = None,
        **kwargs
    ):
        """Log client organization admin mapping creation."""
        return AuditLogService._create_log(
            action="Client organization admin mapping created",
            action_type=AuditLogService.ActionTypes.CLIENT_ADMIN_USER_MAPPING,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ADMIN_USER,
            client_organization=client_org,
            resource_id=admin_mapping.id,
            user=created_by,
            **kwargs
        )

    @staticmethod
    def log_client_admin_user_created(
        client_org: ClientOrganization,
        resource_id: str,
        **kwargs
    ):
        """Log client admin user creation."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.ADMIN_USER,
            action_type=AuditLogService.ActionTypes.ADMIN_USER_CREATE,
            message="Client admin user created",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.ADMIN_USER,
            resource_id=resource_id,
            **kwargs
        )
    
    @staticmethod
    def log_client_admin_user_synced(
        client_org: ClientOrganization,
        resource_id: str,
        **kwargs
    ):
        """Log client admin user synchronization."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.ADMIN_USER,
            action_type=AuditLogService.ActionTypes.CLIENT_ADMIN_USER_SYNCED,
            message="Client admin user synchronized with AMS System",
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.ADMIN_USER,
            resource_id=resource_id,
            **kwargs
        )
    
    @staticmethod
    def log_client_admin_user_role_changed(
        client_org: ClientOrganization,
        resource_id: str,
        message="Client admin user role changed",
        **kwargs
    ):
        """Log client admin user role change."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.ADMIN_USER,
            action_type=AuditLogService.ActionTypes.CLIENT_ADMIN_USER_ROLE_CHANGED,
            message=message,
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.ADMIN_USER,
            resource_id=resource_id,
            **kwargs
        )

    # ==================== Utility Methods ====================
    
    @staticmethod
    def get_ip_from_request(request) -> Optional[str]:
        """
        Extract IP address from Django request object.
        
        Args:
            request: Django HttpRequest object
            
        Returns:
            IP address string or None
        """
        if not request:
            return None
            
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip

    @staticmethod
    def log_custom_action(
        action: str,
        action_type: str,
        message: str = '',
        client_organization: Optional[ClientOrganization] = None,
        **kwargs
    ):
        """
        Log a custom action not covered by specific methods.
        
        Use this for one-off or uncommon actions that don't warrant
        their own dedicated method.
        """
        return AuditLogService._create_log(
            action=action,
            action_type=action_type,
            message=message,
            client_organization=client_organization,
            **kwargs
        )
    
    @staticmethod
    def log_post_tenant_setup_jobs(
        client_org: ClientOrganization,
        action_type: str,
        message: str = '',
        **kwargs
    ):
        """Log post tenant setup jobs."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.POST_TENANT_SETUP_JOBS,
            action_type=action_type,
            message=message,
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(client_org.id),
            **kwargs
        )
    
    @staticmethod
    def log_adjust_inconsistency(
        client_org: ClientOrganization,
        action_type: str,
        message: str = '',
        **kwargs
    ):
        """Log adjust inconsistency actions."""
        return AuditLogService._create_log(
            action=AuditLogService.Action.ADJUST_INCONSISTENCY,
            action_type=action_type,
            message=message,
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(client_org.id),
            **kwargs
        )
    
    # ==================== Terraform Logs ====================

    @staticmethod
    def log_terraform_event(
        client_org: ClientOrganization,
        action_type: str,
        message: str = '',
        **kwargs
    ):
        """Log a Terraform event."""

        print(f"Logging Terraform event: {action_type} for org {client_org}")
        print(f"Details : {kwargs}")
        
        return AuditLogService._create_log(
            action=AuditLogService.Action.TERRAFORM,
            action_type=action_type,
            message=message,
            client_organization=client_org,
            resource_type=AuditLogService.ResourceTypes.CLIENT_ORGANIZATION,
            resource_id=str(client_org.id),
            **kwargs
        )
