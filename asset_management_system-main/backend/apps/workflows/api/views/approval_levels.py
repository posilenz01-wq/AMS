"""
API views for approval levels.
"""

from rest_framework import generics, status, views
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from django.shortcuts import get_object_or_404
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.workflows.models import (
    WorkflowTemplate, ApprovalLevel
)
from apps.workflows.serializers import (
    ApprovalLevelSerializer
)
from apps.core.pagination import StandardResultsSetPagination
from apps.workflows.permissions import (
    HasWorkflowTemplateAddPermission,
    HasWorkflowTemplateViewPermission,
    HasWorkflowTemplateDeletePermission
)


class ApprovalLevelListCreateView(generics.ListCreateAPIView):
    """
    List all approval levels for a workflow template or create a new one.
    
    GET: List approval levels for a workflow template
    POST: Create a new approval level for a workflow template
    """
    # Use standard authentication but allow any authenticated user
    permission_classes = [HasWorkflowTemplateViewPermission]
    
    serializer_class = ApprovalLevelSerializer
    
    pagination_class = StandardResultsSetPagination
    
    # Add Swagger tags to ensure this endpoint appears under "workflows" section
    swagger_tags = ['workflows']

    def get_permissions(self):
        if self.request.method == 'POST':
            self.permission_classes = [HasWorkflowTemplateAddPermission]
        return super().get_permissions()
    
    @swagger_auto_schema(
        operation_description="List all approval levels for a workflow template",
        operation_id="approval_levels_list",
        tags=['workflows'],
        responses={200: ApprovalLevelSerializer(many=True)}
    )
    def get(self, request, workflow_template_id=None, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_description="Create a new approval level for a workflow template",
        operation_id="approval_levels_create",
        tags=['workflows'],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['approval_mode', 'approval_type'],
            properties={
                'level': openapi.Schema(type=openapi.TYPE_INTEGER, description='Level number (optional, will be auto-assigned if not provided)'),
                'description': openapi.Schema(type=openapi.TYPE_STRING, description='Description of the approval level'),
                'approval_mode': openapi.Schema(type=openapi.TYPE_STRING, enum=['user_role', 'specific_user', 'reporting_hierarchy'], description='Approval mode'),
                'approval_type': openapi.Schema(type=openapi.TYPE_STRING, enum=['sequential', 'parallel', 'conditional'], description='Approval type'),
                'user_role': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_UUID, description='User role ID (required if approval_mode is user_role)'),
                'specific_user': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_UUID, description='Specific user ID (required if approval_mode is specific_user)'),
                'reporting_level': openapi.Schema(type=openapi.TYPE_INTEGER, description='Reporting level (required if approval_mode is reporting_hierarchy)'),
                'reminder_sla_value': openapi.Schema(type=openapi.TYPE_INTEGER, description='Reminder SLA value'),
                'reminder_sla_unit': openapi.Schema(type=openapi.TYPE_STRING, enum=['minutes', 'hours', 'days'], description='Reminder SLA unit'),
                'escalation_sla_value': openapi.Schema(type=openapi.TYPE_INTEGER, description='Escalation SLA value'),
                'escalation_sla_unit': openapi.Schema(type=openapi.TYPE_STRING, enum=['minutes', 'hours', 'days'], description='Escalation SLA unit'),
                'approval_required': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='Whether approval is required')
            }
        ),
        responses={201: ApprovalLevelSerializer}
    )
    def post(self, request, workflow_template_id=None, *args, **kwargs):
        return super().post(request, *args, **kwargs)
    
    def get_queryset(self):
        """
        Get the queryset for the view.
        
        Returns:
            QuerySet: The filtered queryset.
        """
        workflow_template_id = self.kwargs.get('workflow_template_id')
        if workflow_template_id:
            return ApprovalLevel.objects.filter(
                workflow_template_id=workflow_template_id
            ).order_by('level')
        return ApprovalLevel.objects.all().order_by('workflow_template', 'level')
    
    def perform_create(self, serializer):
        """
        Create a new approval level.
        
        Args:
            serializer: The serializer instance.
        """
        # Get workflow_template_id from URL kwargs or request data
        workflow_template_id = self.kwargs.get('workflow_template_id')
        if not workflow_template_id and 'workflow_template' in self.request.data:
            workflow_template_id = self.request.data.get('workflow_template')
        
        workflow_template = get_object_or_404(
            WorkflowTemplate, pk=workflow_template_id
        )
        
        # Handle level from request data
        level = serializer.validated_data.get('level')
        if not level and 'level' in self.request.data:
            level = self.request.data.get('level')
        
        # Get the next available level if not provided in the request
        if not level:
            max_level = ApprovalLevel.objects.filter(
                workflow_template=workflow_template
            ).order_by('-level').values_list('level', flat=True).first()
            
            level = 1 if max_level is None else max_level + 1
        
        serializer.save(
            workflow_template=workflow_template,
            level=level
        )


class ApprovalLevelDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete an approval level.
    
    GET: Retrieve approval level details
    PUT: Update an approval level
    DELETE: Delete an approval level
    """
    # Explicitly disable authentication
    # Use standard authentication but allow any authenticated user
    permission_classes = [HasWorkflowTemplateViewPermission]
    
    serializer_class = ApprovalLevelSerializer
    
    lookup_url_kwarg = 'pk'
    
    # Add Swagger tags to ensure this endpoint appears under "workflow-approval" section
    swagger_tags = ['workflows']

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH']:
            self.permission_classes = [HasWorkflowTemplateAddPermission]
        elif self.request.method == 'DELETE':
            self.permission_classes = [HasWorkflowTemplateDeletePermission]
        return super().get_permissions()
    
    @swagger_auto_schema(
        operation_description="Retrieve an approval level",
        operation_id="approval_level_read",
        tags=['workflows'],
        responses={200: ApprovalLevelSerializer}
    )
    def get(self, request, workflow_template_id=None, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_description="Update an approval level",
        operation_id="approval_level_update",
        tags=['workflows'],
        request_body=ApprovalLevelSerializer,
        responses={200: ApprovalLevelSerializer}
    )
    def put(self, request, workflow_template_id=None, *args, **kwargs):
        return super().put(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_description="Delete an approval level",
        operation_id="approval_level_delete",
        tags=['workflows'],
        responses={204: "No content"}
    )
    def delete(self, request, workflow_template_id=None, *args, **kwargs):
        return super().delete(request, *args, **kwargs)
    
    def get_queryset(self):
        """
        Get the queryset for the view.
        
        Returns:
            QuerySet: The filtered queryset.
        """
        workflow_template_id = self.kwargs.get('workflow_template_id')
        return ApprovalLevel.objects.filter(
            workflow_template_id=workflow_template_id
        )
    
    def perform_destroy(self, instance):
        """
        Delete an approval level and reorder the remaining levels.
        
        Args:
            instance: The approval level instance to delete.
        """
        with transaction.atomic():
            # Get the level of the instance to be deleted
            deleted_level = instance.level
            
            # Delete the instance
            instance.delete()
            
            # Reorder the remaining levels
            levels_to_update = ApprovalLevel.objects.filter(
                workflow_template=instance.workflow_template,
                level__gt=deleted_level
            ).order_by('level')
            
            for level_obj in levels_to_update:
                level_obj.level -= 1
                level_obj.save(update_fields=['level'])


class ApprovalLevelReorderView(views.APIView):
    """
    Reorder approval levels for a workflow template.
    
    POST: Reorder approval levels
    """
    # Explicitly disable authentication
    # Use standard authentication but allow any authenticated user
    permission_classes = [HasWorkflowTemplateAddPermission]
    
    
    # Add Swagger tags to ensure this endpoint appears under "workflow-approval" section
    swagger_tags = ['workflows']
    
    @swagger_auto_schema(
        operation_description="Reorder approval levels for a workflow template",
        operation_id="approval_levels_reorder",
        tags=['workflows'],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['levels'],
            properties={
                'levels': openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        required=['id', 'level'],
                        properties={
                            'id': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_UUID),
                            'level': openapi.Schema(type=openapi.TYPE_INTEGER)
                        }
                    )
                )
            }
        ),
        responses={200: ApprovalLevelSerializer(many=True)}
    )
    
    @transaction.atomic
    def post(self, request, workflow_template_id=None, format=None):
        """
        Reorder approval levels.
        
        Request body format:
        {
            "levels": [
                {"id": "uuid1", "level": 1},
                {"id": "uuid2", "level": 2},
                ...
            ]
        }
        
        Args:
            request: The HTTP request.
            workflow_template_id: The workflow template ID.
            format: The response format.
            
        Returns:
            Response: The response containing the reordered approval levels.
        """
        workflow_template = get_object_or_404(
            WorkflowTemplate, pk=workflow_template_id
        )
        
        levels_data = request.data.get('levels', [])
        
        if not levels_data:
            return Response(
                {"detail": "No levels provided."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate that all levels belong to the workflow template
        level_ids = [item.get('id') for item in levels_data]
        existing_levels = ApprovalLevel.objects.filter(
            workflow_template=workflow_template,
            id__in=level_ids
        )
        
        if len(existing_levels) != len(level_ids):
            return Response(
                {"detail": "One or more levels do not exist or do not belong to this workflow template."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate that all level numbers are unique and sequential
        level_numbers = [item.get('level') for item in levels_data]
        if sorted(level_numbers) != list(range(1, len(level_numbers) + 1)):
            return Response(
                {"detail": "Level numbers must be unique and sequential starting from 1."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update the levels
        for item in levels_data:
            level_id = item.get('id')
            level_number = item.get('level')
            
            level_obj = next((l for l in existing_levels if str(l.id) == level_id), None)
            if level_obj:
                level_obj.level = level_number
                level_obj.save(update_fields=['level'])
        
        # Return the updated levels
        updated_levels = ApprovalLevel.objects.filter(
            workflow_template=workflow_template
        ).order_by('level')
        serializer = ApprovalLevelSerializer(updated_levels, many=True)
        
        return Response(serializer.data)


# Test view for approval levels
class ApprovalLevelTestView(APIView):
    """
    Test view for approval levels.
    """
    # Use standard authentication but allow any authenticated user
    permission_classes = [HasWorkflowTemplateViewPermission]
    
    
    @swagger_auto_schema(
        operation_description="Test endpoint for approval levels",
        operation_id="approval_levels_test",
        tags=['workflows'],
        responses={200: "Success"}
    )
    def get(self, request, workflow_template_id=None, format=None):
        """
        Test endpoint for approval levels.
        """
        return Response({"message": "Test endpoint working", "workflow_template_id": workflow_template_id})