"""
Django management command to sync all permissions and assign them to system roles.

Usage:
    python manage.py sync_permissions
"""

import logging
from django.core.management.base import BaseCommand
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.utils import timezone
from django.contrib.auth import get_user_model

from apps.core.enums import get_all_entitlements
from apps.users.models import Permission, Role, RolePermission
from apps.company.models import Company

logger = logging.getLogger('apps')

User = get_user_model()


class Command(BaseCommand):
    help = "Sync all permissions and assign them to system roles"

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("🚀 Starting permission sync process..."))

        try:
            with transaction.atomic():
                # Step 1: Create all required Permission entries
                self.stdout.write("🔎 Checking existing permissions...")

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
                        self.stdout.write(self.style.SUCCESS(f"✅ Created permission: {obj}"))
                    else:
                        existing_count += 1
                        obj.name = f"{perm['action'].capitalize()} {perm['entity_type'].replace('_', ' ').capitalize()}"
                        obj.description = f"Permission to {perm['action'].capitalize()} {perm['entity_type'].replace('_', ' ').capitalize()}"
                        obj.updated_at = timezone.now()
                        obj.save()
                        self.stdout.write(self.style.WARNING(f"ℹ️ Permission already exists: {obj}"))

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Permissions created: {created_count}, already existing: {existing_count}"
                    )
                )

                # Step 2: Remove the permissions that are no longer use by application (flush from DB)
                self.stdout.write("\n🧹 Cleaning up obsolete permissions...")

                valid_permissions = {(perm['action'], perm['entity_type']) for perm in default_permissions}
                obsolete_permissions = Permission.objects.exclude(
                    action__in=[p[0] for p in valid_permissions],
                    entity_type__in=[p[1] for p in valid_permissions]
                )
                obsolete_count = obsolete_permissions.count()
                obsolete_permissions.delete()

                self.stdout.write(
                    self.style.SUCCESS(f"✅ Removed {obsolete_count} obsolete permissions."))
                

                # Step 3: Assign permissions to system roles
                self.stdout.write("\n🔐 Assigning permissions to system roles...")

                all_permissions = list(Permission.objects.all())
                system_roles = Role.objects.filter(is_system_role=True)

                for role in system_roles:
                    self.stdout.write(
                        self.style.NOTICE(
                            f"\n🔧 Processing role: {role.name} ({role.role_type}) in {role.company.name}"
                        )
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

                    self.stdout.write(
                        self.style.NOTICE(
                            f"  ➡️ Assigning {len(permissions_to_assign)} permissions to {role.name}..."
                        )
                    )

                    assigned_new = 0
                    already_assigned = 0

                    for perm in permissions_to_assign:
                        _, created = RolePermission.objects.get_or_create(
                            role=role,
                            permission=perm,
                            company=role.company,
                            defaults={
                                "created_at": timezone.now(),
                                "updated_at": timezone.now(),
                                "created_by": role.created_by,
                                "updated_by": role.updated_by,
                            }
                        )
                        if created:
                            assigned_new += 1
                            self.stdout.write(self.style.SUCCESS(f"  ➕ Assigned: {_}"))
                        else:
                            already_assigned += 1
                            self.stdout.write(self.style.WARNING(f"  🔁 Already assigned: {_}"))

                    self.stdout.write(
                        self.style.SUCCESS(
                            f"  ✅ Finished role {role.name}: {assigned_new} new, {already_assigned} already assigned."
                        )
                    )

                self.stdout.write(
                    self.style.SUCCESS(f"✅ Removed {obsolete_count} obsolete permissions."))
                self.stdout.write(self.style.SUCCESS("\n✅ Permission sync and role assignment completed."))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Error during sync: {e}"))
            logger.error(
                "Error creating or assigning permissions",
                extra={"error": str(e), "action": "sync_permissions"},
            )
