"""
API views for approval tasks.
"""

import logging
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from django.utils.translation import gettext_lazy as _
from django.db.models import Q
from jose import jwt
from apps.core.pagination import StandardResultsSetPagination
from apps.core.permissions.role_permissions import IsAuthenticated
from apps.core.company_context import get_current_company_id
from apps.multi_tenancy import transaction
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)

from apps.workflows.models_transaction import ApprovalTask
from apps.workflows.api.serializers.approval_task_serializers import (
    ApprovalTaskListSerializer,
    ApprovalTaskDetailSerializer,
    ApprovalTaskReassignSerializer,
    ApprovalTaskCancelSerializer,
    ApprovalActionSerializer,
    ApprovalTaskBulkApproveSerializer,
    ApprovalTaskBulkRejectSerializer
)
from apps.workflows.services.approval_task_service import ApprovalTaskService
from apps.workflows.services.approval_action_service import ApprovalActionService
from apps.workflows.models_transaction import ApprovalStatus
from apps.workflows.permissions import (
    HasWorkflowViewPermission,
    HasWorkflowOverridePermission,
    has_override_task_permission,
)

logger = logging.getLogger(__name__)


def extract_role_from_token(request):
    """
    Extract role information from the bearer token.
    
    Args:
        request: The request object.
        
    Returns:
        dict: A dictionary containing role information:
            - role_ids: List of role IDs
            - has_admin_role: Boolean indicating if user has Admin role
            - has_approver_role: Boolean indicating if user has Approver role
    """
    role_info = {
        'role_ids': [],
        'has_admin_role': False,
        'has_approver_role': False
    }
    
    auth_header = request.META.get('HTTP_AUTHORIZATION', '')
    if auth_header.startswith('Bearer '):
        token = auth_header.split(' ')[1]
        try:
            # Get the unverified header to check the algorithm
            unverified_header = jwt.get_unverified_header(token)
            
            # Decode the token payload without verification
            # This is safe because we're only using it to extract role information
            # that will be validated against the database
            payload = jwt.get_unverified_claims(token)
            
            # Extract roles from the token
            roles = payload.get('roles', [])
            logger = logging.getLogger(__name__)
            
            for role in roles:
                role_id = role.get('id')
                role_name = role.get('name')
                role_type = role.get('role_type')
                
                if role_id:
                    role_info['role_ids'].append(role_id)
                
                # Check for admin or approver roles
                if role_name == 'Admin' or role_type == 'admin':
                    role_info['has_admin_role'] = True
                    logger.info(f"Found Admin role: {role_id}")
                
                if role_name == 'Approver':
                    role_info['has_approver_role'] = True
                    logger.info(f"Found Approver role: {role_id}")
            
            logger.info(f"Extracted roles: {role_info}")
        except Exception as e:
            logger = logging.getLogger(__name__)
            logger.error(f"Error extracting roles from token: {str(e)}")
    
    return role_info


