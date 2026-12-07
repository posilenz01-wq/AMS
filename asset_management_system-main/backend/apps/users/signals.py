"""
Signal handlers for the users app.
"""

import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.company.models import Company
from apps.assets.categories.models import AssetCategory
from apps.master.models import Location, AssetStatus
from .models import (
    Role, 
    Permission, 
    RolePermission, 
    UserRoleAssignment,
    )

logger = logging.getLogger('apps')


@receiver(post_save, sender=Company)
def create_system_roles(sender, instance, created, **kwargs):
    """
    Create the system-defined roles for a new company.

    Only two system roles are created (VAMSG-1798):
      - Admin: all permissions. Always given to the organization's first user,
        the admin created with the tenant (TenantService.initiate_tenant_setup).
      - Member: basic access (view permissions + edit asset). Always given to
        users who sign in through SSO (SSOService.assign_member_role).
    Owner and User roles are no longer created. Invited and directly created
    users get the role selected in the form; there is no default role.

    Args:
        sender: The model class.
        instance: The actual instance being saved.
        created: A boolean; True if a new record was created.
        **kwargs: Additional keyword arguments.
    """
    if created:
        try:
            with transaction.atomic():
                # Create Admin role
                admin_role = Role.objects.create(
                    name="Admin",
                    description="Administrator role with full permissions",
                    company=instance,
                    is_system_role=True,
                    role_type='admin',
                    created_by=instance.created_by
                )
                logging.info(f"Admin role created for company: {instance.name}")

                # Create Member role (basic access)
                member_role = Role.objects.create(
                    name="Member",
                    description="Basic access for regular users",
                    company=instance,
                    is_system_role=True,
                    role_type='member',
                    created_by=instance.created_by
                )
                logging.info(f"Member role created for company: {instance.name}")

                # Assign all permissions to Admin role
                for permission in Permission.objects.all():
                    RolePermission.objects.create(
                        role=admin_role,
                        permission=permission,
                        company=instance,
                        created_by=instance.created_by
                    )

                logging.info("All permissions assigned to Admin role")

                # Assign view permissions to Member role
                for permission in Permission.objects.filter(action='view'):
                    RolePermission.objects.create(
                        role=member_role,
                        permission=permission,
                        company=instance,
                        created_by=instance.created_by
                    )

                logging.info("View permissions assigned to Member role")

                # Add edit permission for assets to Member role
                edit_asset_permission = Permission.objects.filter(
                    action='edit',
                    entity_type='asset'
                ).first()

                if edit_asset_permission:
                    RolePermission.objects.create(
                        role=member_role,
                        permission=edit_asset_permission,
                        company=instance,
                        created_by=instance.created_by
                    )

                logging.info("Edit permission for assets assigned to Member role")
                
                logger.info(
                    f"System roles created for company: {instance.name}",
                    extra={
                        'company_id': str(instance.id),
                        'action': 'create_system_roles'
                    }
                )
        except Exception as e:
            logger.error(
                f"Error creating system roles for company: {instance.name}",
                extra={
                    'company_id': str(instance.id),
                    'error': str(e),
                    'action': 'create_system_roles'
                }
            )


@receiver(post_save, sender=Permission)
def assign_permissions_to_roles(sender, instance, created, **kwargs):
    
    if not created:
        return

    # assign the created permission to the owner& admin role_type

    roles = Role.objects.filter(is_system_role=True, role_type__in=['owner', 'admin'])
    for role in roles:
        role_permission, created = RolePermission.objects.get_or_create(
            role=role,
            permission=instance,
            company=role.company,
            defaults={
                'created_by': role.created_by,
                'updated_by': role.updated_by,
                'created_at': instance.created_at,
                'updated_at': instance.updated_at,
            }
        )

        if created:
            logger.info("New Permissions has been assigned to Owner/Admin role")

    # assign permisison to member/user that has action "view"
    if instance.action == 'view':

        roles = Role.objects.filter(is_system_role=True, role_type__in=['member', 'user'])
        for role in roles:
            role_permission, created = RolePermission.objects.get_or_create(
                role=role,
                permission=instance,
                company=role.company,
                defaults={
                    'created_by': role.created_by,
                    'updated_by': role.updated_by,
                    'created_at': instance.created_at,
                    'updated_at': instance.updated_at,
                }
            )

            if created:
                logger.info("New Permissions having 'view' action has been assigned to Member/User role")


