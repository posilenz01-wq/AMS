"""
Serializers for workflow transactions.
"""

from rest_framework import serializers
from django.utils.translation import gettext_lazy as _
from apps.core.utils.mixins import ReadOnlySerializerMixin

from apps.workflows.models_transaction import WorkflowTransaction
from apps.workflows.models import WorkflowTemplate


class WorkflowTransactionCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating workflow transactions.
    """
    workflow_template = serializers.PrimaryKeyRelatedField(
        queryset=WorkflowTemplate.objects.all()
    )
    form_data = serializers.JSONField()
    reference_object_type = serializers.CharField(required=True)
    reference_object_id = serializers.CharField(required=False, allow_null=True)

    class Meta:
        model = WorkflowTransaction
        fields = [
            'workflow_template', 
            'form_data', 
            'reference_object_type', 
            'reference_object_id'
        ]

    def create(self, validated_data):
        # Get the user from the request if available
        if 'request' in self.context and hasattr(self.context['request'], 'user'):
            user = self.context['request'].user
            if user and user.is_authenticated:
                validated_data['initiator'] = user
        
        # Create the workflow transaction
        transaction = WorkflowTransaction.objects.create(**validated_data)
        
        return transaction


class WorkflowTransactionBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Docstring for WorkflowTransactionBasicInfoSerializer
    """
    ref_object_type = serializers.SerializerMethodField()
    ref_object_id = serializers.SerializerMethodField()

    class Meta:
        model = WorkflowTransaction
        fields = "__all__"
        # exclude = ['reference_object']  # GenericForeignKey – not DRF-serializable

    def get_ref_object_type(self, obj):
        return obj.ref_object_type.model if obj.ref_object_type else None

    def get_ref_object_id(self, obj):
        return str(obj.ref_object_id) if obj.ref_object_id else None


class WorkflowTransactionDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for workflow transaction details.
    """
    initiator = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    workflow_template = serializers.SerializerMethodField()
    ref_object_type = serializers.SerializerMethodField()
    ref_object_id = serializers.SerializerMethodField()

    class Meta:
        model = WorkflowTransaction
        fields = [
            'id',
            'transaction_id',
            'workflow_template',
            'initiator',
            'status',
            'status_display',
            'current_approval_level',
            'form_data',
            'reference_object_type',
            'reference_object_id',
            'ref_object_id',
            'ref_object_type',
            'submission_date',
            'estimated_completion_date',
            'completion_date'
        ]
        read_only_fields = fields

    def get_initiator(self, obj):
        return {
            'id': obj.initiator.id,
            'name': f"{obj.initiator.first_name} {obj.initiator.last_name}".strip()
        }

    def get_workflow_template(self, obj):
        return {
            'id': obj.workflow_template.id,
            'name': obj.workflow_template.name
        }

    def get_ref_object_type(self, obj):
        return obj.ref_object_type.model if obj.ref_object_type else None

    def get_ref_object_id(self, obj):
        return str(obj.ref_object_id) if obj.ref_object_id else None


class WorkflowTransactionListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing workflow transactions.
    """
    name = serializers.SerializerMethodField()
    initiator = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    workflow_template = serializers.SerializerMethodField()
    ref_object_type = serializers.SerializerMethodField()
    ref_object_id = serializers.SerializerMethodField()

    class Meta:
        model = WorkflowTransaction
        fields = [
            'id',
            'transaction_id',
            'name',
            'workflow_template',
            'initiator',
            'status',
            'status_display',
            'current_approval_level',
            'reference_object_type',
            'reference_object_id',
            'ref_object_id',
            'ref_object_type',
            'submission_date',
            'estimated_completion_date',
            'completion_date'
        ]
        read_only_fields = fields

    def get_name(self, obj):
        name = obj.form_data.get('name') or obj.form_data.get('asset_name') or obj.form_data.get('first_name')
        return name

    def get_initiator(self, obj):
        return {
            'id': obj.initiator.id,
            'name': f"{obj.initiator.first_name} {obj.initiator.last_name}".strip()
        }

    def get_workflow_template(self, obj):
        return {
            'id': obj.workflow_template.id,
            'name': obj.workflow_template.name
        }

    def get_ref_object_type(self, obj):
        return obj.ref_object_type.model if obj.ref_object_type else None

    def get_ref_object_id(self, obj):
        return str(obj.ref_object_id) if obj.ref_object_id else None