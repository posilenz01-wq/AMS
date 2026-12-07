"""
API views for the workflows app.
"""
import os
from rest_framework import generics, status, filters, views, viewsets
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)
from django.db.models import Min, Max, Avg, Count
# from django.db import transaction, models # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.core.permissions.role_permissions import IsAuthenticated, DenyApplicationAccess

from apps.workflows.models import (
    WorkflowTemplate, WorkflowRoleAssignment, WorkflowCondition
)
from apps.workflows.enums import (
    EntityType, EventType, ConditionOperator, WorkflowPriority
)
from apps.workflows.serializers import (
    WorkflowTemplateSerializer,
    WorkflowRoleAssignmentSerializer,
    WorkflowConditionSerializer
)
from apps.users.models import Role
from apps.core.company_context import get_current_company_id
from apps.workflows.services.dropdown_service import DropdownService
from apps.workflows.services.condition_evaluation_service import ConditionEvaluationService
from apps.core.pagination import StandardResultsSetPagination
from apps.core.utils.mixins import DeleteModelMixin
from apps.workflows.permissions import (
    HasWorkflowViewPermission,
    HasWorkflowTemplateAddPermission,
    HasWorkflowTemplateDeletePermission,
    HasWorkflowTemplateViewPermission
)


class WorkflowTemplateListCreateView(generics.ListCreateAPIView):
    """
    List all workflow templates or create a new one.
    
    GET: List workflow templates with filtering options
    POST: Create a new workflow template
    """
    permission_classes = [HasWorkflowTemplateAddPermission]
    serializer_class = WorkflowTemplateSerializer
    queryset = WorkflowTemplate.objects.all().order_by('-created_at')
    filter_backends = [
        RuntimeDjangoFilterBackend,
        filters.SearchFilter,
        RuntimeOrderingBackend,
    ]
    pagination_class = StandardResultsSetPagination
    table_config_name = "workflow_template"
    search_fields = ["name", "description"]

    def get_permissions(self):

        if self.request.method == 'GET':
            # For GET requests, use the custom permission class
            self.permission_classes = [HasWorkflowTemplateViewPermission]
        elif self.request.method == 'POST':
            self.permission_classes = [HasWorkflowTemplateAddPermission]
        else:
            self.permission_classes = [DenyApplicationAccess]

        return super().get_permissions()
    
    def create(self, request, *args, **kwargs):
        """
        Override create method to explicitly set the company ID.
        """
        print("Creating workflow template with data:", request.data)  # Debugging line
        # Get the serializer data
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Get company ID from company context
        company_id = get_current_company_id()
        if company_id is None:
            raise ValidationError("Company context not found")

        # Create the workflow template with the company ID
        from apps.company.models import Company
        try:
            company = Company.objects.get(id=company_id)
            instance = serializer.save(company=company)
            headers = self.get_success_headers(serializer.data)
            return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
        except Company.DoesNotExist:
            raise ValidationError({
                "code": "company_not_found",
                "detail": f"Company with ID {company_id} not found"
            })


