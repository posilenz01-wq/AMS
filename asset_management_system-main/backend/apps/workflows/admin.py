"""
Admin configuration for the workflows app.
"""

from django.contrib import admin
from apps.workflows.models import (
    WorkflowTemplate, WorkflowRoleAssignment, WorkflowCondition, ApprovalLevel,
    ApprovalDelegation, ApprovalEscalation
)


@admin.register(WorkflowTemplate)
class WorkflowTemplateAdmin(admin.ModelAdmin):
    """
    Admin configuration for the WorkflowTemplate model.
    """
    list_display = ('name', 'entity_type', 'event_type', 'priority', 'created_by', 'created_at')
    list_filter = ('entity_type', 'event_type', 'created_at', 'updated_at')
    search_fields = ('name', 'description')
    readonly_fields = ('created_by', 'created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('name', 'description', 'entity_type', 'event_type', 'priority')
        }),
        ('Audit Information', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        """
        Override save_model to set created_by to the current user when creating a new object.
        
        Args:
            request: The HTTP request.
            obj: The object being saved.
            form: The form used to save the object.
            change: Whether this is a change to an existing object.
        """
        if not change:  # If creating a new object
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class WorkflowConditionInline(admin.TabularInline):
    """
    Inline admin for WorkflowCondition model.
    """
    model = WorkflowCondition
    extra = 1
    fields = ('field_name', 'operator', 'value')


@admin.register(WorkflowRoleAssignment)
class WorkflowRoleAssignmentAdmin(admin.ModelAdmin):
    """
    Admin configuration for the WorkflowRoleAssignment model.
    """
    list_display = ('workflow_template', 'role', 'created_at', 'updated_at')
    list_filter = ('workflow_template', 'role', 'created_at', 'updated_at')
    search_fields = ('workflow_template__name', 'role__name')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('workflow_template', 'role')
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(WorkflowCondition)
class WorkflowConditionAdmin(admin.ModelAdmin):
    """
    Admin configuration for the WorkflowCondition model.
    """
    list_display = ('workflow_template', 'field_name', 'operator', 'value', 'created_at')
    list_filter = ('workflow_template', 'operator', 'created_at')
    search_fields = ('workflow_template__name', 'field_name', 'value')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('workflow_template', 'field_name', 'operator', 'value')
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ApprovalLevel)
class ApprovalLevelAdmin(admin.ModelAdmin):
    """
    Admin configuration for the ApprovalLevel model.
    """
    list_display = ('workflow_template', 'level', 'approval_mode', 'approval_type', 'user_role', 'reporting_level', 'reminder_sla_value', 'reminder_sla_unit', 'description', 'created_at')
    list_filter = ('workflow_template', 'level', 'approval_mode', 'approval_type', 'user_role', 'reminder_sla_unit', 'created_at')
    search_fields = ('workflow_template__name', 'description', 'user_role__name')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('workflow_template', 'level', 'description')
        }),
        ('Approval Configuration', {
            'fields': ('approval_mode', 'approval_type', 'user_role', 'specific_user', 'reporting_level'),
            'description': 'Configure how approvals are assigned for this level.'
        }),
        ('Reminder SLA Configuration', {
            'fields': ('reminder_sla_value', 'reminder_sla_unit'),
            'description': 'Configure reminder Service Level Agreements for this approval level.'
        }),
        ('Parallel Approval Configuration', {
            'fields': ('parallel_approvers_required',),
            'description': 'Configure parallel approval requirements.',
            'classes': ('collapse',),
        }),
        ('Conditional Approval Configuration', {
            'fields': ('conditional_field', 'conditional_operator', 'conditional_value'),
            'description': 'Configure conditional approval rules.',
            'classes': ('collapse',),
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ApprovalDelegation)
class ApprovalDelegationAdmin(admin.ModelAdmin):
    """
    Admin configuration for the ApprovalDelegation model.
    """
    list_display = ('delegator', 'delegate', 'workflow_template', 'status', 'start_date', 'end_date', 'created_at')
    list_filter = ('status', 'workflow_template', 'start_date', 'end_date', 'created_at')
    search_fields = ('delegator__username', 'delegator__email', 'delegate__username', 'delegate__email', 'workflow_template__name')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('delegator', 'delegate', 'workflow_template')
        }),
        ('Schedule', {
            'fields': ('start_date', 'end_date', 'status'),
            'description': 'Configure when the delegation is active.'
        }),
        ('Additional Information', {
            'fields': ('reason',),
            'classes': ('collapse',),
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ApprovalEscalation)
class ApprovalEscalationAdmin(admin.ModelAdmin):
    """
    Admin configuration for the ApprovalEscalation model.
    """
    list_display = ('approval_level', 'escalation_trigger', 'escalate_to_user', 'escalate_to_role', 'escalate_to_reporting_level', 'created_at')
    list_filter = ('escalation_trigger', 'approval_level__workflow_template', 'created_at')
    search_fields = ('approval_level__workflow_template__name', 'escalate_to_user__username', 'escalate_to_role')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('approval_level', 'escalation_trigger')
        }),
        ('SLA Configuration', {
            'fields': ('escalation_sla_value', 'escalation_sla_unit'),
            'description': 'Configure SLA for escalation trigger.',
            'classes': ('collapse',),
        }),
        ('Escalation Target', {
            'fields': ('escalate_to_user', 'escalate_to_role', 'escalate_to_reporting_level'),
            'description': 'Configure who receives the escalation.'
        }),
        ('Notification', {
            'fields': ('notification_template',),
            'description': 'Configure the notification message for escalation.',
            'classes': ('collapse',),
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )