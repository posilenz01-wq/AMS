"""
API views for workflow transactions.
"""

import logging
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, NotFound
from django.utils.translation import gettext_lazy as _
from drf_yasg.utils import swagger_auto_schema

from apps.multi_tenancy import transaction

from apps.core.permissions.role_permissions import DenyApplicationAccess

from apps.workflows.models_transaction import (
    WorkflowTransaction,
    WorkflowTransactionHistory,
)
from apps.workflows.api.serializers.workflow_transaction_serializers import (
    WorkflowTransactionCreateSerializer,
    WorkflowTransactionDetailSerializer,
    WorkflowTransactionListSerializer
)
from apps.workflows.services.approval_action_service import ApprovalActionService
from apps.workflows.services.workflow_status_service import WorkflowStatusService
from apps.workflows.services.form_data_validator import WorkflowFormDataValidator
from apps.workflows.services.modifiable_fields_service import ModifiableFieldsService

from apps.core.pagination import StandardResultsSetPagination
from apps.workflows.permissions import (
    HasWorkflowViewPermission
)
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)

logger = logging.getLogger(__name__)

class WorkflowTransactionListCreateView(generics.ListCreateAPIView):
    """
    API view for listing and creating workflow transactions.
    """
    permission_classes = [HasWorkflowViewPermission]
    pagination_class = StandardResultsSetPagination
    table_config_name = "workflow_transaction"
    filter_backends = [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]

    def get_permissions(self):
        if self.request.method == 'GET':
            self.permission_classes = [HasWorkflowViewPermission]
        elif self.request.method == 'POST':
            self.permission_classes = [DenyApplicationAccess]   # check and remove the entire create process, until that permission is removed
        return super().get_permissions()

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return WorkflowTransactionCreateSerializer
        return WorkflowTransactionListSerializer
    
    def get_queryset(self):
        """
        Filter transactions based on query parameters.

        When ?cf=true is present, filtering and ordering are handled entirely by
        RuntimeDjangoFilterBackend / RuntimeOrderingBackend.  The manual ORM
        filters below are skipped to avoid conflicting with the GC path.
        """
        user = self.request.user
        queryset = WorkflowTransaction.objects.all()

        # GC path: RuntimeDjangoFilterBackend takes over — skip manual filters.
        if self.request.query_params.get('cf'):
            return queryset.order_by('-submission_date')

        # Legacy path: manual ORM filtering for existing non-cf callers.
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        template_filter = self.request.query_params.get('template')
        if template_filter:
            queryset = queryset.filter(workflow_template_id=template_filter)

        entity_type_filter = self.request.query_params.get('entity_type')
        if entity_type_filter:
            queryset = queryset.filter(reference_object_type=entity_type_filter)

        # Filter by initiator if requested
        initiator_filter = self.request.query_params.get('initiator')
        if initiator_filter == 'me':
            queryset = queryset.filter(initiator=user)

        return queryset.order_by('-submission_date')
    
    def create(self, request, *args, **kwargs):
        """
        Create a new workflow transaction.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Create the workflow transaction
        transaction = serializer.save()
        
        # Create the initial approval tasks
        ApprovalActionService._create_approval_tasks(
            transaction, 
            transaction.workflow_template.approval_levels.filter(level=1).first()
        )
        
        # Return the transaction details
        response_serializer = WorkflowTransactionDetailSerializer(transaction)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class WorkflowTransactionDetailView(generics.RetrieveDestroyAPIView):
    """
    API view for retrieving and deleting workflow transaction details.

    retrieve:
        Get detailed information about a workflow transaction.

    destroy:
        Delete a workflow transaction.
        Only pending or rejected transactions can be deleted.
        Only admins, the transaction initiator, or users with explicit permission can delete transactions.

    Form-data edits live on a dedicated endpoint — see
    ``WorkflowTransactionFormDataView`` (PATCH /workflow-transactions/<id>/form-data/).
    PUT/PATCH are intentionally not exposed here.
    """
    permission_classes = [HasWorkflowViewPermission]
    serializer_class = WorkflowTransactionDetailSerializer
    queryset = WorkflowTransaction.objects.all()

    def get_permissions(self):
        if self.request.method == 'GET':
            self.permission_classes = [HasWorkflowViewPermission]
        elif self.request.method == 'DELETE':
            self.permission_classes = [DenyApplicationAccess]
        return super().get_permissions()

    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve workflow transaction details.
        """
        try:
            instance = self.get_object()
            
            # Use the workflow status service to get detailed information
            transaction_details = WorkflowStatusService.get_workflow_transaction_details(instance.id)
            
            return Response(transaction_details)
        except WorkflowTransaction.DoesNotExist:
            raise NotFound("Workflow transaction not found")
        except Exception as e:
            logger.error(f"Error retrieving workflow transaction: {str(e)}")
            raise

    @swagger_auto_schema(
        operation_description="Delete a workflow transaction",
        responses={
            204: "No Content - Transaction deleted successfully",
            400: "Bad Request - Transaction cannot be deleted",
            403: "Forbidden - User does not have permission",
            404: "Not Found - Transaction not found"
        }
    )
    def destroy(self, request, *args, **kwargs):
        """
        Delete a workflow transaction.
        
        Only pending or rejected transactions can be deleted.
        Only admins, the transaction initiator, or users with explicit permission can delete transactions.
        """
        try:
            instance = self.get_object()
            
            # Check if transaction can be deleted
            if instance.status not in ['pending', 'rejected']:
                raise ValidationError("Only pending or rejected transactions can be deleted")
            
            # Store transaction ID for logging
            transaction_id = instance.transaction_id
            
            # Delete the transaction
            instance.delete()
            
            # Log the deletion
            logger.info(f"Workflow transaction {transaction_id} deleted by user {request.user.id}")
            
            return Response(status=status.HTTP_204_NO_CONTENT)
        except WorkflowTransaction.DoesNotExist:
            raise NotFound("Workflow transaction not found")
        except Exception as e:
            logger.error(f"Error deleting workflow transaction: {str(e)}")
            raise


