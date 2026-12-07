#  Adjust inconsistencies in tenant databases
import logging
import io
from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command

from django.core.management import color
from django.core.management.base import OutputWrapper

from apps.multi_tenancy.tenant_context import tenant_context
from apps.multi_tenancy.service import setup_tenant_database
from apps.multi_tenancy.models import ClientOrganization

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = "Custom permission command for multi-tenant setup with optional tenant UUID."

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            '--tenant',
            type=str,
            help='Tenant UUID. If provided, tenant migrations will run on the tenant DB.'
        )

    def handle(self, *args, **options):
        tenant_uuid = options.get("tenant")

        if tenant_uuid and tenant_uuid != "default":

            # Get the list of active client organization
            organization = ClientOrganization.objects.get(id=tenant_uuid)

            self._run_jobs(organization, raise_exception=True)
                                
        else:
            # Get the list of active client organization
            organizations = ClientOrganization.objects.filter(is_active=True)
            
            for org in organizations:    
                self._run_jobs(org)

    def _run_jobs(self, organization, raise_exception=False):
        
        from apps.users.services.permission import PermissionService
        from apps.multi_tenancy.services.auditlog import AuditLogService
        from apps.assets.services import AssetService
        from apps.master.services import LocationService, ActiveStatusService
        from apps.assets.categories.services import AssetCategoryService
        from apps.rfid.services.reader_mqtt_credential_service import ensure_tenant_mqtt_group
        # Django command uses self.stdout and self.stderr for output
        # Create a no-color style
        self.style = color.no_style()
        
        try:

            with tenant_context(organization.id):

                self.stdout.write(f"Starting Adjusting Inconsistencies for {organization.name} {organization.id}")

                #  Admin Portal related inconsistency adjustments
                # 1.1 Add missing Provisioning Steps
                from apps.multi_tenancy.service import ProvisioningService, ClientOrganizationService
                
                ProvisioningService.create_provisioning_steps(organization)

                # 1.2 Adjust the storage provisioning variables if not available [for transition]
                # This is a one-time adjustment for existing tenants
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_ADJUST_STORAGE_VARS,
                    f"Adjusting storage provisioning variables for organization {organization.name} ({organization.id})",
                    async_log=False
                )
                
                ProvisioningService.adjust_storage_provisioning_variables(organization)
                
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_ADJUST_STORAGE_VARS,
                    f"Adjusted storage provisioning variables for organization {organization.name} ({organization.id})",
                    async_log=False
                )

                #  1.3 Change the Storage creation Provisioning from skipped to pending (so manual provisoning can trigger the run)
                # Only skipped steps are reset to pending
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_RESET_STORAGE_STEP,
                    f"Resetting storage provisioning step for organization {organization.name} ({organization.id})",
                    async_log=False
                )

                ProvisioningService.reset_storage_provisioning_step(organization)

                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_RESET_STORAGE_STEP,
                    f"Reset storage provisioning step for organization {organization.name} ({organization.id})", 
                    async_log=False
                )

                #  1.4 Default Currency adjustment for existing tenants (if missing)
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.ORG_UPDATE,
                    f"Setting default currency for organization {organization.name} ({organization.id})", 
                    async_log=False
                )

                ClientOrganizationService.set_default_currency_ifnot(organization)
                
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.ORG_UPDATE,
                    f"Set default currency for organization {organization.name} ({organization.id})", 
                    async_log=False
                )

                # Setup the tenant database (add DB config to Django at runtime)
                setup_tenant_database(organization)
                
                # Tenant Application related inconsistency adjustments

                # 2.1 Sync tenant permissions

                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_SYNC_PERMISSIONS,
                    f"Syncing permissions for organization {organization.name} ({organization.id})",
                    async_log=False
                )

                PermissionService.create_and_sync()
                
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_SYNC_PERMISSIONS,
                    f"Synced permissions for organization {organization.name} ({organization.id})",
                    async_log=False
                )

                # 2.2 Load countries and states
                call_command("mt_ai_first_user_role", tenant=str(organization.id))

                # 2.3 Create one to one relationship model instances for asset if not exist (for transition)
                AssetService.create_direct_related_models_for_assets_without_it()

                # 2.4 Location Hierarchy naming adjustment (for transition)
                LocationService.calculate_location_tree()

                # 2.5 Category Hierarchy naming adjustment (for transition)
                AssetCategoryService.calculate_category_tree()

                # 2.6 Location type inconsistency adjustment (for transition)
                LocationService.adjust_location_type_inconsistency()

                # 2.7 Workflow Transaction inconsistency adjustment (for transition)
                from apps.workflows.services.workflow_transaction_service import WorkflowTransactionService
                WorkflowTransactionService.migrate_transaction_table_reference_object()

                # 2.8 is_active inconsistency adjustment (for transition)
                ActiveStatusService.adjust_is_active_inconsistency()

                # 2.9 Pre-create SystemFieldVisibility records for all CUSTOMFORMS_ENTITY_MAPPING models
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_CREATE_SYSTEM_FIELD_VISIBILITY,
                    f"Pre-creating SystemFieldVisibility records for organization {organization.name} ({organization.id})",
                    async_log=False
                )

                from apps.custom_forms.services.system_field_service import create_system_field_visibility_for_all_models
                sfv_result = create_system_field_visibility_for_all_models()

                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_CREATE_SYSTEM_FIELD_VISIBILITY,
                    f"Pre-created SystemFieldVisibility records for organization {organization.name} ({organization.id}): "
                    f"{sfv_result['created']} created, {sfv_result['skipped']} skipped, {len(sfv_result['errors'])} error(s)",
                    async_log=False
                )

                # 2.10 Sync code-enforced is_mandatory values to SystemFieldVisibility records
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_SYNC_SYSTEM_FIELD_MANDATORY,
                    f"Syncing code-enforced mandatory system fields for organization {organization.name} ({organization.id})",
                    async_log=False
                )

                from apps.custom_forms.services.system_field_service import sync_code_enforced_mandatory_fields
                result = sync_code_enforced_mandatory_fields()

                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_SYNC_SYSTEM_FIELD_MANDATORY,
                    f"Synced code-enforced mandatory system fields for organization {organization.name} ({organization.id}): "
                    f"{result['updated']} record(s) updated, {len(result['errors'])} error(s)",
                    async_log=False
                )

                # 2.11 Reset code-declared non-mandatory fields in SystemFieldVisibility
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_RESET_SYSTEM_FIELD_NON_MANDATORY,
                    f"Resetting non-mandatory system fields for organization {organization.name} ({organization.id})",
                    async_log=False
                )

                from apps.custom_forms.services.system_field_service import reset_code_non_mandatory_fields
                result = reset_code_non_mandatory_fields()

                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_RESET_SYSTEM_FIELD_NON_MANDATORY,
                    f"Reset non-mandatory system fields for organization {organization.name} ({organization.id}): "
                    f"{result['updated']} record(s) updated, {len(result['errors'])} error(s)",
                    async_log=False
                )

                # 2.12 Audit Asset extra flag → status=EXTRA adjustment (for transition)
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_ADJUST_EXTRA_ASSET_STATUS,
                    f"Adjusting extra asset status inconsistency for organization {organization.name} ({organization.id})",
                    async_log=False
                )

                from apps.audits.services import AuditAssetService
                updated_count = AuditAssetService.adjust_extra_asset_status_inconsistency()

                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_ADJUST_EXTRA_ASSET_STATUS,
                    f"Adjusted extra asset status to EXTRA for organization {organization.name} ({organization.id}): {updated_count} record(s) updated",
                    async_log=False
                )

                # 2.13 Ensure the tenant's MQTT broker group exists - best-effort
                # pre-warming for tenants older than this feature (see
                # ensure_tenant_mqtt_group's docstring). Own try/except, unlike
                # the steps above: an unreachable broker must not block the
                # rest of this tenant's reconciliation.
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_ENSURE_MQTT_TENANT_GROUP,
                    f"Ensuring MQTT broker group for organization {organization.name} ({organization.id})",
                    async_log=False
                )
                try:
                    ensure_tenant_mqtt_group(organization.id)
                    AuditLogService.log_adjust_inconsistency(
                        organization,
                        AuditLogService.ActionTypes.AI_ENSURE_MQTT_TENANT_GROUP,
                        f"Ensured MQTT broker group for organization {organization.name} ({organization.id})",
                        async_log=False
                    )
                except Exception as mqtt_error:
                    self.stdout.write(f"Could not ensure MQTT broker group for {organization.name} ({organization.id}): {mqtt_error}")

                # 2.14 Clean up references to removed Asset fields (far_reference / eam_reference)
                # Deletes their SystemFieldVisibility records and drops them from approval level
                # modifiable_fields. Workflow conditions on them are only reported (they change
                # approval routing, so the workflow owner has to decide).
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_CLEANUP_REMOVED_ASSET_FIELDS,
                    f"Cleaning up removed Asset field references for organization {organization.name} ({organization.id})",
                    async_log=False
                )

                result = AssetService.cleanup_removed_asset_field_references()

                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_CLEANUP_REMOVED_ASSET_FIELDS,
                    f"Cleaned up removed Asset field references for organization {organization.name} ({organization.id}): "
                    f"{result['system_fields_deleted']} system field record(s) deleted, "
                    f"{result['approval_levels_updated']} approval level(s) updated, "
                    f"{len(result['conditions_to_review'])} workflow condition(s) to review, {len(result['errors'])} error(s)",
                    async_log=False
                )
                for item in result["conditions_to_review"]:
                    self.stdout.write(f"REVIEW NEEDED for {organization.name} ({organization.id}) — {item}")

                # 2.15 Report workflows that still use a system field hidden in Custom Forms (read-only).
                # Hiding a field in use is now blocked, but older data may already have one; such a
                # condition never matches, so the workflow owner has to decide (no automatic change).
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_REPORT_HIDDEN_FIELD_WORKFLOWS,
                    f"Checking workflows that use hidden system fields for organization {organization.name} ({organization.id})",
                    async_log=False
                )

                from apps.custom_forms.services.system_field_service import report_workflows_using_hidden_system_fields
                result = report_workflows_using_hidden_system_fields()

                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_REPORT_HIDDEN_FIELD_WORKFLOWS,
                    f"Checked workflows that use hidden system fields for organization {organization.name} ({organization.id}): "
                    f"{len(result['to_review'])} reference(s) to review, {len(result['errors'])} error(s)",
                    async_log=False
                )
                for item in result["to_review"]:
                    self.stdout.write(f"REVIEW NEEDED for {organization.name} ({organization.id}) — {item}")

                self.stdout.write(f"Adjusting inconsistencies successfully for tenant: {organization.name} {organization.id}")

        except Exception as error:
            self.stdout.write(f"Error in Adjusting Inconsistencies for {organization.name} {organization.id}: {str(error)}")
            if raise_exception:
                raise error