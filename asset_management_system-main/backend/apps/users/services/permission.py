"""
Django management command to sync all permissions and assign them to system roles.

Usage:
    python manage.py sync_permissions
"""

import logging
from django.core.management.base import BaseCommand
from django.db.models import Q
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.utils import timezone
from django.contrib.auth import get_user_model

from apps.core.enums import get_all_entitlements
from apps.users.models import Permission, Role, RolePermission
from apps.company.models import Company

logger = logging.getLogger('apps')

User = get_user_model()


class PermissionService:
    """
    Sync all permissions and assign them to system roles
    """

    @staticmethod
    def create_and_sync(raise_exception=False):
        logger.info("🚀 Starting permission sync process...")

        try:
            with transaction.atomic():
                # Step 1: Create all required Permission entries
                logger.info("🔎 Checking existing permissions...")

                created_count = 0
                existing_count = 0

                default_permissions = [
                    {"action": action.value, "entity_type": entity.value}
                    for entity, action in get_all_entitlements()
                ]

                for perm in default_permissions:
                    obj, created = Permission.objects.get_or_create(
                        action=perm['action'],
                        entity_type=perm['entity_type'],
                        defaults={
                            "name": f"{perm['action'].capitalize()} {perm['entity_type'].replace('_', ' ').capitalize()}",
                            "description": f"Permission to {perm['action'].capitalize()} {perm['entity_type'].replace('_', ' ').capitalize()}",
                            "created_at": timezone.now(),
                            "updated_at": timezone.now(),
                        }
                    )
                    if created:
                        created_count += 1
                        logger.info(f"✅ Created permission: {obj}")
                    else:
                        existing_count += 1
                        obj.name = f"{perm['action'].capitalize()} {perm['entity_type'].replace('_', ' ').capitalize()}"
                        obj.description = f"Permission to {perm['action'].capitalize()} {perm['entity_type'].replace('_', ' ').capitalize()}"
                        obj.updated_at = timezone.now()
                        obj.save()
                        logger.info(f"ℹ️ Permission already exists: {obj}")

                logger.info(
                        f"Permissions created: {created_count}, already existing: {existing_count}"
                    )

                # Step 2: Remove the permissions that are no longer use by application (flush from DB)
                logger.info("\n🧹 Cleaning up obsolete permissions...")

                valid_permissions = {(perm['action'], perm['entity_type']) for perm in default_permissions}

                # Build Q object for valid combinations
                valid_q = Q()
                for action, entity_type in valid_permissions:
                    valid_q |= Q(action=action, entity_type=entity_type)

                # Find obsolete permissions (NOT matching valid pairs)
                obsolete_permissions = Permission.objects.exclude(valid_q)
                obsolete_count = obsolete_permissions.count()
                obsolete_permissions.delete()

                logger.info(f"✅ Removed {obsolete_count} obsolete permissions.")
                

                # Step 3: Assign permissions to system roles
                logger.info("\n🔐 Assigning permissions to system roles...")

                all_permissions = list(Permission.objects.all())
                system_roles = list(Role.objects.filter(is_system_role=True).select_related('company', 'created_by', 'updated_by'))

                existing_mappings = set(
                    RolePermission.objects.filter(role__in=system_roles).values_list('role_id', 'permission_id', 'company_id')
                )

                new_role_permissions = []
                total_created = 0

                for role in system_roles:
                    logger.info(f"\n🔧 Processing role: {role.name} ({role.role_type}) in {role.company.name}"
                        )

                    if role.role_type in ['owner', 'admin']:
                        # Assign all permissions
                        permissions_to_assign = all_permissions
                    elif role.role_type in ['member']:
                        # Assign only view permissions
                        permissions_to_assign = [perm for perm in all_permissions if perm.action == 'view']
                    else:
                        # Default fallback: only view
                        permissions_to_assign = [perm for perm in all_permissions if perm.action == 'view']

                    logger.info(
                            f"  ➡️ Assigning {len(permissions_to_assign)} permissions to {role.name}..."
                        )
                    
                    created_count = 0

                    for perm in permissions_to_assign:
                        key = (role.id, perm.id, role.company.id)

                        if key not in existing_mappings:

                            new_role_permissions.append(
                                RolePermission(
                                    role=role,
                                    permission=perm,
                                    company=role.company,
                                    created_at=timezone.now(),
                                    updated_at=timezone.now(),
                                    created_by=role.created_by,
                                    updated_by=role.updated_by,
                                )
                            )

                            created_count += 1
                            total_created += 1

                    logger.info(
                            f"  ➕ Prepared {created_count} new permissions for {role.name} (Total prepared: {total_created})"
                        )
                    
                if new_role_permissions:
                    RolePermission.objects.bulk_create(new_role_permissions, batch_size=500, ignore_conflicts=True)

                logger.info("\n✅ Permission sync and role assignment completed.")

            return True

        except Exception as e:
            logger.error(f"❌ Error during sync: {e}")
            logger.error(
                "Error creating or assigning permissions",
                extra={"error": str(e), "action": "sync_permissions"},
            )
            if raise_exception:
                raise

        return False
