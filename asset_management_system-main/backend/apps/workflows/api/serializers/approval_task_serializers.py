"""
Serializers for approval tasks.
"""

from rest_framework import serializers
from django.utils.translation import gettext_lazy as _

from apps.workflows.models_transaction import ApprovalTask, WorkflowTransaction


class ApprovalTaskListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing approval tasks.
    """
    workflow_transaction = serializers.SerializerMethodField()
    approval_level = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_overdue = serializers.SerializerMethodField()
    
    class Meta:
        model = ApprovalTask
        fields = [
            'id',
            'workflow_transaction',
            'approval_level',
            'assigned_to_user',
            'assigned_to_role',
            'status',
            'status_display',
            'comments',
            'assigned_date',
            'due_date',
            'completed_date',
            'is_overdue'
        ]
        read_only_fields = fields
    
    def get_workflow_transaction(self, obj):
        transaction = obj.workflow_transaction
        name = transaction.form_data.get('name') or transaction.form_data.get('asset_name') or transaction.form_data.get('first_name')
        return {
            'id': transaction.id,
            'transaction_id': transaction.transaction_id,
            'form_name': transaction.workflow_template.name,
            'name': name,
            'category': transaction.workflow_template.entity_type,
            'event_type': transaction.workflow_template.event_type,
            'initiated_date': transaction.submission_date,
            'initiated_by': {
                'id': transaction.initiator.id,
                'name': f"{transaction.initiator.first_name} {transaction.initiator.last_name}".strip()
            }
        }
    
    def get_approval_level(self, obj):
        level = obj.approval_level
        return {
            'level_number': level.level,
            'description': level.description,
            'approval_mode': level.approval_mode
        }
    
    def get_is_overdue(self, obj):
        if obj.due_date and obj.status == 'pending':
            from django.utils import timezone
            return obj.due_date < timezone.now()
        return False


class ApprovalTaskDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for approval task details.
    """
    workflow_transaction = serializers.SerializerMethodField()
    approval_level = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    assigned_to_user = serializers.SerializerMethodField()
    completed_by = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()
    
    class Meta:
        model = ApprovalTask
        fields = [
            'id',
            'workflow_transaction',
            'approval_level',
            'assigned_to_user',
            'assigned_to_role',
            'status',
            'status_display',
            'comments',
            'assigned_date',
            'due_date',
            'completed_date',
            'completed_by',
            'is_current',
            'is_overdue'
        ]
        read_only_fields = fields
    
    def get_workflow_transaction(self, obj):
        transaction = obj.workflow_transaction
        return {
            'id': transaction.id,
            'transaction_id': transaction.transaction_id,
            'form_name': transaction.workflow_template.name,
            'category': transaction.workflow_template.entity_type,
            'event_type': transaction.workflow_template.event_type,
            'initiated_date': transaction.submission_date,
            'initiated_by': {
                'id': transaction.initiator.id,
                'name': f"{transaction.initiator.first_name} {transaction.initiator.last_name}".strip()
            },
            'form_data': transaction.form_data
        }
    
    def get_approval_level(self, obj):
        level = obj.approval_level
        return {
            'level_number': level.level,
            'description': level.description,
            'approval_mode': level.approval_mode,
            'approval_type': level.approval_type
        }
    
    def get_assigned_to_user(self, obj):
        if obj.assigned_to_user:
            return {
                'id': obj.assigned_to_user.id,
                'name': f"{obj.assigned_to_user.first_name} {obj.assigned_to_user.last_name}".strip()
            }
        return None
    
    def get_completed_by(self, obj):
        if obj.completed_by:
            return {
                'id': obj.completed_by.id,
                'name': f"{obj.completed_by.first_name} {obj.completed_by.last_name}".strip()
            }
        return None
    
    def get_is_overdue(self, obj):
        if obj.due_date and obj.status == 'pending':
            from django.utils import timezone
            return obj.due_date < timezone.now()
        return False


class ApprovalActionSerializer(serializers.Serializer):
    """
    Serializer for approval actions (approve/reject).
    """
    comments = serializers.CharField(required=False, allow_blank=True)


# Most approval tasks that can be approved / rejected in one bulk request. Each task runs its own
# transaction (workflow advance, entity update, notifications), so the batch is kept small.
# Keep in sync with BULK_ACTION_MAX_TASKS in frontend/src/config/constants.ts.
BULK_ACTION_MAX_TASKS = 25


class ApprovalTaskBulkApproveSerializer(serializers.Serializer):
    """
    Serializer for approving several approval tasks at once.
    The same optional comment is saved on every selected task.
    """
    ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False,
        max_length=BULK_ACTION_MAX_TASKS,
        error_messages={
            'max_length': _("You can select up to {max_length} tasks at a time."),
        }
    )
    comments = serializers.CharField(required=False, allow_blank=True)


class ApprovalTaskBulkRejectSerializer(ApprovalTaskBulkApproveSerializer):
    """
    Serializer for rejecting several approval tasks at once.
    The same rejection reason (required) is saved on every selected task.
    """
    comments = serializers.CharField(
        trim_whitespace=True,
        error_messages={
            'required': _("Comments are required for rejection."),
            'blank': _("Comments are required for rejection."),
        }
    )


class ApprovalTaskReassignSerializer(serializers.Serializer):
    """
    Serializer for reassigning approval tasks to a user or a role (exactly one).
    """
    assigned_to_user = serializers.UUIDField(required=False, allow_null=True)
    assigned_to_role = serializers.UUIDField(required=False, allow_null=True)
    reason = serializers.CharField(trim_whitespace=True)

    def validate(self, data):
        if bool(data.get('assigned_to_user')) == bool(data.get('assigned_to_role')):
            raise serializers.ValidationError(_("Select either a user or a role to reassign the task to."))
        return data


class ApprovalTaskCancelSerializer(serializers.Serializer):
    """
    Serializer for cancelling the workflow of an approval task.
    """
    comments = serializers.CharField(required=False, allow_blank=True)
