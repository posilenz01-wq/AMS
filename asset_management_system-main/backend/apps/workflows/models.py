"""
Models for the workflows app.
"""

import json
import re
import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model

from apps.users.models import Role
from apps.core.models import BaseModel
from apps.workflows.enums import (
    EntityType, EventType, WorkflowPriority, ConditionOperator,
    ApprovalMode, ApprovalType, SLATimeUnit, DelegationStatus, EscalationTrigger
)
from apps.core.managers import CompanyManager

_UUID_RE = re.compile(
    r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
)


class WorkflowTemplate(BaseModel):
    """
    Model for workflow templates.
    """
    name = models.CharField(max_length=100, verbose_name=_("Name"))
    description = models.TextField(blank=True, verbose_name=_("Description"))
    event_type = models.CharField(
        max_length=50,
        choices=EventType.choices,
        verbose_name=_("Event Type")
        # default=EventType.CREATE
    )
    entity_type = models.CharField(
        max_length=50,
        choices=EntityType.choices,
        verbose_name=_("Entity Type"),
        # default=EntityType.ASSET,
        help_text=_("Type of entity this template applies to (e.g., 'Location', 'Asset', 'User')")
    )
    priority = models.IntegerField(
        choices=WorkflowPriority.choices,
        default=WorkflowPriority.MEDIUM,
        verbose_name=_("Priority")
    )
    is_deleted = models.BooleanField(_("Deleted"), default=False)
    is_system_template = models.BooleanField(default=False, help_text=_("Indicates if this is a system-provided template"), verbose_name=_("System Template"))
    version = models.CharField(max_length=20, default="1.0.0", help_text=_("Template version for tracking updates"), verbose_name=_("Version"))
    parent_template = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='derived_templates',
        verbose_name=_("Parent Template"),
        help_text=_("Reference to the parent template if this is a customized version")
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="workflow_templates",
        verbose_name=_("Company"),
        help_text=_("The company this workflow template belongs to")
    )

    objects = CompanyManager()
    
    class Meta:
        verbose_name = _('Workflow Template')
        verbose_name_plural = _('Workflow Templates')
        ordering = ['name', 'event_type', 'entity_type']

        constraints = [
            models.UniqueConstraint(
                fields=['company', 'name', 'event_type', 'entity_type'],
                condition=models.Q(is_deleted=False),
                name='unique_template_name_event_entity_not_deleted',
            )
        ]

        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["event_type"]),
            models.Index(fields=["entity_type"]),
            models.Index(fields=["is_deleted"]),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.entity_type} - {self.get_event_type_display()})"
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a workflow template is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['name']
    
    def clean(self):
        """
        Validate the workflow template.
        """
        # Check for duplicate workflow templates (now includes name in uniqueness)
        if self.event_type and self.entity_type and self.name:
            duplicate_exists = WorkflowTemplate.objects.exclude(pk=self.pk).filter(
                event_type=self.event_type,
                entity_type=self.entity_type,
                name=self.name
            ).exists()
            
            if duplicate_exists:
                raise ValidationError({
                    'name': _(f"A workflow template with name '{self.name}' for this configuration already exists.")
                })


class WorkflowRoleAssignment(BaseModel):
    """
    Model for workflow role assignments.
    """
    workflow_template = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.CASCADE,
        related_name='role_assignments',
        verbose_name=_("Workflow Template")
    )
    role = models.CharField(max_length=100, verbose_name=_("Role"))
    description = models.TextField(blank=True, verbose_name=_("Description"))
    
    class Meta:
        verbose_name = _('Workflow Role Assignment')
        verbose_name_plural = _('Workflow Role Assignments')
        unique_together = ('workflow_template', 'role')
    
    def __str__(self):
        return f"{self.workflow_template} - {self.role}"
    
    def clean(self):
        """
        Validate the workflow role assignment.
        """
        # Check if the role exists
        try:
            Role.objects.get(id=self.role)
        except (Role.DoesNotExist, ValueError):
            raise ValidationError({
                'role': _(f"Role with ID '{self.role}' does not exist.")
            })


