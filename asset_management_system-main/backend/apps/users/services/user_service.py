from apps.users.models import User
from django.db.models import Prefetch
from apps.users.models import UserRoleAssignment
from apps.users.models import (
    RolePermission, 
    RoleCategoryAccess, 
    RoleLocationAccess, 
    RoleStatusVisibility
)
from django.db.models import QuerySet
from apps.core.enums import PermissionEntityType, PermissionAction, get_all_entitlements


def get_detailed_user_qs_for_request(**kwargs)-> QuerySet:
    """
    Returns a queryset of Users with detailed annotations for the current request.
    :return: QuerySet of Users with detailed annotations

    Note: this includes all the foreignkeys and indirect relations of roles and permissions
    """

    if "detailed_qs" in kwargs and kwargs["detailed_qs"]:

        return User.objects.select_related(
            # Direct foreign key relationships (1-to-1, many-to-1)
            'company', 
            'reporting_manager',
            'profile',  # OneToOne relationship
        ).prefetch_related(
            # Reverse foreign key and many-to-many relationships
            # Role assignments with nested relationships
            
            'role_assignments__role',
            
            # Role permissions through role assignments - FIXED: Added select_related for permission
            Prefetch(
                'role_assignments__role__permissions',
                queryset=RolePermission.objects.select_related('permission')
            ),
            
            # # Role category access through role assignments
            # 'role_assignments__role__category_access',    # Temp removed as it affects perf. on all apis
            
            # # Role location access through role assignments
            # 'role_assignments__role__location_access',    # Temp removed as it affects perf. on all apis
            
            # # Role status visibility through role assignments
            # 'role_assignments__role__status_visibility',  # Temp removed as it affects perf. on all apis

            # # Profile picture document if exists
            'profile__profile_picture',
        )
    
    return User.objects.select_related('company')


def get_user_with_all_relationships(user_id):
    """
    Fetch a user with all related data in a single optimized query.
    
    Args:
        user_id: The ID of the user to fetch
        
    Returns:
        User: User instance with all relationships loaded
    """
    return User.objects.select_related(
        # Direct foreign key relationships (1-to-1, many-to-1)
        'company', 
        'reporting_manager',
        'profile',  # OneToOne relationship
        'notification_preferences'  # OneToOne relationship
    ).prefetch_related(
        # Reverse foreign key and many-to-many relationships
        'direct_reports',  # Users who report to this user
        
        # Role assignments with nested relationships
        Prefetch(
            'role_assignments',
            queryset=UserRoleAssignment.objects.select_related('role', 'created_by')
        ),
        
        # Role permissions through role assignments
        Prefetch(
            'role_assignments__role__permissions',
            queryset=RolePermission.objects.select_related(
                'permission',
                'company', 
                'created_by',
                'updated_by'
            )
        ),
        
        # Role category access through role assignments
        Prefetch(
            'role_assignments__role__category_access',
            queryset=RoleCategoryAccess.objects.select_related(
                'category',
                'company',
                'created_by',
                'updated_by'
            )
        ),
        
        # Role location access through role assignments
        Prefetch(
            'role_assignments__role__location_access', 
            queryset=RoleLocationAccess.objects.select_related(
                'location',
                'company',
                'created_by',
                'updated_by'
            )
        ),
        
        # Role status visibility through role assignments
        Prefetch(
            'role_assignments__role__status_visibility',
            queryset=RoleStatusVisibility.objects.select_related(
                'status',
                'company',
                'created_by', 
                'updated_by'
            )
        ),
        
        # Profile picture document if exists
        'profile__profile_picture',
        
        # Created/updated relationships
        'created_roles',
        'updated_roles', 
        'created_role_assignments',
        'created_role_permissions',
        'updated_role_permissions',
        'created_role_category_access',
        'updated_role_category_access',
        'created_role_location_access',
        'updated_role_location_access',
        'created_role_status_visibility',
        'updated_role_status_visibility'
        
    ).get(id=user_id)


