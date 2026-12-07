"""
API views for retrieving field metadata for workflow conditions.
"""

from rest_framework import views
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.core.permissions.role_permissions import IsAuthenticated


class FieldMetadataView(views.APIView):
    """
    API view for retrieving field metadata for an entity type.
    
    GET: Get field metadata for an entity type
    
    Query Parameters:
        entity_type (required): The entity type to get field metadata for.
                          Example: 'asset', 'location', 'user'
    """
    permission_classes = [IsAuthenticated]
    
    
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                name='entity_type',
                in_=openapi.IN_QUERY,
                description='The entity type to get field metadata for (e.g., Location, Asset, User).',
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                name='event_type',
                in_=openapi.IN_QUERY,
                description='The event type to get field metadata for (e.g., Create, Update, Delete).',
                type=openapi.TYPE_STRING,
                required=True,
            ),
        ],
        responses={
            200: openapi.Response(
                description='Field metadata retrieved successfully',
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'name': openapi.Schema(type=openapi.TYPE_STRING),
                            'label': openapi.Schema(type=openapi.TYPE_STRING),
                            'type': openapi.Schema(type=openapi.TYPE_STRING),
                            'operators': openapi.Schema(
                                type=openapi.TYPE_ARRAY,
                                items=openapi.Schema(type=openapi.TYPE_STRING)
                            ),
                        }
                    )
                )
            ),
            400: 'Bad Request',
            404: 'Not Found'
        }
    )
    def get(self, request, format=None):
        """
        Get field metadata for an entity type.
        
        Args:
            request: The HTTP request.
            format: The response format.
            
        Query Parameters:
            entity_type (required): The entity type to get field metadata for.
                              Example: 'asset', 'location', 'user'
            
        Returns:
            Response: The response containing the field metadata.
        """
        from apps.workflows.services.field_service import FieldService
        entity_type = request.query_params.get('entity_type')
        event_type = request.query_params.get('event_type')
        if not entity_type or not event_type:
            raise ValidationError("Both Entity type and Event type are required.")
        
        try:
            fields = FieldService.get_fields_for_entity_type(entity_type)   # Validate entity type  : dict
            
            all_fields:list = []
            for field_type, field_list in fields.items():
                all_fields.extend(field_list)
            
            # Get field metadata
            field_metadata:list = []
            for field in all_fields:
                field_type = FieldService.get_field_type(entity_type, field['name'])   # Updated to use FieldService
                if field_type:
                    operators = FieldService.get_valid_operators(field_type)
                    field_metadata.append({
                        "name": field['name'],
                        "label": field['label'],
                        "type": field_type,
                        "operators": operators
                    })
            
            return Response(field_metadata)
        except Exception as e:
            raise
