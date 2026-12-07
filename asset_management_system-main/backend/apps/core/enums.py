from enum import Enum
from django.db import models
from django.utils.translation import gettext_lazy as _

class PermissionEntityType(str, Enum):
    """
    Permission entity types that can be assigned.
    """
    
    ASSET = "asset"
    LOCATION = "location"
    ASSET_CATEGORY = "asset_category"
    USER = "user"
    MANUFACTURER = "manufacturer"
    MODEL = "model"
    DEPARTMENT = "department"
    WORKFLOW = "workflow"
    
    ASSET_TRANSFER = "asset_transfer"
    SITE = "site"
    ASSET_STATUS = "asset_status"
    ASSET_CONDITION = "asset_condition"
    ACTIVITY_TYPE = "activity_type"

    ROLE = "role"

    USER_GROUP = "user_group"
    SUPPLIER = "supplier"

    ASSET_DISPOSAL = "asset_disposal"
    SCHEDULE = "schedule"
    COST_TEMPLATE = "cost_template"
    WORKFLOW_TEMPLATE = "workflow_template"
    CHECKLIST_TEMPLATE = "checklist_template"
    AUDIT = "audit"
    REPORT = "report"
    
    FLOOR_PLAN = "floor_plan"

    ACTIVITY = "activity"
    AUDIT_TASK = "audit_task"
    BULK_UPLOAD = "bulk_upload"

    CUSTOM_FORM = "custom_form"
    DASHBOARD = "dashboard"

    PERMIT = "permit"

    # RFID Master
    READER = "reader"
    VEHICLE = "vehicle"

class PermissionAction(str, Enum):
    """
    Permission actions that can be performed.
    """
    
    ADD = "add"
    EDIT = "edit"
    DELETE = "delete"
    VIEW = "view"
    EXECUTE = "execute"
    MANAGE = "manage"  # Specific permissions for Floor Plan only.
    OVERRIDE = "override"  # Specific permission for Workflow only (Override task).
    # Add more as needed

    @classmethod
    def add(cls):
        return [cls.ADD]

    @classmethod
    def add_or_edit(cls):
        return [cls.ADD, cls.EDIT]

    @classmethod
    def delete(cls):
        return [cls.DELETE]

    @classmethod
    def view(cls):
        return [cls.VIEW]

    @classmethod
    def edit(cls):
        return [cls.EDIT]

    @classmethod
    def execute(cls):
        return [cls.EXECUTE]

    @classmethod
    def manage(cls):
        return [cls.MANAGE]

    @classmethod
    def override(cls):
        return [cls.OVERRIDE]


class RoleType(models.TextChoices):
    """
    Role types that can be assigned.
    """

    OWNER = "owner", _("Owner")
    ADMIN = "admin", _("Admin")
    MEMBER = "member", _("Member")
    USER = "user", _("User")
    CUSTOM = "custom", _("Custom")

class DropdownFields(str, Enum):
    """
    Fields that require dropdown value to ID conversion in bulk uploads.
    """
    ASSET_CATEGORY = "asset_category"
    ASSET_STATUS = "asset_status"
    ASSET_CONDITION = "asset_condition"
    PARENT_ASSET = "parent_asset"
    MANUFACTURER = "manufacturer"
    MODEL = "model"
    SITE = "site"
    LOCATION = "location"
    DEPARTMENT = "department"
    ASSIGNED_TO = "assigned_to"
    PARENT_CATEGORY = "parent_category"
    CONTACT_PERSON = "contact_person"
    PARENT_LOCATION = "parent_location"
    LOCATION_TYPE = "location_type"
    ROLE = "role"
    REPORTING_MANAGER = "reporting_manager"
    SUPPLIER = "supplier"
    VENDOR = "vendor"
    WARRANTY_VENDOR = "warranty_vendor"
    AMC_VENDOR = "amc_vendor"
    DEPRECIATION_STATUS = "depreciation_status"
    REASON = "reason"
    COUNTRY = "country"
    STATE = "state"

    @classmethod
    def get_all_fields(cls):
        """Returns list of all dropdown field values."""
        return [field.value for field in cls]

