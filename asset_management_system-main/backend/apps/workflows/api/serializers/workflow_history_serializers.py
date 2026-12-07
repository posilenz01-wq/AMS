"""
Serializers for workflow transaction history.
"""

from rest_framework import serializers

from apps.workflows.models_transaction import WorkflowTransactionHistory
from apps.users.serializers import UserDropDownSerializer


class WorkflowTransactionHistorySerializer(serializers.ModelSerializer):
    """
    Serializer for workflow transaction history.
    """
    user = UserDropDownSerializer(source='user', read_only=True)
    
    class Meta:
        model = WorkflowTransactionHistory
        fields = [
            'id',
            'workflow_transaction',
            'action_type',
            'action_date',
            'user',
            'approval_level',
            'comments',
            'metadata'
        ]
        read_only_fields = fields
