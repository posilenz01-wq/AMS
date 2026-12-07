"""
API views for approval modes in the workflows app.
"""

from rest_framework import views
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.core.permissions.role_permissions import IsAuthenticated
from apps.workflows.services.approval_service import ApprovalService


class ApprovalModesListView(views.APIView):
    """
    List all available approval modes.
    
    GET: List all available approval modes
    """
    permission_classes = [IsAuthenticated]
    
    # Add Swagger tags to ensure this endpoint appears under "workflow-approval" section
    swagger_tags = ['workflow-approval']
    
    @swagger_auto_schema(
        operation_description="List all available approval modes",
        operation_id="approval_modes_list",
        tags=['workflow-approval'],
        responses={200: openapi.Schema(
            type=openapi.TYPE_ARRAY,
            items=openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'id': openapi.Schema(type=openapi.TYPE_STRING),
                    'name': openapi.Schema(type=openapi.TYPE_STRING),
                    'description': openapi.Schema(type=openapi.TYPE_STRING)
                }
            )
        )}
    )
    def get(self, request, *args, **kwargs):
        """
        Get a list of all available approval modes.
        
        Returns:
            Response: A response containing a list of available approval modes.
        """
        modes = ApprovalService.get_available_approval_modes()
        return Response(modes)