class WorkflowCondition(BaseModel):
    """
    Model for workflow conditions.
    """
    workflow_template = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.CASCADE,
        related_name='conditions',
        verbose_name=_("Workflow Template")
    )
    field_name = models.CharField(max_length=100, verbose_name=_("Field Name"))
    operator = models.CharField(
        max_length=50,
        choices=ConditionOperator.choices,
        default=ConditionOperator.EQUALS,
        verbose_name=_("Operator")
    )
    value = models.TextField(blank=True, verbose_name=_("Value"))
    field_value = models.JSONField(
        blank=True, 
        null=True, 
        help_text=_("Structured value for the condition, used for complex data types"),
        verbose_name=_("Field Value")
        )
    
    class Meta:
        verbose_name = _('Workflow Condition')
        verbose_name_plural = _('Workflow Conditions')
    
    def __str__(self):
        if not self.field_value:
            return f"{self.workflow_template} - {self.field_name} {self.get_operator_display()}"
        return f"{self.workflow_template} - {self.field_name} {self.get_operator_display()} {self.field_value}"

    @staticmethod
    def references_value_q(value):
        """
        Q matching conditions that reference ``value``, whatever the operator.

        The condition evaluators read ``field_value``: a scalar for
        EQUALS / NOT_EQUALS, an array for IN / NOT_IN. ``value`` mirrors it as
        text (the id itself, or the JSON-encoded array for list operators) and is
        still matched for older single-value rows.

        Type and case sensitivity: matching is exact on ``str(value)``.
        ``field_value__contains`` only hits array elements stored as **strings**,
        and a UUID only matches in its canonical lowercase hyphenated form.
        ``save()`` normalises UUID strings to that form, so mixed-case input is
        found; ids stored as non-strings (e.g. raw ints) are not matched. All
        guarded master-data models use UUID primary keys.
        """
        value = str(value)
        return (
            models.Q(value=value)
            | models.Q(field_value=value)
            | models.Q(field_value__contains=[value])
        )

    @classmethod
    def referencing(cls, values, field_names=None, field_name_icontains=None):
        """
        Conditions that reference any of ``values`` (see ``references_value_q``),
        limited to active workflow templates.

        Narrow the field with ``field_names`` (exact names) or
        ``field_name_icontains`` (substring; used by guards that must also catch
        derived fields such as ``details[*].from_location`` or ``parent_asset``).

        Conditions of soft-deleted templates are ignored: those templates are
        hidden in the UI, so the user could never remove the reference.
        """
        values = list(values)
        if not values:
            return cls.objects.none()
        q = models.Q()
        for value in values:
            q |= cls.references_value_q(value)
        queryset = cls.objects.filter(q, workflow_template__is_deleted=False)
        if field_names is not None:
            queryset = queryset.filter(field_name__in=list(field_names))
        if field_name_icontains is not None:
            queryset = queryset.filter(field_name__icontains=field_name_icontains)
        return queryset

    @classmethod
    def is_referenced(cls, value, field_names=None, field_name_icontains=None):
        """True if an active workflow template has a condition referencing ``value``."""
        return cls.referencing(
            [value], field_names=field_names, field_name_icontains=field_name_icontains
        ).exists()

    @classmethod
    def referencing_template_names(cls, values, field_names=None, field_name_icontains=None):
        """
        Sorted names of the active workflow templates whose conditions reference
        any of ``values``. Used by delete guards to tell the user what to edit.
        """
        return list(
            cls.referencing(
                values, field_names=field_names, field_name_icontains=field_name_icontains
            )
            .values_list('workflow_template__name', flat=True)
            .distinct()
            .order_by('workflow_template__name')
        )

    @staticmethod
    def _normalize_uuid_str(item):
        """Lowercase a canonical (8-4-4-4-12) UUID string; return anything else unchanged."""
        if isinstance(item, uuid.UUID):
            return str(item)
        if isinstance(item, str) and _UUID_RE.match(item):
            return item.lower()
        return item

    def _normalize_ids(self):
        """
        Normalise what is stored so that the evaluators and the delete guards'
        exact-match lookups (``references_value_q``) see the same ids:

        - UUID references are stored in canonical lowercase form, however the
          client sent them.
        - An IN / NOT_IN condition written with its list only in ``value`` (JSON
          text) gets ``field_value`` filled from it. The UI always sends both,
          but the conditions API accepts either.
        """
        if (
            self.operator in (ConditionOperator.IN, ConditionOperator.NOT_IN)
            and self.field_value in (None, '', [])
            and isinstance(self.value, str)
        ):
            try:
                parsed = json.loads(self.value)
            except ValueError:
                parsed = None
            if isinstance(parsed, list):
                self.field_value = parsed

        norm = self._normalize_uuid_str
        if isinstance(self.field_value, list):
            self.field_value = [norm(item) for item in self.field_value]
        else:
            self.field_value = norm(self.field_value)

        if isinstance(self.value, str):
            stripped = self.value.strip()
            if stripped.startswith('['):
                # IN / NOT_IN mirror the list as JSON text in `value`
                try:
                    parsed = json.loads(stripped)
                except ValueError:
                    parsed = None
                if isinstance(parsed, list):
                    self.value = json.dumps([norm(item) for item in parsed])
            else:
                self.value = norm(self.value)

    def save(self, *args, **kwargs):
        self._normalize_ids()
        super().save(*args, **kwargs)

    def clean(self):
        """
        Validate the workflow condition.
        """
        # Import here to avoid circular imports
        from apps.workflows.services.field_service import FieldService
        
        # Check if the field exists for the entity type
        if self.workflow_template and self.workflow_template.entity_type:
            # get_fields_for_entity_type returns a dict grouped by field type;
            # flatten all groups into a single list of field names.
            fields_by_type = FieldService.get_fields_for_entity_type(self.workflow_template.entity_type)
            available_fields = [field['name'] for fields in fields_by_type.values() for field in fields]
            
            if self.field_name not in available_fields:
                raise ValidationError({
                    'field_name': _(f"Field '{self.field_name}' is not available for the entity type '{self.workflow_template.entity_type}'.")
                })
            
            # Check if the operator is valid for the field type
            field_type = FieldService.get_field_type(self.workflow_template.entity_type, self.field_name)   # Updated to use FieldService
            
            if not field_type:
                raise ValidationError({
                    'field_name': _(f"Field '{self.field_name}' does not have a recognised type.")
                })
            
            valid_operators = FieldService.get_valid_operators(field_type)   # Updated to use FieldService
            
            if self.operator not in valid_operators:
                raise ValidationError({
                    'operator': _(f"Operator '{self.operator}' is not valid for field type '{field_type}'.")
                })

            # Validate field_value shape based on operator
            list_operators = [ConditionOperator.IN, ConditionOperator.NOT_IN]
            if self.operator in list_operators:
                if not isinstance(self.field_value, list) or len(self.field_value) == 0:
                    raise ValidationError({
                        'field_value': _(
                            f"Operator '{self.operator}' requires field_value to be a non-empty list."
                        )
                    })
            else:
                if isinstance(self.field_value, list):
                    raise ValidationError({
                        'field_value': _(
                            f"Operator '{self.operator}' requires field_value to be a single value, not a list."
                        )
                    })


