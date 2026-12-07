import logging
from django.db import transaction
from django.utils import timezone

from apps.core.enums import (
    RoleType
    )

from apps.multi_tenancy.helper import get_tenant_db_alias
from apps.multi_tenancy.tenant_context import tenant_context
from apps.multi_tenancy.models import (
    ClientOrganization,
    ConnectionConfiguration,
    ProvisioningStep,
    ClientAdminUser,
    AuditLog,
    AdminUser
)

from apps.company.models import Company
from apps.users.models import (
    User,
    Role,
    UserRoleAssignment    
)
from apps.users.services.permission import PermissionService

logger = logging.getLogger(__name__)

class TenantService:
    """
    Service for managing tenants [Company].
    """

    @staticmethod
    def get_tenant_by_id(tenant_id:str):
        """
        Get a tenant by its ID.

        Args:
            tenant_id (int): The ID of the tenant.

        Returns:
            Company: The tenant.
        """


        return Company.objects.get(id=tenant_id)

    @staticmethod
    def get_tenant_by_auth0_id(auth0_id:str):
        """
        Get a tenant by its Auth0 ID.

        Args:
            auth0_id (str): The Auth0 ID of the tenant.

        Returns:
            Company: The tenant.
        """
        return Company.objects.get(auth0_id=auth0_id)
    
    @staticmethod
    def get_tenant_admin(company:Company|str):

        if isinstance(company, str):
            company = TenantService.get_tenant_by_id(company)

        return company.created_by
    
    @staticmethod
    def initiate_tenant_setup(client_org:ClientOrganization, raise_exception=False):
        """
        Client Organization have the admin related to them with help of that 
        tenant_setup will be initiated.

        Args:
            client_org (ClientOrganization): The client organization.
        """

        tenant_db = get_tenant_db_alias(client_org.id)

        try:
            with tenant_context(client_org.id):

                admin_user_mapping = client_org.admin_user
                if not admin_user_mapping:
                    raise Exception(f"No admin users found for client organization: {client_org.name} (ID: {client_org.id})")

                admin_user:AdminUser = admin_user_mapping.user

                with transaction.atomic(using=tenant_db):
                    
                    # 1. create a company
                    tenant_company, _company_created = Company.objects.using(tenant_db).get_or_create(
                        name=client_org.name,
                        organization_id= client_org.organization_id,
                        defaults={
                            "id": str(client_org.id),
                            "description": client_org.description,
                            "sso_enabled": client_org.sso_enabled,
                            "sso_provider": client_org.sso_provider,
                            "sso_connection_id":client_org.sso_connection_id,
                            "sso_settings": client_org.sso_settings,
                            "created_at" : timezone.now(),
                            "updated_at": timezone.now(),
                        }
                    )
                    if _company_created:
                        logger.info(f"Created tenant company for client organization: {client_org.name} (ID: {client_org.id})") 

                    # 2. Create a new user for the tenant admin
                    tenant_admin, _user_created = User.objects.using(tenant_db).get_or_create(
                        email=admin_user.email,
                        company=tenant_company,
                        auth0_user_id= admin_user.auth0_user_id,
                        defaults = {
                            "id": str(admin_user.id),
                            "username":admin_user.username,
                            "first_name": admin_user.first_name,
                            "last_name": admin_user.last_name,    
                            "is_active":True,
                            "is_staff":True,
                        }
                    )

                    if _user_created:
                        logger.info(f"Created tenant admin for the company: {tenant_company}")

                    tenant_company.created_by = tenant_admin
                    tenant_company.updated_by = tenant_admin
                    tenant_company.save()

                    # 3. create a admin role for the admin
                    admin_role, _role_created = Role.objects.using(tenant_db).get_or_create(
                        name="Admin",
                        company=tenant_company,
                        defaults={
                            "description": "Admin will have all the access to this company.",
                            "role_type": RoleType.ADMIN,
                            "is_system_role": True,
                            "is_active": True,
                            "created_by": tenant_admin.id,
                            "updated_by": tenant_admin.id,
                            "created_at": timezone.now(),
                            "updated_at": timezone.now()
                        }
                    )

                    if _role_created:
                        logger.info(f"Created admin role for client organization: {client_org.name} (ID: {client_org.id})")

                    # 4. assign the admin role to the admin
                    admin_assignment, _assignment_created = UserRoleAssignment.objects.using(tenant_db).get_or_create(
                        user=tenant_admin,
                        role=admin_role,
                        defaults={
                            "created_at": timezone.now(),
                            "created_by": tenant_admin
                        }                    
                    )
                    if _assignment_created:
                        logger.info(f"Created admin assignment for client organization: {client_org.name} (ID: {client_org.id})")

                    # 5. Add Application permission to the tenant
                    PermissionService.create_and_sync(raise_exception=True)

        except Exception as error:
            logger.error(f"Unexpected errors: {error}")
            if raise_exception:
                raise

    @staticmethod
    def get_user_count(organization:ClientOrganization, raise_exception=False) -> int:
        """
        Get the user count for a tenant.

        Args:
            organization (ClientOrganization): The tenant organization.
        Returns:
            int: The user count.
        """

        from apps.multi_tenancy.service import setup_tenant_database
        from apps.users.models import User
        # Get the organization ID from the current instance

        try:
            setup_tenant_database(organization)

            tenant_id = organization.id
            with tenant_context(tenant_id):

                return User.objects.all().count()
        except Exception as e:
            logger.error(str(e))
            if raise_exception:
                raise
        
        return 0