def get_screens_permissions_for_user(permissions: list[tuple[str, str]]) -> list:
    """
    Get a dictionary of screen permissions for a user based on their role assignments.
    
    Args:
        permissions: A list of tuples of (action, entity_type) to check for user permissions
    Returns:
        list: A list of screen names that the user has permissions for
    """

    CONS_MENUS = [        
        "dashboard_menu", 
        "master_menu", 
        "asset_transfer_menu", 
        "asset_disposal_menu", 
        "floor_plan_menu", 
        "depreciation_menu",
        "reports_menu", 
        "rfid_mgmt_menu", 
        "schedule_mgmt_menu",
        "audit_mgmt_menu", 
        "workflow_mgmt_menu",
        "bulk_upload_menu",
        "custom_form_menu",
        "user_mgmt_menu",
        "user_profile_menu",
        "download_at_permit",
        "download_ad_permit",
        "download_ac_permit",
        "rfid_mgmt_menu"
        ]
    
    user_mgmt_menu_entities = [
        PermissionEntityType.USER.value,
        PermissionEntityType.ROLE.value,
    ]
    
    audit_mgmt_entities = [
        PermissionEntityType.AUDIT.value,
        PermissionEntityType.AUDIT_TASK.value,
    ]

    master_menu_entities = [
        PermissionEntityType.ASSET_CATEGORY.value,
        PermissionEntityType.ASSET_STATUS.value,
        PermissionEntityType.ASSET_CONDITION.value,
        PermissionEntityType.SITE.value,
        PermissionEntityType.LOCATION.value,
        PermissionEntityType.DEPARTMENT.value,
        PermissionEntityType.SUPPLIER.value,
        PermissionEntityType.MANUFACTURER.value,
        PermissionEntityType.MODEL.value,
    ]

    schedule_menu_entities = [
        PermissionEntityType.SCHEDULE.value,
        PermissionEntityType.ACTIVITY.value,
        PermissionEntityType.USER_GROUP.value,
        PermissionEntityType.ACTIVITY_TYPE.value,
        PermissionEntityType.CHECKLIST_TEMPLATE.value,
        PermissionEntityType.COST_TEMPLATE.value
    ]

    workflow_mgmt_menu_entities = [PermissionEntityType.WORKFLOW.value, PermissionEntityType.WORKFLOW_TEMPLATE.value]

    rfid_mgmt_entities = [
        PermissionEntityType.READER.value,
        PermissionEntityType.VEHICLE.value,
    ]

    screens = []

    if not permissions:
        return screens
    
    #  Individual screens
    for action, entity_type in permissions:
        if action == PermissionAction.ADD.value and entity_type == PermissionEntityType.WORKFLOW_TEMPLATE.value:
            screens.append(f"edit_{entity_type}_scr")
        if action == PermissionAction.ADD.value and entity_type == PermissionEntityType.FLOOR_PLAN.value:
            screens.append(f"edit_{entity_type}_scr")
        # Override task grants all the workflow entitlements on the frontend (not workflow_template)
        if action == PermissionAction.OVERRIDE.value and entity_type == PermissionEntityType.WORKFLOW.value:
            screens.extend(
                f"{workflow_action.value}_{entity_type}_scr"
                for workflow_entity, workflow_action in get_all_entitlements()
                if workflow_entity == PermissionEntityType.WORKFLOW
            )
        screens.append(f"{action}_{entity_type}_scr")

    # Consolidated Main Menu
    for con_menu in CONS_MENUS:
        
        if con_menu == "dashboard_menu":
            screens.append(con_menu)

        elif con_menu == "user_profile_menu":
            screens.append(con_menu)

        elif con_menu == "user_mgmt_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type in user_mgmt_menu_entities):
                screens.append(con_menu)

        elif con_menu == "asset_transfer_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type == PermissionEntityType.ASSET_TRANSFER.value):
                screens.append(con_menu)

        elif con_menu == "asset_disposal_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type == PermissionEntityType.ASSET_DISPOSAL.value):
                screens.append(con_menu)

        elif con_menu == "depreciation_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type == PermissionEntityType.ASSET.value and action in ["view", "edit"]):
                screens.append(con_menu)

        elif con_menu == "reports_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type == PermissionEntityType.REPORT.value):
                screens.append(con_menu)

        elif con_menu == "audit_mgmt_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type in audit_mgmt_entities):
                screens.append(con_menu)

        elif con_menu == "rfid_mgmt_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type in rfid_mgmt_entities):
                screens.append(con_menu)

        elif con_menu == "schedule_mgmt_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type in schedule_menu_entities):
                screens.append(con_menu)

        elif con_menu == "master_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type in master_menu_entities):
                screens.append(con_menu)

        elif con_menu == "workflow_mgmt_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type in workflow_mgmt_menu_entities):
                screens.append(con_menu)

        elif con_menu == "bulk_upload_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type == PermissionEntityType.BULK_UPLOAD.value):
                screens.append(con_menu)

        elif con_menu == "custom_form_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type == PermissionEntityType.CUSTOM_FORM.value):
                screens.append(con_menu)

        elif con_menu == "floor_plan_menu":
            if any(f"{action}_{entity_type}_scr" in screens for action, entity_type in permissions if entity_type == PermissionEntityType.FLOOR_PLAN.value):
                screens.append(con_menu)
        
        elif con_menu == "download_at_permit":
            if (
                f"view_{PermissionEntityType.PERMIT.value}_scr" in screens
                and
                f"view_{PermissionEntityType.ASSET_TRANSFER.value}_scr" in screens
            ):
                screens.append(con_menu)

        elif con_menu == "download_ad_permit":
            if (
                f"view_{PermissionEntityType.PERMIT.value}_scr" in screens
                and
                f"view_{PermissionEntityType.ASSET_DISPOSAL.value}_scr" in screens
            ):
                screens.append(con_menu)

        elif con_menu == "download_ac_permit":
            if (
                f"view_{PermissionEntityType.PERMIT.value}_scr" in screens
                and
                f"view_{PermissionEntityType.ACTIVITY.value}_scr" in screens
            ):
                screens.append(con_menu)

    return screens