class ExcludeFields(str, Enum):
    """
    Fields to exclude from bulk upload templates and processing.
    """
    ID = "id"
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    CREATED_BY = "created_by"
    UPDATED_BY = "updated_by"
    COMPANY = "company"
    COMPANY_ID = "company_id"
    COMPANY_DETAIL = "company_detail"
    SITE_DETAIL = "site_detail"
    PARENT_LOCATION_DETAIL = "parent_location_detail"
    CONTACT_PERSON_DETAIL = "contact_person_detail"
    PARENT_CATEGORY_DETAIL = "parent_category_detail"
    ASSIGNED_TO_EMAIL = "assigned_to_email"
    LANGUAGE = "language"
    CHILD_COUNT = "child_count"
    ASSET_COUNT = "asset_count"
    LOCATION_HIERARCHY = "location_hierarchy"
    IMAGE_IDS = "image_ids"
    DOCUMENT_IDS = "document_ids"
    IS_DISPOSED = "is_disposed"
    IS_DELETED = "is_deleted"
    CATEGORY_HIERARCHY = "category_hierarchy"

    @classmethod
    def get_all_fields(cls):
        """Returns list of all exclude field values."""
        return [field.value for field in cls]

def get_all_entitlements() -> list[tuple[PermissionEntityType, PermissionAction]]:

    """
    Returns a list of all possible entitlements in the format ("entity_type","entity_action").

    1. Execute is only for the Audit Task & Activity
    2. AUDIT_TASK can only be view/execute
    3. ACTIVITY can only be add/view/execute
    """
    entitlements = []
    for entity in PermissionEntityType:
        for action in PermissionAction:
            if entity == PermissionEntityType.ACTIVITY:
                # ACTIVITY can only be add/view/execute
                if action in (PermissionAction.VIEW, PermissionAction.ADD, PermissionAction.EXECUTE):
                    entitlements.append((entity, action))
                
            elif entity == PermissionEntityType.AUDIT_TASK:
                # AUDIT_TASK can only be view/execute
                if action in (PermissionAction.VIEW, PermissionAction.EXECUTE):
                    entitlements.append((entity, action))

            elif entity == PermissionEntityType.WORKFLOW:
                # Workflow can only be viewed, not edited or deleted.
                # OVERRIDE (Override task) lets a user act on any open approval task.
                if action in (PermissionAction.VIEW, PermissionAction.OVERRIDE):
                    entitlements.append((entity, action))
            elif entity == PermissionEntityType.WORKFLOW_TEMPLATE:
                # Workflow Template can only be viewed, added or deleted
                if action in (PermissionAction.ADD, PermissionAction.VIEW, PermissionAction.DELETE):
                    entitlements.append((entity, action))
            
            elif entity == PermissionEntityType.REPORT:
                # REPORT can only be view
                if action == PermissionAction.VIEW:
                    entitlements.append((entity, action))

            elif entity == PermissionEntityType.BULK_UPLOAD:
                # BULK_UPLOAD can only be add/view
                if action in (PermissionAction.ADD, PermissionAction.VIEW):
                    entitlements.append((entity, action))

            elif entity == PermissionEntityType.FLOOR_PLAN:
                # FLOOR_PLAN can only be view/add/manage/delete, not execute
                if action in (PermissionAction.VIEW, PermissionAction.ADD, PermissionAction.MANAGE, PermissionAction.DELETE):
                    entitlements.append((entity, action))

            elif entity == PermissionEntityType.DASHBOARD:
                # DASHBOARD has a single 'manage' entitlement covering add/edit/delete
                if action == PermissionAction.MANAGE:
                    entitlements.append((entity, action))
            
            elif entity == PermissionEntityType.PERMIT:
                # PERMIT can only be view
                if action in (PermissionAction.VIEW):
                    entitlements.append((entity, action))

            else:
                # Execute can't be applicable for all the entity types so skip.
                if action in (PermissionAction.EXECUTE, PermissionAction.MANAGE, PermissionAction.OVERRIDE):
                    continue
                entitlements.append((entity, action))
    return entitlements