class WorkflowTemplateDetailView(DeleteModelMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a workflow template.
    
    GET: Retrieve workflow template details
    PUT: Update a workflow template
    DELETE: Delete a workflow template
    """
    permission_classes = [HasWorkflowTemplateViewPermission]
    serializer_class = WorkflowTemplateSerializer
    queryset = WorkflowTemplate.objects.all()
    
    lookup_field = "pk"

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH']:
            self.permission_classes = [HasWorkflowTemplateAddPermission]
        elif self.request.method == 'DELETE':
            self.permission_classes = [HasWorkflowTemplateDeletePermission]
        return super().get_permissions()

    def destroy(self, request, *args, **kwargs):
        """
        Delete a workflow template after checking for pending transactions.
        """
        template = self.get_object()

        try:
            with transaction.atomic():
                # Check if template has pending transactions
                from apps.workflows.models_transaction import WorkflowTransaction, ApprovalTask
                if WorkflowTransaction.objects.filter(
                    workflow_template=template,
                    status__in=['pending', 'in_progress']
                ).exists():
                    raise ValidationError('Cannot delete workflow template that has pending transactions')

                # Check if template has pending approval tasks
                if ApprovalTask.objects.filter(
                    workflow_transaction__workflow_template=template,
                    status='pending'
                ).exists():
                    raise ValidationError('Cannot delete workflow template that has pending approval tasks')

                # Delete related objects using related names 
                # We are not deleting the following entities as they willbe stay masked in the database
                
                # template.role_assignments.all().delete()
                # template.conditions.all().delete()
                # template.approval_levels.all().delete()

                # Proceed with deletion
                return super().destroy(request, *args, **kwargs)
        except ValidationError as e:
            raise
        except Exception as e:
            raise


class RoleListView(generics.ListAPIView):
    """
    List all available roles.
    
    GET: List all roles in the organization
    """
    permission_classes = [HasWorkflowViewPermission]
    # serializer_class = UserRoleSerializer
    queryset = Role.objects.all()
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["name", "description"]
    ordering_fields = ["name"]
    pagination_class = StandardResultsSetPagination


class WorkflowRoleAssignmentListCreateView(generics.ListCreateAPIView):
    """
    List all role assignments for a workflow template or create a new one.
    
    GET: List role assignments for a workflow template
    POST: Assign a role to a workflow template
    """
    permission_classes = [HasWorkflowTemplateAddPermission]
    serializer_class = WorkflowRoleAssignmentSerializer
    

    pagination_class = StandardResultsSetPagination
    # Add Swagger tags to ensure this endpoint appears under "workflows" section
    swagger_tags = ['workflows']

    def get_permissions(self):
        if self.request.method == 'GET':
            # For GET requests, use the custom permission class
            self.permission_classes = [HasWorkflowTemplateViewPermission]
        return super().get_permissions()
    
    @swagger_auto_schema(
        operation_description="List all role assignments for a workflow template",
        operation_id="workflow_role_assignments_list",
        tags=['workflows'],
        responses={200: WorkflowRoleAssignmentSerializer(many=True)}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_description="Assign a role to a workflow template. The workflow_template is automatically set from the URL parameter and should not be included in the request body.",
        operation_id="workflow_role_assignments_create",
        tags=['workflows'],
        request_body=WorkflowRoleAssignmentSerializer,
        responses={201: WorkflowRoleAssignmentSerializer}
    )
    def post(self, request, *args, **kwargs):
        # Add workflow_template_id to swagger documentation
        return super().post(request, *args, **kwargs)
    
    def get_queryset(self):
        """
        Get the queryset for the view.
        
        Returns:
            QuerySet: The filtered queryset.
        """
        workflow_template_id = self.kwargs.get('workflow_template_id')
        return WorkflowRoleAssignment.objects.filter(
            workflow_template_id=workflow_template_id
        )
    
    def perform_create(self, serializer):
        """
        Create a new role assignment.
        
        Args:
            serializer: The serializer instance.
        """
        workflow_template_id = self.kwargs.get('workflow_template_id')
        workflow_template = get_object_or_404(
            WorkflowTemplate, pk=workflow_template_id
        )
        # Use the workflow_template_id from the URL instead of requiring it in the payload
        serializer.save(workflow_template=workflow_template)


class WorkflowRoleAssignmentDetailView(generics.RetrieveDestroyAPIView):
    """
    Retrieve or delete a role assignment.
    
    GET: Retrieve role assignment details
    DELETE: Remove a role assignment
    """
    permission_classes = [HasWorkflowTemplateViewPermission]
    serializer_class = WorkflowRoleAssignmentSerializer
    
    lookup_url_kwarg = 'role_assignment_id'
    
    # Add Swagger tags to ensure this endpoint appears under "workflows" section
    swagger_tags = ['workflows']

    def get_permissions(self):
        if self.request.method == 'DELETE':
            self.permission_classes = [HasWorkflowTemplateAddPermission]
        return super().get_permissions()
    
    @swagger_auto_schema(
        operation_description="Retrieve a role assignment",
        operation_id="workflow_role_assignment_read",
        tags=['workflows'],
        responses={200: WorkflowRoleAssignmentSerializer}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_description="Delete a role assignment",
        operation_id="workflow_role_assignment_delete",
        tags=['workflows'],
        responses={204: "No content"}
    )
    def delete(self, request, *args, **kwargs):
        return super().delete(request, *args, **kwargs)
    
    def get_queryset(self):
        """
        Get the queryset for the view.
        
        Returns:
            QuerySet: The filtered queryset.
        """
        workflow_template_id = self.kwargs.get('workflow_template_id')
        return WorkflowRoleAssignment.objects.filter(
            workflow_template_id=workflow_template_id
        )


class WorkflowEventsListView(views.APIView):
    """
    List all available event types for workflow templates.
    
    GET: List all available event types
    """
    permission_classes = [IsAuthenticated]
    
    pagination_class = StandardResultsSetPagination
    
    def get(self, request, *args, **kwargs):
        """
        Get a list of all available event types.
        
        Returns:
            Response: A response containing a list of available event types.
        """
        from apps.workflows.event_config import EventConfig

        entity_type = request.query_params.get('entity_type')
        event_types = EventType

        if entity_type:
            event_types = EventType.get_choices_for_entity(entity_type)
        
        events = []
        for event_type in event_types:
            event_data = {
                'value': event_type.value,
                'label': event_type.label,
                'description': self._get_event_description(event_type.value),
                'db_operation': EventConfig.get_db_operation_for_event(event_type),
                'validation_rules': EventConfig.get_validation_rules_for_event(event_type)
            }
            
            # Get the handler name if available
            handler = EventConfig.get_handler_for_event(event_type)
            if handler:
                event_data['handler'] = handler
            
            events.append(event_data)
        
        return Response(events)
    
    def _get_event_description(self, event_value):
        """
        Get a description for an event type.
        
        Args:
            event_value: The value of the event type.
            
        Returns:
            str: A description of the event type.
        """
        from apps.workflows.event_config import EventConfig
        
        for event_type in EventType:
            if event_type.value == event_value:
                return str(EventConfig.get_event_description(event_type))
        
        return ""

class WorkflowEntitiesListView(views.APIView):
    """
    List all available entity types for workflow templates.

    GET: List all available entity types
    """
    permission_classes = [IsAuthenticated]

    pagination_class = StandardResultsSetPagination

    @swagger_auto_schema(
        operation_description="Get a list of all available entity types for workflow templates.",
        responses={
            200: openapi.Response(
                description='List of entity types retrieved successfully',
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'value': openapi.Schema(type=openapi.TYPE_STRING),
                            'label': openapi.Schema(type=openapi.TYPE_STRING),
                            'description': openapi.Schema(type=openapi.TYPE_STRING)
                        }
                    )
                )
            )
        }
    )
    def get(self, request, *args, **kwargs):
        """
        Get a list of all available entity types.

        Returns:
            Response: A response containing a list of available entity types.
        """
        entities = []
        for entity_type in EntityType:
            entities.append({
                'value': entity_type.value,
                'label': entity_type.label,
                'description': self._get_entity_description(entity_type.value)
            })

        return Response(entities)

    def _get_entity_description(self, entity_value):
        """
        Get a description for an entity type.

        Args:
            entity_value: The value of the entity type.

        Returns:
            str: A description of the entity type.
        """
        descriptions = {
            EntityType.LOCATION.value: "Workflow for managing location information.",
            EntityType.USER.value: "Workflow for managing user accounts.",
            EntityType.ASSET.value: "Workflow for managing asset information.",
            EntityType.ASSET_TRANSFER.value: "Workflow for transferring assets between locations.",
            EntityType.ASSET_DISPOSAL.value: "Workflow for disposing of assets.",
        }

        return descriptions.get(entity_value, "")


class WorkflowTemplateBulkPriorityUpdateView(views.APIView):
    """
    Update priorities for multiple workflow templates.
    
    PATCH: Update priorities for multiple workflow templates
    """
    permission_classes = [IsAuthenticated]
    
    pagination_class = StandardResultsSetPagination
    
    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        """
        Update priorities for multiple workflow templates.
        
        Request body format:
        {
            "priorities": [
                {"id": "uuid1", "priority": 3},
                {"id": "uuid2", "priority": 2},
                ...
            ]
        }
        
        Returns:
            Response: A response containing the updated workflow templates.
        """
        priorities_data = request.data.get('priorities', [])
        
        if not priorities_data:
            raise ValidationError({
                "code": "invalid_input",
                "detail": "No priority data provided."
            })
        
        updated_templates = []
        errors = []
        
        for item in priorities_data:
            template_id = item.get('id')
            priority = item.get('priority')
            
            if not template_id or priority is None:
                errors.append({
                    "id": template_id,
                    "error": "Both id and priority are required."
                })
                continue
            
            try:
                # Validate priority value
                try:
                    priority = int(priority)
                except (ValueError, TypeError):
                    errors.append({
                        "id": template_id,
                        "error": "Priority must be a numeric value"
                    })
                    continue
                
                valid_priorities = [p.value for p in WorkflowPriority]
                if priority not in valid_priorities:
                    errors.append({
                        "id": template_id,
                        "error": f"Priority value must be one of: {', '.join(map(str, valid_priorities))}"
                    })
                    continue
                
                # Get and update the workflow template
                template = WorkflowTemplate.objects.get(pk=template_id)
                template.priority = priority
                template.save(update_fields=["priority", "updated_at"])
                
                # Add to updated templates
                updated_templates.append({
                    "id": str(template.id),
                    "name": template.name,
                    "priority": template.priority
                })
            
            except WorkflowTemplate.DoesNotExist:
                errors.append({
                    "id": template_id,
                    "error": "Workflow template not found."
                })
            except Exception as e:
                errors.append({
                    "id": template_id,
                    "error": str(e)
                })
        
        response_data = {
            "updated": updated_templates,
            "errors": errors
        }
        
        if not updated_templates and errors:
            return Response(response_data, status=status.HTTP_400_BAD_REQUEST)
        
        return Response(response_data)


class WorkflowTemplatePriorityStatsView(views.APIView):
    """
    Get statistics about workflow template priorities.
    
    GET: Get statistics about workflow template priorities
    """
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    
    def get(self, request, *args, **kwargs):
        """
        Get statistics about workflow template priorities.
        
        Returns:
            Response: A response containing priority statistics.
        """
        # Get all workflow templates
        templates = WorkflowTemplate.objects.all()
        
        # Calculate statistics
        stats = templates.aggregate(
            min_priority=Min('priority'),
            max_priority=Max('priority'),
            avg_priority=Avg('priority'),
            total_templates=Count('id')
        )
        
        # Get priority distribution by WorkflowPriority enum values
        priority_distribution = []
        for priority in WorkflowPriority:
            count = templates.filter(priority=priority.value).count()
            priority_distribution.append({
                'priority': priority.value,
                'label': str(priority.label),  # Convert to string to avoid __proxy__ objects
                'count': count
            })
        
        # Get priority by entity type
        priority_by_entity = {}
        for entity_type in EntityType:
            try:
                entity_templates = templates.filter(entity_type=entity_type.value)
                if entity_templates.exists():
                    entity_stats = entity_templates.aggregate(
                        min=Min('priority'),
                        max=Max('priority'),
                        avg=Avg('priority'),
                        count=Count('id')
                    )
                    
                    # Convert Decimal to float to ensure JSON serialization
                    if entity_stats['avg'] is not None:
                        entity_stats['avg'] = float(entity_stats['avg'])
                    
                    # Convert label to string to avoid __proxy__ objects as dictionary keys
                    priority_by_entity[str(entity_type.label)] = entity_stats
            except Exception as e:
                # Log the error but continue processing other entity types
                print(f"Error processing entity type {entity_type.label}: {str(e)}")
        
        # Get priority by event type
        priority_by_event = {}
        for event_type in EventType:
            try:
                event_templates = templates.filter(event_type=event_type.value)
                if event_templates.exists():
                    event_stats = event_templates.aggregate(
                        min=Min('priority'),
                        max=Max('priority'),
                        avg=Avg('priority'),
                        count=Count('id')
                    )
                    
                    # Convert Decimal to float to ensure JSON serialization
                    if event_stats['avg'] is not None:
                        event_stats['avg'] = float(event_stats['avg'])
                    
                    # Convert label to string to avoid __proxy__ objects as dictionary keys
                    priority_by_event[str(event_type.label)] = event_stats
            except Exception as e:
                # Log the error but continue processing other event types
                print(f"Error processing event type {event_type.label}: {str(e)}")
        
        # Also convert the main stats avg to float if it exists
        if stats.get('avg_priority') is not None:
            stats['avg_priority'] = float(stats['avg_priority'])
        
        response_data = {
            'statistics': stats,
            'distribution': priority_distribution,
            'by_entity': priority_by_entity,
            'by_event': priority_by_event
        }
        
        return Response(response_data)


class DropdownFieldValuesView(views.APIView):
    """
    API view for retrieving dropdown field values.
    """
    permission_classes = [IsAuthenticated]
    
    
    @swagger_auto_schema(
        operation_description="Get all possible values for a dropdown field",
        manual_parameters=[
            openapi.Parameter(
                name='entity_type',
                in_=openapi.IN_PATH,
                description='The entity type to get dropdown fields for (e.g., asset, user, location)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                name='field_name',
                in_=openapi.IN_PATH,
                description='The name of the dropdown field to get values for (e.g., status, location, department)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
        ],
        responses={
            200: openapi.Response(
                description='Dropdown values retrieved successfully',
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'value': openapi.Schema(type=openapi.TYPE_STRING),
                            'label': openapi.Schema(type=openapi.TYPE_STRING),
                        }
                    )
                )
            ),
            400: 'Bad Request',
        }
    )
    def get(self, request, field_name, format=None, **kwargs):
        """
        Get all possible values for a dropdown field.
        
        Args:
            request: The HTTP request.
            field_name: The name of the dropdown field.
            format: The response format.
            
        Returns:
            Response: The response containing the dropdown values.
        """
        try:
            values = DropdownService.get_dropdown_values(field_name, **kwargs)
            return Response(values)
        except ValueError as e:
            raise ValidationError(str(e))


class DropdownFieldsView(views.APIView):
    """
    API view for retrieving dropdown fields for an entity type.
    """
    permission_classes = [IsAuthenticated]
    
    
    @swagger_auto_schema(
        operation_description="Get all dropdown fields for an entity type",
        manual_parameters=[
            openapi.Parameter(
                name='entity_type',
                in_=openapi.IN_PATH,
                description='The entity type to get dropdown fields for (e.g., asset, user, location)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                name='event_type',
                in_=openapi.IN_PATH,
                description='The event type to get dropdown fields for (e.g., create, update, delete)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
        ],
        responses={
            200: openapi.Response(
                description='Dropdown fields retrieved successfully',
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'name': openapi.Schema(type=openapi.TYPE_STRING),
                            'display_name': openapi.Schema(type=openapi.TYPE_STRING),
                        }
                    )
                )
            ),
            400: 'Bad Request',
            404: 'Not Found',
        }
    )
    def get(self, request, entity_type, event_type, format=None):
        """
        Get all dropdown fields for an entity type.
        
        Args:
            request: The HTTP request.
            entity_type: The entity type.
            event_type: The event type.
            format: The response format.
            
        Returns:
            Response: The response containing the dropdown fields.
        """
        try:
            # Will fetch fields based on the entity type not based on event type as dropdown fields are generally associated with the entity and not the event. 
            # However, if there are specific dropdown fields that vary based on the event type, we can enhance the logic to handle that as well.
            
            if not entity_type:
                raise ValidationError("Entity type is required to fetch dropdown fields")
            
            # Use the FieldService to get entity-specific fields
            from apps.workflows.services.field_service import FieldService

            all_fields = FieldService.get_fields_for_entity_type(entity_type)
            fields = all_fields.get('dropdown', [])

            return Response(fields)

        except ValueError as e:
            raise


class TextFieldsView(views.APIView):
    """
    API view for retrieving text fields for an entity type.
    """
    permission_classes = [IsAuthenticated]
    
    
    @swagger_auto_schema(
        operation_description="Get all text fields for an entity type",
        manual_parameters=[
            openapi.Parameter(
                name='entity_type',
                in_=openapi.IN_PATH,
                description='The entity type to get text fields for (e.g., asset, user, location)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                name='event_type',
                in_=openapi.IN_PATH,
                description='The event type to get text fields for (e.g., create, update, delete)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
        ],
        responses={
            200: openapi.Response(
                description='Text fields retrieved successfully',
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'name': openapi.Schema(type=openapi.TYPE_STRING),
                            'display_name': openapi.Schema(type=openapi.TYPE_STRING),
                        }
                    )
                )
            ),
            400: 'Bad Request',
            404: 'Not Found',
        }
    )
    def get(self, request, entity_type, event_type, format=None):
        """
        Get all text fields for an entity type.
        
        Args:
            request: The HTTP request.
            entity_type: The entity type.
            event_type: The event type.
            format: The response format.
            
        Returns:
            Response: The response containing the text fields.
        """
        try:
            # Will fetch fields based on the entity type not based on event type as text fields are generally associated with the entity and not the event. 
            # However, if there are specific text fields that vary based on the event type, we can enhance the logic to handle that as well.
            
            if not entity_type:
                raise ValidationError("Entity type is required to fetch text fields")
            
            # Use the FieldService to get entity-specific fields
            from apps.workflows.services.field_service import FieldService
            all_fields = FieldService.get_fields_for_entity_type(entity_type)
            fields = all_fields.get('text', [])
            
            return Response(fields)
            
        except ValueError as e:
            raise


class NumericFieldsView(views.APIView):
    """
    API view for retrieving numeric fields for an entity type.
    """
    permission_classes = [IsAuthenticated]
    
    
    @swagger_auto_schema(
        operation_description="Get all numeric fields for an entity type",
        manual_parameters=[
            openapi.Parameter(
                name='entity_type',
                in_=openapi.IN_PATH,
                description='The entity type to get numeric fields for (e.g., asset, user, location)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                name='event_type',
                in_=openapi.IN_PATH,
                description='The event type to get numeric fields for (e.g., create, update, delete)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
        ],
        responses={
            200: openapi.Response(
                description='Numeric fields retrieved successfully',
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'name': openapi.Schema(type=openapi.TYPE_STRING),
                            'display_name': openapi.Schema(type=openapi.TYPE_STRING),
                        }
                    )
                )
            ),
            400: 'Bad Request',
            404: 'Not Found',
        }
    )
    def get(self, request, entity_type, event_type, format=None):
        """
        Get all numeric fields for an entity type.
        
        Args:
            request: The HTTP request.
            entity_type: The entity type.
            event_type: The event type.
            format: The response format.
            
        Returns:
            Response: The response containing the numeric fields.
        """
        try:
            # Will fetch fields based on the entity type not based on event type as numeric fields are generally associated with the entity and not the event.
            # However, if there are specific numeric fields that vary based on the event type, we can enhance the logic to handle that as well.
            if not entity_type:
                raise ValidationError("Entity type is required to fetch numeric fields")
            
            # Use the FieldService to get entity-specific fields
            from apps.workflows.services.field_service import FieldService
            all_fields = FieldService.get_fields_for_entity_type(entity_type)
            fields = all_fields.get('number', [])

            return Response(fields)

        except ValueError as e:
            raise


class DateFieldsView(views.APIView):
    """
    API view for retrieving date fields for an entity type.
    """
    permission_classes = [IsAuthenticated]
    
    
    @swagger_auto_schema(
        operation_description="Get all date fields for an entity type",
        manual_parameters=[
            openapi.Parameter(
                name='entity_type',
                in_=openapi.IN_PATH,
                description='The entity type to get date fields for (e.g., asset, user, location)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                name='event_type',
                in_=openapi.IN_PATH,
                description='The event type to get date fields for (e.g., create, update, delete)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
        ],
        responses={
            200: openapi.Response(
                description='Date fields retrieved successfully',
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'name': openapi.Schema(type=openapi.TYPE_STRING),
                            'display_name': openapi.Schema(type=openapi.TYPE_STRING),
                        }
                    )
                )
            ),
            400: 'Bad Request',
            404: 'Not Found',
        }
    )
    def get(self, request, entity_type, event_type, format=None):
        """
        Get all date fields for an entity type.
        
        Args:
            request: The HTTP request.
            entity_type: The entity type.
            event_type: The event type.
            format: The response format.
            
        Returns:
            Response: The response containing the date fields.
        """
        try:
            # Date fields can sometimes be specific to certain entity/event combinations (e.g., "purchase_date" for an asset create event), so we can first check if there are any entity/event-specific date fields before falling back to general entity-specific date fields.
            if not entity_type:
                raise ValidationError("Entity type is required to fetch date fields")
            
            # Use the FieldService to get entity-specific fields
            from apps.workflows.services.field_service import FieldService
            all_fields = FieldService.get_fields_for_entity_type(entity_type)
            fields = all_fields.get('date', [])

            return Response(fields)
            
        except ValueError as e:
            raise


class ConditionEvaluationView(views.APIView):
    """
    API view for evaluating workflow conditions.
    """
    permission_classes = [IsAuthenticated]
    
    
    @swagger_auto_schema(
        operation_description="Evaluate workflow conditions for a given data object",
        manual_parameters=[
            openapi.Parameter(
                name='workflow_template_id',
                in_=openapi.IN_PATH,
                description='The ID of the workflow template to evaluate conditions for',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True,
            ),
        ],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['data'],
            properties={
                'data': openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    description='The data object to evaluate conditions against',
                ),
            },
        ),
        responses={
            200: openapi.Response(
                description='Conditions evaluated successfully',
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'result': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        'conditions': openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                properties={
                                    'id': openapi.Schema(type=openapi.TYPE_STRING),
                                    'field_name': openapi.Schema(type=openapi.TYPE_STRING),
                                    'operator': openapi.Schema(type=openapi.TYPE_STRING),
                                    'value': openapi.Schema(type=openapi.TYPE_STRING),
                                    'result': openapi.Schema(type=openapi.TYPE_BOOLEAN),
                                }
                            )
                        ),
                    }
                )
            ),
            400: 'Bad Request',
            404: 'Not Found',
        }
    )
    def post(self, request, workflow_template_id, format=None):
        """
        Evaluate workflow conditions for a given data object.
        
        Args:
            request: The HTTP request.
            workflow_template_id: The workflow template ID.
            format: The response format.
            
        Returns:
            Response: The response containing the evaluation results.
        """
        try:
            # Get the workflow template
            workflow_template = get_object_or_404(WorkflowTemplate, pk=workflow_template_id)
            
            # Get the data object from the request
            data = request.data.get('data', {})
            
            # Evaluate the conditions
            result = ConditionEvaluationService.evaluate_conditions(workflow_template, data)
            
            return Response(result)
        except Exception as e:
            raise ValidationError(str(e))


class WorkflowConditionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for workflow conditions.
    """
    permission_classes = [HasWorkflowTemplateViewPermission]
    serializer_class = WorkflowConditionSerializer
    queryset = WorkflowCondition.objects.select_related('workflow_template').all()
    
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        if self.request.method in ['POST', 'PUT', 'PATCH']:
            self.permission_classes = [HasWorkflowTemplateAddPermission]
        elif self.request.method == 'DELETE':
            self.permission_classes = [HasWorkflowTemplateDeletePermission]
        return super().get_permissions()
    
    @swagger_auto_schema(
        operation_description="List all workflow conditions, optionally filtered by workflow template",
        manual_parameters=[
            openapi.Parameter(
                name='workflow_template_id',
                in_=openapi.IN_QUERY,
                description='Filter conditions by workflow template ID',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=False,
            ),
        ],
        responses={
            200: WorkflowConditionSerializer(many=True),
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_description="Create a new workflow condition",
        request_body=WorkflowConditionSerializer,
        responses={
            201: WorkflowConditionSerializer,
            400: 'Bad Request',
        }
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_description="Retrieve a workflow condition by ID",
        responses={
            200: WorkflowConditionSerializer,
            404: 'Not Found',
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_description="Update a workflow condition",
        request_body=WorkflowConditionSerializer,
        responses={
            200: WorkflowConditionSerializer,
            400: 'Bad Request',
            404: 'Not Found',
        }
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_description="Delete a workflow condition",
        responses={
            204: 'No Content',
            404: 'Not Found',
        }
    )
    def destroy(self, request, *args, **kwargs):
        with transaction.atomic():
            condition = self.get_object()
            condition = WorkflowCondition.objects.select_related('workflow_template').select_for_update().get(
                pk=condition.pk
            )
            workflow_template = WorkflowTemplate.objects.select_for_update().get(
                pk=condition.workflow_template_id
            )

            remaining_conditions_exist = WorkflowCondition.objects.filter(
                workflow_template_id=workflow_template.id
            ).exclude(id=condition.id).exists()

            if not remaining_conditions_exist:
                unconditional_exists = WorkflowTemplate.objects.filter(
                    event_type=workflow_template.event_type,
                    entity_type=workflow_template.entity_type,
                ).exclude(id=workflow_template.id).annotate(
                    condition_count=Count('conditions')
                ).filter(condition_count=0).exists()

                if unconditional_exists:
                    raise ValidationError({
                        "conditions": "At least one condition is required. An unconditional workflow template already exists for this entity and event combination."
                    })

            condition.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
    
    def get_queryset(self):
        """
        Get the queryset for the view.
        
        Returns:
            QuerySet: The filtered queryset.
        """
        queryset = WorkflowCondition.objects.all()
        
        # Filter by workflow template if provided
        workflow_template_id = self.request.query_params.get('workflow_template_id')
        if workflow_template_id:
            queryset = queryset.filter(workflow_template_id=workflow_template_id)
        
        return queryset
    
    def perform_create(self, serializer):
        """
        Create a new workflow condition.
        """
        serializer.save()
    
    def perform_update(self, serializer):
        """
        Update a workflow condition.
        """
        serializer.save()


class OperatorsForFieldView(views.APIView):
    """
    API view for retrieving valid operators for a field.
    """
    permission_classes = [IsAuthenticated]
    
    pagination_class = StandardResultsSetPagination
    
    @swagger_auto_schema(
        operation_description="Get all valid operators for a field",
        manual_parameters=[
            openapi.Parameter(
                name='entity_type',
                in_=openapi.IN_PATH,
                description='The entity type the field belongs to (e.g., asset, user, location)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                name='event_type',
                in_=openapi.IN_PATH,
                description='The event type the field belongs to (e.g., create, update, delete)',
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                name='field_name',
                in_=openapi.IN_PATH,
                description='The name of the field to get operators for',
                type=openapi.TYPE_STRING,
                required=True,
            ),
        ],
        responses={
            200: openapi.Response(
                description='Field operators retrieved successfully',
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'value': openapi.Schema(type=openapi.TYPE_STRING),
                            'label': openapi.Schema(type=openapi.TYPE_STRING),
                        }
                    )
                )
            ),
            400: 'Bad Request',
            404: 'Not Found',
        }
    )
    def get(self, request, field_name, entity_type, event_type, format=None):
        """
        Get all valid operators for a field.
        
        Args:
            request: The HTTP request.
            field_name: The field name.
            entity_type: The entity type.
            event_type: The event type (e.g., create, update, delete).
            format: The response format.
            
        Returns:
            Response: The response containing the valid operators.
        """
        try:
            # Warning: Here we are not using the event type to determine the field type becoz it will not change if the event change
            if not entity_type:
                raise ValidationError("Entity type is required.")
            
            if not field_name:
                raise ValidationError("Field name is required.")
            
            
            from apps.workflows.services.field_service import FieldService
            field_type = FieldService.get_field_type(entity_type, field_name)

            if not field_type:
                raise ValidationError(f"Field '{field_name}' not found for entity type '{entity_type}'.")
            
            operators = FieldService.get_valid_operators(field_type)
            
            # Format the operators
            formatted_operators = []
            for operator in operators:
                for op in ConditionOperator:
                    if op.value == operator:
                        formatted_operators.append({
                            'value': op.value,
                            'label': op.label
                        })
                        break
            
            return Response(formatted_operators)
        except Exception as e:
            raise