class ApprovalLevel(BaseModel):
    """
    Model for approval levels.
    """
    workflow_template = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.CASCADE,
        related_name='approval_levels',
        verbose_name=_("Workflow Template")
    )
    level = models.PositiveIntegerField(verbose_name=_("Level"))
    description = models.TextField(blank=True, verbose_name=_("Description"))
    approval_mode = models.CharField(
        max_length=50,
        choices=ApprovalMode.choices,
        default=ApprovalMode.USER_ROLE,
        verbose_name=_("Approval Mode")
    )
    approval_type = models.CharField(
        max_length=50,
        choices=ApprovalType.choices,
        default=ApprovalType.SEQUENTIAL,
        verbose_name=_("Approval Type")
    )
    user_role = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("User Role"))
    specific_user = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='approval_levels',
        verbose_name=_("Specific User")
    )
    reporting_level = models.PositiveIntegerField(blank=True, null=True, verbose_name=_("Reporting Level"))
    reminder_sla_value = models.PositiveIntegerField(blank=True, null=True, verbose_name=_("Reminder SLA Value"))
    reminder_sla_unit = models.CharField(
        max_length=20,
        choices=SLATimeUnit.choices,
        blank=True,
        null=True,
        verbose_name=_("Reminder SLA Unit")
    )
    escalation_sla_value = models.PositiveIntegerField(blank=True, null=True, verbose_name=_("Escalation SLA Value"))
    escalation_sla_unit = models.CharField(
        max_length=20,
        choices=SLATimeUnit.choices,
        blank=True,
        null=True,
        verbose_name=_("Escalation SLA Unit")
    )
    parallel_approvers_required = models.PositiveIntegerField(
        blank=True, 
        null=True,
        verbose_name=_("Parallel Approvers Required"),
        help_text=_("Number of approvers required for parallel approval. If null, all approvers are required.")
    )
    conditional_field = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Conditional Field"))
    conditional_operator = models.CharField(
        max_length=50,
        choices=ConditionOperator.choices,
        blank=True,
        null=True,
        verbose_name=_("Conditional Operator")
    )
    conditional_value = models.TextField(blank=True, null=True, verbose_name=_("Conditional Value"))
    modifiable_fields = models.JSONField(
        help_text=_("Modifiable Fields of form on workflow approval"),
        blank=True,
        null=True,
        verbose_name=_("Modifiable Fields")
    )
    approval_required = models.BooleanField(default=True, help_text=_("Whether approval is required for this level"), verbose_name=_("Approval Required"))
    
    class Meta:
        verbose_name = _('Approval Level')
        verbose_name_plural = _('Approval Levels')
        unique_together = ('workflow_template', 'level')
        ordering = ['workflow_template', 'level']
    
    def __str__(self):
        return f"{self.workflow_template} - Level {self.level}"
    
    def clean(self):
        """
        Validate the approval level.
        """
        # Validate approval mode specific fields
        if self.approval_mode == ApprovalMode.USER_ROLE and not self.user_role:
            raise ValidationError({
                'user_role': _("User role is required for User Role approval mode.")
            })
        
        if self.approval_mode == ApprovalMode.SPECIFIC_USER and not self.specific_user:
            raise ValidationError({
                'specific_user': _("Specific user is required for Specific User approval mode.")
            })

        if self.approval_mode == ApprovalMode.SPECIFIC_USER and self.workflow_template and self.specific_user:
            duplicate_specific_user_levels = ApprovalLevel.objects.filter(
                workflow_template=self.workflow_template,
                approval_mode=ApprovalMode.SPECIFIC_USER,
                specific_user=self.specific_user,
            ).exclude(pk=self.pk)

            if duplicate_specific_user_levels.exists():
                raise ValidationError({
                    'specific_user': _("This user is already assigned to another approval level in this workflow template.")
                })
        
        if self.approval_mode == ApprovalMode.REPORTING_HIERARCHY and not self.reporting_level:
            raise ValidationError({
                'reporting_level': _("Reporting level is required for Reporting Hierarchy approval mode.")
            })
        
        # Validate approval type specific fields
        if self.approval_type == ApprovalType.PARALLEL and self.parallel_approvers_required is None:
            raise ValidationError({
                'parallel_approvers_required': _("Number of required approvers must be specified for Parallel approval type.")
            })
        
        if self.approval_type == ApprovalType.CONDITIONAL and (
            not self.conditional_field or 
            not self.conditional_operator or 
            self.conditional_value is None
        ):
            raise ValidationError({
                'conditional_field': _("Conditional field, operator, and value are required for Conditional approval type.")
            })
        
        # Check for duplicate levels
        if self.workflow_template and self.level:
            existing_levels = ApprovalLevel.objects.filter(
                workflow_template=self.workflow_template,
                level=self.level
            ).exclude(pk=self.pk)
            
            if existing_levels.exists():
                raise ValidationError({
                    'level': _(f"Level {self.level} already exists for this workflow template.")
                })