def get_supporting_entitlements(entity_type: str, action: str) -> list[tuple[PermissionEntityType, PermissionAction]]:
    """
    Returns supporting entitlements needed for a given entity type and action.
    
    Rules:
    1. If any add permission is given, view is also granted
    2. Add/Edit Asset -> view(location, category, status, user, manufacturer, model, department, asset_condition)
    3. Add/Edit Model -> view(manufacturer)
    4. Add/Edit Location -> view(site, user)
    5. Add/Edit Department -> view(user)
    6. Add/Edit Supplier -> view(user)
    7. Add/Edit Manufacturer -> view(user)
    8. Add/Edit Asset Transfer -> view(asset, department, location, user)
    9. Add/Edit Asset Disposal -> view(asset, user)
    10. Add/Edit Schedule -> view(asset, usergroup, activity_type, checklist_template, cost_template)
    11. Add/Edit Audit -> view(asset, user, location, category, department, status, condition)
    12. Add/Edit Usergroup -> view(user)
    13. View Worfklow -> view(worflow_template)
    14. Add/Edit User -> view(role, department, location)
    
    """
    supporting = []

    # converting the str to the Enum type for comparisons
    entity_type = PermissionEntityType(entity_type)
    action = PermissionAction(action)

    supporting.append((entity_type, action))
    
    # Note : Below code is commented out due to RBAC implementation. will be removed in future.

    # # Rule 1: Add permission includes view permission
    # if action == PermissionAction.ADD:
    #     supporting.append((entity_type, PermissionAction.VIEW))
    
    # # Rule 2: Asset add/edit requires view access to related entities
    # if entity_type == PermissionEntityType.ASSET and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.extend([
    #         (PermissionEntityType.LOCATION, PermissionAction.VIEW),
    #         (PermissionEntityType.ASSET_CATEGORY, PermissionAction.VIEW),
    #         (PermissionEntityType.ASSET_STATUS, PermissionAction.VIEW),
    #         (PermissionEntityType.USER, PermissionAction.VIEW),
    #         (PermissionEntityType.MANUFACTURER, PermissionAction.VIEW),
    #         (PermissionEntityType.MODEL, PermissionAction.VIEW),
    #         (PermissionEntityType.DEPARTMENT, PermissionAction.VIEW),
    #         (PermissionEntityType.ASSET_CONDITION, PermissionAction.VIEW),
    #     ])
    
    # # Rule 3: Model add/edit requires manufacturer view
    # elif entity_type == PermissionEntityType.MODEL and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.append((PermissionEntityType.MANUFACTURER, PermissionAction.VIEW))
    
    # # Rule 4: Location add/edit requires site and user view
    # elif entity_type == PermissionEntityType.LOCATION and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.extend([
    #         (PermissionEntityType.SITE, PermissionAction.VIEW),
    #         (PermissionEntityType.USER, PermissionAction.VIEW)
    #     ])
    
    # # Rule 5: Department add/edit requires user view
    # elif entity_type == PermissionEntityType.DEPARTMENT and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.append((PermissionEntityType.USER, PermissionAction.VIEW))
    
    # # Rule 6: Supplier add/edit requires user view
    # elif entity_type == PermissionEntityType.SUPPLIER and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.append((PermissionEntityType.USER, PermissionAction.VIEW))
    
    # # Rule 7: Manufacturer add/edit requires user view
    # elif entity_type == PermissionEntityType.MANUFACTURER and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.append((PermissionEntityType.USER, PermissionAction.VIEW))

    # # Rule 8: Asset Transfer add/edit requires asset, department, location, and user view
    # elif entity_type == PermissionEntityType.ASSET_TRANSFER and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.extend([
    #         (PermissionEntityType.ASSET, PermissionAction.VIEW),
    #         (PermissionEntityType.DEPARTMENT, PermissionAction.VIEW),
    #         (PermissionEntityType.LOCATION, PermissionAction.VIEW),
    #         (PermissionEntityType.USER, PermissionAction.VIEW)
    #     ])

    # # Rule 9: Asset Disposal add/edit requires asset and user view
    # elif entity_type == PermissionEntityType.ASSET_DISPOSAL and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.extend([
    #         (PermissionEntityType.ASSET, PermissionAction.VIEW),
    #         (PermissionEntityType.USER, PermissionAction.VIEW)
    #     ])  

    # # Rule 10: Schedule add/edit requires asset, usergroup, activity_type, checklist_template, and cost_template view
    # elif entity_type == PermissionEntityType.SCHEDULE and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.extend([
    #         (PermissionEntityType.ASSET, PermissionAction.VIEW),
    #         (PermissionEntityType.USER_GROUP, PermissionAction.VIEW),
    #         (PermissionEntityType.ACTIVITY_TYPE, PermissionAction.VIEW),
    #         (PermissionEntityType.CHECKLIST_TEMPLATE, PermissionAction.VIEW),
    #         (PermissionEntityType.COST_TEMPLATE, PermissionAction.VIEW)
    #     ])

    # # Rule 11: Audit add/edit requires asset, user, location, category, department, status, and condition view
    # elif entity_type == PermissionEntityType.AUDIT and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.extend([
    #         (PermissionEntityType.ASSET, PermissionAction.VIEW),
    #         (PermissionEntityType.USER, PermissionAction.VIEW),
    #         (PermissionEntityType.LOCATION, PermissionAction.VIEW),
    #         (PermissionEntityType.ASSET_CATEGORY, PermissionAction.VIEW),
    #         (PermissionEntityType.DEPARTMENT, PermissionAction.VIEW),
    #         (PermissionEntityType.ASSET_STATUS, PermissionAction.VIEW),
    #         (PermissionEntityType.ASSET_CONDITION, PermissionAction.VIEW)
    #     ])

    # # Rule 12: Usergroup add/edit requires user view
    # elif entity_type == PermissionEntityType.USER_GROUP and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.append((PermissionEntityType.USER, PermissionAction.VIEW))

    # # Rule 13: Workflow view requires workflow_template view
    # elif entity_type == PermissionEntityType.WORKFLOW and action == PermissionAction.VIEW:
    #     supporting.append((PermissionEntityType.WORKFLOW_TEMPLATE, PermissionAction.VIEW))

    # # Rule 14: User add/edit requires role, department, and location view
    # elif entity_type == PermissionEntityType.USER and action in [PermissionAction.ADD, PermissionAction.EDIT]:
    #     supporting.extend([
    #         (PermissionEntityType.ROLE, PermissionAction.VIEW),
    #         (PermissionEntityType.DEPARTMENT, PermissionAction.VIEW),
    #         (PermissionEntityType.LOCATION, PermissionAction.VIEW)
    #     ])
    
    return supporting


