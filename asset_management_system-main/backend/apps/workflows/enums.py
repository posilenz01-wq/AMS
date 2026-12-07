"""
Enum classes for the workflows app.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _


class EntityType(models.TextChoices):
    """
    Entity types for workflow templates.
    """
    LOCATION = 'location', _('Location')
    USER = 'user', _('User')
    ASSET = 'asset', _('Asset')
    ASSET_TRANSFER = 'asset_transfer', _('Asset Transfer')
    ASSET_DISPOSAL = 'asset_disposal', _('Asset Disposal')


class EventType(models.TextChoices):
    """
    Event types for workflow templates.
    """
    CREATE = 'create', _('Create')
    UPDATE = 'update', _('Update')
    DELETE = 'delete', _('Delete')
    # APPROVE = 'approve', _('Approve')
    # REJECT = 'reject', _('Reject')
    # ASSIGN = 'assign', _('Assign')
    # COMPLETE = 'complete', _('Complete')
    # CANCEL = 'cancel', _('Cancel')
    # CUSTOM = 'custom', _('Custom')

    @classmethod
    def get_choices_for_entity(cls, entity_type):
        """
        Get valid event types based on the entity type.
        """
        if entity_type in [EntityType.ASSET, EntityType.LOCATION, EntityType.USER]:
            return [
                cls.CREATE,
                cls.UPDATE,
                cls.DELETE,
            ]
        elif entity_type in [EntityType.ASSET_TRANSFER, EntityType.ASSET_DISPOSAL]:
            return [
                cls.CREATE,
            ]
        else:
            return []


class WorkflowPriority(models.IntegerChoices):
    """
    Priority levels for workflow templates.
    """
    LOW = 1, _('Low')
    MEDIUM = 2, _('Medium')
    HIGH = 3, _('High')
    CRITICAL = 4, _('Critical')


class ConditionOperator(models.TextChoices):
    """
    Operators for workflow conditions.
    """
    EQUALS = 'equals', _('Equals')
    NOT_EQUALS = 'not_equals', _('Not Equals')
    GREATER_THAN = 'greater_than', _('Greater Than')
    LESS_THAN = 'less_than', _('Less Than')
    GREATER_THAN_OR_EQUALS = 'greater_than_or_equals', _('Greater Than or Equals')
    LESS_THAN_OR_EQUALS = 'less_than_or_equals', _('Less Than or Equals')
    CONTAINS = 'contains', _('Contains')
    NOT_CONTAINS = 'not_contains', _('Not Contains')
    STARTS_WITH = 'starts_with', _('Starts With')
    ENDS_WITH = 'ends_with', _('Ends With')
    IN = 'in', _('In')
    NOT_IN = 'not_in', _('Not In')
    IS_NULL = 'is_null', _('Is Null')
    IS_NOT_NULL = 'is_not_null', _('Is Not Null')
    IS_EMPTY = 'is_empty', _('Is Empty')
    IS_NOT_EMPTY = 'is_not_empty', _('Is Not Empty')
    BETWEEN = 'between', _('Between')
    NOT_BETWEEN = 'not_between', _('Not Between')


class ApprovalMode(models.TextChoices):
    """
    Approval modes for approval levels.
    """
    USER_ROLE = 'user_role', _('User Role')
    SPECIFIC_USER = 'specific_user', _('Specific User')
    REPORTING_HIERARCHY = 'reporting_hierarchy', _('Reporting Hierarchy')


class ApprovalType(models.TextChoices):
    """
    Approval types for approval levels.
    """
    SEQUENTIAL = 'sequential', _('Sequential')
    PARALLEL = 'parallel', _('Parallel')
    CONDITIONAL = 'conditional', _('Conditional')


class SLATimeUnit(models.TextChoices):
    """
    Time units for SLA configuration.
    """
    MINUTES = 'minutes', _('Minutes')
    HOURS = 'hours', _('Hours')
    DAYS = 'days', _('Days')


class DelegationStatus(models.TextChoices):
    """
    Status options for approval delegation.
    """
    ACTIVE = 'active', _('Active')
    INACTIVE = 'inactive', _('Inactive')
    SCHEDULED = 'scheduled', _('Scheduled')


class EscalationTrigger(models.TextChoices):
    """
    Trigger types for approval escalation.
    """
    SLA_BREACH = 'sla_breach', _('SLA Breach')
    MANUAL = 'manual', _('Manual')
    REJECTION = 'rejection', _('Rejection')
    INACTIVITY = 'inactivity', _('Inactivity')