class ApprovalDelegation(BaseModel):
    """
    Model for approval delegations.
    """
    delegator = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        related_name='delegated_approvals',
        verbose_name=_("Delegator")
    )
    delegate = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        related_name='received_delegations',
        verbose_name=_("Delegate")
    )
    workflow_template = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.CASCADE,
        related_name='delegations',
        blank=True,
        null=True,
        verbose_name=_("Workflow Template")
    )
    start_date = models.DateTimeField(verbose_name=_("Start Date"))
    end_date = models.DateTimeField(verbose_name=_("End Date"))
    status = models.CharField(
        max_length=20,
        choices=DelegationStatus.choices,
        default=DelegationStatus.SCHEDULED,
        verbose_name=_("Status")
    )
    reason = models.TextField(blank=True, verbose_name=_("Reason"))
    
    class Meta:
        verbose_name = _('Approval Delegation')
        verbose_name_plural = _('Approval Delegations')
    
    def __str__(self):
        return f"{self.delegator} to {self.delegate} ({self.get_status_display()})"
    
    def clean(self):
        """
        Validate the approval delegation.
        """
        # Check that the delegator and delegate are different users
        if self.delegator == self.delegate:
            raise ValidationError({
                'delegate': _("Delegator and delegate cannot be the same user.")
            })
        
        # Check that the start date is before the end date
        if self.start_date and self.end_date and self.start_date >= self.end_date:
            raise ValidationError({
                'end_date': _("End date must be after start date.")
            })
        
        # Check for overlapping delegations
        overlapping_delegations = ApprovalDelegation.objects.filter(
            delegator=self.delegator,
            status__in=[DelegationStatus.ACTIVE, DelegationStatus.SCHEDULED]
        ).exclude(pk=self.pk)
        
        if self.workflow_template:
            overlapping_delegations = overlapping_delegations.filter(
                workflow_template=self.workflow_template
            )
        
        for delegation in overlapping_delegations:
            if (
                (self.start_date <= delegation.end_date and self.end_date >= delegation.start_date) or
                (delegation.start_date <= self.end_date and delegation.end_date >= self.start_date)
            ):
                raise ValidationError({
                    'start_date': _("This delegation overlaps with an existing delegation.")
                })