class ApprovalTaskListView(generics.ListAPIView):
    """
    API view for listing approval tasks.
    """
    permission_classes = [HasWorkflowViewPermission]
    serializer_class = ApprovalTaskListSerializer
    pagination_class = StandardResultsSetPagination
    table_config_name = "approval_task"
    filter_backends = [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]

    # Add Swagger tags to ensure this endpoint appears under "workflows" section
    swagger_tags = ['workflows']
    
    @swagger_auto_schema(
        operation_description="List approval tasks with optional filtering",
        manual_parameters=[
            openapi.Parameter(
                name='status',
                in_=openapi.IN_QUERY,
                description='Filter tasks by status (e.g., pending, approved, rejected)',
                type=openapi.TYPE_STRING,
                required=False
            ),
            openapi.Parameter(
                name='page',
                in_=openapi.IN_QUERY,
                description='Page number for pagination',
                type=openapi.TYPE_INTEGER,
                required=False
            ),
            openapi.Parameter(
                name='page_size',
                in_=openapi.IN_QUERY,
                description='Number of items per page',
                type=openapi.TYPE_INTEGER,
                required=False
            ),
            openapi.Parameter(
                name='form_name',
                in_=openapi.IN_QUERY,
                description='Filter by workflow template name',
                type=openapi.TYPE_STRING,
                required=False
            ),
            openapi.Parameter(
                name='category',
                in_=openapi.IN_QUERY,
                description='Filter by entity type category',
                type=openapi.TYPE_STRING,
                required=False
            ),
            openapi.Parameter(
                name='event_type',
                in_=openapi.IN_QUERY,
                description='Filter by event type',
                type=openapi.TYPE_STRING,
                required=False
            ),
            openapi.Parameter(
                name='initiated_by',
                in_=openapi.IN_QUERY,
                description='Filter by initiator name',
                type=openapi.TYPE_STRING,
                required=False
            ),
            openapi.Parameter(
                name='date_from',
                in_=openapi.IN_QUERY,
                description='Filter by submission date (from)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False
            ),
            openapi.Parameter(
                name='date_to',
                in_=openapi.IN_QUERY,
                description='Filter by submission date (to)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False
            ),
            openapi.Parameter(
                name='template',
                in_=openapi.IN_QUERY,
                description='Filter by workflow template ID',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=False
            ),
            openapi.Parameter(
                name='entity_type',
                in_=openapi.IN_QUERY,
                description='Filter by entity type',
                type=openapi.TYPE_STRING,
                required=False
            ),
            openapi.Parameter(
                name='transaction_id',
                in_=openapi.IN_QUERY,
                description='Filter by transaction ID (partial match)',
                type=openapi.TYPE_STRING,
                required=False
            ),
            openapi.Parameter(
                name='completed_date_from',
                in_=openapi.IN_QUERY,
                description='Filter by completion date (from)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False
            ),
            openapi.Parameter(
                name='completed_date_to',
                in_=openapi.IN_QUERY,
                description='Filter by completion date (to)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False
            ),
            openapi.Parameter(
                name='ordering',
                in_=openapi.IN_QUERY,
                description='Order by field (prefix with - for descending). e.g. ordering=-assigned_date',
                type=openapi.TYPE_STRING,
                required=False
            ),
        ],
        tags=['workflows'],
    )
    def get(self, request, *args, **kwargs):
        print("******************!*******************")
        return super().get(request, *args, **kwargs)
    
    def get_queryset(self):
        """
        Filter tasks based on query parameters and user permissions.

        When ?cf=true is present, filtering and ordering are handled entirely by
        RuntimeDjangoFilterBackend / RuntimeOrderingBackend.  The manual ORM
        filters below are skipped to avoid conflicting with the GC path.
        """
        user = self.request.user

        # Extract roles from the token if available
        role_info = extract_role_from_token(self.request)

        # Get tasks assigned to the user or their roles
        queryset = ApprovalTaskService.get_approval_tasks_for_user(
            user,
            role_ids=role_info['role_ids'],
            has_override_permission=has_override_task_permission(user)
        )

        # GC path: RuntimeDjangoFilterBackend takes over — skip manual filters.
        if self.request.query_params.get('cf'):
            return queryset

        # Legacy path: manual ORM filtering for existing non-cf callers.
        logger.info(f"Initial queryset count: {queryset.count()}")
        logger.info(f"User roles: {list(user.role_assignments.values_list('role__name', flat=True))}")

        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
            logger.info(f"After status filter '{status_filter}', count: {queryset.count()}")

        # Filter by task id (exact match)
        task_id_filter = self.request.query_params.get('id')
        if task_id_filter:
            queryset = queryset.filter(id=task_id_filter)
        
        # Filter by form name
        form_name_filter = self.request.query_params.get('form_name')
        if form_name_filter:
            queryset = queryset.filter(
                workflow_transaction__workflow_template__name__icontains=form_name_filter
            )
        
        # Filter by category
        category_filter = self.request.query_params.get('category')
        if category_filter:
            queryset = queryset.filter(
                workflow_transaction__workflow_template__entity_type__icontains=category_filter
            )

        # Filter by name (entity type / display name)
        name_filter = self.request.query_params.get('name')
        if name_filter:
            queryset = queryset.filter(
                workflow_transaction__workflow_template__entity_type__icontains=name_filter
            )
        
        # Filter by event type
        event_type_filter = self.request.query_params.get('event_type')
        if event_type_filter:
            queryset = queryset.filter(
                workflow_transaction__workflow_template__event_type__icontains=event_type_filter
            )
        
        # Filter by initiated by
        initiated_by_filter = self.request.query_params.get('initiated_by')
        if initiated_by_filter:
            queryset = queryset.filter(
                Q(workflow_transaction__initiator__first_name__icontains=initiated_by_filter) |
                Q(workflow_transaction__initiator__last_name__icontains=initiated_by_filter)
            )
        
        # Filter by date range
        date_from = self.request.query_params.get('date_from')
        if date_from:
            queryset = queryset.filter(workflow_transaction__submission_date__gte=date_from)
        
        date_to = self.request.query_params.get('date_to')
        if date_to:
            queryset = queryset.filter(workflow_transaction__submission_date__lte=date_to)
        
        # Filter by workflow template if provided
        template_filter = self.request.query_params.get('template')
        if template_filter:
            queryset = queryset.filter(workflow_transaction__workflow_template_id=template_filter)
        
        # Filter by entity type if provided
        entity_type_filter = self.request.query_params.get('entity_type')
        if entity_type_filter:
            queryset = queryset.filter(
                workflow_transaction__reference_object_type=entity_type_filter
            )

        # Filter by transaction_id (search)
        transaction_id_filter = self.request.query_params.get('transaction_id')
        if transaction_id_filter:
            queryset = queryset.filter(
                workflow_transaction__transaction_id__icontains=transaction_id_filter
            )

        # Filter by completed date range
        completed_date_from = self.request.query_params.get('completed_date_from')
        if completed_date_from:
            queryset = queryset.filter(completed_date__gte=completed_date_from)
        completed_date_to = self.request.query_params.get('completed_date_to')
        if completed_date_to:
            queryset = queryset.filter(completed_date__lte=completed_date_to)

        # Ordering: allow ordering param (e.g. ordering=-assigned_date or ordering=workflow_transaction__transaction_id)
        allowed_ordering = {
            'id', '-id',
            'assigned_date', '-assigned_date',
            'completed_date', '-completed_date',
            'status', '-status',
            'workflow_transaction__transaction_id', '-workflow_transaction__transaction_id',
            'workflow_transaction__submission_date', '-workflow_transaction__submission_date',
            'workflow_transaction__workflow_template__name', '-workflow_transaction__workflow_template__name',
            'workflow_transaction__workflow_template__entity_type', '-workflow_transaction__workflow_template__entity_type',
            'workflow_transaction__workflow_template__event_type', '-workflow_transaction__workflow_template__event_type',
        }
        ordering_param = self.request.query_params.get('ordering', '-assigned_date')
        order_fields = [f.strip() for f in ordering_param.split(',') if f.strip()]
        valid_ordering = [f for f in order_fields if f in allowed_ordering]
        if valid_ordering:
            return queryset.order_by(*valid_ordering)
        return queryset.order_by('-assigned_date')


