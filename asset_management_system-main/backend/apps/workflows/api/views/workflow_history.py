"""
API views for workflow transaction history.
"""

from rest_framework import generics
from django.shortcuts import get_object_or_404
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.workflows.models_transaction import WorkflowTransaction, WorkflowTransactionHistory
from apps.workflows.api.serializers.workflow_history_serializers import WorkflowTransactionHistorySerializer
from apps.workflows.permissions import HasWorkflowViewPermission



class WorkflowTransactionHistoryView(generics.ListAPIView):
    """
    API view for retrieving workflow transaction history.
    
    Returns a paginated list of all history entries for a specific workflow transaction.
    """
    permission_classes = [HasWorkflowViewPermission]
    serializer_class = WorkflowTransactionHistorySerializer
    
    
    @swagger_auto_schema(
        operation_description="Get the history of a workflow transaction",
        operation_summary="Workflow Transaction History",
        manual_parameters=[
            openapi.Parameter(
                'transaction_id',
                openapi.IN_PATH,
                description="UUID of the workflow transaction",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True
            )
        ],
        responses={
            200: openapi.Response(
                description="List of workflow transaction history entries",
                schema=WorkflowTransactionHistorySerializer(many=True)
            ),
            404: "Workflow transaction not found"
        }
    )
    def get(self, request, *args, **kwargs):
        """
        Get the history of a workflow transaction.
        """
        return super().get(request, *args, **kwargs)
    
    def get_queryset(self):
        """
        Filter history entries for the specified workflow transaction.
        """
        transaction_id = self.kwargs.get('transaction_id')
        transaction = get_object_or_404(WorkflowTransaction, id=transaction_id)
        
        # Get all history entries for this transaction, ordered by action_date (newest first)
        return WorkflowTransactionHistory.objects.filter(
            workflow_transaction=transaction
        ).order_by('-action_date')