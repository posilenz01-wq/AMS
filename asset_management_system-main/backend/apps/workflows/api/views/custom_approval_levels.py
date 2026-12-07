"""
Custom API views for approval levels with authentication disabled.
"""

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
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
    HasWorkflowTemplateDeletePermission,
)

class CustomApprovalLevelListCreateView(APIView):
    """
    Custom view to list and create approval levels with authentication disabled.
    
    GET: List approval levels for a workflow template
    POST: Create a new approval level for a workflow template
    """
    permission_classes = [HasWorkflowTemplateViewPermission]
    pagination_class = StandardResultsSetPagination  # Disable pagination for this view

    def get_permissions(self):
        if self.request.method == 'POST':
            self.permission_classes = [HasWorkflowTemplateAddPermission]
        return super().get_permissions()
    
    @swagger_auto_schema(
        operation_description="List all approval levels for a workflow template",
        operation_id="custom_approval_levels_list",
        tags=['workflows'],
        responses={200: ApprovalLevelSerializer(many=True)}
    )
    def get(self, request, workflow_template_id=None, format=None):
        """
        List all approval levels for a workflow template.
        """
        workflow_template = get_object_or_404(
            WorkflowTemplate, pk=workflow_template_id
        )
        
        approval_levels = ApprovalLevel.objects.filter(
            workflow_template=workflow_template
        ).order_by('level')
        
        serializer = ApprovalLevelSerializer(approval_levels, many=True)
        return Response(serializer.data)
    
    @swagger_auto_schema(
        operation_description="Create a new approval level for a workflow template",
        operation_id="custom_approval_levels_create",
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
                'modifiable_fields': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_STRING), description='List of Modifiable Fields of the approval level'),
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
    def post(self, request, workflow_template_id=None, format=None):
        """
        Create a new approval level.
        """
        # Get workflow template
        workflow_template = get_object_or_404(
            WorkflowTemplate, pk=workflow_template_id
        )
        
        # Create serializer with data
        serializer = ApprovalLevelSerializer(
            data=request.data,
            context={'workflow_template': workflow_template, 'request': request, 'view': self}
        )
        
        if serializer.is_valid():
            # Handle level from request data
            level = serializer.validated_data.get('level')
            if not level and 'level' in request.data:
                level = request.data.get('level')
            
            # Get the next available level if not provided in the request
            if not level:
                max_level = ApprovalLevel.objects.filter(
                    workflow_template=workflow_template
                ).order_by('-level').values_list('level', flat=True).first()
                
                level = 1 if max_level is None else max_level + 1
            
            # Save the approval level
            approval_level = serializer.save(
                workflow_template=workflow_template,
                level=level
            )
            
            return Response(
                ApprovalLevelSerializer(approval_level).data,
                status=status.HTTP_201_CREATED
            )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CustomApprovalLevelDetailView(APIView):
    """
    Custom view to retrieve, update or delete an approval level with authentication disabled.
    
    GET: Retrieve approval level details
    PUT: Update an approval level
    DELETE: Delete an approval level
    """
    permission_classes = [HasWorkflowTemplateViewPermission]
    pagination_class = StandardResultsSetPagination  
    
    def get_permissions(self):
        if self.request.method == 'PUT':
            self.permission_classes = [HasWorkflowTemplateAddPermission]
        elif self.request.method == 'DELETE':
            self.permission_classes = [HasWorkflowTemplateDeletePermission]
        return super().get_permissions()

    def get_object(self, workflow_template_id, pk):
        """
        Get the approval level object.
        """
        return get_object_or_404(
            ApprovalLevel,
            workflow_template_id=workflow_template_id,
            pk=pk
        )
    
    @swagger_auto_schema(
        operation_description="Retrieve an approval level",
        operation_id="custom_approval_level_read",
        tags=['workflows'],
        responses={200: ApprovalLevelSerializer}
    )
    def get(self, request, workflow_template_id=None, pk=None, format=None):
        """
        Retrieve an approval level.
        """
        approval_level = self.get_object(workflow_template_id, pk)
        serializer = ApprovalLevelSerializer(approval_level)
        return Response(serializer.data)
    
    @swagger_auto_schema(
        operation_description="Update an approval level",
        operation_id="custom_approval_level_update",
        tags=['workflows'],
        request_body=ApprovalLevelSerializer,
        responses={200: ApprovalLevelSerializer}
    )
    def put(self, request, workflow_template_id=None, pk=None, format=None):
        """
        Update an approval level.
        """
        approval_level = self.get_object(workflow_template_id, pk)
        serializer = ApprovalLevelSerializer(
            approval_level,
            data=request.data,
            context={'workflow_template': approval_level.workflow_template, 'request': request, 'view': self}
        )
        
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @swagger_auto_schema(
        operation_description="Delete an approval level",
        operation_id="custom_approval_level_delete",
        tags=['workflows'],
        responses={204: "No content"}
    )
    def delete(self, request, workflow_template_id=None, pk=None, format=None):
        """
        Delete an approval level and reorder the remaining levels.
        """
        approval_level = self.get_object(workflow_template_id, pk)
        
        with transaction.atomic():
            # Get the level of the instance to be deleted
            deleted_level = approval_level.level
            
            # Delete the instance
            approval_level.delete()
            
            # Reorder the remaining levels
            levels_to_update = ApprovalLevel.objects.filter(
                workflow_template_id=workflow_template_id,
                level__gt=deleted_level
            ).order_by('level')
            
            for level_obj in levels_to_update:
                level_obj.level -= 1
                level_obj.save(update_fields=['level'])
        
        return Response(status=status.HTTP_204_NO_CONTENT)


class CustomApprovalLevelReorderView(APIView):
    """
    Custom view to reorder approval levels with authentication disabled.
    
    POST: Reorder approval levels
    """
    permission_classes = [HasWorkflowTemplateAddPermission]
    
    @swagger_auto_schema(
        operation_description="Reorder approval levels for a workflow template",
        operation_id="custom_approval_levels_reorder",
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
        # First pass: assign temporary levels to avoid unique constraint conflict
        TEMP_OFFSET = 1000
        for item in levels_data:
            level_id = item.get('id')
            level_obj = next((l for l in existing_levels if str(l.id) == level_id), None)
            if level_obj:
                level_obj.level = TEMP_OFFSET + item['level']
                level_obj.save(update_fields=['level'])

        # Second pass: assign correct levels
        for item in levels_data:
            level_id = item.get('id')
            level_obj = next((l for l in existing_levels if str(l.id) == level_id), None)
            if level_obj:
                level_obj.level = item['level']
                level_obj.save(update_fields=['level'])
        
        # Return the updated levels
        updated_levels = ApprovalLevel.objects.filter(
            workflow_template=workflow_template
        ).order_by('level')
        serializer = ApprovalLevelSerializer(updated_levels, many=True)
        
        return Response(serializer.data)