@receiver(post_save, sender=AssetCategory)
def assign_role_access_for_category(sender, instance, created, **kwargs):
    """
    Automatically assigns RoleCategoryAccess to the user who created the AssetCategory.
    """

    if not created:
        return

    user = getattr(instance, "created_by", None)
    if not user:
        logger.error("AssetCategory created without `created_by` field. This should not be NULL")
        return
    
    # assignments = (
    #     UserRoleAssignment.objects
    #     .filter(user=user, role__company=instance.company)
    #     .select_related("role")
    #     .all()
    # )

    # if not assignments:
    #     return

    #  This edge case must not happen, admin need to manually assign location
    # for ra in assignments:
    #     role = ra.role

    #     # Either get existing RoleCategoryAccess or create new
    #     access_obj, _ = RoleCategoryAccess.objects.get_or_create(
    #         role=role,
    #         category=instance,
    #         company=instance.company,
    #         defaults={
    #             "created_by": instance.created_by,
    #             "updated_by": instance.updated_by,
    #             "created_at": instance.created_at,
    #             "updated_at": instance.updated_at,
    #         }
    #         )

    #     # check the obj is created or not and print log
    #     if access_obj:
    #         logger.info(f"RoleCategoryAccess assigned for user : {instance.name} , {role.name}, {instance.created_by.email}")


@receiver(post_save, sender=Location)
def assign_role_access_for_location(sender, instance, created, **kwargs):
    if not created:
        return

    user = getattr(instance, "created_by", None)
    if not user:
        logger.error("Location created without `created_by` field. This should not be NULL")
        return

    # assignments = (
    #     UserRoleAssignment.objects
    #     .filter(user=user, role__company=instance.site.company)
    #     .select_related("role")
    #     .all()
    # )

    # if not assignments:
    #     return

    #  This edge case must not happen, admin need to manually assign location
    # for ra in assignments:
    #     role = ra.role

    #     access_obj, created_access = RoleLocationAccess.objects.get_or_create(
    #         role=role,
    #         location=instance,
    #         company=instance.site.company,
    #         defaults={
    #             "created_by": instance.created_by,
    #             "updated_by": instance.updated_by,
    #             "created_at": instance.created_at,
    #             "updated_at": instance.updated_at,
    #         }
    #     )

    #     # check the obj is created or not and print log
    #     if access_obj:
    #         logger.info(f"RoleLocationAccess assigned for user : {instance.name} , {role.name}, {instance.created_by.email}")


@receiver(post_save, sender=AssetStatus)
def assign_role_access_for_status(sender, instance, created, **kwargs):
    if not created:
        return

    user = getattr(instance, "created_by", None)
    if not user:
        logger.error("AssetStatus created without `created_by` field. This should not be NULL")
        return

    # assignments = (
    #     UserRoleAssignment.objects
    #     .filter(user=user, role__company=instance.company)
    #     .select_related("role")
    #     .all()
    # )

    # if not assignments:
    #     return

    #  This edge case must not happen, admin need to manually assign location
    # for ra in assignments:
    #     role = ra.role

    #     access_obj, created_access = RoleStatusVisibility.objects.get_or_create(
    #         role=role,
    #         status=instance,
    #         company=instance.company,
    #         defaults={
    #             "created_by": instance.created_by,
    #             "updated_by": instance.updated_by,
    #             "created_at": instance.created_at,
    #             "updated_at": instance.updated_at,
    #         }
    #     )

    #     # check the obj is created or not and print log
    #     if access_obj:
    #         logger.info(f"RoleStatusVisibility assigned for user : {instance.name} , {role.name}, {instance.created_by.email}")


@receiver(post_delete, sender=UserRoleAssignment)
def invalidate_permission_context_on_role_removal(sender, instance, **kwargs):
    """
    Clear the thread-local permission context when a UserRoleAssignment is
    deleted so that the stale cached frozenset is not reused for the remainder
    of the current request.

    The context will be rebuilt on the next has_permission() call, picking up
    the now-reduced role set.

    Args:
        sender  : UserRoleAssignment model class.
        instance: The deleted UserRoleAssignment instance.
    """
    from apps.core.context import get_permission_context, clear_permission_context

    ctx = get_permission_context()
    if ctx is not None and ctx.user_id == str(instance.user_id):
        clear_permission_context()
        logger.debug(
            f"Permission context invalidated for user {instance.user_id} "
            f"after role assignment deletion (role: {instance.role_id})."
        )
