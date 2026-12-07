#  !/usr/bin/env python3
#  Adjust Inconsistency in User Role Assignment for First User of the Company in Multi-Tenant Setup

import logging
import uuid
from django.core.management.base import BaseCommand, CommandError
from apps.multi_tenancy.tenant_context import tenant_context

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = "Adjust the role of the first user created for each company to ensure they have the correct permissions."

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            '--tenant',
            type=str,
            help='Tenant UUID. If provided, tenant migrations will run on the tenant DB.'
        )

    def handle(self, *args, **options):

        from apps.multi_tenancy.models import ClientOrganization
        from apps.multi_tenancy.service import setup_tenant_database

        from apps.multi_tenancy.services.auditlog import AuditLogService
        from apps.company.models import Company
        from apps.users.services.role_access_service import RoleService

        tenant_uuid = options.get("tenant")
        
        if tenant_uuid and tenant_uuid != "default":

            # tenant uuid must be provided and a proper uuid
            try:
                uuid_obj = uuid.UUID(tenant_uuid)
            except (ValueError, TypeError):
                self.stdout.write(self.style.ERROR("Invalid or missing tenant UUID. Please provide a valid tenant UUID using --tenant option."))
                raise CommandError("Invalid or missing tenant UUID.")

            # Get the list of active client organization
            organization = ClientOrganization.objects.select_related("connection_configuration", 'admin_user').get(id=tenant_uuid)

            with tenant_context(organization.id):

                # Setup the tenant database (add DB config to Django at runtime)
                setup_tenant_database(organization)

                company = Company.objects.select_related('created_by').get(id=organization.id)

                #  Place logic here to adjust the first user role
                RoleService.migrate_user_to_role(
                    company_id=str(company.id),
                    user_id=str(company.created_by.id),
                    role_name="Admin"
                )
                AuditLogService.log_client_admin_user_role_changed(
                    client_org=organization,
                    resource_id=str(organization.admin_user.id),
                    message="Adjusted first user role to Admin via management command."
                )

                logger.info(f"Tenant's first user role adjusted for: {organization.name}")

        else:

            # Get the list of active client organization
            organizations = ClientOrganization.objects.select_related("connection_configuration", 'admin_user').filter(is_active=True)
            for org in organizations:
                try:
                    with tenant_context(org.id):

                        # Setup the tenant database (add DB config to Django at runtime)
                        setup_tenant_database(org)

                        company = Company.objects.select_related('created_by').get(id=org.id)
                        
                        #  Place logic here to adjust the first user role
                        RoleService.migrate_user_to_role(
                            company_id=str(company.id),
                            user_id=str(company.created_by.id),
                            role_name="Admin"
                        )

                        AuditLogService.log_client_admin_user_role_changed(
                            client_org=org,
                            resource_id=str(org.admin_user.id),
                            message="Adjusted first user role to Admin via management command."
                        )
                        
                        logger.info(f"Tenant's first user role adjusted for: {org.name}")

                except Exception as error:
                    logger.error(f"Error adjusting first user role for tenant {org.name}: {str(error)}", exc_info=True)
                    continue