class WorkflowTransactionFormDataView(generics.GenericAPIView):
    """
    Dedicated endpoint for editing a workflow transaction's ``form_data``.

    Why a separate endpoint
    -----------------------
    Form-data editing has its own concerns — modifiable-fields enforcement,
    full entity-serializer validation, and history audit — that should not be
    mixed with the detail view's retrieve/destroy responsibilities. Keeping it
    isolated also makes the "what can change on a transaction" surface explicit:
    only ``form_data`` mutates through this endpoint, nothing else.

    Method
    ------
    PATCH /workflow-transactions/<uuid:pk>/form-data/
        Body: ``{ "form_data": { ... } }``

    Pipeline
    --------
    1. Resolve the transaction's current ``ApprovalLevel``.
    2. Enforce ``ApprovalLevel.modifiable_fields`` against the diff.
    3. Run full entity-serializer validation on the new ``form_data``.
    4. Persist ``form_data`` and write a ``WorkflowTransactionHistory`` row.
    Steps 3–4 run inside a single ``transaction.atomic()``.
    """
    permission_classes = [HasWorkflowViewPermission]
    serializer_class = WorkflowTransactionDetailSerializer
    queryset = WorkflowTransaction.objects.all()

    @swagger_auto_schema(
        operation_description="Edit a workflow transaction's form_data with validation, modifiable-field enforcement, and history audit.",
        request_body=None,
        responses={
            200: "Form data updated",
            400: "Validation error",
            403: "Field not permitted at this approval level",
            404: "Workflow transaction not found",
        },
        tags=['workflows'],
    )
    def patch(self, request, *args, **kwargs):
        user = request.user
        workflow_transaction = self.get_object()

        if 'form_data' not in request.data:
            raise ValidationError({"form_data": _("form_data is required.")})

        old_form_data = workflow_transaction.form_data or {}
        new_form_data = request.data['form_data']

        approval_level = self._get_current_approval_level(workflow_transaction)

        changed_fields = ModifiableFieldsService.assert_only_modifiable_changed(
            old_form_data, new_form_data, approval_level
        )

        if not changed_fields:
            serializer = self.get_serializer(workflow_transaction)
            return Response(
                {"message": "No changes detected.", "data": serializer.data},
                status=status.HTTP_200_OK,
            )

        entity_type = workflow_transaction.workflow_template.entity_type
        event_type = workflow_transaction.workflow_template.event_type
        WorkflowFormDataValidator.validate(
            entity_type=entity_type,
            event_type=event_type,
            form_data=new_form_data,
            reference_object=workflow_transaction.reference_object,
            user=user,
        )

        with transaction.atomic():
            workflow_transaction.form_data = new_form_data
            workflow_transaction.updated_by = user
            workflow_transaction.save(update_fields=["form_data", "updated_at", "updated_by"])

            WorkflowTransactionHistory.log_form_data_edit(
                workflow_transaction=workflow_transaction,
                user=user,
                approval_level=approval_level,
                old_form_data=old_form_data,
                new_form_data=new_form_data,
                changed_fields=changed_fields,
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
            )

        serializer = self.get_serializer(workflow_transaction)
        return Response(
            {
                "message": "Form data updated.",
                "data": serializer.data,
                "changed_fields": changed_fields,
            },
            status=status.HTTP_200_OK,
        )

    @staticmethod
    def _get_current_approval_level(workflow_transaction):
        """Return the ApprovalLevel matching the transaction's current level."""
        return (
            workflow_transaction.workflow_template.approval_levels
            .filter(level=workflow_transaction.current_approval_level)
            .first()
        )