class ApprovalTaskDetailView(generics.RetrieveAPIView):
    """
    API view for retrieving approval task details.
    """
    permission_classes = [HasWorkflowViewPermission]
    serializer_class = ApprovalTaskDetailSerializer
    queryset = ApprovalTask.objects.all()
    
    
    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve approval task details.
        """
        instance = self.get_object()
        
        # Use the approval task service to get detailed information
        task_details = ApprovalTaskService.get_approval_task_details(instance.id)
        
        return Response(task_details)


class ApprovalTaskApproveView(generics.GenericAPIView):
    """
    API view for approving an approval task.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ApprovalActionSerializer
    queryset = ApprovalTask.objects.all()
    
    
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        """
        Approve an approval task.
        """
        task = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        ip_address = request.META.get('REMOTE_ADDR', None)
        user_agent = request.META.get('HTTP_USER_AGENT', None)

        # Authorization is enforced inside ApprovalActionService.approve_task
        # via _can_user_approve_task — no duplicate check needed here.
        result = ApprovalActionService.approve_task(
            task_id=task.id,
            user=user,
            comments=serializer.validated_data.get('comments', ''),
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return Response(result)


class ApprovalTaskBulkApproveView(generics.GenericAPIView):
    """
    API view for approving several approval tasks at once.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ApprovalTaskBulkApproveSerializer
    queryset = ApprovalTask.objects.all()

    @swagger_auto_schema(
        operation_description=(
            "Approve several approval tasks. Each task is approved in its own transaction, "
            "so a task that cannot be approved does not block the others."
        ),
        request_body=ApprovalTaskBulkApproveSerializer,
        tags=['workflows']
    )
    def post(self, request, *args, **kwargs):
        """
        Approve the selected approval tasks and report which ones failed.

        Deliberately not wrapped in @transaction.atomic: one request-wide transaction
        would roll back every approval when a single task fails.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Authorization is enforced per task inside ApprovalActionService.approve_task
        result = ApprovalActionService.bulk_approve_tasks(
            task_ids=serializer.validated_data['ids'],
            user=request.user,
            comments=serializer.validated_data.get('comments', ''),
            ip_address=request.META.get('REMOTE_ADDR', None),
            user_agent=request.META.get('HTTP_USER_AGENT', None)
        )

        return Response(result, status=status.HTTP_200_OK)


class ApprovalTaskBulkRejectView(generics.GenericAPIView):
    """
    API view for rejecting several approval tasks at once.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ApprovalTaskBulkRejectSerializer
    queryset = ApprovalTask.objects.all()

    @swagger_auto_schema(
        operation_description=(
            "Reject several approval tasks with one rejection reason. Each task is rejected in its own "
            "transaction, so a task that cannot be rejected does not block the others."
        ),
        request_body=ApprovalTaskBulkRejectSerializer,
        tags=['workflows']
    )
    def post(self, request, *args, **kwargs):
        """
        Reject the selected approval tasks and report which ones failed.

        Deliberately not wrapped in @transaction.atomic: one request-wide transaction
        would roll back every rejection when a single task fails.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Authorization is enforced per task inside ApprovalActionService.reject_task
        result = ApprovalActionService.bulk_reject_tasks(
            task_ids=serializer.validated_data['ids'],
            user=request.user,
            comments=serializer.validated_data['comments'],
            ip_address=request.META.get('REMOTE_ADDR', None),
            user_agent=request.META.get('HTTP_USER_AGENT', None)
        )

        return Response(result, status=status.HTTP_200_OK)


class ApprovalTaskRejectView(generics.GenericAPIView):
    """
    API view for rejecting an approval task.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ApprovalActionSerializer
    queryset = ApprovalTask.objects.all()
    
    
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        """
        Reject an approval task.
        """
        task = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        ip_address = request.META.get('REMOTE_ADDR', None)
        user_agent = request.META.get('HTTP_USER_AGENT', None)

        # Authorization is enforced inside ApprovalActionService.reject_task
        # via _can_user_approve_task — no duplicate check needed here.
        result = ApprovalActionService.reject_task(
            task_id=task.id,
            user=user,
            comments=serializer.validated_data.get('comments', ''),
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return Response(result)


class ApprovalTaskReassignView(generics.GenericAPIView):
    """
    API view for reassigning an approval task.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ApprovalTaskReassignSerializer
    queryset = ApprovalTask.objects.all()
    

    @swagger_auto_schema(
        operation_description="Reassign an approval task to a different user or role",
        request_body=ApprovalTaskReassignSerializer,
        tags=['workflows']
    )
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        """
        Reassign an approval task to a different user or role.
        """
        task = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Authorization (assignee or "Override task" permission) is enforced inside
        # ApprovalActionService.reassign_task via _can_user_approve_task.
        result = ApprovalActionService.reassign_task(
            task_id=task.id,
            user=request.user,
            reason=serializer.validated_data['reason'],
            assigned_to_user_id=serializer.validated_data.get('assigned_to_user'),
            assigned_to_role_id=serializer.validated_data.get('assigned_to_role'),
            ip_address=request.META.get('REMOTE_ADDR', None),
            user_agent=request.META.get('HTTP_USER_AGENT', None)
        )

        return Response(result, status=status.HTTP_200_OK)


class ApprovalTaskCancelView(generics.GenericAPIView):
    """
    API view for cancelling the workflow transaction of an approval task.
    Requires the "Override task" permission.
    """
    permission_classes = [HasWorkflowOverridePermission]
    serializer_class = ApprovalTaskCancelSerializer
    queryset = ApprovalTask.objects.all()

    @swagger_auto_schema(
        operation_description="Cancel the workflow transaction of a pending approval task",
        request_body=ApprovalTaskCancelSerializer,
        tags=['workflows']
    )
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        """
        Cancel the whole workflow transaction the approval task belongs to.
        """
        task = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if task.status != ApprovalStatus.PENDING:
            raise ValidationError(_("Only pending tasks can be cancelled."))

        result = ApprovalActionService.cancel_workflow(
            workflow_transaction_id=task.workflow_transaction_id,
            user=request.user,
            comments=serializer.validated_data.get('comments') or None,
            ip_address=request.META.get('REMOTE_ADDR', None),
            user_agent=request.META.get('HTTP_USER_AGENT', None),
            extra_metadata={
                "task_id": str(task.id),
                "is_override": True
            }
        )
        result['task_id'] = task.id

        return Response(result, status=status.HTTP_200_OK)


class ApprovalTaskOverrideUserListView(APIView):
    """
    API view for listing the users an approval task can be reassigned to.
    Only users with the "Override task" permission can be selected for reassignment.
    """
    permission_classes = [HasWorkflowViewPermission]

    @swagger_auto_schema(
        operation_description="List the users with the Override task permission (reassignment targets)",
        manual_parameters=[
            openapi.Parameter(
                name='search',
                in_=openapi.IN_QUERY,
                description='Filter by first name, last name or email',
                type=openapi.TYPE_STRING,
                required=False
            ),
        ],
        tags=['workflows']
    )
    def get(self, request, format=None):
        """
        Get the users with the Override task permission.
        """
        users = ApprovalTaskService.get_override_task_users(
            company_id=get_current_company_id(),
            search=request.query_params.get('search')
        )

        return Response({
            'results': [
                {
                    'id': user.id,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'email': user.email,
                }
                for user in users
            ]
        })


class ApprovalTaskCountView(APIView):
    """
    API view for getting the count of approval tasks by status.
    """
    permission_classes = [HasWorkflowViewPermission]
    
    
    def get(self, request, format=None):
        """
        Get the count of approval tasks by status.
        """
        user = request.user
        
        # Extract roles from the token if available
        role_info = extract_role_from_token(request)
        
        # Get tasks assigned to the user or their roles with explicit None for status
        queryset = ApprovalTaskService.get_approval_tasks_for_user(
            user,
            status=None,
            role_ids=role_info['role_ids'],
            has_override_permission=has_override_task_permission(user)
        )

        # Count by status
        pending_count = queryset.filter(status='pending').count()
        approved_count = queryset.filter(status='approved').count()
        rejected_count = queryset.filter(status='rejected').count()
        
        return Response({
            'pending': pending_count,
            'approved': approved_count,
            'rejected': rejected_count,
            'total': pending_count + approved_count + rejected_count
        })