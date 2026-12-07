"""
API views for roles in the workflows app.
"""

from rest_framework import views
from rest_framework.response import Response

from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.core.permissions.role_permissions import IsAuthenticated, DenyApplicationAccess

from apps.workflows.services.role_approval_service import RoleApprovalService


class RolesListView(views.APIView):
    """
    List all available roles.
    
    GET: List all available roles
    """
    permission_classes = [IsAuthenticated]
    
    
    # Add Swagger tags to ensure this endpoint appears under "workflow-approval" section
    swagger_tags = ['workflow-approval']
    
    @swagger_auto_schema(
        operation_description="List all available roles",
        operation_id="roles_list",
        tags=['workflow-approval'],
        responses={200: openapi.Schema(
            type=openapi.TYPE_ARRAY,
            items=openapi.Schema(type=openapi.TYPE_OBJECT)
        )}
    )
    def get(self, request, *args, **kwargs):
        """
        Get a list of all available roles.
        
        Returns:
            Response: A response containing a list of available roles.
        """
        roles = RoleApprovalService.get_all_roles()
        return Response(roles)


class RoleDetailView(views.APIView):
    """
    Retrieve detailed information about a role.
    
    GET: Retrieve role details
    """
    permission_classes = [IsAuthenticated]
    
    
    # Add Swagger tags to ensure this endpoint appears under "workflow-approval" section
    swagger_tags = ['workflow-approval']
    
    @swagger_auto_schema(
        operation_description="Retrieve detailed information about a role",
        operation_id="role_detail",
        tags=['workflow-approval'],
        responses={
            200: openapi.Schema(type=openapi.TYPE_OBJECT),
            404: openapi.Response(description="Role not found")
        }
    )
    def get(self, request, role_id, *args, **kwargs):
        """
        Get detailed information about a role.
        
        Args:
            request: The HTTP request.
            role_id: The ID of the role.
            
        Returns:
            Response: A response containing role details.
        """
        role_details = RoleApprovalService.get_role_details(role_id)
        if role_details is None:
            return Response({"detail": "Role not found."}, status=404)
        
        return Response(role_details)


class AssignmentStrategiesView(views.APIView):
    """
    List all available assignment strategies.
    
    GET: List all available assignment strategies
    """
    permission_classes = [DenyApplicationAccess]
    
    
    # Add Swagger tags to ensure this endpoint appears under "workflow-approval" section
    swagger_tags = ['workflow-approval']
    
    @swagger_auto_schema(
        operation_description="List all available assignment strategies",
        operation_id="assignment_strategies_list",
        tags=['workflow-approval'],
        responses={200: openapi.Schema(
            type=openapi.TYPE_ARRAY,
            items=openapi.Schema(type=openapi.TYPE_OBJECT)
        )}
    )
    def get(self, request, *args, **kwargs):
        """
        Get a list of all available assignment strategies.
        
        Returns:
            Response: A response containing a list of available assignment strategies.
        """
        strategies = RoleApprovalService.get_assignment_strategies()
        return Response(strategies)