class EntityTypeMapping(Enum):   # This class is depreciated and will be removed in future.
    """
    Enum for mapping entity types to their corresponding Django models.
    """

    ASSET = 'assets.Asset'
    USER = 'users.User'
    SITE = 'master.Site'
    LOCATION = 'master.Location'
    DEPARTMENT = 'company.Department'
    SUPPLIER = 'suppliers.Supplier'
    MANUFACTURER = 'manufacturers.Manufacturer'
    MODEL = 'master.Model'
    ASSET_CATEGORY = 'categories.AssetCategory'
    ASSET_STATUS = 'master.AssetStatus'
    ASSET_CONDITION = 'master.AssetCondition'
    COST_TEMPLATE = 'schedule.CostTemplate'
    CHECKLIST_TEMPLATE = 'schedule.ChecklistTemplate'
    ACTIVITY_TYPE = 'master.ActivityType'
    FLOOR_PLAN = 'floor_plans.FloorPlan'


    @classmethod
    def get_model_path(cls, entity_type: str) -> str:
        """
        Get model path for entity type.

        Args:
            entity_type: The entity type string

        Returns:
            str: Model path in format 'app_label.ModelName'
        """
        try:
            return cls[entity_type.upper()].value
        except KeyError:
            return None
        


COMMON_DOCUMENT_REQ_KEYS = [
    "documents",
    "images",
    "files",
    "attachments",
]