class ApprovalEscalation(BaseModel):
    """
    Model for approval escalations.
    """
    approval_level = models.ForeignKey(
        ApprovalLevel,
        on_delete=models.CASCADE,
        related_name='escalations',
        verbose_name=_("Approval Level")
    )
    escalation_trigger = models.CharField(
        max_length=20,
        choices=EscalationTrigger.choices,
        default=EscalationTrigger.SLA_BREACH,
        verbose_name=_("Escalation Trigger")
    )
    escalation_sla_value = models.PositiveIntegerField(blank=True, null=True, verbose_name=_("Escalation SLA Value"))
    escalation_sla_unit = models.CharField(
        max_length=20,
        choices=SLATimeUnit.choices,
        blank=True,
        null=True,
        verbose_name=_("Escalation SLA Unit")
    )
    escalate_to_user = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        related_name='escalated_approvals',
        blank=True,
        null=True,
        verbose_name=_("Escalate To User")
    )
    escalate_to_role = models.CharField(max_length=100, blank=True, null=True, verbose_name=_("Escalate To Role"))
    escalate_to_reporting_level = models.PositiveIntegerField(blank=True, null=True, verbose_name=_("Escalate To Reporting Level"))
    notification_template = models.TextField(blank=True, verbose_name=_("Notification Template"))
    
    class Meta:
        verbose_name = _('Approval Escalation')
        verbose_name_plural = _('Approval Escalations')
    
    def __str__(self):
        return f"{self.approval_level} - {self.get_escalation_trigger_display()}"
    
    def clean(self):
        """
        Validate the approval escalation.
        """
        # Validate escalation trigger specific fields
        if self.escalation_trigger == EscalationTrigger.SLA_BREACH and (
            not self.escalation_sla_value or
            not self.escalation_sla_unit
        ):
            raise ValidationError({
                'escalation_sla_value': _("SLA value and unit are required for SLA Breach escalation trigger.")
            })
        
        # Validate that at least one escalation target is specified
        if not self.escalate_to_user and not self.escalate_to_role and not self.escalate_to_reporting_level:
            raise ValidationError({
                'escalate_to_user': _("At least one escalation target (user, role, or reporting level) must be specified.")
            })


# Import transaction models here (after all models above are defined) so Django's
# Phase 2 model discovery registers them without relying on signals or ready().
from apps.workflows.models_transaction import (  # noqa: E402, F401
    WorkflowTransaction,
    ApprovalTask,
    WorkflowTransactionHistory,
)

